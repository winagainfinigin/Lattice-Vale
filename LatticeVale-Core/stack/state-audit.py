#!/usr/bin/env python3
"""Read-only Hermes stack state audit.

The state file is advisory. Status is derived from the filesystem, selected options,
container state, and Hermes config whenever possible. No secrets are printed.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import subprocess
import time
import shutil
import sys
import urllib.request
import urllib.error
from urllib.parse import urlsplit
from pathlib import Path
from typing import Any

try:
    from latticevale_arch import (
        classify_backends, parse_compatibility, parse_env_state, probe_hardware,
        validate_runtime_policy_document, validate_runtime_policy_state,
    )
except Exception:
    classify_backends = None
    parse_compatibility = None
    parse_env_state = None
    probe_hardware = None
    validate_runtime_policy_document = None
    validate_runtime_policy_state = None

STATES = {"NOT_INSTALLED", "PARTIAL", "CONFIGURED", "STOPPED", "STARTING", "RUNNING", "BROKEN", "OUTDATED", "DISABLED", "UNKNOWN"}
STARTUP_GRACE_SECONDS = 300
AUDIT_TIMINGS = False

# The installer manages the rootful Engine in this distro. Auditing must never follow a
# caller's remote Docker context and report/mutate state from a different daemon.
for _name in ("DOCKER_CONTEXT", "DOCKER_TLS", "DOCKER_TLS_VERIFY", "DOCKER_CERT_PATH", "DOCKER_API_VERSION"):
    os.environ.pop(_name, None)
os.environ["DOCKER_HOST"] = "unix:///var/run/docker.sock"


def run(cmd: list[str], cwd: Path | None = None, timeout: int = 8) -> tuple[int, str]:
    started = time.monotonic()
    rc = 127
    label = Path(cmd[0]).name
    if label == 'docker' and len(cmd) > 1 and cmd[1] in ('compose', 'exec', 'inspect', 'ps', 'info'):
        label += ' ' + cmd[1]
    if label.startswith('python') and len(cmd) > 1 and Path(cmd[1]).name == 'resource-burst-controller.py':
        label = 'resource snapshot verifier'
    if AUDIT_TIMINGS:
        print(f'Audit probe starting: {label} (limit {timeout}s)', file=sys.stderr, flush=True)
    try:
        p = subprocess.run(cmd, cwd=str(cwd) if cwd else None, text=True, stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, timeout=timeout, check=False)
        rc = p.returncode
        return rc, p.stdout.strip()
    except subprocess.TimeoutExpired:
        rc = 124
        return rc, ""
    except Exception:
        return rc, ""
    finally:
        if AUDIT_TIMINGS or rc == 124:
            print(f'Audit probe finished: {label} exit={rc} elapsed={time.monotonic()-started:.2f}s', file=sys.stderr, flush=True)


def normalize_wsl_networking_mode(value: Any) -> str:
    """Keep the persisted VirtioProxy spelling; never equate NAT with fallback."""
    modes = set()
    for line in str(value or "").splitlines():
        mode = line.strip().lower()
        if mode == "consomme":
            mode = "virtioproxy"
        if mode in {"nat", "mirrored", "virtioproxy", "bridged", "none"}:
            modes.add(mode)
    return next(iter(modes)) if len(modes) == 1 else ""


def observe_wsl_networking(saved: Any, offline: bool, find=shutil.which, probe=run) -> dict:
    mode = normalize_wsl_networking_mode(saved)
    result = {"savedPolicy": mode or "unknown", "effectiveMode": "unknown",
              "status": "UNVERIFIED", "detail": "offline; effective mode not probed"}
    if offline:
        return result
    executable = find("wslinfo")
    if not executable:
        result["detail"] = "wslinfo unavailable; transport not inferred"
        return result
    rc, output = probe([executable, "--networking-mode"], timeout=5)
    live = normalize_wsl_networking_mode(output) if rc == 0 else ""
    if not live:
        result["detail"] = f"effective mode unavailable or unrecognized (probe exit={rc}); transport not inferred"
        return result
    result["effectiveMode"] = live
    if live == "none":
        result.update(status="DISCONNECTED", detail="WSL reports no networking; check actual transport and host state")
    elif not mode:
        result["detail"] = "effective mode observed; saved topology unknown; transport not inferred"
    elif live != mode:
        result.update(status="MISMATCH", detail="effective mode differs from saved policy; transport not inferred")
    else:
        result.update(status="OBSERVED", detail="mode agrees with saved policy; not a transport test")
    return result


def read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def dependency_readiness(service: str, argv: list[str], probe, observed_health: str = "unknown") -> dict:
    """Classify an independent local dependency probe without exposing its output.

    Docker's own health check is separate evidence; disagreement is not a broken
    dependency diagnosis. The caller supplies only fixed service/command values.
    """
    rc, output = probe(["docker", "exec", "hermes-" + service, *argv], timeout=8)
    if rc == 0 and (argv[0] == "pg_isready" or output.strip() == "PONG"):
        status, detail = "READY", "independent readiness probe passed"
    else:
        status = "UNVERIFIED"
        if rc == 124:
            detail = "bounded independent probe timed out"
        elif rc == 127:
            detail = "independent probe executable or transport unavailable"
        elif rc == 0:
            detail = "independent probe returned unexpected response"
        else:
            detail = "independent probe returned nonzero; cause not established"
    health = observed_health if observed_health in {"healthy", "unhealthy", "starting"} else "unknown"
    return {"status": status, "exit": rc, "detail": detail, "dockerHealth": health,
            "disagreesWithDockerHealth": (status == "UNVERIFIED" and health == "healthy")}


def recorded_profile_activation(maintenance: dict, name: str, now: int) -> dict | None:
    """Return only allowlisted historical observation fields, never provider data."""
    if not isinstance(maintenance, dict):
        return None
    activation = maintenance.get("activation")
    if not isinstance(activation, dict) or activation.get("status") not in {"assessed", "deferred"}:
        return None
    profiles = activation.get("profiles")
    if not isinstance(profiles, dict):
        return None
    row = profiles.get(name)
    if not isinstance(row, dict) or row.get("status") not in {"current", "excluded", "deferred"}:
        return None
    stamp = row.get("observedAt")
    if type(stamp) is not int or not 0 < stamp <= now:
        return None
    result = {"status": row["status"], "observedAt": stamp,
              "scope": "historical fresh-agent activation/exclusion; not live memory I/O"}
    cid = row.get("containerId")
    if isinstance(cid, str) and re.fullmatch(r"[0-9a-f]{64}", cid):
        result["containerId"] = cid
    revision = row.get("pluginRevision")
    if isinstance(revision, str) and re.fullmatch(r"[0-9a-f]{40}", revision):
        result["pluginRevision"] = revision
    return result


def qmd_index_observation(root: Path, *, now: int | None = None) -> dict:
    """Recorded indexer progress, not a semantic-query or live-process proof."""
    now = int(time.time()) if now is None else now
    path = root / "data/qmd/config/latticevale-index-status.json"
    result = {"status":"UNVERIFIED", "scope":"recorded indexing cycle; MCP/semantic query not tested"}
    try:
        if path.resolve() != path or not path.is_file() or path.stat().st_size > 16384:
            return result
        state = json.loads(path.read_text(encoding="utf-8"))
        phase = state.get("phase"); stamp = state.get("observedAt"); interval = state.get("intervalSeconds")
        if (state.get("schema") != 1 or phase not in {"initializing","indexing","updated","complete","collection-failed","update-failed","embedding-failed"} or
                type(stamp) is not int or not 0 < stamp <= now or type(interval) is not int or interval <= 0):
            return result
        result.update(phase=phase, observedAt=stamp, intervalSeconds=interval)
        for key in ("lastAttempt","lastUpdateSuccess","lastEmbeddingSuccess","lastCycleSuccess"):
            value = state.get(key)
            if type(value) is int and 0 < value <= stamp:
                result[key] = value
        index = root / "data/qmd/cache/index.sqlite"
        result["indexFileAccessible"] = index.resolve() == index and index.is_file() and os.access(index, os.R_OK)
        if phase.endswith("-failed"):
            result["status"] = "FAILED_ATTEMPT"
        elif now - stamp > interval + max(300, interval // 10):
            result["status"] = "OVERDUE_OR_LONG_RUNNING"
        elif phase == "complete" and result.get("lastCycleSuccess") == stamp and result["indexFileAccessible"]:
            result["status"] = "RECORDED_SUCCESS"
        elif phase != "complete":
            result["status"] = "IN_PROGRESS_OR_STARTING"
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return result


def recorded_floating_image_digests(root: Path) -> list[str]:
    """Inspect recorded (not remote) floating tags, without exposing .env secrets."""
    inventory = read_json(root / "data/latticevale/managed-upstreams.json", {})
    images = inventory.get("images", {}) if isinstance(inventory, dict) else {}
    if not isinstance(images, dict):
        return []
    rows = []
    for key in ("HERMES_IMAGE", "SYNAPSE_IMAGE", "SEARXNG_IMAGE", "OLLAMA_IMAGE"):
        item = images.get(key)
        if not isinstance(item, dict):
            continue
        ref = item.get("declaredRef")
        # Never print arbitrary user-controlled image names (possible credentials).
        if not isinstance(ref, str) or not re.fullmatch(r"[A-Za-z0-9._/-]+:latest", ref):
            continue
        digests = item.get("repoDigests")
        digests = digests if isinstance(digests, list) else []
        hashes = sorted({match.group(1) for entry in digests if isinstance(entry, str)
                         if (match := re.fullmatch(r"[A-Za-z0-9._/-]+@sha256:([0-9a-fA-F]{64})", entry))})
        rows.append(f"{key}={ref} digest=" + ("sha256:" + hashes[0] if hashes else "unavailable"))
    return rows


def recorded_hermes_image_identity(root: Path) -> str:
    """Print only validated recorded identity fields, never a custom image reference."""
    inventory = read_json(root / "data/latticevale/managed-upstreams.json", {})
    item = inventory.get("hermesContainer") if isinstance(inventory, dict) else None
    if not isinstance(item, dict) or item.get("available") is not True:
        return "unavailable"
    image = item.get("imageId")
    container = item.get("containerId")
    if (not isinstance(image, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", image)
            or not isinstance(container, str) or not re.fullmatch(r"[0-9a-f]{64}", container)):
        return "unavailable"
    rev = item.get("revisionLabel")
    revision = rev if isinstance(rev, str) and re.fullmatch(r"[0-9a-f]{40}", rev) else "unavailable"
    match = item.get("matchesDeclaredImage")
    running = item.get("running")
    observed = inventory.get("resolvedAt")
    stamp = observed if isinstance(observed, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9:.]+Z", observed) else "unavailable"
    return (f"at={stamp} image={image} container={container} "
            f"running={str(running).lower() if type(running) is bool else 'unknown'} "
            f"matches-declared-tag={str(match).lower() if type(match) is bool else 'unknown'} "
            f"revision-label={revision}")


def parse_memory_size_bytes(value: Any) -> int:
    """Parse Docker/Compose memory-size syntax using Docker's binary k/m/g semantics."""
    if isinstance(value, (int, float)):
        return int(value)
    raw = str(value or "").strip().lower()
    if not raw:
        return 0
    if raw.isdigit():
        return int(raw)
    m = re.fullmatch(r"([0-9]+(?:\.[0-9]+)?)\s*([kmgt]?i?b?)", raw)
    if not m:
        return 0
    number = float(m.group(1))
    unit = m.group(2)
    multipliers = {
        "": 1, "b": 1,
        "k": 1024, "kb": 1024, "ki": 1024, "kib": 1024,
        "m": 1024**2, "mb": 1024**2, "mi": 1024**2, "mib": 1024**2,
        "g": 1024**3, "gb": 1024**3, "gi": 1024**3, "gib": 1024**3,
        "t": 1024**4, "tb": 1024**4, "ti": 1024**4, "tib": 1024**4,
    }
    return int(number * multipliers.get(unit, 0))


def parse_cpu_nanos(value: Any) -> int:
    """Convert a Compose cpus value to Docker NanoCPUs."""
    try:
        return int(round(float(value or 0) * 1_000_000_000))
    except (TypeError, ValueError):
        return 0


def effective_compose_resource_limits(root: Path) -> dict[str, tuple[int, int]]:
    """Return final Compose (memory bytes, NanoCPUs) after user overrides."""
    rc, out = run(["docker", "compose", "config", "--format", "json"], cwd=root, timeout=15)
    if rc != 0 or not out:
        return {}
    try:
        data = json.loads(out)
    except Exception:
        return {}
    result: dict[str, tuple[int, int]] = {}
    services = data.get("services") if isinstance(data, dict) else None
    if not isinstance(services, dict):
        return result
    for name, cfg in services.items():
        if isinstance(cfg, dict):
            memory = parse_memory_size_bytes(cfg.get("mem_limit"))
            cpu_nanos = parse_cpu_nanos(cfg.get("cpus"))
            if memory > 0 or cpu_nanos > 0:
                result[str(name)] = (memory, cpu_nanos)
    return result


def effective_compose_memory_limits(root: Path) -> dict[str, int]:
    """Backward-compatible memory-only view used by older tests/helpers."""
    return {name: limits[0] for name, limits in effective_compose_resource_limits(root).items() if limits[0] > 0}


def env_keys(path: Path) -> set[str]:
    out: set[str] = set()
    if not path.is_file():
        return out
    try:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                out.add(line.split("=", 1)[0].strip())
    except Exception:
        pass
    return out


def env_value(path: Path, key: str) -> str:
    """Read one dotenv value without exposing unrelated secrets."""
    if not path.is_file():
        return ""
    try:
        prefix = key + "="
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith(prefix):
                return line.split("=", 1)[1].strip()
    except Exception:
        pass
    return ""


def yaml_model_name(path: Path) -> str:
    if not path.is_file() or path.stat().st_size == 0:
        return ""
    try:
        import yaml  # type: ignore
        cfg = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        model = cfg.get("model") or {}
        return str(model.get("default") or "").strip() if isinstance(model, dict) else ""
    except Exception:
        text = path.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"(?ms)^model:\s*\n(?:^[ \t]+.*\n)*?^[ \t]+default:\s*['\"]?([^\s'\"#]+)", text)
        return m.group(1).strip() if m else ""


def yaml_model_default(path: Path) -> bool:
    if not path.is_file() or path.stat().st_size == 0:
        return False
    try:
        import yaml  # type: ignore
        cfg = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        model = cfg.get("model")
        return isinstance(model, dict) and isinstance(model.get("default"), str) and bool(model["default"].strip())
    except Exception:
        text = path.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"(?ms)^model:\s*\n(?:^[ \t]+.*\n)*?^[ \t]+default:\s*['\"]?([^\s'\"#]+)", text)
        return bool(m and m.group(1).strip())


def yaml_server_name(path: Path) -> str:
    if not path.is_file():
        return ""
    try:
        import yaml  # type: ignore
        cfg = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        value = cfg.get("server_name") if isinstance(cfg, dict) else ""
        return value.strip() if isinstance(value, str) else ""
    except Exception:
        text = path.read_text(encoding="utf-8", errors="replace")
        match = re.search(r"(?m)^server_name:\s*['\"]?([^'\"#\s]+)", text)
        return match.group(1).strip() if match else ""

def yaml_multiplex_enabled(path: Path) -> bool:
    """True when a conflicting legacy multiplex override remains in profile YAML.

    Hermes' migration command writes gateway.multiplex_profiles: true to the
    default profile config to enable the host multiplexer. That exact setting
    is expected there; the same setting in a worker profile, a top-level key,
    or a disabled/malformed value remains a repair condition.
    """
    if not path.is_file() or path.stat().st_size == 0:
        return False
    is_default_config = (
        path.name == "config.yaml"
        and path.parent.name == "hermes"
        and path.parent.parent.name == "data"
    )
    try:
        import yaml  # type: ignore
        cfg = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if not isinstance(cfg, dict):
            return False
        if cfg.get("multiplex_profiles") is not None:
            return True
        gateway = cfg.get("gateway") or {}
        if not isinstance(gateway, dict) or gateway.get("multiplex_profiles") is None:
            return False
        if is_default_config and gateway.get("multiplex_profiles") is True:
            return False
        return True
    except Exception:
        text = path.read_text(encoding="utf-8", errors="replace")
        # Conservative fallback for malformed/unparseable YAML.
        top_level_setting = re.search(r"(?m)^multiplex_profiles:\s*(.*?)\s*(?:#.*)?$", text, re.I)
        if top_level_setting and top_level_setting.group(1).strip().lower() not in {"", "null", "~"}:
            return True
        gateway_setting = re.search(
            r"(?ms)^gateway:\s*\n(?:^[ \t]+.*\n)*?^[ \t]+multiplex_profiles:\s*(.*?)\s*(?:#.*)?$",
            text,
            re.I,
        )
        if not gateway_setting or gateway_setting.group(1).strip().lower() in {"", "null", "~"}:
            return False
        if is_default_config and gateway_setting.group(1).strip().lower() == "true":
            return False
        return True


