# Private VM monitoring transport and HTTPS ingress

This is an operator configuration guide, not evidence that a deployment has
passed. Consult [the local validation record](2_VALIDATION.md) for executed tests
and [the architecture](0_ARCHITECTURE.md) for the full acceptance checklist.
Use production-only event volumes; keep fixture traffic in a separate stack.

## Fixed private routes

| Route | Role | Backend |
| --- | --- | --- |
| VM2 `10.17.0.230:80` | Existing business API entrance | VM2 loopback `8000` |
| VM2 `https://10.17.0.230/metrics` | Authenticated producer metrics for VM3 | VM2 loopback `8000` |
| VM2 `https://10.17.0.230/health` | Independent HTTPS readiness probe | VM2 loopback `8000` |
| VM3 `https://10.17.0.166` | Ingestion and protected reports | VM3 loopback `8002` |
| VM3 `https://10.17.0.166:8443` | Authenticated Grafana | VM3 loopback `3000` |

The producer-metrics TLS virtual host is separate from the existing business
proxy. Correct that proxy's upstream only after checking the actual serving
port and keeping a restorable copy of its previous configuration.

## Certificates and runtime credentials

Create a private CA and two server leaf certificates in the authorized operator
environment. The monitor certificate must contain `subjectAltName=IP:10.17.0.166`;
the producer certificate must contain `subjectAltName=IP:10.17.0.230`. Require
`basicConstraints=critical,CA:FALSE` and `extendedKeyUsage=serverAuth` on the
leaves. The CA must have CA basic constraints and certificate-signing key usage.
Verify both chains, expiry and IP identities before installation.

Keep the CA private signing key on its protected signing host. Generate the VM2
server key on VM2 and transfer only its CSR to the signing host, then return the
signed leaf certificate and public CA. No private key belongs in a release
bundle, Docker image, Git history, application logs or project transcript.

| Host | Runtime certificate path |
| --- | --- |
| VM3 | `/etc/laia/tls/monitor-server.crt` |
| VM3 | `/etc/laia/tls/monitor-server.key` |
| VM2 | `/etc/laia/tls/producer-server.crt` |
| VM2 | `/etc/laia/tls/producer-server.key` |
| VM2 and VM3 | `/etc/laia/tls/monitor-ca.crt` |

Server private keys must be root-owned with mode `0600`; public certificates
may be root-owned `0644`. Nginx's root master reads the private keys. Store any
CA signing key in a separate root-only directory with mode `0700`. Restrict
token files to their actual service reader group, as described in the
[operator guide](1_LOCAL_MONITORING.md). File paths and public CA certificates
can be deployment configuration; actual ingestion/read tokens and Grafana
passwords remain host runtime secrets.

Grafana browsers also need to trust the public CA through the administrator's
approved trust-installation process after checking its fingerprint through a
trusted channel. A CA mounted into the shipper or collectors does not configure
browser trust. Never distribute the signing private key with the public CA.

## Install the reverse proxies

Use [the VM3 template](../../deploy/monitoring/nginx/vm3-monitoring.conf) and
[the VM2 template](../../deploy/monitoring/nginx/vm2-producer-metrics.conf) as
Nginx `http`-context includes. The VM3 file contains a `map` for Grafana Live
WebSocket upgrades. Preserve any unrelated sites and existing business routes.
The template authenticates ingestion/read requests at the application backend,
and restricts producer-metrics requests to the expected machine addresses.

Run `sudo nginx -t` before reloading Nginx. If the check fails, retain the running
configuration and repair the candidate. Reload only the validated candidate;
then check both old business access and the new HTTPS routes.

Keep central `8002`, Grafana `3000`, Prometheus `9090` and Alertmanager `9093`
bound to loopback. Configure Grafana with
`GF_SERVER_ROOT_URL=https://10.17.0.166:8443/` and
`GF_SERVER_PROTOCOL=http`; TLS terminates at Nginx and Grafana uses the external
HTTPS URL for its links. This root deployment does not need subpath rewriting.

Allow only the necessary source/port pairs in the VM firewall: VM2 to VM3
`443`, VM3 to VM2 `443`, and approved VPN administrator sources to VM3 `8443`
and any approved report-viewing route. Retain SSH management access while
applying firewall changes. Do not broadly expose unencrypted container ports.

## Verified event shipping

Mount the public CA from `/etc/laia/tls/monitor-ca.crt` on VM2 as a read-only
file at `/run/certs/monitor-ca.crt` in the shipper. The required target is
`https://10.17.0.166`; the CLI appends `/ingest` internally. Supply the actual
ingestion token only through its protected file.

