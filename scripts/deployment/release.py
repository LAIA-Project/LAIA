"""Validate release identities, select immutable artifacts and retain recovery bundles."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def file_sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def require(value, pattern, field):
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        raise ValueError(f"Invalid {field}")
    return value


def identifier(value):
    if type(value) is int and value > 0:
        return str(value)
    return require(value, r"[1-9][0-9]*", "run/artifact identifier")


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON field")
        result[key] = value
    return result


def load(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 65536:
        raise ValueError("Expected a regular release record below 64 KiB")
    raw = path.read_bytes()
    return json.loads(raw, object_pairs_hook=unique_keys), raw


def candidate(data, repository, tree=None, delivery_run=None, attempt=None):
    require(repository, r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", "repository")
    source, training = data["source"], data["training"]
    if data["phase"] != "candidate" or source["repository"] != repository or source["branch"] != "develop":
        raise ValueError("Candidate origin/phase mismatch")
    for key in ("sha", "tree"):
        require(source[key], r"[0-9a-f]{40}", "source " + key)
    identifier(source["ci_run_id"])
    run, run_attempt = identifier(training["delivery_run_id"]), identifier(training["attempt"])
    if data["release_id"] != f"r{run}-{run_attempt}":
        raise ValueError("Release ID does not match Delivery")
    require(training["model_sha256"], r"[0-9a-f]{64}", "model checksum")
    if 'mlflow' in training:
        reference = training['mlflow']
        require(reference['run_id'], r'[0-9a-f]{32}', 'MLflow run ID')
        require(reference['model_name'], r'[A-Za-z0-9_.-]{1,128}', 'MLflow model name')
        identifier(reference['model_version'])
    serving = data["serving"]
    model_format = serving.get("format", "legacy")
    if model_format == "legacy":
        image_name = "ml-flask-app"
    elif model_format == "operational-cascade":
        image_name = "operational-cascade"
        require(training.get("feature_config_sha256"), r"[0-9a-f]{64}", "feature configuration checksum")
        require(serving.get("report_sha256"), r"[0-9a-f]{64}", "candidate report checksum")
        if "evaluation" in data:
            evaluation = data["evaluation"]
            identifier(evaluation["q4_run_id"])
            identifier(evaluation["q4_attempt"])
            for field in ("report_sha256", "seed_sha256", "january_seed_sha256"):
                require(evaluation.get(field), r"[0-9a-f]{64}", "Q4 " + field)
            provenance_fields = [field for field in ("data_manifest_sha256", "dvc_pointer_sha256")
                                 if field in evaluation]
            if len(provenance_fields) != 1:
                raise ValueError("Exactly one Q4 data provenance method is required")
            require(evaluation[provenance_fields[0]], r"[0-9a-f]{64}", "Q4 data checksum")
            if "history" in data:
                raise ValueError("Candidate cannot combine evaluated and direct history")
        else:
            history = data["history"]
            if history.get("kind") != "october-2023":
                raise ValueError("Invalid direct history source")
            require(history.get("sha256"), r"[0-9a-f]{64}", "history seed checksum")
    else:
        raise ValueError("Unsupported serving format")
    prefix = f"ghcr.io/{repository.lower()}/{image_name}@sha256:"
    require(data["serving"]["image"], re.escape(prefix) + r"[0-9a-f]{64}", "immutable image")
    if data.get("previous_sha256") is not None:
        raise ValueError("Candidate must start the release chain")
    if tree is not None and source["tree"] != tree:
        raise ValueError("Source tree mismatch")
    if delivery_run is not None and run != identifier(delivery_run):
        raise ValueError("Delivery run mismatch")
    if attempt is not None and run_attempt != identifier(attempt):
        raise ValueError("Delivery attempt mismatch")
    values = {"RELEASE_ID": data["release_id"], "SOURCE_SHA": source["sha"], "TREE": source["tree"],
              "MODEL_SHA256": training["model_sha256"], "IMAGE": data["serving"]["image"]}
    if 'feature_config_sha256' in training:
        values['FEATURE_CONFIG_SHA256'] = require(training['feature_config_sha256'],
                                                  r'[0-9a-f]{64}', 'feature configuration checksum')
    if model_format == "operational-cascade":
        values["SERVING_FORMAT"] = model_format
        values["REPORT_SHA256"] = serving["report_sha256"]
        if "evaluation" in data:
            values["Q4_RUN_ID"] = identifier(evaluation["q4_run_id"])
            values["Q4_ATTEMPT"] = identifier(evaluation["q4_attempt"])
            values["Q4_REPORT_SHA256"] = evaluation["report_sha256"]
            values["SEED_SHA256"] = evaluation["january_seed_sha256"]
            values["SEED_RUN_ID"] = values["Q4_RUN_ID"]
            values["SEED_ATTEMPT"] = values["Q4_ATTEMPT"]
            values["SEED_FILENAME"] = "january-seed.sqlite"
        else:
            values["SEED_SHA256"] = history["sha256"]
            values["SEED_RUN_ID"] = run
            values["SEED_ATTEMPT"] = run_attempt
            values["SEED_FILENAME"] = "october-seed.sqlite"
    return values


def chain(data, staged, raw, repository, tree, staging_run):
    require(tree, r"[0-9a-f]{40}", "expected source tree")
    values = candidate(data, repository, tree=tree)
    if (staged["phase"] != "staging" or staged["result"] != "pass"
            or staged["release_id"] != data["release_id"]
            or staged["previous_sha256"] != hashlib.sha256(raw).hexdigest()
            or identifier(staged["staging_run_id"]) != identifier(staging_run)):
        raise ValueError("Invalid or failed Staging chain")
    identifier(staged.get("staging_attempt", "1"))
    return values


def operational_q4(evidence, raw, *, repository, source_sha, tree, run, attempt, candidate_report_sha256):
    """Admit only full Q4 evidence bound to the exact workflow and candidate."""
    require(repository, r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", "repository")
    require(source_sha, r"[0-9a-f]{40}", "source SHA")
    require(tree, r"[0-9a-f]{40}", "source tree")
    require(candidate_report_sha256, r"[0-9a-f]{64}", "candidate report checksum")
    report = json.loads(raw, object_pairs_hook=unique_keys)
    if not isinstance(report, dict):
        raise ValueError("Invalid Q4 report")
    expected = {
        "repository": repository, "source_sha": source_sha, "source_tree": tree,
        "q4_run_id": identifier(run), "q4_attempt": identifier(attempt),
        "candidate_report_sha256": candidate_report_sha256,
        "report_sha256": hashlib.sha256(raw).hexdigest(),
    }
    if any(evidence.get(key) != value for key, value in expected.items()):
        raise ValueError("Q4 evidence identity mismatch")
    seed = require(evidence.get("seed_sha256"), r"[0-9a-f]{64}", "Q4 seed checksum")
    if "january_seed_sha256" in evidence:
        require(evidence["january_seed_sha256"], r"[0-9a-f]{64}", "January seed checksum")
    if (report.get("scope") != "q4_inference_only"
            or report.get("trusted_candidate_report_sha256") != candidate_report_sha256
            or report.get("history_seed_sha256") != seed
            or not isinstance(report.get("scores"), dict)
            or type(report["scores"].get("count")) is not int
            or report["scores"]["count"] < 1):
        raise ValueError("Q4 report is incomplete or differs from its evidence")
    sources = report.get("source_sha256")
    if (not isinstance(sources, dict) or len(sources) != 3
            or any(not isinstance(name, str) or not isinstance(digest, str)
                   or re.fullmatch(r"[0-9a-f]{64}", digest) is None for name, digest in sources.items())
            or len({Path(name).name for name in sources}) != 3):
        raise ValueError("Q4 archive evidence mismatch")
    methods = [field for field in ("data_manifest_sha256", "dvc_pointer_sha256") if field in evidence]
    if len(methods) != 1:
        raise ValueError("Exactly one Q4 data provenance method is required")
    checksum = require(evidence[methods[0]], r"[0-9a-f]{64}", "Q4 data checksum")
    if methods[0] == "data_manifest_sha256":
        manifest = report.get("trusted_data_manifest")
        if (not isinstance(manifest, dict) or manifest.get("manifest_sha256") != checksum
                or report.get("dvc") is not None
                or {Path(name).name: digest for name, digest in sources.items()} != manifest.get("archive_sha256")):
            raise ValueError("Q4 manifest evidence mismatch")
    else:
        dvc = report.get("dvc")
        if (not isinstance(dvc, dict) or dvc.get("pointer_sha256") != checksum
                or dvc.get("dvc_version") != "3.67.1" or report.get("trusted_data_manifest") is not None):
            raise ValueError("Q4 DVC evidence mismatch")
    return expected["report_sha256"]


def check_run(run, repository, run_id, path, event, attempt=None, sha=None):
    if (identifier(run["id"]) != identifier(run_id) or run["status"] != "completed"
            or run["conclusion"] != "success" or run["event"] != event or run["path"] != path
            or run["head_repository"]["full_name"] != repository):
        raise ValueError("Workflow provenance mismatch")
    if attempt is not None and identifier(run["run_attempt"]) != identifier(attempt):
        raise ValueError("Workflow attempt mismatch")
    if sha is not None and (run["head_sha"] != sha or run["head_branch"] != "develop"):
        raise ValueError("CI tested a different source")


class GitHub:
    def __init__(self, repository):
        require(repository, r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", "repository")
        self.repository = repository
        self.deadline = time.monotonic() + 180

    def get(self, path):
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("GitHub release lookup exceeded its time budget")
        headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        if os.environ.get("GH_TOKEN"):
            headers["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]
        request = Request(f"https://api.github.com/repos/{self.repository}/{path}", headers=headers)
        with urlopen(request, timeout=min(20, remaining)) as response:
            return json.load(response)


def matching_ci_run(api, sha):
    """Find a successful develop push CI run for the exact Q4 source."""
    require(sha, r"[0-9a-f]{40}", "source SHA")
    for page in range(1, 21):
        query = urlencode({"event": "push", "branch": "develop", "head_sha": sha,
                           "status": "success", "per_page": 100, "page": page})
        runs = api.get("actions/workflows/1_ci.yml/runs?" + query)["workflow_runs"]
        for run in runs:
            try:
                check_run(run, api.repository, run["id"], ".github/workflows/1_ci.yml", "push", sha=sha)
            except (KeyError, TypeError, ValueError):
                continue
            return identifier(run["id"])
        if len(runs) < 100:
            break
    raise ValueError("No successful develop CI run for the Q4 source")


def provenance(api, data, staged=None):
    source, training = data["source"], data["training"]
    check_run(api.get("actions/runs/" + identifier(source["ci_run_id"])), source["repository"],
              source["ci_run_id"], ".github/workflows/1_ci.yml", "push", sha=source["sha"])
    direct = data["serving"].get("format") == "operational-cascade" and "history" in data
    check_run(api.get("actions/runs/" + identifier(training["delivery_run_id"])), source["repository"],
              training["delivery_run_id"], ".github/workflows/2_delivery.yml",
              "workflow_dispatch" if direct else "workflow_run", attempt=training["attempt"],
              sha=source["sha"] if direct else None)
    if data["serving"].get("format") == "operational-cascade" and not direct:
        evaluation = data["evaluation"]
        workflow = ("5_operational_q4.yml" if "dvc_pointer_sha256" in evaluation
                    else "6_operational_direct_q4.yml")
        check_run(api.get("actions/runs/" + identifier(evaluation["q4_run_id"])), source["repository"],
                  evaluation["q4_run_id"], ".github/workflows/" + workflow, "workflow_dispatch",
                  attempt=evaluation["q4_attempt"], sha=source["sha"])
    if staged is not None:
        check_run(api.get("actions/runs/" + identifier(staged["staging_run_id"])), source["repository"],
                  staged["staging_run_id"], ".github/workflows/3_staging.yml", "workflow_run",
                  attempt=staged.get("staging_attempt", "1"))


def timestamp(value):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("Artifact timestamp needs a timezone")
    return parsed


def select_artifact(api, tree, staging_run="", now=None):
    """Newest creation time, then artifact ID, across all pages; successful Staging only."""
    require(tree, r"[0-9a-f]{40}", "tree")
    if staging_run:
        identifier(staging_run)
    now = now or datetime.now(timezone.utc)
    artifacts = {}
    for page in range(1, 21):
        query = urlencode({"name": "staged-" + tree, "per_page": 100, "page": page})
        batch = api.get("actions/artifacts?" + query)["artifacts"]
        for item in batch:
            run_id = identifier(item["workflow_run"]["id"])
            if (item["name"] == "staged-" + tree and item["expired"] is False
                    and timestamp(item["expires_at"]) > now
                    and (not staging_run or run_id == staging_run)):
                artifacts[identifier(item["id"])] = item
        if len(batch) < 100:
            break
    else:
        raise ValueError("Artifact pagination limit reached; refusing a partial selection")
    ordered = sorted(artifacts.values(), key=lambda a: (timestamp(a["created_at"]), int(a["id"])), reverse=True)
    for item in ordered:
        run_id = identifier(item["workflow_run"]["id"])
        run = api.get("actions/runs/" + run_id)
        try:
            check_run(run, api.repository, run_id, ".github/workflows/3_staging.yml", "workflow_run")
        except (ValueError, KeyError, TypeError):
            continue
        return {"artifact_id": identifier(item["id"]), "run_id": run_id, "tree": tree}
    raise ValueError("No successful, unexpired staged release; use an explicitly verified recovery bundle")


def write(path, raw, replace=False):
    """Atomic records. Immutable copies may only be repeated with identical bytes."""
    path = Path(path)
    if path.is_symlink():
        raise ValueError("Refusing a symlinked release record")
    if not replace and path.exists():
        if path.read_bytes() != raw:
            raise ValueError("Refusing to replace immutable release evidence")
        return
    fd, name = tempfile.mkstemp(prefix=".release-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(name, 0o660)
        if replace:
            os.replace(name, path)
        else:
            os.link(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def directory(path):
    if Path(path).is_symlink():
        raise ValueError("Refusing a symlinked release directory")
    subprocess.run(["install", "-d", "-m", "0770", str(path)], check=True)
    return Path(path)


def retain(candidate_path, repository, root, staging_path=None):
    data, raw = load(candidate_path)
    candidate(data, repository)
    root = Path(root).resolve(strict=True)
    release = directory(root / data["release_id"])
    write(release / "candidate.json", raw)
    if staging_path:
        staged, staged_raw = load(staging_path)
        identifier(staged["staging_run_id"])
        attempt = identifier(staged.get("staging_attempt", "1"))
        if (staged["release_id"] != data["release_id"] or staged["phase"] != "staging"
                or staged["result"] not in ("pass", "fail")
                or staged["previous_sha256"] != hashlib.sha256(raw).hexdigest()):
            raise ValueError("Invalid Staging record")
        name = f"staging-{staged['staging_run_id']}-{attempt}"
        write(release / (name + ".json"), staged_raw)
        if staged["result"] == "pass":
            archive = directory(release / name)
            write(archive / "candidate.json", raw)
            write(archive / "staging.json", staged_raw)
            write(release / "staging.json", staged_raw, replace=True)
    return release


def recover(root, reference, destination, repository, tree, staging_run=""):
    require(reference, r"r[1-9][0-9]*-[1-9][0-9]*/staging-[1-9][0-9]*-[1-9][0-9]*", "recovery reference")
    path = Path(root).resolve(strict=True)
    for part in reference.split("/"):
        path = path / part
        if path.is_symlink():
            raise ValueError("Refusing a symlinked recovery bundle")
    data, raw = load(path / "candidate.json")
    staged, staged_raw = load(path / "staging.json")
    run = identifier(staged["staging_run_id"])
    expected = f"{data['release_id']}/staging-{run}-{identifier(staged.get('staging_attempt', '1'))}"
    if reference != expected or (staging_run and staging_run != run):
        raise ValueError("Recovery identity mismatch")
    chain(data, staged, raw, repository, tree, run)
    write(Path(destination) / "candidate.json", raw)
    write(Path(destination) / "staging.json", staged_raw)
    return {"tree": tree, "run_id": run, "artifact_id": ""}


def emit(path, values):
    with open(path, "a", encoding="utf-8") as stream:
        for key, value in values.items():
            if "\n" in str(value) or "\r" in str(value):
                raise ValueError("Invalid workflow output")
            stream.write(f"{key}={value}\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("candidate", "chain", "record", "select", "operational-q4"))
    parser.add_argument("--repository", default=os.environ.get("GITHUB_REPOSITORY"), required="GITHUB_REPOSITORY" not in os.environ)
    for name in ("candidate", "staging", "tree", "delivery-run", "attempt", "staging-run", "github-env", "persist-root", "directory", "run-id", "source-sha", "recovery-release", "destination", "github-output", "evidence", "report", "candidate-report-sha256"):
        parser.add_argument("--" + name)
    parser.add_argument("--result", choices=("pass", "fail"))
    parser.add_argument("--archive-root", default="/srv/releases")
    parser.add_argument("--check-provenance", action="store_true")
    args = parser.parse_args()
    if args.operation == "operational-q4":
        evidence, _ = load(args.evidence)
        path = Path(args.report)
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 16 * 1024 * 1024:
            raise ValueError("Expected a regular Q4 report below 16 MiB")
        report_hash = operational_q4(
            evidence, path.read_bytes(), repository=args.repository, source_sha=args.source_sha, tree=args.tree,
            run=args.run_id, attempt=args.attempt, candidate_report_sha256=args.candidate_report_sha256)
        if args.check_provenance:
            api = GitHub(args.repository)
            run = api.get("actions/runs/" + identifier(args.run_id))
            workflow = ("5_operational_q4.yml" if "dvc_pointer_sha256" in evidence
                        else "6_operational_direct_q4.yml")
            check_run(run, args.repository, args.run_id, ".github/workflows/" + workflow,
                      "workflow_dispatch", attempt=args.attempt, sha=args.source_sha)
            ci_run = matching_ci_run(api, args.source_sha)
        else:
            ci_run = None
        if args.github_env:
            values = {"Q4_REPORT_SHA256": report_hash}
            if ci_run is not None:
                values["CI_RUN_ID"] = ci_run
            emit(args.github_env, values)
        return
    if args.operation == "select":
        sha = require(args.source_sha, r"[0-9a-f]{40}", "source SHA")
        api = GitHub(args.repository)
        commit = api.get("git/commits/" + sha)
        if commit["sha"] != sha:
            raise ValueError("Resolved commit mismatch")
        tree = require(commit["tree"]["sha"], r"[0-9a-f]{40}", "resolved tree")
        values = (recover(args.archive_root, args.recovery_release, args.destination, args.repository, tree, args.staging_run or "")
                  if args.recovery_release else select_artifact(api, tree, args.staging_run or ""))
        emit(args.github_output, values)
        return
    data, raw = load(args.candidate)
    if args.operation == "record":
        candidate(data, args.repository)
        if args.result is None:
            raise ValueError("Staging result is required")
        staged = {"release_id": data["release_id"], "phase": "staging", "result": args.result,
                  "staging_run_id": identifier(args.run_id), "staging_attempt": identifier(args.attempt),
                  "validated_at": datetime.now(timezone.utc).isoformat(), "previous_sha256": hashlib.sha256(raw).hexdigest()}
        path = Path(args.directory) / "staging.json"
        write(path, (json.dumps(staged, sort_keys=True) + "\n").encode())
        retain(args.candidate, args.repository, args.persist_root, path)
        return
    staged = load(args.staging)[0] if args.operation == "chain" else None
    values = (chain(data, staged, raw, args.repository, args.tree, args.staging_run) if staged is not None
              else candidate(data, args.repository, args.tree, args.delivery_run, args.attempt))
    if args.check_provenance:
        provenance(GitHub(args.repository), data, staged)
    if args.persist_root:
        retain(args.candidate, args.repository, args.persist_root)
    if args.github_env:
        emit(args.github_env, values)


if __name__ == "__main__":
    main()