def yaml_gateway_standalone(path: Path) -> bool:
    """Return the explicit user-owned gateway.standalone=true choice."""
    if not path.is_file():
        return False
    try:
        import yaml  # type: ignore
        cfg = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        gateway = cfg.get("gateway") if isinstance(cfg, dict) else None
        value = gateway.get("standalone") if isinstance(gateway, dict) else None
        return value is True or (isinstance(value, str) and value.strip().lower() in {"true", "yes", "on", "1"})
    except Exception:
        text = path.read_text(encoding="utf-8", errors="replace")
        match = re.search(
            r"(?ms)^gateway:\s*\n(?:^[ \t]+.*\n)*?^[ \t]+standalone:\s*['\"]?(true|yes|on|1)['\"]?\s*(?:#.*)?$",
            text,
            re.I,
        )
        return bool(match)


def gateway_heartbeat_age_seconds(record: dict[str, Any]) -> float | None:
    value = str(record.get("updated_at") or "").strip()
    if not value:
        return None
    try:
        if value.endswith("Z"):
            value = value[:-1] + "+00:00"
        dt = datetime.datetime.fromisoformat(value)
        if dt.tzinfo is None:
            return None
        return (datetime.datetime.now(datetime.timezone.utc) - dt.astimezone(datetime.timezone.utc)).total_seconds()
    except Exception:
        return None


def gateway_process_birth_proven(pid: int, record: dict[str, Any]) -> bool:
    """Read-only PID birth proof inside Hermes' PID namespace, never the host's."""
    stamp = str(record.get('updated_at') or '')
    try:
        timestamp = datetime.datetime.fromisoformat(stamp.replace('Z', '+00:00'))
        if timestamp.tzinfo is None:
            return False
        expected_epoch = timestamp.timestamp()
    except (ValueError, OverflowError, OSError):
        return False
    # Docker's exec provides a separate process, but reads the gateway PID's
    # kernel-backed birth data; no access to credentials or modifications.
    script = (
        "import os,pathlib,sys; "
        "pid=int(sys.argv[1]);stamp=float(sys.argv[2]); "
        "raw=pathlib.Path('/proc/%s/stat'%pid).read_text(); "
        "end=raw.rfind(')'); "
        "assert end>=0; "
        "ticks=int(raw[end+1:].split()[19]); "
        "boot=int(next(x.split()[1] for x in pathlib.Path('/proc/stat').read_text().splitlines() if x.startswith('btime '))); "
        "birth=boot+ticks/os.sysconf('SC_CLK_TCK'); "
        "sys.exit(0 if birth<=stamp+2 else 1)"
    )
    rc, _ = run(['docker', 'exec', '-u', 'hermes', 'hermes-agent', 'python', '-c',
                 script, str(pid), str(expected_epoch)], timeout=15)
    return rc == 0


def exact_gateway_s6_pid(name: str) -> int | None:
    rc, out = run(["docker", "exec", "-u", "hermes", "hermes-agent", "/command/s6-svstat", f"/run/hermes-service/gateway-{name}"], timeout=15)
    if rc != 0:
        return None
    match = re.match(r"^up \(pid ([0-9]+) pgid [0-9]+\)", out.strip())
    return int(match.group(1)) if match else None


def verify_shared_gateway_runtime(root: Path, expected_profiles: set[str]) -> tuple[bool, str, dict[str, Any]]:
    """Verify the live default s6 gateway against its authoritative runtime record."""
    pid = exact_gateway_s6_pid("default")
    if pid is None:
        return False, "default gateway s6 slot is not up", {}
    record = read_json(root / "data/hermes/gateway_state.json", {})
    if not isinstance(record, dict) or record.get("gateway_state") != "running":
        return False, "default gateway runtime record is missing or not running", record if isinstance(record, dict) else {}
    try:
        record_pid = int(record.get("pid"))
    except (TypeError, ValueError):
        return False, "gateway runtime PID is invalid", record
    if record_pid != pid:
        return False, f"gateway runtime PID {record_pid} does not match default s6 PID {pid}", record
    age = gateway_heartbeat_age_seconds(record)
    if age is None:
        return False, "gateway heartbeat timestamp is missing or invalid", record
    if age > 120 and not gateway_process_birth_proven(pid, record):
        return False, f"gateway heartbeat is stale ({int(age)}s old; process-birth evidence unavailable or mismatched)", record
    if age < -30:
        return False, f"gateway heartbeat is {int(-age)}s in the future", record
    served = record.get("served_profiles")
    if not isinstance(served, list) or any(not isinstance(name, str) for name in served):
        return False, "gateway served_profiles is missing or malformed", record
    missing = sorted(expected_profiles - set(served))
    if missing:
        return False, "gateway is missing expected served profile(s): " + ", ".join(missing), record
    pid_after = exact_gateway_s6_pid("default")
    if pid_after != pid:
        return False, "default gateway s6 PID changed during verification", record
    return True, f"live default s6 gateway serves {', '.join(sorted(expected_profiles))}", record


def verify_standalone_gateway_runtime(root: Path, name: str) -> tuple[bool, str, dict[str, Any]]:
    """Verify an explicit standalone profile from its exact s6 slot and own runtime record."""
    pid = exact_gateway_s6_pid(name)
    if pid is None:
        return False, f"standalone gateway s6 slot for {name} is not up", {}
    record = read_json(root / "data/hermes/profiles" / name / "gateway_state.json", {})
    if not isinstance(record, dict) or record.get("gateway_state") != "running":
        return False, f"standalone gateway runtime record for {name} is missing or not running", record if isinstance(record, dict) else {}
    try:
        record_pid = int(record.get("pid"))
    except (TypeError, ValueError):
        return False, f"standalone gateway runtime PID for {name} is invalid", record
    if record_pid != pid:
        return False, f"standalone gateway runtime PID {record_pid} does not match {name} s6 PID {pid}", record
    age = gateway_heartbeat_age_seconds(record)
    if age is None:
        return False, f"standalone gateway heartbeat for {name} is missing or invalid", record
    if age > 120 and not gateway_process_birth_proven(pid, record):
        return False, f"standalone gateway heartbeat for {name} is stale ({int(age)}s old; process-birth evidence unavailable or mismatched)", record
    if age < -30:
        return False, f"standalone gateway heartbeat for {name} is {int(-age)}s in the future", record
    pid_after = exact_gateway_s6_pid(name)
    if pid_after != pid:
        return False, f"standalone gateway s6 PID for {name} changed during verification", record
    return True, f"live standalone s6 gateway verified for {name}", record


def gateway_platform_state(record: dict[str, Any], key: str) -> str:
    platforms = record.get("platforms") if isinstance(record, dict) else None
    row = platforms.get(key) if isinstance(platforms, dict) else None
    return str(row.get("state") or "").strip().lower() if isinstance(row, dict) else ""


def http_ok(url: str, headers: dict[str, str] | None = None, timeout: float = 3.0) -> bool:
    """True only for a successful application-level HTTP response."""
    try:
        req = urllib.request.Request(url, headers=headers or {})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return 200 <= int(r.status) < 400
    except Exception:
        return False


def matrix_backend_reachable_from_hermes() -> bool:
    """Verify Docker DNS + Synapse API from the actual Hermes container network."""
    script = (
        "import http.client,socket; "
        "socket.getaddrinfo('synapse',8008); "
        "c=http.client.HTTPConnection('synapse',8008,timeout=5); "
        "c.request('GET','/_matrix/client/versions'); "
        "r=c.getresponse(); "
        "raise SystemExit(0 if 200 <= int(r.status) < 400 else 1)"
    )
    rc, _ = run(["docker", "exec", "hermes-agent", "python3", "-c", script], timeout=10)
    return rc == 0


def http_json(url: str, headers: dict[str, str] | None = None, timeout: float = 3.0) -> Any:
    """Return parsed JSON for a successful HTTP response, otherwise None."""
    try:
        req = urllib.request.Request(url, headers=headers or {})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            if not (200 <= int(r.status) < 400):
                return None
            return json.loads(r.read().decode('utf-8'))
    except Exception:
        return None


def http_reachable(url: str, timeout: float = 3.0) -> bool:
    """True when an HTTP service answers, including expected auth failures such as 401."""
    try:
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return 100 <= int(r.status) < 500
    except urllib.error.HTTPError as e:
        return 100 <= int(e.code) < 500
    except Exception:
        return False


def classify_service(enabled: bool, configured: bool, running: bool, broken: bool = False) -> str:
    if not enabled:
        return "DISABLED"
    if broken:
        return "BROKEN"
    if running:
        return "RUNNING"
    if configured:
        return "CONFIGURED"
    return "PARTIAL"


def container_state(name: str) -> dict[str, Any]:
    """Return enough Docker state to distinguish startup, clean stop, and real failure."""
    rc, out = run(["docker", "inspect", "-f", "{{json .State}}\n{{.HostConfig.RestartPolicy.Name}}\n{{.HostConfig.Memory}}\n{{.HostConfig.NanoCpus}}", name])
    empty = {"exists": False, "running": False, "health": "", "age": None, "status": "", "exitCode": None, "oomKilled": False, "error": "", "restartPolicy": "", "memoryLimitBytes": 0, "cpuLimitNanoCpus": 0}
    if rc != 0 or not out:
        return empty
    parts = out.splitlines()
    try:
        state = json.loads(parts[0])
    except Exception:
        return {**empty, "exists": True}
    restart_policy = parts[1].strip().lower() if len(parts) > 1 else ""
    try:
        memory_limit_bytes = int(parts[2].strip()) if len(parts) > 2 and parts[2].strip() else 0
    except Exception:
        memory_limit_bytes = 0
    try:
        cpu_limit_nano = int(parts[3].strip()) if len(parts) > 3 and parts[3].strip() else 0
    except Exception:
        cpu_limit_nano = 0
    health = str(((state.get("Health") or {}).get("Status") or "")).strip().lower()
    running = bool(state.get("Running"))
    age = None
    started = str(state.get("StartedAt") or "").strip()
    if running and started:
        try:
            # Docker commonly emits RFC3339 with nanoseconds; datetime supports six-digit
            # microseconds, so trim the fractional part without changing the timezone.
            value = started
            m = re.match(r"^(.*?\.)(\d+)(Z|[+-]\d\d:\d\d)$", value)
            if m:
                value = m.group(1) + m.group(2)[:6].ljust(6, "0") + m.group(3)
            if value.endswith("Z"):
                value = value[:-1] + "+00:00"
            dt = datetime.datetime.fromisoformat(value)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=datetime.timezone.utc)
            age = max(0.0, (datetime.datetime.now(datetime.timezone.utc) - dt.astimezone(datetime.timezone.utc)).total_seconds())
        except Exception:
            age = None
    try:
        exit_code = int(state.get("ExitCode")) if state.get("ExitCode") is not None else None
    except Exception:
        exit_code = None
    return {
        "exists": True,
        "running": running,
        "health": health,
        "age": age,
        "status": str(state.get("Status") or "").strip().lower(),
        "exitCode": exit_code,
        "oomKilled": bool(state.get("OOMKilled")),
        "error": str(state.get("Error") or "").strip(),
        "restartPolicy": restart_policy,
        "memoryLimitBytes": memory_limit_bytes,
        "cpuLimitNanoCpus": cpu_limit_nano,
    }


def runtime_failed(state: dict[str, Any]) -> bool:
    """True only when Docker state contains evidence of a runtime failure, not a clean stop."""
    if not state.get("exists") or state.get("running"):
        return False
    if state.get("oomKilled") or state.get("error"):
        return True
    if state.get("status") in {"dead", "restarting"}:
        return True
    code = state.get("exitCode")
    # Compose uses restart: unless-stopped. Explicit `docker compose stop` may leave
    # a graceful SIGTERM/SIGKILL-derived 143/137 exit code even though the user
    # intentionally stopped the service. If Docker leaves such a container exited
    # under unless-stopped, do not diagnose corruption merely from that exit code.
    if state.get("status") == "exited" and state.get("restartPolicy") == "unless-stopped" and code in {0, 137, 143}:
        return False
    return isinstance(code, int) and code != 0


def runtime_stopped(state: dict[str, Any]) -> bool:
    return bool(state.get("exists") and not state.get("running") and not runtime_failed(state))


def runtime_probe_failed(state: dict[str, Any]) -> bool:
    """A live service probe failed and Docker state no longer explains it as normal startup/stop."""
    if runtime_failed(state) or not state.get("exists"):
        return True
    if state.get("running") and state.get("health") == "unhealthy":
        return True
    if state.get("running") and not is_settling(state):
        return True
    return False


def is_settling(state: dict[str, Any]) -> bool:
    if not state.get("running"):
        return False
    if state.get("health") == "starting":
        return True
    age = state.get("age")
    return isinstance(age, (int, float)) and age < STARTUP_GRACE_SECONDS


def classify_runtime(enabled: bool, configured: bool, running: bool, state: dict[str, Any], broken: bool = False) -> str:
    if not enabled:
        return "DISABLED"
    if running:
        return "RUNNING"
    if configured and is_settling(state):
        return "STARTING"
    if configured and runtime_stopped(state):
        return "STOPPED"
    if broken:
        return "BROKEN"
    if configured:
        return "CONFIGURED"
    return "PARTIAL"


# Deliberately executed only on explicit operator request. No private text, model
# output, config secrets, or arbitrary upstream error bodies leave the container.
_HONCHO_EMBEDDING_PROBE = r'''
import http.client, json, math, signal, sys, time, tomllib
from urllib.parse import urlsplit

started = time.monotonic()
def result(status, **fields):
    print(json.dumps({"status": status, "elapsedSeconds": round(time.monotonic()-started, 2), **fields}), flush=True)
    raise SystemExit(0 if status == "PASS" else 3)
def expired(*_):
    raise TimeoutError()
signal.signal(signal.SIGALRM, expired)
expected_model, expected_base, seconds = sys.argv[1:]
seconds = int(seconds)
signal.alarm(seconds)
conn = None
try:
    with open("/app/config.toml", "rb") as config:
        embedding = tomllib.load(config)["embedding"]
    model = embedding["model_config"]
    base = model["overrides"]["base_url"].rstrip("/")
    if (embedding.get("VECTOR_DIMENSIONS") != 1536 or model.get("transport") != "openai"
            or model.get("model") != expected_model or base != expected_base):
        result("CONFIG_UNVERIFIED")
    target = urlsplit(base)
    # Use direct HTTP to the generated local route only; no proxy, no redirects,
    # no credentials and no model pulls. Never test a custom external provider.
    conn = http.client.HTTPConnection(target.hostname, target.port, timeout=seconds)
    body = json.dumps({"model": expected_model, "input": "LatticeVale embedding capability check.",
                       "dimensions": 1536, "encoding_format": "float"}).encode("utf-8")
    conn.request("POST", "/v1/embeddings", body, {"Content-Type": "application/json", "Connection": "close"})
    response = conn.getresponse()
    if response.status != 200:
        result("HTTP_UNVERIFIED", httpStatus=response.status)
    raw = response.read(1024 * 1024 + 1)
    if len(raw) > 1024 * 1024:
        result("RESPONSE_UNVERIFIED")
    payload = json.loads(raw)
    rows = payload["data"]
    if not isinstance(rows, list) or len(rows) != 1:
        result("RESPONSE_UNVERIFIED")
    vector = rows[0]["embedding"]
    if (not isinstance(vector, list) or len(vector) != 1536
            or not all(type(x) in (int, float) and math.isfinite(x) for x in vector)):
        result("RESPONSE_UNVERIFIED")
    result("PASS", httpStatus=200, dimensions=1536)
except TimeoutError:
    result("TIMEOUT_UNVERIFIED")
except (KeyError, TypeError, ValueError, OverflowError, OSError, http.client.HTTPException):
    result("REQUEST_UNVERIFIED")
finally:
    signal.alarm(0)
    if conn is not None:
        conn.close()
'''


