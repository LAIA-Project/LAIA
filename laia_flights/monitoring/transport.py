"""Authenticated, bounded, at-least-once shipping of durable monitoring events."""
from contextlib import closing
from http.client import HTTPException
import ipaddress
import json
import math
import os
from pathlib import Path
import ssl
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener


MAX_REQUEST_BYTES = 16 * 1024 * 1024
MAX_ACK_BYTES = 64 * 1024
MAX_LABEL_EVENTS = 2000


class TransportError(RuntimeError):
    """A sanitized delivery/configuration error; queued events remain durable."""


def validate_token(value):
    if (not isinstance(value, str) or not 24 <= len(value) <= 4096
            or any(not 33 <= ord(character) <= 126 for character in value)):
        raise TransportError("Monitoring token must contain at least 24 visible ASCII characters")
    return value


def read_secret(path=None, env_name="MONITORING_INGEST_TOKEN"):
    """Read one token from an explicit file or an environment variable.

    Secret files may end with a newline. Embedded newlines and all whitespace
    inside the actual token are rejected. No credentials are written to disk.
    """
    if path is not None:
        try:
            with Path(path).open(encoding="utf-8") as stream:
                value = stream.read(8193)
        except (OSError, UnicodeError, TypeError, ValueError):
            raise TransportError("Unable to read monitoring token file") from None
        return validate_token(value.rstrip("\r\n"))
    if not isinstance(env_name, str) or not env_name or "=" in env_name or "\x00" in env_name:
        raise TransportError("Invalid monitoring token environment variable name")
    return validate_token(os.environ.get(env_name))


def _endpoint(target, allow_http):
    if (not isinstance(target, str) or not target or any(c.isspace() for c in target)
            or any(ord(c) < 32 or ord(c) == 127 for c in target) or "\\" in target):
        raise TransportError("Monitoring target must be an absolute HTTP(S) URL")
    if type(allow_http) is not bool:
        raise TransportError("allow_http must be a boolean")
    try:
        parsed = urlsplit(target)
        hostname, port = parsed.hostname, parsed.port
        if (parsed.scheme.lower() not in {"http", "https"} or not hostname
                or parsed.username is not None or parsed.password is not None
                or "@" in parsed.netloc or "?" in target or "#" in target
                or (port is not None and not 1 <= port <= 65535)):
            raise ValueError
        loopback = hostname.lower() == "localhost"
        try:
            loopback = loopback or ipaddress.ip_address(hostname).is_loopback
        except ValueError:
            pass
        if parsed.scheme.lower() == "http" and not (loopback or allow_http):
            raise TransportError("HTTPS is required for a non-loopback monitoring target")
        return urlunsplit((parsed.scheme.lower(), parsed.netloc,
                           parsed.path.rstrip("/") + "/ingest", "", ""))
    except TransportError:
        raise
    except (ValueError, TypeError):
        raise TransportError("Invalid monitoring target URL") from None


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Even a redirect to another path must not forward the bearer token.
        return None


def _payload(events, field="events"):
    prefix = b'{"events":[],"labels":[' if field == "labels" else b'{"events":['
    suffix = b"]}"
    payload = bytearray(prefix)
    sequences = []
    for event in events:
        try:
            encoded = json.dumps(event, separators=(",", ":"), ensure_ascii=False,
                                 allow_nan=False).encode("utf-8", "backslashreplace")
        except (TypeError, ValueError, UnicodeError):
            raise TransportError("A queued monitoring event cannot be encoded") from None
        if len(payload) + len(encoded) + len(suffix) + bool(sequences) > MAX_REQUEST_BYTES:
            if not sequences:
                raise TransportError("One queued monitoring event exceeds the delivery limit")
            break
        if sequences:
            payload.extend(b",")
        payload.extend(encoded)
        sequences.append(event["sequence"])
    payload.extend(suffix)
    return sequences, bytes(payload)