```console
python -m scripts.monitoring.monitoring ship --db /spool/events.sqlite3 --target https://10.17.0.166 --token-file /run/secrets/ingest_token --ca-file /run/certs/monitor-ca.crt --interval 5
```

`--ca-file` can also be supplied by `MONITORING_CA_FILE`. An explicit CA extends
the system roots while preserving certificate-chain and hostname/IP checks.
Without it, normal system trust applies. A missing/malformed file fails even
with an empty queue. A CA file with an HTTP target is rejected. Never disable
certificate verification or use the private HTTP test exception for VM traffic.

For VM3 Prometheus, mount the same public CA and configure the producer scrape
job with `scheme: https`, target `10.17.0.230:443`, the read-token file and
`tls_config.ca_file: /run/certs/monitor-ca.crt`. Keep certificate verification
enabled. Its independent blackbox probe also needs the CA in its own container
and corresponding TLS configuration; trust mounted into another container is
not automatically shared.

## VM3 Compose overlay

Use [the VM overlay](../../deploy/monitoring/compose.vm.yaml) with the base
central stack. It selects independent VM Prometheus and blackbox configuration
and production discovery targets, mounts the public CA read-only into both
collectors, and sets Grafana's external root URL. Node-exporter discovery stays
empty until actual approved host exporters are configured. Keep the local
simulation overlay out of this invocation.

Load the reviewed monitoring image bundle into VM3 before startup and put its
local immutable `sha256:` image ID in `LAIA_MONITORING_IMAGE`. Check that
`docker image inspect "$LAIA_MONITORING_IMAGE" --format '{{.Id}}'` returns that
same ID. The runtime environment file contains paths and image identity; actual
tokens/passwords remain in the existing protected secret files. Set
`LAIA_MONITOR_CA_FILE=/etc/laia/tls/monitor-ca.crt` or use that overlay default.

Run from the installed release root, with the operator's actual runtime
environment file:

```console
docker compose --env-file /etc/laia/config/monitoring.env -f deploy/monitoring/compose.yaml -f deploy/monitoring/compose.vm.yaml config --quiet
docker compose --env-file /etc/laia/config/monitoring.env -f deploy/monitoring/compose.yaml -f deploy/monitoring/compose.vm.yaml up -d --no-build --wait --wait-timeout 120
```

The base monitoring service retains its source-build definition for local
development, so `--no-build` is mandatory here. The two Python services have
`pull_policy: never`; they use the explicitly loaded image. Obtain the pinned
third-party service images through the approved operator provisioning process
before the acceptance run.

The VM blackbox module rejects plaintext targets, redirects and non-200
responses. It validates the CA and IP identity for both HTTPS health probes;
Prometheus independently validates VM2's certificate while scraping its
authenticated metrics. Startup of VM3 is separate from activation of VM2's
metrics/probe routes. Until VM2 is approved and connected, those producer
targets correctly report down and must not be represented as passed end-to-end
acceptance.

## Acceptance and recovery

1. Validate both proxies, certificate chains and IP SANs. An untrusted CA and a
   wrong server identity must fail. Missing/wrong Bearer credentials must fail.
2. Check serving readiness and authenticated producer metrics through VM2's TLS
   proxy. Check central readiness through VM3 TLS and authenticated Grafana
   login through `8443`, including Grafana Live WebSocket routing.
3. Submit an approved prediction with complete flight identity. Reconcile its
   original request ID between the VM2 spool and VM3 ledger, then confirm the
   queue is acknowledged and repeated delivery does not create new events.
4. In an approved maintenance window, exercise central outage/recovery, process
   restarts and consistent database backup/restore. Verify retained predictions,
   labels and delivery checkpoints. Restoring only a container is insufficient
   if a database schema also changed.
5. Check actual Prometheus targets, dashboard data, rule evaluation and the
   selected notification receiver. A private local receiver provides durable
   local evidence; external notification delivery needs its own configured and
   authorized destination.

Retain the previous API image/container and Nginx configuration until new
readiness and monitoring forwarding pass. Use consistent pre-migration database
backups when reverting to code with an older schema. Configure certificate
expiry monitoring and a renewal process; an expired certificate intentionally
stops forwarding while preserving queued events.

## Primary references

- [Nginx WebSocket proxying](https://nginx.org/en/docs/http/websocket.html)
  explains forwarding `Upgrade` and `Connection` explicitly.
- [Grafana reverse proxy guide](https://grafana.com/tutorials/run-grafana-behind-a-proxy/)
  covers root URL, HTTPS termination and Grafana Live forwarding.
- [Grafana server configuration](https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/#server)
  defines the external root URL and internal protocol settings.
- [Python 3.10 TLS contexts](https://docs.python.org/3.10/library/ssl.html#ssl.create_default_context)
  describes default verification and additional trusted authorities.