def honcho_embedding_route(opts: dict) -> tuple[str, str] | None:
    """Select only a known installer-generated local route, never an arbitrary URL.

    Match the audit's schema <=24 DirectML fallback resolution, including a
    separate Ollama embedding role when DirectML owns text. Invalid options
    defer the opt-in probe rather than silently selecting another backend.
    """
    if opts.get("honcho") is not True:
        return None
    backend = opts.get("ollamaBackend", "managed")
    if backend not in {"managed", "windows-native"}:
        return None
    if opts.get("localTextBackend", "ollama") == "directml" and opts.get("useGpuAcceleration", True):
        fallback = opts.get("directmlFallbackPolicy", backend)
        if fallback not in {"managed", "windows-native", "none"}:
            return None
        if fallback != "none":
            backend = fallback
    model = opts.get("localEmbeddingModel")
    if not isinstance(model, str) or not model.strip() or len(model) > 512:
        return None
    if backend == "windows-native":
        port = opts.get("windowsOllamaBridgePort", 11435)
        if type(port) is not int or not 1 <= port <= 65535:
            return None
        base = f"http://windows.host:{port}/v1"
    else:
        base = "http://ollama:11434/v1"
    return model, base


def verify_honcho_embedding(root: Path, opts: dict, seconds: int, probe=run) -> dict:
    """One explicitly authorized synthetic probe; never retries or unloads a model."""
    scope = "mounted Honcho embedding configuration; not memory I/O, queue execution, or model-switch qualification"
    if opts.get("honcho") is not True:
        return {"status": "NOT_SELECTED", "scope": scope}
    route = honcho_embedding_route(opts)
    if route is None:
        return {"status": "CONFIG_UNVERIFIED", "scope": scope}
    if type(seconds) is not int or not 1 <= seconds <= 900:
        return {"status": "CONFIG_UNVERIFIED", "scope": scope}
    model, base = route
    # Use this stack's Compose service, not a global container-name match. The
    # child has its own deadline so killing the local CLI isn't the sole bound.
    rc, output = probe(["docker", "compose", "exec", "-T", "honcho-api",
                        "/app/.venv/bin/python", "-B", "-c", _HONCHO_EMBEDDING_PROBE,
                        model, base, str(seconds)], root, timeout=seconds+15)
    if rc == 124:
        return {"status": "TIMEOUT_UNVERIFIED", "scope": scope}
    try:
        result = json.loads(output)
        if not isinstance(result, dict):
            raise ValueError()
        status = result.get("status")
        if status == "PASS" and rc == 0 and result.get("dimensions") == 1536 and result.get("httpStatus") == 200:
            return {"status": "PASS", "dimensions": 1536, "httpStatus": 200, "scope": scope}
        if rc == 3 and status in {"CONFIG_UNVERIFIED", "HTTP_UNVERIFIED", "RESPONSE_UNVERIFIED",
                                  "TIMEOUT_UNVERIFIED", "REQUEST_UNVERIFIED"}:
            return {"status": status, "scope": scope}
    except (ValueError, TypeError):
        pass
    return {"status": "TRANSPORT_UNVERIFIED", "scope": scope}


def storage_mounts(root: Path, mountinfo: str) -> tuple[str, ...]:
    """Exclude nested mounts even when bind mounts share the same st_dev."""
    mounts = set()
    for line in mountinfo.splitlines():
        fields = line.split()
        if len(fields) < 6 or " - " not in line:
            raise ValueError("invalid mount inventory")
        target = Path(re.sub(r"\\([0-7]{3})", lambda m: chr(int(m[1], 8)), fields[4]))
        if target != root and root in target.parents:
            mounts.add(str(target))
    return tuple(sorted(mounts))


def measure_allocated_storage(root: Path, paths: tuple[str, ...] = (".",), seconds: int = 20) -> dict:
    """Bounded, same-filesystem allocated blocks; never elevate or follow symlinks.

    Nested mounts, including same-device bind mounts, are excluded explicitly.
    An unavailable or changing mount inventory makes the result unverified.
    """
    result = {"rows": {}, "exit": 127, "reason": "unavailable", "excludedMounts": 0, "absentPaths": 0}
    if any(p not in {".", "data", "backups", "workspace", "vendor", "vault"} for p in paths):
        return result
    try:
        root = root.resolve(strict=True)
        before = storage_mounts(root, Path("/proc/self/mountinfo").read_text())
        result["excludedMounts"] = len(before)
        # GNU du matches shell patterns, not regular expressions. Escape every
        # metacharacter so a mount name cannot widen the exclusion.
        def literal_pattern(value):
            return "".join({"*":"[*]", "?":"[?]", "[":"[[]", "\\":"[\\\\]"}.get(ch, ch) for ch in value)
        targets = {}
        for name in paths:
            target = root / name
            if str(target) in before:
                continue
            try:
                target.lstat()
            except FileNotFoundError:
                result["absentPaths"] += 1
                continue
            targets[str(target)] = name
        if not targets:
            result.update(exit=125 if "." in paths else 0, reason="selected paths unavailable" if "." in paths else "complete within selected scope")
            return result
        proc = subprocess.run(["/usr/bin/du", "-P", "-skx", "--null", *["--exclude="+literal_pattern(m) for m in before],
                               "--", *targets], capture_output=True, text=True, timeout=seconds,
                              env={**os.environ, "LC_ALL":"C"})
        after = storage_mounts(root, Path("/proc/self/mountinfo").read_text())
        if before != after:
            result.update(exit=125, reason="mount inventory changed")
            return result
        result["exit"] = proc.returncode
        result["reason"] = "complete within selected scope" if proc.returncode == 0 else (
            "permission denied" if "Permission denied" in proc.stderr else "measurement error")
        for row in proc.stdout.split("\0"):
            count, sep, name = row.partition("\t")
            if sep and count.isascii() and count.isdigit() and len(count) <= 15 and name in targets:
                result["rows"][targets[name]] = int(count) * 1024
        if proc.returncode == 0 and len(result["rows"]) != len(targets):
            result.update(exit=125, reason="incomplete output")
    except subprocess.TimeoutExpired:
        result.update(exit=124, reason="timeout")
    except (OSError, ValueError):
        result.update(exit=125, reason="mount or measurement unavailable")
    return result


def authorized_storage_snapshot(raw: str, uid: int) -> dict:
    """Validate the selected real user-owned stack before the root-only size probe."""
    root = Path(raw)
    try:
        if os.geteuid() != 0 or not 1000 <= uid <= 65534 or not root.is_absolute() or root.name != "hermes-stack":
            raise ValueError()
        if root.resolve(strict=True) != root or not root.is_dir() or root.stat().st_uid != uid:
            raise ValueError()
        options = root / "install-options.json"
        if options.is_symlink() or not options.is_file() or options.stat().st_uid != uid:
            raise ValueError()
        identity = root.stat()
        result = measure_allocated_storage(root, (".",), 15)
        # Recheck ownership and inode after traversal; never present a detected race as total.
        after = root.stat()
        if root.resolve(strict=True) != root or after.st_uid != uid or (after.st_dev, after.st_ino) != (identity.st_dev, identity.st_ino) or options.is_symlink() or options.stat().st_uid != uid:
            raise ValueError()
        return result
    except (OSError, ValueError):
        return {"rows": {}, "exit": 125, "reason": "selected stack ownership unverified", "excludedMounts": 0}