def _acknowledge(opener, endpoint, token, payload, timeout):
    request = Request(endpoint, data=payload, method="POST", headers={
        "Authorization": "Bearer " + token, "Content-Type": "application/json",
        "Accept": "application/json",
    })
    try:
        with opener.open(request, timeout=timeout) as response:
            if response.status != 200:
                raise TransportError("Monitoring receiver did not acknowledge the batch")
            content = response.read(MAX_ACK_BYTES + 1)
            if len(content) > MAX_ACK_BYTES:
                raise TransportError("Monitoring acknowledgement exceeds the size limit")
            return json.loads(content.decode("utf-8"))
    except (HTTPError, URLError, OSError, HTTPException, ValueError, UnicodeError):
        raise TransportError("Monitoring delivery failed; queued events were retained") from None


def _confirmed(counts, keys, expected):
    return (isinstance(counts, dict) and counts.keys() == keys
            and all(type(value) is int and value >= 0 for value in counts.values())
            and sum(counts.values()) == expected)


def ship_once(store, target, token, *, batch_size=100, checkpoint_name="central",
              timeout=10, allow_http=False, ca_file=None):
    """Ship bounded request and label batches, advancing each cursor after acknowledgement."""
    endpoint = _endpoint(target, allow_http)
    token = validate_token(token)
    handlers = [_NoRedirect()]
    if ca_file is not None:
        if not endpoint.startswith("https://"):
            raise TransportError("A monitoring CA file requires an HTTPS target")
        try:
            context = ssl.create_default_context()
            context.load_verify_locations(cafile=os.fspath(ca_file))
        except (OSError, TypeError, ValueError):
            raise TransportError("Unable to load monitoring CA certificate file") from None
        handlers.append(HTTPSHandler(context=context))
    try:
        valid_timeout = type(timeout) in {int, float} and math.isfinite(timeout) and timeout > 0
    except OverflowError:
        valid_timeout = False
    if not valid_timeout:
        raise TransportError("Monitoring timeout must be a finite positive number")
    if type(batch_size) is not int or not 1 <= batch_size <= 100:
        raise TransportError("Monitoring batch_size must be between 1 and 100")
    opener = build_opener(*handlers)
    label_checkpoint_name = checkpoint_name + ":labels"
    sent = labels_sent = 0
    try:
        checkpoint = store.get_checkpoint(checkpoint_name)
        with closing(store.iter_requests(after_sequence=checkpoint, limit=batch_size)) as events:
            selected, payload = _payload(events)
        if selected:
            ack = _acknowledge(opener, endpoint, token, payload, timeout)
            if not _confirmed(ack, {"inserted", "duplicates"}, len(selected)):
                raise TransportError("Monitoring receiver did not confirm the complete request batch")
            sent, checkpoint = len(selected), selected[-1]
            store.set_checkpoint(checkpoint_name, checkpoint)
        after = store.get_checkpoint(label_checkpoint_name)
        with closing(store.iter_labels(after, checkpoint, MAX_LABEL_EVENTS)) as events:
            selected, payload = _payload(events, "labels")
        if selected:
            ack = _acknowledge(opener, endpoint, token, payload, timeout)
            if (not isinstance(ack, dict) or ack.keys() != {"inserted", "duplicates", "labels"}
                    or not _confirmed({k: ack[k] for k in ("inserted", "duplicates")}, {"inserted", "duplicates"}, 0)
                    or not _confirmed(ack["labels"], {"inserted", "duplicates", "expired", "conflicts"}, len(selected))):
                raise TransportError("Monitoring receiver did not confirm the complete label batch")
            labels_sent = len(selected)
            store.set_checkpoint(label_checkpoint_name, selected[-1])
        pending = store.queue_status(checkpoint_name)["pending_count"]
    except TransportError:
        raise
    except Exception:
        raise TransportError("Unable to read or acknowledge the delivery queue; retry is safe") from None
    result = {"sent": sent, "checkpoint": checkpoint, "pending_count": pending}
    if labels_sent:
        result["labels_sent"] = labels_sent
    return result