def main() -> int:
    global AUDIT_TIMINGS
    ap = argparse.ArgumentParser()
    ap.add_argument("--stack", default=".")
    ap.add_argument("--storage-only", action="store_true", help="Root bootstrap only: bounded read-only allocated-size snapshot")
    ap.add_argument("--storage-owner-uid", type=int, default=-1, help="Expected Linux stack owner for root snapshot")
    ap.add_argument("--compat", default="", help="Optional bundled compatibility.conf used for read-only migration diagnostics")
    ap.add_argument("--windows-snapshot", default="", help="Optional fresh Windows hardware snapshot used without mutating the installed stack")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--offline", action="store_true", help="Do not query Docker or HTTP endpoints")
    ap.add_argument("--strict", action="store_true", help="Exit nonzero if selected components are broken/partial")
    ap.add_argument("--timings", action="store_true", help="Print bounded probe timing/status to stderr without command arguments or credentials")
    ap.add_argument("--verify-honcho-embedding", action="store_true", help="Explicit synthetic local embedding request; may load a model")
    ap.add_argument("--probe-timeout", type=int, default=180, help="Synthetic request deadline in seconds (1-900)")
    args = ap.parse_args()
    if args.verify_honcho_embedding and (args.offline or not 1 <= args.probe_timeout <= 900):
        ap.error("synthetic embedding verification requires online mode and a 1-900s timeout")
    AUDIT_TIMINGS = args.timings
    if args.storage_only:
        result = authorized_storage_snapshot(args.stack, args.storage_owner_uid)
        total = result["rows"].get(".")
        if result["exit"] == 0 and total is not None:
            print(f"Root-authorized pre-repair storage snapshot: {total / 1024**3:.2f} GiB allocated; nested mounts excluded: {result['excludedMounts']}; point-in-time, not VHDX allocation.")
            return 0
        print(f"Root-authorized pre-repair storage snapshot unavailable/incomplete: {result['reason']} (exit={result['exit']}); no total asserted.")
        return 2

    root = Path(args.stack).expanduser().resolve()
    compat_path = Path(args.compat).expanduser().resolve() if args.compat else (root / "compatibility.conf")
    windows_snapshot_path = Path(args.windows_snapshot).expanduser().resolve() if args.windows_snapshot else (root / "data/latticevale/windows-hardware.json")
    opts = read_json(root / "install-options.json", {}) if root.exists() else {}
    if args.verify_honcho_embedding:
        if not isinstance(opts, dict) or not (root / ".configured").is_file():
            print(json.dumps({"status": "CONFIG_UNVERIFIED", "scope": "configured stack required"}))
            return 3
        print("Submitting one synthetic embedding request; no retry or forced unload.", file=sys.stderr, flush=True)
        result = verify_honcho_embedding(root, opts, args.probe_timeout)
        print(json.dumps(result, sort_keys=True))
        return 0 if result["status"] == "PASS" else 3
    state = read_json(root / ".installer-state.json", {}) if root.exists() else {}
    selected = lambda k: bool(opts.get(k, False))

    def option_port(key: str, default: int) -> int:
        try:
            value = int(opts.get(key, default))
            return value if 1 <= value <= 65535 else default
        except Exception:
            return default

    hermes_api_port = option_port("hermesApiPort", 8642)
    dashboard_port = option_port("dashboardLocalPort", 9119)
    matrix_port = option_port("matrixLocalPort", 8008)
    searxng_port = option_port("searxngLocalPort", 8888)
    honcho_port = option_port("honchoLocalPort", 8000)

    report: dict[str, Any] = {
        "schema": 2,
        "architectureVersion": "14.6",
        "stackPath": str(root),
        "installerStateSchema": state.get("schema"),
        "installerVersion": state.get("installerVersion"),
        "currentStage": state.get("currentStage"),
        "lastRunStatus": state.get("status"),
        "components": {},
        "profiles": [],
        "legacyArtifacts": [],
        "notes": [],
        "windowsHints": state.get("windows", {}) if isinstance(state.get("windows"), dict) else {},
        "windowsFollowup": [],
    }
    c = report["components"]

    if not root.exists():
        c["stack"] = {"status": "NOT_INSTALLED", "detail": "~/hermes-stack does not exist"}
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print("Hermes stack: NOT_INSTALLED")
        return 1 if args.strict else 0

    options_schema = opts.get("schema") if isinstance(opts, dict) else None
    state_version = state.get("installerVersion") if isinstance(state, dict) else None
    options_version = opts.get("installerVersion") if isinstance(opts, dict) else None

    def version_tuple(value):
        if not isinstance(value, str):
            return ()
        text = value.strip().lower().lstrip("v")
        parts = text.split(".")
        out = []
        for part in parts[:3]:
            if not part.isdigit():
                break
            out.append(int(part))
        return tuple(out)

    # The Windows installer stages this audit before upgrading an existing stack. Do not
    # classify a healthy v14.4.x installation as BROKEN merely because v14.5 read-only
    # helper files have not been copied yet; require them once stack metadata is v14.5+.
    core_files = ["compose.yaml", "configure-stack.sh", "manage.sh", "install-options.json"]
    detected_version = state_version or options_version
    if version_tuple(detected_version) >= (14, 5):
        core_files.extend(["state-audit.py", "latticevale_readonly.py", "repair-plan.py", "audit-free.py", "checkpoint-metadata.json"])
    if version_tuple(detected_version) >= (14, 6):
        core_files.extend(["compatibility.conf", "latticevale_arch.py", "hardware-capabilities.py", "backend-capabilities.py", "runtime-policy.py", "diagnostics.py"])
    if selected("qmd"):
        core_files.extend(["Dockerfile.qmd", "qmd-index-cycle.sh"])
    missing = [x for x in core_files if not (root / x).is_file()]
    legacy_schema = isinstance(options_schema, int) and options_schema < 13
    def version_major(value):
        if not isinstance(value, str):
            return None
        text=value.strip().lower()
        if text.startswith("v"):
            text=text[1:]
        head=text.split(".",1)[0]
        return int(head) if head.isdigit() else None
    state_major = version_major(state_version)
    legacy_state = state_major is not None and state_major < 13
    version_mismatch = bool(options_version and state_version and str(options_version) != str(state_version))
    if missing:
        stack_status, stack_detail = "BROKEN", "missing: " + ", ".join(missing)
    elif legacy_schema or legacy_state:
        stack_status, stack_detail = "OUTDATED", f"installer metadata predates v13 (options schema={options_schema!r}, state version={state_version!r})"
    elif version_mismatch:
        stack_status, stack_detail = "OUTDATED", f"installer options/state versions differ ({options_version!r} vs {state_version!r}); rerun Resume / repair"
    else:
        stack_status, stack_detail = "CONFIGURED", f"installer metadata consistent (version={state_version or options_version!r})"
    c["stack"] = {"status": stack_status, "detail": stack_detail}

    # v14.6 architecture state is derived and dependency-ordered. Re-probe through
    # the canonical engines instead of reproducing hardware/backend calculations here.
    canonical_compat: dict[str, str] = {}
    canonical_live_hardware: dict[str, Any] = {}
    canonical_live_backends: dict[str, Any] = {}
    if version_tuple(detected_version) >= (14, 6):
        arch_issues: list[str] = []
        try:
            if parse_compatibility is None or probe_hardware is None or classify_backends is None:
                raise ValueError("canonical architecture library is unavailable")
            canonical_compat = parse_compatibility(compat_path)
            stored_hardware = read_json(root / "data/latticevale/hardware-capabilities.json", {})
            stored_backends = read_json(root / "data/latticevale/backend-capabilities.json", {})
            runtime_doc = read_json(root / "data/latticevale/runtime-policy.json", {})
            windows_snapshot = read_json(windows_snapshot_path, {})

            canonical_live_hardware = probe_hardware(root, canonical_compat, windows_snapshot)
            canonical_live_backends = classify_backends(canonical_live_hardware, opts, root, canonical_compat)

            if not isinstance(stored_hardware, dict) or not stored_hardware.get("hardwareFingerprint"):
                arch_issues.append("canonical hardware-capabilities.json is missing or invalid")
            elif stored_hardware.get("hardwareFingerprint") != canonical_live_hardware.get("hardwareFingerprint"):
                arch_issues.append("live hardware fingerprint changed; Resume / repair will regenerate derived hardware/backend/policy state")

            if not isinstance(stored_backends, dict) or not stored_backends.get("backendFingerprint"):
                arch_issues.append("canonical backend-capabilities.json is missing or invalid")
            elif stored_backends.get("backendFingerprint") != canonical_live_backends.get("backendFingerprint"):
                arch_issues.append("backend capability/selection state is stale for the current hardware/options fingerprint")

            if not isinstance(runtime_doc, dict) or not runtime_doc.get("policyFingerprint"):
                arch_issues.append("canonical runtime-policy.json is missing or invalid")

            expected_hw_schema = int(canonical_compat.get("HARDWARE_CAPABILITIES_SCHEMA", "0"))
            expected_backend_schema = int(canonical_compat.get("BACKEND_CAPABILITIES_SCHEMA", "0"))
            expected_policy_schema = int(canonical_compat.get("RUNTIME_POLICY_SCHEMA", "0"))
            if isinstance(stored_hardware, dict) and stored_hardware and stored_hardware.get("schema") != expected_hw_schema:
                arch_issues.append("hardware capability schema is stale/future")
            if isinstance(stored_backends, dict) and stored_backends and stored_backends.get("schema") != expected_backend_schema:
                arch_issues.append("backend capability schema is stale/future")
            if isinstance(runtime_doc, dict) and runtime_doc and runtime_doc.get("schema") != expected_policy_schema:
                arch_issues.append("runtime policy schema is stale/future")
        except Exception as exc:
            arch_issues.append(f"canonical architecture live validation failed: {exc}")
        c["architecture"] = {
            "status": "PARTIAL" if arch_issues else "CONFIGURED",
            "detail": "; ".join(arch_issues) if arch_issues else "live hardware -> backend -> runtime-policy canonical state is current",
        }
    else:
        c["architecture"] = {"status": "LEGACY", "detail": "pre-14.6 managed stack; a 14.6 Resume / repair will generate canonical derived architecture state"}

    # The audit normally runs as the selected Ubuntu user. Verify the paths that the
    # installer and UID/GID-mapped containers are expected to modify. Container-owned
    # database/model trees are intentionally excluded.
    writable_dirs = [
        root, root / "data", root / "config", root / "config/searxng", root / "backups",
        root / "secrets", root / "logs", root / "vendor", root / "vault", root / "workspace",
        root / "data/hermes", root / "data/qmd", root / "data/qmd/config", root / "data/qmd/cache",
        root / "data/synapse", root / "data/directml", root / "data/latticevale", root / "data/searxng-valkey", root / "data/honcho-redis",
    ]
    writable_files = [
        root / "compose.yaml", root / "configure-stack.sh", root / "manage.sh", root / "state-audit.py", root / "directml-gateway.py", root / "directml-gateway.sh", root / "directml-requirements.txt",
        root / "latticevale_readonly.py", root / "latticevale_arch.py", root / "hardware-capabilities.py", root / "backend-capabilities.py", root / "runtime-policy.py", root / "diagnostics.py", root / "repair-plan.py", root / "audit-free.py", root / "checkpoint-metadata.json",
        root / "install-options.json", root / ".env", root / ".installer-state.json",
    ]
    permission_failures: list[str] = []
    for path in writable_dirs:
        if path.exists() and (not path.is_dir() or not os.access(path, os.W_OK | os.X_OK)):
            permission_failures.append(str(path.relative_to(root)) if path != root else ".")
    for path in writable_files:
        if path.exists() and (not path.is_file() or not os.access(path, os.W_OK)):
            permission_failures.append(str(path.relative_to(root)))
    if permission_failures:
        c["permissions"] = {
            "status": "BROKEN",
            "detail": "selected Ubuntu user cannot write: " + ", ".join(permission_failures[:12]) + (" ..." if len(permission_failures) > 12 else ""),
        }
    else:
        c["permissions"] = {
            "status": "CONFIGURED",
            "detail": "installer/user-owned write paths are writable; database/Ollama container-owned paths excluded",
        }

    docker_cli = shutil.which("docker") is not None
    docker_available = False
    compose_valid = False
    container_rows: dict[str, str] = {}
    if docker_cli:
        rc, _ = run(["docker", "compose", "config", "--quiet"], root)
        compose_valid = rc == 0
    if not args.offline and docker_cli:
        rc, _ = run(["docker", "info"])
        docker_available = rc == 0
        if docker_available:
            rc, out = run(["docker", "ps", "-a", "--format", "{{.Names}}|{{.Status}}"])
            if rc == 0:
                for line in out.splitlines():
                    if "|" in line:
                        n, st = line.split("|", 1)
                        container_rows[n.strip()] = st.strip()
    if not docker_cli:
        docker_status, docker_detail = "NOT_INSTALLED", "docker CLI not found"
    elif not compose_valid:
        docker_status, docker_detail = "BROKEN", "Docker CLI present; compose model invalid/unavailable"
    elif docker_available:
        docker_status, docker_detail = "RUNNING", "daemon reachable; compose valid"
    else:
        docker_status, docker_detail = "CONFIGURED", "Docker/Compose installed; daemon not currently reachable"
    c["docker"] = {"status": docker_status, "detail": docker_detail}

    # Repair should notice age-related storage pressure before pulls/builds fail. This
    # reports the Linux filesystem view; host-side PowerShell separately checks the
    # Windows partition that stores the WSL VHDX. Do not infer physical VHDX size here.
    try:
        usage = shutil.disk_usage(root)
        free_gib = usage.free / (1024 ** 3)
        total_gib = usage.total / (1024 ** 3)
        measured = measure_allocated_storage(root)
        rc, failure = measured["exit"], measured["reason"]
        stack_gib = measured["rows"].get(".")
        if stack_gib is not None:
            stack_gib /= 1024 ** 3
        if free_gib < 2:
            storage_status = "BROKEN"
        else:
            storage_status = "CONFIGURED"
        detail = f"WSL filesystem free={free_gib:.1f} GiB of {total_gib:.1f} GiB"
        if stack_gib is not None and rc == 0:
            detail += f"; Hermes stack={stack_gib:.1f} GiB allocated (nested mounts excluded: {measured['excludedMounts']})"
        else:
            partial = f"; partial measured footprint={stack_gib:.1f} GiB (not total)" if stack_gib is not None else ""
            detail += f"; stack footprint unavailable/incomplete (du exit={rc}, {failure}){partial}; filesystem free-space measurement remains valid"
        if free_gib < 5:
            detail += "; Resume / repair can reclaim only disposable cache and will preserve persistent application/user data"
        c["storage"] = {"status": storage_status, "detail": detail}
    except Exception as exc:
        c["storage"] = {"status": "UNKNOWN", "detail": f"storage audit unavailable: {exc}"}

    runtime_cache: dict[str, dict[str, Any]] = {}
    def runtime(name: str) -> dict[str, Any]:
        if not docker_available:
            return {"exists": False, "running": False, "health": "", "age": None, "status": "", "exitCode": None, "oomKilled": False, "error": "", "restartPolicy": "", "memoryLimitBytes": 0, "cpuLimitNanoCpus": 0}
        if name not in runtime_cache:
            runtime_cache[name] = container_state(name)
        return runtime_cache[name]

    model_ok = yaml_model_default(root / "data/hermes/config.yaml")
    hermes_running = False
    if docker_available:
        rc, _ = run(["docker", "exec", "-u", "hermes", "hermes-agent", "hermes", "--version"])
        hermes_running = rc == 0
    hermes_state = runtime("hermes-agent")
    hermes_broken = docker_available and model_ok and not hermes_running and not args.offline and runtime_probe_failed(hermes_state)
    hermes_status = classify_runtime(True, model_ok, hermes_running, hermes_state, hermes_broken)
    c["hermes"] = {"status": hermes_status, "detail": ("provider/model configured; container is still starting" if hermes_status == "STARTING" else ("provider/model configured; container is stopped" if hermes_status == "STOPPED" else ("provider/model configured" if model_ok else "provider/model not configured")))}

    runtime_keys = env_keys(root / "secrets/hermes-runtime.env")
    default_profile_keys = env_keys(root / "data/hermes/.env")
    api_cfg = {"API_SERVER_ENABLED", "API_SERVER_HOST", "API_SERVER_PORT", "API_SERVER_KEY"}.issubset(default_profile_keys)
    api_run = False if args.offline else http_ok(f"http://127.0.0.1:{hermes_api_port}/health")
    api_broken = docker_available and api_cfg and not api_run and not args.offline and runtime_probe_failed(hermes_state)
    api_status = classify_runtime(True, api_cfg, api_run, hermes_state, api_broken)
    c["api"] = {"status": api_status, "detail": f"authenticated Hermes API configured on localhost:{hermes_api_port}" + ("; container is still starting" if api_status == "STARTING" else ("; container is stopped" if api_status == "STOPPED" else "")) if api_cfg else "Hermes API configuration incomplete"}

    dash_keys = runtime_keys
    dash_cfg = {"HERMES_DASHBOARD_BASIC_AUTH_USERNAME", "HERMES_DASHBOARD_BASIC_AUTH_PASSWORD_HASH"}.issubset(dash_keys)
    dash_run = False if args.offline else http_reachable(f"http://127.0.0.1:{dashboard_port}/")
    dash_broken = selected("dashboard") and docker_available and dash_cfg and not dash_run and not args.offline and runtime_probe_failed(hermes_state)
    dash_status = classify_runtime(selected("dashboard"), dash_cfg, dash_run, hermes_state, dash_broken)
    c["dashboard"] = {"status": dash_status, "detail": ("authenticated dashboard config present; Hermes container is still starting" if dash_status == "STARTING" else ("authenticated dashboard config present; Hermes container is stopped" if dash_status == "STOPPED" else "authenticated dashboard config present")) if dash_cfg else "dashboard credentials/config incomplete"}

    # Profiles are verified from actual directories/config, not checkpoint markers.
    for worker in opts.get("workers", []) if isinstance(opts.get("workers"), list) else []:
        name = str(worker.get("name", "")).strip()
        if not name:
            continue
        pdir = root / "data/hermes/profiles" / name
        exists = pdir.is_dir()
        configured = yaml_model_default(pdir / "config.yaml") if exists else False
        matrix_opts = worker.get("matrix") if isinstance(worker.get("matrix"), dict) else {}
        report["profiles"].append({
            "name": name,
            "status": "CONFIGURED" if configured else ("PARTIAL" if exists else "NOT_INSTALLED"),
            "model": yaml_model_name(pdir / "config.yaml") if configured else "",
            "matrixEnabled": bool(matrix_opts.get("enabled", False)),
        })
    c["profiles"] = {"status": "DISABLED" if not selected("multiAgent") else ("CONFIGURED" if all(p["status"] == "CONFIGURED" for p in report["profiles"]) else "PARTIAL"), "detail": f"{len(report['profiles'])} managed profile(s)"}

    # Explicit gateway.standalone choices are user-owned topology. The default
    # profile's gateway.multiplex_profiles=true is Hermes' canonical durable host-
    # multiplexer setting; worker/top-level/disabled overrides remain repair findings.
    topology_paths = [("default", root / "data/hermes/config.yaml")]
    managed_names: set[str] = set()
    try:
        managed_names.update(x.strip() for x in (root / ".installer-managed-profiles").read_text(encoding="utf-8").splitlines() if x.strip())
    except Exception:
        pass
    managed_names.update(p["name"] for p in report["profiles"] if p.get("name"))
    topology_paths.extend((name, root / "data/hermes/profiles" / name / "config.yaml") for name in sorted(managed_names))
    multiplex_profiles = [name for name, path in topology_paths if yaml_multiplex_enabled(path)]
    expected_shared_profiles = {"default"}
    for name in sorted(managed_names):
        path = root / "data/hermes/profiles" / name / "config.yaml"
        if path.is_file() and not yaml_gateway_standalone(path):
            expected_shared_profiles.add(name)
    temporary_gateway_profiles: list[str] = []
    temporary_gateway_record_invalid = False
    temporary_gateway_record = root / ".installer-temporary-standalone-profiles.json"
    try:
        ownership=json.loads(temporary_gateway_record.read_text(encoding="utf-8"))
        if isinstance(ownership,dict): temporary_gateway_profiles=sorted(name for name in ownership if name in managed_names)
        else: temporary_gateway_record_invalid=True
    except Exception:
        temporary_gateway_record_invalid=temporary_gateway_record.exists()
    env_override_locations: list[str] = []
    env_paths = [
        ("container runtime", root / "secrets/hermes-runtime.env", True),
        ("default", root / "data/hermes/.env", True),
    ]
    env_paths.extend((name, root / "data/hermes/profiles" / name / ".env", False) for name in sorted(managed_names))
    for label, env_path, allow_true in env_paths:
        try:
            for line in env_path.read_text(encoding="utf-8").splitlines():
                if not line.startswith("GATEWAY_MULTIPLEX_PROFILES="):
                    continue
                value=line.split("=",1)[1].strip().lower()
                if value == "true" and allow_true:
                    continue
                if value in {"false", "no", "off", "0"}:
                    env_override_locations.append(label + " (retired disabled value)")
                elif value == "true":
                    env_override_locations.append(label + " (worker override)")
                else:
                    env_override_locations.append(label + " (invalid value)")
        except Exception:
            pass

    shared_gateway_live = False
    shared_gateway_detail = "runtime not tested"
    shared_gateway_record: dict[str, Any] = {}
    marker_present = (root / ".installer-gateway-multiplex-owned").exists()
    if docker_available and not args.offline and not runtime_stopped(hermes_state):
        shared_gateway_live, shared_gateway_detail, shared_gateway_record = verify_shared_gateway_runtime(root, expected_shared_profiles)

    topology_issues: list[str] = []
    if multiplex_profiles: topology_issues.append("conflicting multiplex YAML settings: " + ", ".join(multiplex_profiles))
    if temporary_gateway_profiles: topology_issues.append("installer-owned temporary standalone profiles: " + ", ".join(temporary_gateway_profiles))
    if temporary_gateway_record_invalid: topology_issues.append("installer temporary standalone ownership record is invalid")
    if env_override_locations: topology_issues.append("conflicting GATEWAY_MULTIPLEX_PROFILES override in: " + ", ".join(env_override_locations))
    if managed_names and not marker_present: topology_issues.append("installer shared-gateway ownership marker is missing")

    if topology_issues:
        c["gatewayTopology"] = {"status": "PARTIAL", "detail": "; ".join(topology_issues) + "; Resume / repair will preserve explicit standalone choices and reconcile only installer-owned topology"}
    elif managed_names and docker_available and not args.offline and not runtime_stopped(hermes_state):
        if shared_gateway_live:
            c["gatewayTopology"] = {"status": "CONFIGURED", "detail": "Hermes shared host gateway is durably configured and live-verified: " + shared_gateway_detail}
        elif is_settling(hermes_state):
            c["gatewayTopology"] = {"status": "STARTING", "detail": "Hermes container/shared gateway is still settling: " + shared_gateway_detail}
        else:
            c["gatewayTopology"] = {"status": "PARTIAL", "detail": "shared gateway failed live convergence verification: " + shared_gateway_detail + "; Resume / repair will verify before any migration retry"}
    elif managed_names:
        c["gatewayTopology"] = {"status": "CONFIGURED", "detail": "shared-gateway durable config/ownership is present; runtime not tested because the stack is stopped/offline"}
    else:
        c["gatewayTopology"] = {"status": "CONFIGURED", "detail": "default gateway topology is configured; no installer-managed secondary profile requires shared-gateway ownership"}

    matrix_cfg = (root / "data/synapse/homeserver.yaml").is_file() and (root / "secrets/matrix-bot.env").is_file()
    matrix_run = False if args.offline else http_ok(f"http://127.0.0.1:{matrix_port}/health")
    matrix_token_valid = False
    if selected("matrix") and matrix_run and (root / "secrets/matrix-bot.env").is_file() and not args.offline:
        token = ""
        try:
            for line in (root / "secrets/matrix-bot.env").read_text(encoding="utf-8").splitlines():
                if line.startswith("MATRIX_ACCESS_TOKEN="):
                    token = line.split("=", 1)[1].strip()
                    break
        except Exception:
            pass
        if token:
            expected_default_user = env_value(root / "secrets/matrix-bot.env", "MATRIX_USER_ID")
            whoami = http_json(f"http://127.0.0.1:{matrix_port}/_matrix/client/v3/account/whoami", {"Authorization": f"Bearer {token}"})
            matrix_token_valid = isinstance(whoami, dict) and bool(expected_default_user) and whoami.get("user_id") == expected_default_user
    matrix_state = runtime("hermes-synapse")
    matrix_db_state = runtime("hermes-synapse-db")
    matrix_internal_ready = False
    if selected("matrix") and docker_available and not args.offline and not runtime_stopped(hermes_state):
        matrix_internal_ready = matrix_backend_reachable_from_hermes()
    matrix_settling = is_settling(matrix_state) or is_settling(matrix_db_state) or is_settling(hermes_state)
    matrix_runtime_failed = runtime_probe_failed(matrix_state) or runtime_probe_failed(matrix_db_state)
    matrix_broken = selected("matrix") and docker_available and matrix_cfg and not args.offline and (
        ((not matrix_run or not matrix_token_valid) and matrix_runtime_failed) or
        (matrix_run and matrix_token_valid and not runtime_stopped(hermes_state) and not is_settling(hermes_state) and not matrix_internal_ready)
    )
    matrix_stopped = selected("matrix") and matrix_cfg and runtime_stopped(matrix_state) and runtime_stopped(matrix_db_state)
    if selected("matrix") and matrix_cfg and not (matrix_run and matrix_token_valid) and matrix_settling:
        matrix_status = "STARTING"
    elif matrix_stopped and not matrix_broken:
        matrix_status = "STOPPED"
    else:
        matrix_live_ok = matrix_run and matrix_token_valid and (runtime_stopped(hermes_state) or matrix_internal_ready)
        matrix_status = classify_service(selected("matrix"), matrix_cfg, matrix_live_ok, matrix_broken)
    matrix_domain = yaml_server_name(root / "data/synapse/homeserver.yaml")
    matrix_client_url = str(opts.get("matrixClientHomeserverUrl") or "").strip()
    if not matrix_client_url:
        matrix_port = int(opts.get("matrixLocalPort") or 8008)
        if bool(opts.get("tailscaleMatrix")):
            ts_host = str(opts.get("tailscaleHostname") or env_value(root / ".tailscale-info", "TAILSCALE_DNS") or "").strip().rstrip(".")
            if ts_host:
                ts_port = int(opts.get("tailscaleMatrixPort") or 443)
                matrix_client_url = f"https://{ts_host}" + (f":{ts_port}" if ts_port != 443 else "") + "/"
        else:
            matrix_client_url = f"http://localhost:{matrix_port}/"
    matrix_detail = f"homeserver + bot identity present; Matrix ID domain={matrix_domain or 'unknown'}"
    if matrix_client_url:
        matrix_detail += f"; Element homeserver URL={matrix_client_url}"
    if bool(opts.get("tailscaleMatrix")) and matrix_domain:
        try:
            client_uri = urlsplit(matrix_client_url)
            client_host = client_uri.hostname or ""
            standard_https = client_uri.scheme == "https" and client_uri.port in (None, 443)
        except ValueError:
            client_host, standard_https = "", False
        if not standard_https or matrix_domain.lower().endswith(".local") or (client_host and matrix_domain.rstrip(".").lower() != client_host.rstrip(".").lower()):
            matrix_detail += "; MANUAL_HOMESERVER_REQUIRED if identity-domain discovery has not been verified in the Windows installer; use the displayed client homeserver URL in Element"
    if matrix_status == "STARTING":
        matrix_detail += "; containers are still starting"
    elif matrix_status == "STOPPED":
        matrix_detail += "; containers are stopped"
    elif selected("matrix") and not args.offline and not runtime_stopped(hermes_state) and not matrix_internal_ready:
        matrix_detail += "; Synapse is not reachable from inside hermes-agent"
    c["matrix"] = {"status": matrix_status, "detail": matrix_detail if matrix_cfg else "Matrix bootstrap incomplete"}

    # Matrix-enabled secondary profiles keep independent identity/room/E2EE state,
    # but non-standalone profiles are served by the verified default host multiplexer.
    # Explicit gateway.standalone=true remains user-owned and uses its exact s6 slot.
    profile_matrix_rows: list[dict[str, Any]] = []
    for worker in opts.get("workers", []) if isinstance(opts.get("workers"), list) else []:
        if not isinstance(worker, dict):
            continue
        name = str(worker.get("name", "")).strip()
        matrix_opts = worker.get("matrix") if isinstance(worker.get("matrix"), dict) else {}
        if not name or not bool(matrix_opts.get("enabled", False)):
            continue
        localpart = str(matrix_opts.get("localpart") or name).strip()
        expected_user = f"@{localpart}:{matrix_domain or 'hermes.local'}"
        pdir = root / "data/hermes/profiles" / name
        secret = root / "secrets/matrix-profiles" / f"{name}.env"
        info = root / ".matrix-profiles" / f"{name}.info"
        penv = pdir / ".env"
        model = yaml_model_name(pdir / "config.yaml")
        info_model = env_value(info, "HERMES_MODEL")
        token = env_value(secret, "MATRIX_ACCESS_TOKEN")
        user_id = env_value(secret, "MATRIX_USER_ID")
        room_id = env_value(secret, "MATRIX_ALLOWED_ROOMS")
        provisioning_state = env_value(secret, "LATTICEVALE_PROVISIONING_STATE") or env_value(secret, "FOUNDRY_PROVISIONING_STATE")
        recovery_key = env_value(secret, "MATRIX_RECOVERY_KEY")
        runtime_recovery_key = env_value(penv, "MATRIX_RECOVERY_KEY")
        cross_signing_state = env_value(secret, "LATTICEVALE_CROSS_SIGNING_STATE")
        if not cross_signing_state:
            cross_signing_state = "complete" if recovery_key and runtime_recovery_key == recovery_key else "pending"
        default_token = env_value(root / "secrets/matrix-bot.env", "MATRIX_ACCESS_TOKEN")
        configured = bool(
            model and info_model == model and secret.is_file() and info.is_file() and penv.is_file() and token and
            (not default_token or token != default_token) and
            user_id == expected_user and room_id.startswith("!") and ":" in room_id and
            env_value(penv, "MATRIX_ACCESS_TOKEN") == token and
            env_value(penv, "MATRIX_USER_ID") == expected_user and
            env_value(penv, "MATRIX_ALLOWED_ROOMS") == room_id and
            env_value(penv, "MATRIX_HOME_ROOM") == room_id
        )
        live_identity = False
        gateway_running = False
        adapter_connected = False
        standalone = yaml_gateway_standalone(pdir / "config.yaml")
        topology_label = "explicit standalone gateway" if standalone else "shared host gateway"
        adapter_state = ""
        if configured and docker_available and not args.offline:
            whoami = http_json(
                f"http://127.0.0.1:{matrix_port}/_matrix/client/v3/account/whoami",
                {"Authorization": f"Bearer {token}"},
            )
            live_identity = isinstance(whoami, dict) and whoami.get("user_id") == expected_user
            if provisioning_state != "pending-manual":
                if standalone:
                    gateway_running, _, standalone_record = verify_standalone_gateway_runtime(root, name)
                    adapter_state = gateway_platform_state(standalone_record, "matrix")
                    adapter_connected = gateway_running and adapter_state == "connected"
                else:
                    served = shared_gateway_record.get("served_profiles") if isinstance(shared_gateway_record, dict) else None
                    gateway_running = bool(shared_gateway_live and isinstance(served, list) and name in served)
                    adapter_state = gateway_platform_state(shared_gateway_record, f"{name}:matrix")
                    adapter_connected = gateway_running and adapter_state == "connected"
        if not configured:
            status = "PARTIAL"
            detail = "profile model/Matrix identity-room binding is incomplete"
        elif provisioning_state == "pending-manual":
            if args.offline or not docker_available:
                status = "CONFIGURED"
                detail = f"{expected_user} -> {room_id}; model={model}; resources ready, Hermes activation incomplete; Resume / repair/start will retry; runtime not tested"
            elif live_identity:
                status = "CONFIGURED"
                detail = f"{expected_user} -> {room_id}; model={model}; resources ready, Hermes activation incomplete; Resume / repair/start will retry"
            elif matrix_status == "STOPPED":
                status = "STOPPED"
                detail = f"{expected_user} -> {room_id}; model={model}; resources preserved, Matrix is stopped"
            else:
                status = "BROKEN"
                detail = f"{expected_user} -> {room_id}; model={model}; incomplete activation token identity failed live verification"
        elif args.offline or not docker_available:
            status = "CONFIGURED"
            detail = f"{expected_user} -> {room_id}; model={model}; topology={topology_label}; runtime not tested"
        elif live_identity and gateway_running and adapter_connected and matrix_internal_ready and cross_signing_state == "pending":
            status = "CONFIGURED"
            detail = f"{expected_user} -> {room_id}; model={model}; {topology_label} running; Matrix adapter connected; E2EE cross-signing persistence pending; Resume / repair will retry"
        elif live_identity and gateway_running and adapter_connected and matrix_internal_ready:
            status = "RUNNING"
            detail = f"{expected_user} -> {room_id}; model={model}; {topology_label} running; Matrix adapter connected; cross-signing persisted"
        elif matrix_status == "STARTING" or is_settling(hermes_state):
            status = "STARTING"
            detail = f"{expected_user} -> {room_id}; model={model}; Matrix/Hermes runtime is still starting"
        elif matrix_status == "STOPPED" or runtime_stopped(hermes_state):
            status = "STOPPED"
            detail = f"{expected_user} -> {room_id}; model={model}; Matrix/gateway runtime is stopped"
        else:
            status = "BROKEN"
            if not standalone and not gateway_running:
                detail = f"{expected_user} -> {room_id}; model={model}; profile is not proven served by the live shared gateway"
            elif gateway_running and not adapter_connected:
                detail = f"{expected_user} -> {room_id}; model={model}; {topology_label} is running but Matrix adapter state is {adapter_state or 'missing'}"
            elif gateway_running and not matrix_internal_ready:
                detail = f"{expected_user} -> {room_id}; model={model}; {topology_label} is running but Synapse is unreachable from inside hermes-agent"
            else:
                detail = f"{expected_user} -> {room_id}; model={model}; identity or {topology_label} failed live verification"
        profile_matrix_rows.append({"name": name, "status": status, "detail": detail, "userId": expected_user, "roomId": room_id, "model": model, "crossSigningState": cross_signing_state, "gatewayMode": "standalone" if standalone else "shared", "matrixAdapterState": adapter_state})
    report["profileMatrix"] = profile_matrix_rows
    if not selected("matrix") or not profile_matrix_rows:
        c["profileMatrix"] = {"status": "DISABLED", "detail": "no secondary profile selected for Matrix"}
    elif any(x["status"] == "BROKEN" for x in profile_matrix_rows):
        c["profileMatrix"] = {"status": "BROKEN", "detail": "one or more Matrix-enabled profile identities/gateway routes failed live verification"}
    elif any(x["status"] == "PARTIAL" for x in profile_matrix_rows):
        c["profileMatrix"] = {"status": "PARTIAL", "detail": "one or more Matrix-enabled profiles are not fully provisioned"}
    elif any(x["status"] == "STARTING" for x in profile_matrix_rows):
        c["profileMatrix"] = {"status": "STARTING", "detail": "one or more Matrix-enabled profile routes are still starting"}
    elif any(x["status"] == "STOPPED" for x in profile_matrix_rows):
        c["profileMatrix"] = {"status": "STOPPED", "detail": "Matrix-enabled profile configuration is preserved but its gateway route is stopped"}
    elif all(x["status"] in {"RUNNING", "CONFIGURED"} for x in profile_matrix_rows):
        pending_count = sum("Hermes activation incomplete" in x.get("detail", "") for x in profile_matrix_rows)
        shared_count = sum(x.get("gatewayMode") == "shared" for x in profile_matrix_rows)
        standalone_count = len(profile_matrix_rows) - shared_count
        detail = f"{len(profile_matrix_rows)} profile Matrix identity/room binding(s); shared={shared_count}; explicit-standalone={standalone_count}"
        if pending_count:
            detail += f"; {pending_count} profile(s) need automatic activation retry via Resume / repair/start"
        c["profileMatrix"] = {"status": "RUNNING" if any(x["status"] == "RUNNING" for x in profile_matrix_rows) else "CONFIGURED", "detail": detail}
    else:
        c["profileMatrix"] = {"status": "UNKNOWN", "detail": "profile Matrix state could not be classified"}

    local_ai = selected("honcho") or selected("hermesLocalAI")
    gpu_acceleration_enabled = bool(opts.get("useGpuAcceleration", True))
    local_text_backend = str(opts.get("localTextBackend", "ollama")).strip().lower()
    if local_text_backend not in {"ollama", "directml"}:
        local_text_backend = "ollama"
    directml_selected = local_ai and gpu_acceleration_enabled and local_text_backend == "directml"
    directml_model = str(opts.get("directmlTextModel") or "Qwen/Qwen2.5-1.5B-Instruct").strip()
    try:
        directml_port = int(opts.get("directmlPort", 11436) or 11436)
    except Exception:
        directml_port = 11436
    ollama_backend = str(opts.get("ollamaBackend", "managed")).strip().lower()
    if ollama_backend not in {"managed", "windows-native"}:
        ollama_backend = "managed"
    directml_fallback_policy = str(opts.get("directmlFallbackPolicy", "")).strip().lower()
    if directml_fallback_policy not in {"managed", "windows-native", "none"}:
        # Schema <=22 had no independent DirectML fallback field; migrate the
        # previous Ollama backend choice without changing historical behavior.
        directml_fallback_policy = ollama_backend if directml_selected else "none"
    text_fallback_enabled = directml_selected and directml_fallback_policy != "none"
    ollama_text_role = local_ai and (local_text_backend == "ollama" or text_fallback_enabled)
    ollama_embedding_role = selected("honcho")
    ollama_role = ollama_text_role or ollama_embedding_role
    effective_ollama_backend = directml_fallback_policy if text_fallback_enabled else ollama_backend
    if effective_ollama_backend not in {"managed", "windows-native"}:
        effective_ollama_backend = "managed"
    managed_ollama = ollama_role and effective_ollama_backend == "managed"
    native_ollama = ollama_role and effective_ollama_backend == "windows-native"
    native_ollama_port = int(opts.get("windowsOllamaBridgePort", 11435) or 11435)

    # v14.2 runtime policy is installer-owned configuration, but legacy installs that
    # predate these options remain valid until the user explicitly opts in. Verify the
    # generated overlay/acceleration handoff without exposing secrets.
    policy_issues: list[str] = []
    policy_notes: list[str] = []
    limits_selected = bool(opts.get("containerResourceLimits", False))
    overlay_path = root / "compose.latticevale.yaml"
    compose_selector = env_value(root / ".env", "COMPOSE_FILE")
    if limits_selected:
        if not overlay_path.is_file():
            policy_issues.append("adaptive resource limits selected but compose.latticevale.yaml is missing")
        else:
            try:
                overlay_text = overlay_path.read_text(encoding="utf-8", errors="replace")
                if "cpus:" not in overlay_text or "mem_limit:" not in overlay_text:
                    policy_issues.append("adaptive resource overlay is incomplete")
                if "MALLOC_ARENA_MAX:" not in overlay_text:
                    policy_issues.append("adaptive RAM-efficiency allocator tuning is missing")
                if selected("matrix") and "SYNAPSE_CACHE_FACTOR:" not in overlay_text:
                    policy_issues.append("adaptive Synapse cache tuning is missing")
                if (selected("matrix") or selected("honcho")) and "shared_buffers=" not in overlay_text:
                    policy_issues.append("adaptive PostgreSQL shared-buffer tuning is missing")
            except Exception:
                policy_issues.append("adaptive resource overlay is unreadable")
        if "compose.latticevale.yaml" not in compose_selector.split(":"):
            policy_issues.append("COMPOSE_FILE does not include the adaptive resource overlay")
        resource_state = root / ".latticevale-resource-state"
        resource_report = root / "resource-policy-report.txt"
        if not resource_report.is_file():
            policy_issues.append("resource-policy-report.txt is missing; Resume / repair will regenerate the secret-free policy diagnostic")
        if not resource_state.is_file():
            policy_issues.append("adaptive resource fingerprint is missing; start or repair LatticeVale to recalculate it")
        else:
            try:
                values = {}
                for line in resource_state.read_text(encoding="utf-8", errors="replace").splitlines():
                    if "=" in line:
                        k,v=line.split("=",1); values[k.strip()]=v.strip()
                # Authoritative generated-state validation. The same canonical engine that
                # writes resource state validates both representations against live-derived
                # hardware/backend state. state-audit does not reimplement policy formulas.
                if (parse_compatibility is None or parse_env_state is None or
                        validate_runtime_policy_state is None or validate_runtime_policy_document is None):
                    policy_issues.append("canonical architecture validator is unavailable")
                else:
                    try:
                        compat = canonical_compat or parse_compatibility(compat_path)
                        state_values = parse_env_state(resource_state)
                        validate_runtime_policy_state(state_values, compat, opts, canonical_live_hardware or None, canonical_live_backends or None)
                        runtime_doc = read_json(root / "data/latticevale/runtime-policy.json", {})
                        hardware_for_validation = canonical_live_hardware or read_json(root / "data/latticevale/hardware-capabilities.json", {})
                        backends_for_validation = canonical_live_backends or read_json(root / "data/latticevale/backend-capabilities.json", {})
                        validate_runtime_policy_document(
                            runtime_doc, state_values, hardware_for_validation, backends_for_validation, compat, opts
                        )
                    except Exception as exc:
                        policy_issues.append(f"canonical runtime policy validation failed: {exc}")
                # v14.5.1 repair correctness: desired policy files are not enough. Compare
                # Docker's live hard ceiling with the EFFECTIVE Compose model after the
                # user-owned compose.override.yaml layer, so user overrides stay authoritative.
                live_limit_pairs = [("hermes", "hermes-agent")]
                if selected("matrix"):
                    live_limit_pairs += [("synapse-db", "hermes-synapse-db"), ("synapse", "hermes-synapse")]
                if selected("searxng"):
                    live_limit_pairs += [("searxng-valkey", "hermes-searxng-valkey"), ("searxng", "hermes-searxng")]
                if selected("qmd"):
                    live_limit_pairs += [("qmd", "hermes-qmd"), ("qmd-indexer", "hermes-qmd-indexer")]
                if managed_ollama:
                    live_limit_pairs += [("ollama", "hermes-ollama")]
                if selected("honcho"):
                    live_limit_pairs += [
                        ("honcho-db", "hermes-honcho-db"), ("honcho-redis", "hermes-honcho-redis"),
                        ("honcho-api", "hermes-honcho-api"), ("honcho-deriver", "hermes-honcho-deriver"),
                    ]
                if docker_available and not args.offline:
                    effective_limits = effective_compose_resource_limits(root)
                    if not effective_limits:
                        policy_issues.append("effective Compose CPU/RAM policy could not be rendered for live-limit verification")
                    else:
                        # v14 bounded borrowing is a separate transient layer.
                        # Trust it only if the controller validates its full live
                        # ID/limit snapshot; user Compose overlays retain priority.
                        burst_valid = False
                        burst_path = root / 'resource-burst-controller.py'
                        # The controller itself rejects resource-affecting overrides.
                        # Do not bypass its validated image-only override allowance.
                        if burst_path.is_file():
                            burst_rc, _burst_msg = run(
                                [sys.executable, str(burst_path), '--verify', '--stack', str(root)],
                                cwd=root, timeout=22)
                            burst_valid = (burst_rc == 0)
                        limit_observations = []
                        stopped_limit_services = []
                        for service_name, container_name in live_limit_pairs:
                            expected_bytes, expected_nano = effective_limits.get(service_name, (0, 0))
                            expected_bytes = int(expected_bytes or 0)
                            expected_nano = int(expected_nano or 0)
                            if expected_bytes <= 0:
                                policy_issues.append(f"effective Compose mem_limit for {service_name} is missing or invalid")
                                continue
                            if expected_nano <= 0:
                                policy_issues.append(f"effective Compose cpus for {service_name} is missing or invalid")
                                continue
                            live_state = runtime(container_name)
                            if not live_state.get("exists"):
                                continue
                            actual_bytes = int(live_state.get("memoryLimitBytes") or 0)
                            actual_nano = int(live_state.get("cpuLimitNanoCpus") or 0)
                            if not live_state.get("running"):
                                stopped_limit_services.append(service_name)
                                continue
                            if actual_bytes != expected_bytes and not burst_valid:
                                limit_observations.append(
                                    f"{container_name} live memory ceiling is {actual_bytes} bytes but effective Compose requires {expected_bytes} bytes"
                                )
                            if actual_nano != expected_nano and not burst_valid:
                                limit_observations.append(
                                    f"{container_name} live CPU ceiling is {actual_nano} NanoCPUs but effective Compose requires {expected_nano} NanoCPUs"
                                )
                        if stopped_limit_services:
                            policy_notes.append("live resource snapshot validation deferred for stopped services: " + ", ".join(stopped_limit_services))
                        if limit_observations and not burst_valid and not stopped_limit_services and burst_path.is_file():
                            # A controller tick can race the first audit. Recheck the complete
                            # live snapshot rather than accepting stale per-container observations.
                            burst_rc, _ = run([sys.executable, str(burst_path), '--verify', '--stack', str(root)], cwd=root, timeout=22)
                            burst_valid = burst_rc == 0
                        if burst_valid:
                            policy_notes.append("complete bounded resource snapshot verified; dynamic leases preserved")
                        elif limit_observations:
                            saved = read_json(root / 'data/latticevale/resource-burst-state.json', None)
                            if not isinstance(saved, dict):
                                evidence = "saved snapshot missing or unreadable"
                            elif saved.get('pending') is not None:
                                evidence = "saved controller transaction pending"
                            elif saved.get('policyFingerprint') != values.get('POLICY_FINGERPRINT'):
                                evidence = "saved snapshot policy fingerprint differs (generation transition requires exact live identity/limit and new envelope verification)"
                            else:
                                evidence = "saved snapshot exists but full live identity/limit proof unavailable"
                            policy_issues.append(evidence + "; dynamic allocation vs actual drift not established; Resume / repair must verify live limits. Observations: " + "; ".join(limit_observations))
            except Exception:
                policy_issues.append("adaptive resource fingerprint is unreadable")

    # Redis/Valkey background-save/fork operations require Linux memory overcommit.
    # LatticeVale owns a sysctl.d drop-in for this prerequisite when either managed
    # Redis/Valkey workload is selected; audit the effective kernel value read-only.
    redis_like_enabled = bool(isinstance(opts, dict) and (opts.get("searxng") is True or opts.get("honcho") is True))
    if redis_like_enabled:
        rc, out = run(["sysctl", "-n", "vm.overcommit_memory"])
        if rc != 0 or out.strip() != "1":
            policy_issues.append("vm.overcommit_memory is not 1; Resume / repair will restore the LatticeVale Redis/Valkey prerequisite")

    accel_managed = isinstance(opts, dict) and "ollamaAcceleration" in opts
    requested_accel = str(opts.get("ollamaAcceleration", "cpu")).strip().lower() if accel_managed else "legacy"
    resolved_accel = env_value(root / ".env", "LATTICEVALE_OLLAMA_ACCELERATION").lower()
    if managed_ollama and accel_managed:
        if resolved_accel not in {"cpu", "nvidia", "amd", "vulkan"}:
            policy_issues.append("managed Ollama acceleration has not been resolved")
        elif requested_accel in {"cpu", "nvidia", "amd", "vulkan"} and resolved_accel != requested_accel:
            policy_issues.append(f"requested Ollama acceleration {requested_accel} resolved unexpectedly as {resolved_accel}")
        image = env_value(root / ".env", "OLLAMA_IMAGE")
        auto_image = env_value(root / ".env", "LATTICEVALE_OLLAMA_IMAGE_AUTO")
        custom_ollama_image = bool(auto_image and image and image != auto_image)
        if resolved_accel == "amd" and not custom_ollama_image and not image.endswith("-rocm"):
            policy_issues.append("AMD/ROCm acceleration is selected but the installer-managed Ollama image is not a ROCm image")
        if resolved_accel in {"nvidia", "amd", "vulkan"}:
            if not overlay_path.is_file():
                policy_issues.append("GPU acceleration is selected but compose.latticevale.yaml is missing")
            elif "compose.latticevale.yaml" not in compose_selector.split(":"):
                policy_issues.append("GPU acceleration overlay is not included by COMPOSE_FILE")
            else:
                try:
                    gpu_overlay = overlay_path.read_text(encoding="utf-8", errors="replace")
                    if resolved_accel == "nvidia" and ("driver: nvidia" not in gpu_overlay or "capabilities: [gpu]" not in gpu_overlay):
                        policy_issues.append("NVIDIA acceleration overlay is incomplete")
                    if resolved_accel == "amd" and ("/dev/kfd:/dev/kfd" not in gpu_overlay or "/dev/dri:/dev/dri" not in gpu_overlay):
                        policy_issues.append("AMD/ROCm acceleration overlay is incomplete")
                    if resolved_accel == "vulkan" and ("/dev/dri:/dev/dri" not in gpu_overlay or 'OLLAMA_VULKAN: "1"' not in gpu_overlay):
                        policy_issues.append("Vulkan acceleration overlay is incomplete")
                except Exception:
                    policy_issues.append("GPU acceleration overlay is unreadable")
            verified_offload = env_value(root / ".env", "LATTICEVALE_OLLAMA_GPU_OFFLOAD_VERIFIED").lower()
            if verified_offload == "cpu":
                policy_issues.append("managed Ollama is configured for GPU acceleration but the last bounded runtime verification reported CPU execution")
            elif verified_offload not in {"", resolved_accel}:
                policy_issues.append(f"managed Ollama GPU verification marker {verified_offload} does not match resolved acceleration {resolved_accel}")

    if native_ollama:
        if resolved_accel not in {"windows-native", ""}:
            policy_issues.append(f"native Windows Ollama selected but persisted acceleration marker is {resolved_accel}")
        native_info_path = root / ".windows-native-info"
        if not native_info_path.is_file():
            policy_issues.append("native Windows Ollama selected but .windows-native-info is missing")
        else:
            native_info = {}
            try:
                for line in native_info_path.read_text(encoding="utf-8", errors="replace").splitlines():
                    if "=" in line:
                        k, v = line.split("=", 1); native_info[k.strip()] = v.strip()
                transport = native_info.get("TRANSPORT", "windows-gateway-relay")
                if transport not in {"windows-gateway-relay", "wsl-localhost-relay", "wsl-host-relay"}:
                    policy_issues.append(f"native Windows Ollama relay transport is invalid: {transport}")
                if transport in {"wsl-localhost-relay", "wsl-host-relay"} and not (root / "native-ollama-relay.sh").is_file():
                    policy_issues.append("WSL-local native Ollama transport is selected but relay helper is missing")
                saved_network_mode = normalize_wsl_networking_mode(opts.get("wslNetworkingMode")) or str(opts.get("wslNetworkingMode", "") or "").strip()
                saved_network_owner = str(opts.get("wslNetworkingModeOwner", "") or "").strip()
                info_network_mode = normalize_wsl_networking_mode(native_info.get("WSL_NETWORKING_MODE")) or native_info.get("WSL_NETWORKING_MODE", "")
                info_network_owner = native_info.get("WSL_NETWORKING_MODE_OWNER", "")
                if info_network_mode and saved_network_mode and info_network_mode != saved_network_mode:
                    policy_issues.append("native Ollama networking metadata disagrees with install-options.json")
                if info_network_owner and saved_network_owner and info_network_owner != saved_network_owner:
                    policy_issues.append("native Ollama networking owner metadata disagrees with install-options.json")
                if saved_network_owner == "shared-native-ollama-tailscale" and saved_network_mode not in {"nat", "virtioproxy"}:
                    policy_issues.append("shared native-Ollama/Tailscale networking policy must record a verified non-mirrored topology")
                if saved_network_owner == "user-existing-mirrored" and saved_network_mode != "mirrored":
                    policy_issues.append("user-existing-mirrored networking metadata must record mirrored mode")
            except Exception:
                policy_issues.append("native Windows Ollama relay metadata is unreadable")

    # v14.5.1: Docker can keep a container running after the kernel OOM-kills one of
    # its child Hermes/worker processes. Endpoint probes may recover quickly and used
    # to let verify report HEALTHY despite an actively starved container. Treat an OOM
    # recorded in the current running container lifecycle as runtime-policy degradation
    # so Resume / repair can regenerate/reconcile policy v9.
    if docker_available and not args.offline:
        oom_candidates = [("Hermes", "hermes-agent")]
        if selected("matrix"):
            oom_candidates.extend([("Synapse DB", "hermes-synapse-db"), ("Synapse", "hermes-synapse")])
        if selected("searxng"):
            oom_candidates.extend([("SearXNG Valkey", "hermes-searxng-valkey"), ("SearXNG", "hermes-searxng")])
        if selected("qmd"):
            oom_candidates.extend([("QMD", "hermes-qmd"), ("QMD indexer", "hermes-qmd-indexer")])
        if managed_ollama:
            oom_candidates.append(("Ollama", "hermes-ollama"))
        if selected("honcho"):
            oom_candidates.extend([
                ("Honcho DB", "hermes-honcho-db"),
                ("Honcho Redis", "hermes-honcho-redis"),
                ("Honcho API", "hermes-honcho-api"),
                ("Honcho deriver", "hermes-honcho-deriver"),
            ])
        for label, container_name in oom_candidates:
            live_state = runtime(container_name)
            if live_state.get("running") and live_state.get("oomKilled"):
                if limits_selected:
                    remedy = "Resume / repair verifies the resource configuration; the OOM event timing and continuing pressure require separate runtime evidence"
                else:
                    remedy = "LatticeVale ceilings are disabled; inspect user Compose overrides or global WSL/container memory pressure"
                policy_issues.append(
                    f"{label} container recorded an OOM kill in its current lifecycle (event recency unknown); "
                    f"a configured memory limit or workload pressure exhausted its cgroup; {remedy}"
                )

    if policy_issues:
        c["runtimePolicy"] = {"status": "PARTIAL", "detail": "; ".join(policy_issues + policy_notes)}
    else:
        details=[]
        details.append("adaptive CPU/RAM ceilings enabled" if limits_selected else "LatticeVale resource ceilings disabled")
        if managed_ollama:
            details.append(f"Ollama acceleration configuration={resolved_accel or requested_accel}")
            image = env_value(root / ".env", "OLLAMA_IMAGE")
            auto_image = env_value(root / ".env", "LATTICEVALE_OLLAMA_IMAGE_AUTO")
            if resolved_accel in {"nvidia", "amd", "vulkan"}:
                verified_offload = env_value(root / ".env", "LATTICEVALE_OLLAMA_GPU_OFFLOAD_VERIFIED").lower()
                if verified_offload == resolved_accel:
                    details.append(f"GPU execution verified at runtime by ollama ps ({resolved_accel})")
                elif verified_offload == "cpu":
                    details.append("last managed Ollama offload verification reported CPU execution")
                else:
                    details.append("GPU container plumbing configured; model offload verification is pending until a managed model is loaded")
            if auto_image and image and image != auto_image:
                details.append("custom Ollama image override preserved")
        elif native_ollama:
            details.append("Ollama backend=native Windows via installer-owned WSL-only relay; native runtime owns GPU/CPU policy")
        if not accel_managed and managed_ollama:
            details.append("legacy acceleration policy preserved")
        c["runtimePolicy"] = {"status": "CONFIGURED", "detail": "; ".join(details + policy_notes)}

    required_ollama_models = set()
    if ollama_text_role:
        required_ollama_models.add(str(opts.get("localTextModel", "")).strip())
    if ollama_embedding_role:
        required_ollama_models.add(str(opts.get("localEmbeddingModel", "")).strip())
    required_ollama_models.discard("")
    ollama_storage_configured = ((root / "data/ollama").exists() if managed_ollama else (root / ".windows-native-info").is_file())
    ollama_configured = bool(ollama_role and required_ollama_models and ollama_storage_configured)
    ollama_running = False
    ollama_models_ok = False
    native_ollama_detail = ""
    if managed_ollama and docker_available and not args.offline:
        rc, health = run(["docker", "inspect", "-f", "{{.State.Health.Status}}", "hermes-ollama"])
        ollama_running = rc == 0 and health.strip() == "healthy"
        if ollama_running:
            rc, models = run(["docker", "compose", "exec", "-T", "ollama", "ollama", "list"], root, timeout=15)
            names = {line.split()[0] for line in models.splitlines()[1:] if line.split()} if rc == 0 else set()
            needed = set(required_ollama_models)
            ollama_models_ok = bool(needed) and needed.issubset(names)
    elif native_ollama and not args.offline:
        native_host = env_value(root / ".env", "WINDOWS_HOST_IP")
        if native_host:
            base = f"http://{native_host}:{native_ollama_port}"
            try:
                opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                with opener.open(base + "/api/version", timeout=5) as resp:
                    version_payload = json.load(resp)
                ollama_running = True
                version = str(version_payload.get("version", "")).strip() if isinstance(version_payload, dict) else ""
                native_ollama_detail = f"native Windows Ollama {version}".strip()
                with opener.open(base + "/api/tags", timeout=8) as resp:
                    tags = json.load(resp)
                names = {str(x.get("name") or x.get("model") or "") for x in tags.get("models", []) if isinstance(x, dict)} if isinstance(tags, dict) else set()
                needed = set(required_ollama_models)
                def present(wanted: str) -> bool:
                    return wanted in names or (":" not in wanted and any(name.startswith(wanted + ":") for name in names))
                ollama_models_ok = bool(needed) and all(present(x) for x in needed)
            except Exception:
                ollama_running = False
        else:
            native_ollama_detail = "native relay host address unavailable from .env"
    ollama_state = runtime("hermes-ollama") if managed_ollama else {"exists": False, "running": False, "health": "", "status": "external", "exit_code": 0, "oom_killed": False, "error": "", "started_at": ""}
    if not ollama_role:
        ollama_status = "DISABLED"
        detail = "no selected Ollama role; DirectML text inference is fail-closed" if directml_selected else "not selected"
    elif native_ollama:
        if not ollama_configured:
            ollama_status = "PARTIAL"
        elif args.offline:
            ollama_status = "CONFIGURED"
        elif ollama_running and ollama_models_ok:
            ollama_status = "RUNNING"
        elif ollama_running:
            ollama_status = "PARTIAL"
        else:
            ollama_status = "BROKEN"
        roles = []
        if ollama_text_role:
            roles.append("text/fallback")
        if ollama_embedding_role:
            roles.append("embeddings")
        detail = "native Windows Ollama via WSL-only relay; role=" + "+".join(roles) + "; models remain in the Windows runtime"
        if native_ollama_detail:
            detail += f" ({native_ollama_detail})"
        if ollama_running and not ollama_models_ok:
            detail += "; one or more selected-role models are missing"
    else:
        ollama_broken = managed_ollama and docker_available and ollama_configured and not args.offline and not (ollama_running and ollama_models_ok) and runtime_probe_failed(ollama_state)
        ollama_status = classify_runtime(managed_ollama, ollama_configured, ollama_running and ollama_models_ok, ollama_state, ollama_broken)
        roles = []
        if ollama_text_role:
            roles.append("text/fallback")
        if ollama_embedding_role:
            roles.append("embeddings")
        detail = "managed Ollama role=" + "+".join(roles)
        if ollama_status == "STARTING":
            detail += "; container is still starting"
        elif ollama_status == "STOPPED":
            detail += "; container is stopped"
    c["ollama"] = {"status": ollama_status, "detail": detail}
    # Model inventory/health cannot establish inference, model switching or queue
    # completion. Keep this distinct from deployment verification/repair findings.
    report["inferenceVerification"] = {
        "ollama": "NOT_TESTED" if ollama_role else "NOT_SELECTED",
        "honchoEmbedding": "NOT_TESTED" if ollama_embedding_role else "NOT_SELECTED",
        "directml": "NOT_TESTED" if directml_selected else "NOT_SELECTED",
        "scope": "readiness only; no inference request, model switch or background job execution",
    }

    if not directml_selected:
        directml_status = "DISABLED"
        directml_detail = "not selected; local text inference uses Ollama"
    else:
        directml_files_ok = all((root / name).is_file() for name in ("directml-gateway.py", "directml-gateway.sh", "directml-requirements.txt"))
        directml_configured = directml_files_ok and bool(directml_model) and 1 <= directml_port <= 65535
        if not directml_configured:
            directml_status = "PARTIAL"
            directml_detail = "DirectML selected but gateway files/model/port configuration is incomplete"
        elif args.offline:
            directml_status = "CONFIGURED"
            directml_detail = f"experimental DirectML text gateway configured for {directml_model}; VRAM admission policy is enforced at runtime; runtime probe skipped offline"
        elif (root / ".directml-gateway.disabled").exists():
            directml_status = "STOPPED"
            directml_detail = f"DirectML text gateway configured for {directml_model} but intentionally stopped"
        else:
            rc, directml_out = run(["bash", str(root / "directml-gateway.sh"), "health"], cwd=root, timeout=12)
            if rc == 0:
                try:
                    dmh = json.loads(directml_out)
                except Exception:
                    dmh = {}
                dml_ready = dmh.get("directml_ready") is True
                fb_ready = dmh.get("fallback_ready") is True
                reported_fallback_enabled = dmh.get("fallback_enabled") is True
                if dml_ready or (text_fallback_enabled and fb_ready):
                    directml_status = "RUNNING"
                    last_backend = ""
                    try:
                        last_backend = (root / "data/directml/last-backend").read_text(encoding="utf-8", errors="replace").strip()
                    except Exception:
                        pass
                    if text_fallback_enabled:
                        directml_detail = f"gateway healthy; model={directml_model}; DirectML={'ready' if dml_ready else 'degraded'}; Ollama fallback={'ready' if fb_ready else 'unavailable'} ({directml_fallback_policy})"
                    else:
                        directml_detail = f"gateway healthy; model={directml_model}; DirectML=ready; Ollama text fallback disabled (fail closed)"
                    if last_backend:
                        directml_detail += f"; last inference={last_backend}"
                else:
                    directml_status = "BROKEN"
                    if text_fallback_enabled:
                        directml_detail = "gateway responds but neither DirectML nor its configured Ollama text fallback is ready"
                    else:
                        directml_detail = "gateway responds but DirectML is not ready; Ollama text fallback is disabled by fail-closed policy"
                if reported_fallback_enabled != text_fallback_enabled:
                    directml_status = "PARTIAL"
                    directml_detail += "; gateway fallback state disagrees with install-options policy"
            else:
                directml_status = "BROKEN"
                directml_detail = "DirectML gateway is selected but its health endpoint is unreachable"
    c["directml"] = {"status": directml_status, "detail": directml_detail}

    service_defs = [
        ("searxng", "searxng", "hermes-searxng", f"http://127.0.0.1:{searxng_port}/", root / "config/searxng/settings.yml"),
        # QMD deliberately has no host-published port in v13. Its audit probe must
        # run inside the container or a healthy QMD would be falsely reported BROKEN.
        ("qmd", "qmd", "hermes-qmd", None, root / "data/qmd"),
        ("honcho", "honcho", "hermes-honcho-api", f"http://127.0.0.1:{honcho_port}/health", root / "data/hermes/honcho.json"),
    ]
    for key, label, container, url, cfgpath in service_defs:
        enabled = selected(key)
        configured = cfgpath.exists()
        if key == "honcho":
            configured = configured and (root / "config/honcho/config.toml").is_file()
            try:
                hcfg = (root / "config/honcho/config.toml").read_text(encoding="utf-8")
                expected_ollama_base = (f'http://windows.host:{native_ollama_port}/v1' if native_ollama else 'http://ollama:11434/v1')
                expected_text_base = (f'http://directml.host:{directml_port}/v1' if directml_selected else expected_ollama_base)
                configured = configured and f'base_url = "{expected_ollama_base}"' in hcfg and f'base_url = "{expected_text_base}"' in hcfg and 'VECTOR_DIMENSIONS = 1536' in hcfg
            except Exception:
                configured = False
        if args.offline:
            running = False
        elif key == "qmd":
            rc, _ = run(["docker", "exec", "hermes-qmd", "curl", "-fsS", "--max-time", "5", "http://127.0.0.1:8181/health"], timeout=8)
            running = rc == 0
        else:
            running = bool(url) and http_ok(url)
        state_now = runtime(container)
        dependency_settling = False
        if key == "searxng":
            dependency_settling = is_settling(runtime("hermes-searxng-valkey"))
        elif key == "honcho":
            dependency_settling = is_settling(runtime("hermes-honcho-db")) or is_settling(runtime("hermes-honcho-redis")) or (managed_ollama and is_settling(runtime("hermes-ollama")))
        settling = is_settling(state_now) or dependency_settling
        dependency_failed = False
        dependency_missing = False
        if key == "searxng":
            dep = runtime("hermes-searxng-valkey")
            dependency_failed = runtime_probe_failed(dep)
        elif key == "honcho":
            deps = [runtime("hermes-honcho-db"), runtime("hermes-honcho-redis")] + ([runtime("hermes-ollama")] if managed_ollama else [])
            dependency_failed = any(runtime_probe_failed(dep) for dep in deps)
        broken = enabled and docker_available and configured and not running and not args.offline and (
            runtime_probe_failed(state_now) or dependency_failed
        )
        stopped_states = [state_now]
        if key == "searxng":
            stopped_states.append(runtime("hermes-searxng-valkey"))
        elif key == "honcho":
            stopped_states.extend([runtime("hermes-honcho-db"), runtime("hermes-honcho-redis")] + ([runtime("hermes-ollama")] if managed_ollama else []))
        cleanly_stopped = enabled and configured and bool(stopped_states) and all(runtime_stopped(dep) for dep in stopped_states)
        if enabled and configured and not running and settling:
            status = "STARTING"
        elif cleanly_stopped and not broken:
            status = "STOPPED"
        else:
            status = classify_service(enabled, configured, running, broken)
        detail = f"{label} selected" if enabled else "not selected"
        if status == "STARTING":
            detail += "; container/dependencies are still starting"
        elif status == "STOPPED":
            detail += "; container/dependencies are stopped"
        if key == "honcho" and enabled:
            if directml_selected:
                text_route = "DirectML gateway with " + (("native Windows Ollama" if directml_fallback_policy == "windows-native" else "managed WSL/Docker Ollama") + " fallback" if text_fallback_enabled else "fail-closed no-Ollama fallback")
            else:
                text_route = "native Windows Ollama" if native_ollama else "local WSL/Docker Ollama"
            embedding_route = "native Windows Ollama" if native_ollama else "local WSL/Docker Ollama"
            detail = ("fully local Honcho + pgvector/Redis; text routed to " + text_route + "; embeddings routed to " + embedding_route) + ("; containers are still starting" if status == "STARTING" else ("; containers are stopped" if status == "STOPPED" else ""))
        c[key] = {"status": status, "detail": detail}

    # Config-only per-profile check. Never invoke plugin code, activate PM, query
    # the catalog, print identity values, or mutate a recovery journal in an audit.
    report["honchoProfiles"] = []
    if selected("honcho"):
        import runpy
        helper = Path(__file__).resolve().with_name("managed-plugins.py")
        try:
            if os.geteuid() == 0 and helper.stat().st_uid != 0:
                raise PermissionError("untrusted elevated helper")
            resolver = runpy.run_path(str(helper))["local_honcho_host"]
        except (OSError, ValueError, KeyError, ImportError):
            resolver = None
        marker = root / ".installer-managed-profiles"
        names = ["default"]
        if marker.is_file() and not marker.is_symlink():
            names.extend(sorted({n for n in marker.read_text(encoding="utf-8", errors="replace").split()
                                 if re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,31}",n) and n!="default"}))
        for name in names:
            home = root / "data/hermes" if name == "default" else root / "data/hermes/profiles" / name
            path = home / "honcho.json"
            if resolver is None:
                report["honchoProfiles"].append({"name":name,"status":"UNVERIFIED","detail":"bundled Honcho audit dependency unavailable","activation":"NOT_TESTED"})
                continue
            try:
                if home.resolve() != home or path.is_symlink() or not path.is_file() or (home / "config.yaml").is_symlink():
                    raise ValueError("config unavailable")
                cfg = read_json(path, None)
                status, reason, _ = resolver(cfg, name)
                import yaml
                profile_cfg = yaml.safe_load((home / "config.yaml").read_text(encoding="utf-8"))
                if not isinstance(profile_cfg,dict): raise ValueError("invalid profile configuration")
                mem = profile_cfg.get("memory") or {}
                plugins = profile_cfg.get("plugins") or {}
                if not isinstance(mem,dict) or not isinstance(plugins,dict): raise ValueError("invalid provider configuration")
                disabled = plugins.get("disabled") or []
                if isinstance(disabled,str): disabled=[disabled]
                if mem.get("provider") != "honcho" or (isinstance(disabled,list) and any(x in ("honcho","memory/honcho") for x in disabled)):
                    status, reason = "preserved", "profile config selects another provider or disables Honcho"
                # Config-only proof is distinct from actual provider selection/activation.
                if "HERMES_HONCHO_HOST" in env_keys(home / ".env"):
                    status, reason = "preserved", "explicit profile host override; effective selection not asserted"
                # Record only timeout mechanism/validated numeric value; environment takes precedence.
                # A profile file cannot establish a multiplexed gateway's effective process environment.
                import math
                timeout_scope={"source":"plugin_default_or_runtime_override","effective":"NOT_TESTED"}
                timeout_cfg=profile_cfg.get("honcho")
                if "HONCHO_TIMEOUT" in env_keys(home / ".env") or "HONCHO_TIMEOUT" in env_keys(root / "data/hermes/.env"):
                    timeout_scope["source"]="environment_override_present"
                elif isinstance(timeout_cfg,dict):
                    for key in ("timeout","request_timeout"):
                        value=timeout_cfg.get(key)
                        try:
                            number=float(value) if not isinstance(value,bool) else 0
                            if math.isfinite(number) and number>0:
                                timeout_scope.update(source="profile_config",configuredSeconds=number)
                                break
                        except (TypeError,ValueError):pass
                journal_path = root / "data/latticevale/managed-plugin-activation-pending.json"
                journal = read_json(journal_path, None) if journal_path.exists() else {}
                activation = "NOT_TESTED"
                if journal_path.is_symlink() or not isinstance(journal,dict) or (journal and not isinstance(journal.get("profiles"),list)):
                    activation = "JOURNAL_UNVERIFIED"
                elif name in journal.get("profiles",[]):
                    activation = "PENDING"
                report["honchoProfiles"].append({"name":name,"status":{"eligible":"CONFIGURED","preserved":"PRESERVED","deferred":"UNVERIFIED"}[status],
                    "detail":reason,"activation":activation,"timeout":timeout_scope,"functionalOperation":"NOT_TESTED"})
            except Exception:
                report["honchoProfiles"].append({"name":name,"status":"UNVERIFIED","detail":"profile configuration unavailable","activation":"NOT_TESTED"})
        report["notes"].append("Honcho service health and profile host configuration do not establish serving dependency activation or memory reads/writes.")

    maintenance = read_json(root / "data/latticevale/managed-plugin-maintenance-status.json", {})
    report["managedPluginMaintenanceRecorded"] = {}
    if isinstance(maintenance,dict):
        for phase in ("catalogRuntime","activation"):
            value = maintenance.get(phase)
            if isinstance(value,dict) and value.get("status") in ("assessed","deferred"):
                report["managedPluginMaintenanceRecorded"][phase] = value["status"]
        for item in report["honchoProfiles"]:
            recorded = recorded_profile_activation(maintenance, item["name"], int(time.time()))
            if recorded is not None:
                item["recordedActivation"] = recorded
    # A retained backup marker plus a nonempty committed archive demonstrates a
    # candidate, not present-day archive integrity or a verified restore.
    backup_counts = {"fullCandidates":0,"configurationSnapshots":0,"unverified":0, "collationCandidates":0, "matrixLimitCandidates":0, "webappMigrationCandidates":0, "otherDirectories":0}
    backup_root = root / "backups"
    if backup_root.is_dir() and not backup_root.is_symlink():
        try:
            for entry in backup_root.iterdir():
                if entry.is_symlink() or not entry.is_dir(): continue
                if re.fullmatch(r"pre-update-\d{8}T\d{6}Z-\d+",entry.name):
                    meta=entry/"BACKUP-INFO.txt"; archive=entry/"files.tar.gz"
                    try:
                        lines=meta.read_text(encoding="utf-8").splitlines() if meta.is_file() and not meta.is_symlink() and meta.stat().st_size<=65536 else []
                        valid=bool(lines and lines[0]=="LatticeVale pre-update safety backup" and f"stack={root}" in lines and archive.is_file() and not archive.is_symlink() and archive.stat().st_size>0)
                    except OSError: valid=False
                    backup_counts["fullCandidates" if valid else "unverified"]+=1
                elif re.match(r"pre-\d+\.",entry.name): backup_counts["configurationSnapshots"]+=1
                elif re.fullmatch(r"collation-(?:honcho|synapse)-db-[A-Za-z0-9_-]+", entry.name): backup_counts["collationCandidates"]+=1
                elif re.fullmatch(r"matrix-limits-\d{8}T\d{6,12}Z", entry.name): backup_counts["matrixLimitCandidates"]+=1
                elif re.fullmatch(r"webapp-migration-[A-Za-z0-9_-]+", entry.name): backup_counts["webappMigrationCandidates"]+=1
                else: backup_counts["otherDirectories"]+=1
        except OSError: backup_counts["unverified"]+=1
    report["backupInventory"] = backup_counts

    kanban_ok = False
    kanban_rc = None
    if selected("kanban") and hermes_running and not args.offline:
        # Same bounded CLI readiness budget as the installer. An eight-second
        # generic audit timeout is not proof of a broken Kanban database.
        kanban_rc, _ = run(["timeout", "--kill-after=5s", "60s", "docker", "exec", "-u", "hermes", "hermes-agent", "hermes", "kanban", "list"], timeout=70)
        kanban_ok = kanban_rc == 0
    if not selected("kanban"):
        kanban_status = "DISABLED"
    elif kanban_ok:
        kanban_status = "RUNNING"
    elif hermes_status == "STARTING":
        kanban_status = "STARTING"
    elif hermes_status == "STOPPED":
        kanban_status = "STOPPED"
    elif kanban_rc in (124, 127, 137) or (hermes_running and kanban_rc is None):
        kanban_status = "UNKNOWN"
    elif docker_available and not args.offline and runtime_probe_failed(hermes_state):
        kanban_status = "BROKEN"
    elif (root / "data/hermes/config.yaml").is_file():
        kanban_status = "CONFIGURED"
    else:
        kanban_status = "PARTIAL"
    kanban_detail = "not selected" if not selected("kanban") else ("shared board list command completed" if kanban_ok else "selected; runtime verification pending")
    if kanban_rc in (124, 127, 137):
        kanban_detail = "board list probe timed out or was unavailable; database failure not established"
    elif kanban_rc not in (None, 0):
        kanban_detail = f"board list command exited {kanban_rc}; root cause unverified"
    c["kanban"] = {"status": kanban_status, "detail": kanban_detail}

    networking_observation = (observe_wsl_networking(opts.get("wslNetworkingMode"), args.offline)
                              if native_ollama or selected("tailscale") else {"status": "NOT_SELECTED"})
    report["wslNetworkingObservation"] = networking_observation
    tailscale_meta = (root / ".tailscale-info").is_file()
    if not selected("tailscale"):
        tailscale_status = "DISABLED"
        tailscale_detail = "not selected"
    elif not tailscale_meta:
        tailscale_status = "PARTIAL"
        tailscale_detail = "Windows-side state must be verified by PowerShell"
    else:
        tailscale_status = "CONFIGURED"
        networking_mode = normalize_wsl_networking_mode(opts.get("wslNetworkingMode"))
        networking_owner = str(opts.get("wslNetworkingModeOwner", "") or "").strip()
        topology = f"; WSL networking={networking_mode or 'unknown'}"
        if networking_owner:
            topology += f" ({networking_owner})"
        tailscale_detail = "Windows-host Serve + loopback bridge metadata present" + topology
        degraded = []
        # install-options.json is the canonical shared networking policy.  A live mode
        # mismatch is actionable because the Windows relay can adapt its target, but the
        # saved policy should still be reconciled on the next Windows repair run.
        live_mode = networking_observation.get("effectiveMode", "unknown")
        tailscale_detail += f"; effective WSL mode={live_mode} ({networking_observation['status']}; not a transport test)"
        if networking_observation["status"] == "MISMATCH":
            degraded.append(f"live WSL networking mode is {live_mode}, saved shared policy is {networking_mode}; Windows relay will adapt but Windows repair should reconcile saved policy")
        elif networking_observation["status"] == "DISCONNECTED":
            degraded.append("WSL reports disconnected networking; verify host and selected service transport before repair")
        if bool(opts.get("tailscaleDashboard")) and c.get("dashboard", {}).get("status") in {"BROKEN", "PARTIAL", "UNKNOWN", "NOT_INSTALLED"}:
            degraded.append("Dashboard dependency is not healthy")
        if bool(opts.get("tailscaleMatrix")) and c.get("matrix", {}).get("status") in {"BROKEN", "PARTIAL", "UNKNOWN", "NOT_INSTALLED"}:
            degraded.append("Matrix dependency is not healthy")
        if native_ollama and not args.offline and ollama_status in {"BROKEN", "PARTIAL", "UNKNOWN", "NOT_INSTALLED"}:
            degraded.append("native Ollama/model dependency is not healthy")
        if degraded:
            tailscale_status = "PARTIAL"
            tailscale_detail += "; remote stack degraded: " + "; ".join(degraded)
    c["tailscale"] = {"status": tailscale_status, "detail": tailscale_detail}

    # Legacy artifacts are reported, never deleted by this audit.
    for p in ["data/tailscale", "data/tailscale-matrix", ".provider-configured"]:
        if (root / p).exists():
            report["legacyArtifacts"].append(p)
    for old_container in ["hermes-tailscale", "hermes-tailscale-matrix"]:
        if old_container in container_rows:
            report["legacyArtifacts"].append(f"container:{old_container}")

    bad = []
    # Core stack/Docker/Hermes are mandatory even when an optional component is disabled.
    mandatory_components = ["stack", "permissions", "storage", "docker", "hermes", "api"]
    if version_tuple(detected_version) >= (14, 6):
        mandatory_components.insert(1, "architecture")
    for name in mandatory_components:
        if c.get(name, {}).get("status") not in {"CONFIGURED", "STARTING", "STOPPED", "RUNNING"}:
            bad.append(name)
    for name, item in c.items():
        if name in {"stack", "architecture", "permissions", "storage", "docker", "hermes", "api", "tailscale"}:
            continue
        if item["status"] in {"BROKEN", "PARTIAL", "UNKNOWN", "NOT_INSTALLED"}:
            bad.append(name)

    # Tailscale and Windows add-ons/autostart live on the Windows host. A WSL-side audit
    # cannot authoritatively verify or repair them, so they are warnings rather than Linux
    # stack repair blockers. The Windows installer remains the authority for these states.
    tailscale_item = c.get("tailscale", {})
    if tailscale_item.get("status") in {"BROKEN", "PARTIAL", "UNKNOWN", "NOT_INSTALLED"}:
        report["windowsFollowup"].append({
            "name": "tailscale",
            "status": tailscale_item.get("status", "UNKNOWN"),
            "detail": tailscale_item.get("detail", "Windows-side verification required"),
        })
    for name, item in report.get("windowsHints", {}).items():
        if name == "verifiedAt" or not isinstance(item, dict):
            continue
        if item.get("status") in {"BROKEN", "PARTIAL", "UNKNOWN", "NOT_INSTALLED"}:
            report["windowsFollowup"].append({
                "name": name,
                "status": item.get("status", "UNKNOWN"),
                "detail": item.get("detail", "Windows-side verification required"),
            })
    if selected("multiAgent"):
        for p in report["profiles"]:
            if p["status"] != "CONFIGURED":
                bad.append(f"profile:{p['name']}")
    starting = [name for name, item in c.items() if item.get("status") == "STARTING"]
    expected_states = [hermes_state]
    if selected("matrix"):
        expected_states.extend([matrix_state, matrix_db_state])
    if selected("searxng"):
        expected_states.extend([runtime("hermes-searxng"), runtime("hermes-searxng-valkey")])
    if selected("qmd"):
        expected_states.extend([runtime("hermes-qmd"), runtime("hermes-qmd-indexer")])
    if managed_ollama:
        expected_states.append(ollama_state)
    if selected("honcho"):
        expected_states.extend([
            runtime("hermes-honcho-db"), runtime("hermes-honcho-redis"),
            runtime("hermes-honcho-api"), runtime("hermes-honcho-deriver"),
        ])
    stack_stopped = bool(
        docker_available
        and expected_states
        and all(runtime_stopped(state_now) for state_now in expected_states)
    )
    # STOPPED is benign only when the whole selected runtime is stopped together.
    # If one selected service is stopped while others are running, that is a partial
    # runtime outage and must not be reported HEALTHY merely because STOPPED is a
    # recognized non-corruption state.
    partial_stopped = [name for name, item in c.items() if item.get("status") == "STOPPED"]
    if partial_stopped and not stack_stopped:
        for name in partial_stopped:
            if name not in bad:
                bad.append(name)
        report["notes"].append("One or more selected services are stopped while the rest of the stack is active; reconcile/start the stopped services.")
    if bad:
        report["overall"] = "NEEDS_REPAIR"
    elif starting:
        report["overall"] = "STARTING"
        report["notes"].append("Selected services are still within the normal startup grace period; wait and verify again before choosing repair.")
    elif stack_stopped:
        report["overall"] = "STOPPED"
        report["notes"].append("The managed stack is configured but intentionally/not-currently running. Start it before treating runtime checks as repair failures.")
    else:
        report["overall"] = "HEALTHY"
    report["serviceHealth"] = report["overall"]
    report["qmdIndexObservation"] = qmd_index_observation(root) if selected("qmd") else {"status":"DISABLED"}
    report["workerReadiness"] = {}
    if docker_available and not args.offline:
        # No GNU timeout inside Alpine images: the host-side probe is bounded.
        probes = []
        if selected("matrix"): probes.append(("synapse-db", ["pg_isready","-U","synapse","-d","synapse"]))
        if selected("honcho"): probes.extend([("honcho-db", ["pg_isready","-U","honcho","-d","honcho"]),("honcho-redis",["redis-cli","PING"])])
        if selected("searxng"): probes.append(("searxng-valkey",["valkey-cli","PING"]))
        for service, argv in probes:
            if runtime("hermes-"+service).get("running"):
                health_rc, health = run(["docker", "inspect", "--format", "{{if .State.Health}}{{.State.Health.Status}}{{end}}", "hermes-"+service], timeout=8)
                report["workerReadiness"][service] = dependency_readiness(service, argv, run, health if health_rc == 0 else "unknown")
            else:
                report["workerReadiness"][service] = {"status": "NOT_RUNNING", "detail": "independent probe not run"}
        if selected("honcho"):
            deriver = runtime("hermes-honcho-deriver")
            report["workerReadiness"]["honcho-deriver"] = {"status":"PROCESS_RUNNING" if deriver.get("running") else "NOT_RUNNING", "queueExecution":"NOT_TESTED"}
    report["deployment"] = {"status": "NOT_TESTED", "services": {}}
    report["maintenanceFindings"] = []
    if docker_available and not args.offline:
        try:
            import runpy
            helper = Path(__file__).resolve().with_name("managed-upstreams.py")
            if os.geteuid() == 0 and helper.stat().st_uid != 0:
                raise PermissionError("untrusted elevated helper")
            inventory = runpy.run_path(str(helper))["deployment_inventory"]
            report["deployment"] = inventory(root, opts)
        except (OSError, ValueError, TypeError, KeyError, ImportError):
            report["deployment"] = {"status": "UNVERIFIED", "services": {}}
    for name, item in report["deployment"].get("services", {}).items():
        if item.get("running") is False and report["serviceHealth"] == "HEALTHY":
            report["maintenanceFindings"].append({"component":"runtime:"+name,"status":"PARTIAL","detail":"selected owned service is not running while stack is active"})
        if item.get("status") == "MISMATCH":
            report["maintenanceFindings"].append({"component":"deployment:"+name,"status":"PARTIAL",
                "detail":"owned container/local tag image mismatch (" + item.get("identityEvidence", "identity comparison") + "); direction and safe replacement require review"})
    if report["qmdIndexObservation"]["status"] in ("FAILED_ATTEMPT", "OVERDUE_OR_LONG_RUNNING"):
        report["maintenanceFindings"].append({"component":"qmd-indexer","status":"UNKNOWN","detail":"recorded indexing failure or overdue progress; inspect before repair"})
    for item in report["honchoProfiles"]:
        if item["activation"] in ("PENDING", "JOURNAL_UNVERIFIED"):
            report["maintenanceFindings"].append({"component":"honcho:"+item["name"],"status":"PARTIAL",
                "detail":"managed activation journal requires verification"})
        elif item["status"] == "UNVERIFIED":
            report["maintenanceFindings"].append({"component":"honcho:"+item["name"],"status":"UNKNOWN",
                "detail":item["detail"]})
    if any(item["status"] in ("OUTDATED","PARTIAL") for item in report["maintenanceFindings"]) and report["overall"] == "HEALTHY":
        report["overall"] = "NEEDS_REPAIR"
        bad.append("managedMaintenance")
    report["verificationPending"] = (networking_observation["status"] in {"UNVERIFIED", "DISCONNECTED", "MISMATCH"} or
        report["deployment"]["status"] == "UNVERIFIED" or
        any(item.get("status") == "UNVERIFIED" for item in report["deployment"].get("services",{}).values()) or
        any(item["status"] == "UNKNOWN" for item in report["maintenanceFindings"]) or
        (selected("qmd") and report["qmdIndexObservation"]["status"] != "RECORDED_SUCCESS") or
        any(item.get("status") == "UNVERIFIED" for item in report["workerReadiness"].values()))
    report["resumeFrom"] = (state.get("currentStage") or bad[0]) if bad else None
    if state.get("status") == "running":
        active = state.get("activeRun")
        observed = "UNVERIFIED (legacy marker or inaccessible process)"
        if isinstance(active,dict) and type(active.get("pid")) is int and active["pid"] > 1:
            try:
                boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
                if boot != active.get("bootId"):
                    observed = "INTERRUPTED (different boot)"
                else:
                    stat = (Path("/proc") / str(active["pid"]) / "stat").read_text()
                    observed = "ACTIVE" if stat[stat.rfind(")")+2:].split()[19] == active.get("startTicks") else "INTERRUPTED (PID reused)"
            except FileNotFoundError:
                observed = "INTERRUPTED (recorded process absent)"
            except (OSError, ValueError, IndexError):
                pass
        report["installerExecution"] = observed

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print("== Existing installation audit ==")
        order = ["stack", "architecture", "permissions", "storage", "docker", "runtimePolicy", "ollama", "directml", "hermes", "api", "dashboard", "profiles", "gatewayTopology", "matrix", "searxng", "qmd", "honcho", "kanban", "tailscale"]
        for name in order:
            item = c.get(name)
            if item:
                print(f"{name:<20} {item['status']}")
                if (name in {"runtimePolicy", "storage"} or item.get("status") in {"BROKEN", "PARTIAL", "OUTDATED", "UNKNOWN", "NOT_INSTALLED", "STARTING", "STOPPED"}) and item.get("detail"):
                    print(f"  - {item['detail']}")
        for p in report["profiles"]:
            suffix = f" model={p.get('model')}" if p.get("model") else ""
            suffix += " matrix=enabled" if p.get("matrixEnabled") else " matrix=disabled"
            print(f"profile:{p['name']:<12} {p['status']}{suffix}")
        for p in report.get("honchoProfiles", []):
            print(f"honcho-profile:{p['name']} {p['status']} - {p['detail']}; activation={p['activation']}")
        for p in report.get("profileMatrix", []):
            print(f"matrix-profile:{p['name']:<5} {p['status']}")
            if p.get("detail"):
                print(f"  - {p['detail']}")
        if report["legacyArtifacts"]:
            print("Legacy artifacts: " + ", ".join(report["legacyArtifacts"]))
        if report.get("windowsHints"):
            print("Windows recovery hints (live Windows state is rechecked by the PowerShell installer):")
            for name, item in report["windowsHints"].items():
                if name == "verifiedAt" or not isinstance(item, dict):
                    continue
                print(f"  {name:<18} {item.get('status','UNKNOWN')}")
                if item.get("status") in {"BROKEN", "PARTIAL", "UNKNOWN", "NOT_INSTALLED"} and item.get("detail"):
                    print(f"    - {item.get('detail')}")
        if report.get("windowsFollowup"):
            print("Windows follow-up remains optional to Linux-stack health; rerun the PowerShell installer only if you want to repair those Windows integrations.")
        floating = recorded_floating_image_digests(root)
        print("Floating image tags (recorded digests): " + ("; ".join(floating) if floating else "none recorded"))
        print("Hermes container image (recorded observation, not live): " + recorded_hermes_image_identity(root))
        if report.get("managedPluginMaintenanceRecorded"):
            print("Managed plugin maintenance (recorded, not live): " + ", ".join(k+"="+v for k,v in report["managedPluginMaintenanceRecorded"].items()))
        counts=report.get("backupInventory",{})
        if counts:
            print(f"Backup inventory: full rollback candidates={counts['fullCandidates']}; configuration snapshots={counts['configurationSnapshots']}; unverified candidates={counts['unverified']}; restore not tested")
        if report.get("installerExecution"):
            print("Installer execution marker: " + report["installerExecution"] + "; separate from service health")
        if report.get("honchoProfiles"):
            print("Health scope: service/configuration checks; live per-profile activation and memory I/O are not asserted by this audit.")
            for item in report["honchoProfiles"]:
                if item.get("timeout"):
                    print("  Honcho timeout " + item["name"] + ": " + json.dumps(item["timeout"],sort_keys=True))
                recorded = item.get("recordedActivation")
                if recorded:
                    print("  Recorded Honcho activation " + item["name"] + ": " + recorded["status"] + " (historical; not live memory I/O)")
        print("Service health: " + report["serviceHealth"] + "; managed deployment alignment: " + report["deployment"]["status"])
        for name, item in report["deployment"].get("services", {}).items():
            if item.get("status") == "MISMATCH":
                print(f"  {name}: local={item['localImageId']} container={item['containerImageId']}; review before replacement")
            elif item.get("status") == "ALIGNED" and item.get("localImageId") != item.get("containerImageId"):
                print(f"  {name}: ALIGNED (equivalent platform manifest; top-level IDs differ)")
            elif item.get("status") != "ALIGNED":
                print(f"  {name}: {item['status']} - {item.get('reason','')}")
        if selected("qmd"):
            print("QMD indexer observation: " + json.dumps(report["qmdIndexObservation"],sort_keys=True))
        if report["workerReadiness"]:
            print("Dependency/worker readiness (queue execution not asserted): " + json.dumps(report["workerReadiness"],sort_keys=True))
        if any(report["inferenceVerification"][key] == "NOT_TESTED" for key in ("ollama", "honchoEmbedding", "directml")):
            print("Inference verification (separate from service health): " + json.dumps(report["inferenceVerification"], sort_keys=True))
        if networking_observation["status"] != "NOT_SELECTED":
            print("WSL networking observation (not transport proof): " + json.dumps(networking_observation, sort_keys=True))
        if report["verificationPending"]:
            print("Verification scope incomplete; service health does not establish managed software convergence.")
        if counts:
            print(f"Other backup name candidates (ownership/restore not verified): collation={counts['collationCandidates']}; Matrix limits={counts['matrixLimitCandidates']}; Webapp migration={counts['webappMigrationCandidates']}; other={counts['otherDirectories']}")
        print(f"Overall: {report['overall']}")
        if report.get("overall") == "STOPPED":
            print("The stack is configured but stopped; use ./manage.sh start or Resume / repair to start/reconcile it without treating stop state as corruption.")
        if report.get("resumeFrom"):
            print(f"Suggested resume point: {report['resumeFrom']}")

    return 2 if args.strict and report["overall"] != "HEALTHY" else 0


if __name__ == "__main__":
    raise SystemExit(main())
