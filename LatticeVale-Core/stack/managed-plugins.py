#!/usr/bin/env python3
"""Maintain only independently released Hermes plugins owned by LatticeVale's choices.

The host never imports or runs plugin code as root. The same helper is sent via
stdin for preflight (before staging) and installed for the uncheckpointed repair
pass. Use the upstream catalog transaction and unattended consent gate; do not
turn on global auto-update, auto-approve, install arbitrary plugins or git pull.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time

CID = re.compile(r"[0-9a-f]{64}")
PROFILE = re.compile(r"[a-z0-9][a-z0-9_-]{0,31}")
OFFICIAL_HERMES = {"nousresearch/hermes-agent:latest", "docker.io/nousresearch/hermes-agent:latest",
                   "index.docker.io/nousresearch/hermes-agent:latest"}
RESULT = "LATTICEVALE_PLUGIN_RESULT="
# This code is executed in the exact owned container as its remapped Hermes user,
# not in the host interpreter. Separate process/home per profile is important:
# upstream provenance and activation are scoped by get_hermes_home().
WORKER = r'''
import contextlib
import inspect
import json
import os
from pathlib import Path
import re
import subprocess
import sys

SHA = re.compile(r"[0-9a-f]{40}")
OFFICIAL = {"https://github.com/plastic-labs/honcho", "https://github.com/plastic-labs/honcho.git"}
SUBDIR = "hermes-plugin-honcho"

class Deferred(Exception):
    pass


def mapping(path, loader):
    if path.is_symlink() or not path.is_file():
        raise Deferred("missing or unsafe profile configuration")
    value = loader(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise Deferred("invalid profile configuration")
    return value


def decision(home, profile):
    """Establish functional ownership, not name-only ownership."""
    import hermes_yaml as yaml
    cfg = mapping(home / "config.yaml", yaml.safe_load)
    memory = cfg.get("memory") or {}
    if not isinstance(memory, dict):
        raise Deferred("invalid memory configuration")
    if memory.get("provider") != "honcho":
        return "preserved", "another memory provider selected", None
    plugins = cfg.get("plugins") or {}
    if not isinstance(plugins, dict):
        raise Deferred("invalid plugins configuration")
    disabled = plugins.get("disabled") or []
    if isinstance(disabled, str):
        disabled = [disabled]
    if not isinstance(disabled, list):
        raise Deferred("invalid disabled-plugin selection")
    if any(x in ("honcho", "memory/honcho") for x in disabled):
        return "preserved", "explicitly disabled", None
    hc = mapping(home / "honcho.json", json.loads)
    # Never claim a cloud/custom Honcho just because its plugin name matches.
    host = "hermes" if profile == "default" else "hermes." + profile
    hosts = hc.get("hosts") or {}
    if hc.get("baseUrl") != "http://honcho-api:8000" or not isinstance(hosts, dict):
        return "preserved", "custom Honcho endpoint or host configuration", None
    block = hosts.get(host)
    if not isinstance(block, dict) or block.get("enabled") is not True:
        return "preserved", "local Honcho host not enabled", None
    # A profile-local endpoint override takes precedence over the shared value.
    if any(block.get(k) not in (None, "", "http://honcho-api:8000") for k in ("baseUrl", "base_url")):
        return "preserved", "custom profile Honcho endpoint", None
    directory = home / "plugins"
    target = directory / "honcho"
    if directory.is_symlink() or target.is_symlink():
        return "preserved", "linked or shared plugin directory", None
    if not target.is_dir():
        # Hermes itself owns the bundled-to-catalog migration and permission grant.
        # Do not silently install a missing plugin or replace a bundled version.
        return "deferred", "no independent Honcho install; upstream migration or manual review required", None
    metadata = directory / ".install-metadata.json"
    if metadata.is_symlink() or not metadata.is_file():
        return "preserved", "no trusted install provenance", None
    rows = mapping(metadata, json.loads)
    row = rows.get("honcho")
    catalog = row.get("catalog") if isinstance(row, dict) else None
    if not isinstance(catalog, dict) or catalog.get("name") != "honcho":
        return "preserved", "not an authoritative official catalog install", None
    source = row.get("source")
    if not isinstance(source, str):
        return "preserved", "unknown catalog source", None
    base, sep, subdir = source.partition("#")
    # The PM normally records the catalog repo plus subdirectory. Accept the
    # canonical repo spelling, never an arbitrary URL or alternate subdirectory.
    if base not in OFFICIAL or not sep or subdir != SUBDIR or catalog.get("repo") not in OFFICIAL:
        return "preserved", "custom catalog source", None
    if row.get("pinned") is True and not catalog.get("pin"):
        return "preserved", "explicit user --ref hold", None
    rev = row.get("revision")
    if not isinstance(rev, str) or not SHA.fullmatch(rev) or catalog.get("sha") != rev:
        return "deferred", "catalog provenance is inconsistent", None
    pin = catalog.get("pin")
    if not isinstance(pin, str) or not SHA.fullmatch(pin):
        return "deferred", "missing verified catalog pin", None
    return "eligible", "official local Honcho catalog plugin", (target, rev, pin)


def catalog_entry(home):
    from hermes_cli import plugin_catalog
    # The upstream fetch falls back to stale cache or bundled catalog on network
    # errors. Require proof this forced request actually published a fresh cache.
    # This writes only Hermes's normal catalog cache (never plugin/config state).
    cache = plugin_catalog._live_cache_path()
    if cache.is_symlink():
        raise Deferred("catalog cache is unsafe")
    before = cache.stat().st_mtime_ns if cache.is_file() else None
    data = plugin_catalog.fetch_live_catalog(force=True)
    after = cache.stat().st_mtime_ns if cache.is_file() else None
    if not isinstance(data, dict) or after is None or before == after:
        raise Deferred("live plugin catalog could not be verified")
    entry = plugin_catalog.get_live_catalog_entry("honcho")
    if entry is None or entry.repo not in OFFICIAL or entry.subdir != SUBDIR or not SHA.fullmatch(entry.sha):
        raise Deferred("official Honcho catalog identity could not be verified")
    from hermes_cli.plugins_manifest import requires_hermes_error
    if entry.requires_hermes and requires_hermes_error({"requires_hermes": entry.requires_hermes}):
        raise Deferred("catalog update requires a newer Hermes release")
    # A removed/blocklisted entry must not be revived by an installer.
    if plugin_catalog.find_removed("honcho") or plugin_catalog.find_removed(entry.repo):
        raise Deferred("plugin removed from upstream catalog")
    return entry


def maintain(home, profile, apply):
    from hermes_constants import get_hermes_home
    if Path(get_hermes_home()) != home or home.is_symlink() or not home.is_dir():
        raise Deferred("Hermes profile home does not match the requested home")
    status, reason, owned = decision(home, profile)
    if owned is None:
        return {"status": status, "reason": reason, "changed": False}
    target, rev, pin = owned
    entry = catalog_entry(home)
    if entry.sha in (rev, pin):
        return {"status": "current", "reason": "catalog pin current", "changed": False}
    if not apply:
        return {"status": "available", "reason": "new official catalog pin", "changed": False}
    # Use upstream's one-plugin transaction, under its own reentrant lock, with
    # the same noninteractive no-force/no-consent semantics as Update All. Do
    # not use the named CLI update: that may override a deliberate --ref hold.
    from hermes_cli.plugins_auto_update import plugin_update_lock
    from hermes_cli.plugins_cmd_update import dashboard_update_user_plugin
    parameters = inspect.signature(dashboard_update_user_plugin).parameters
    if not {"accept_capabilities", "force", "unattended"} <= set(parameters):
        raise Deferred("Hermes has no compatible unattended plugin transaction")
    with plugin_update_lock(target):
        status, reason, again = decision(home, profile)
        if again != owned:
            raise Deferred("plugin ownership changed since check; retry later")
        # Explicit flags are intentionally false. Upstream performs scan,
        # compatibility checks, capability-delta consent and atomic publication.
        result = dashboard_update_user_plugin("honcho", accept_capabilities=False, force=False, unattended=True)
        if not isinstance(result, dict):
            raise Deferred("unrecognized upstream update result")
        if result.get("ok") is not True:
            why = ("capability review required" if result.get("consent_required") else
                   "security scan blocked or requires review" if result.get("scan_blocked") else
                   "user hold preserved" if result.get("held") else "upstream update refused or failed")
            return {"status": "deferred", "reason": why, "changed": False}
        status, reason, after = decision(home, profile)
        if after is None or entry.sha not in after[1:]:
            return {"status": "deferred", "reason": "published pin did not match verified catalog observation", "changed": True}
        if result.get("sha") != entry.sha:
            return {"status": "deferred", "reason": "catalog changed during update; recheck required", "changed": True}
        changed = result.get("unchanged") is not True
        activation = result.get("activation")
        # The upstream update already requests a reload. Do not force a second
        # gateway restart here: report pending activation to the installer and
        # let its ordinary live gateway verification remain authoritative.
        if changed and (not isinstance(activation, dict) or activation.get("name") != "honcho" or
                        activation.get("load_error") or
                        activation.get("missing_dependencies") or result.get("backend_error") or
                        result.get("restart_required") or result.get("gateway_reloaded") is not True):
            return {"status": "deferred", "reason": "catalog pin updated; live activation not confirmed", "changed": True}
        return {"status": "updated" if changed else "current", "reason": "verified catalog pin", "changed": changed}


def main():
    profile, mode = sys.argv[1:3]
    home = Path(os.environ["HERMES_HOME"])
    try:
        with contextlib.redirect_stdout(sys.stderr):
            result = maintain(home, profile, mode == "apply")
    except Deferred as exc:
        result = {"status": "deferred", "reason": str(exc), "changed": False}
    except Exception:
        # Do not echo upstream exceptions, URLs, config, or raw plugin logs into
        # installer output (they may contain credentials or user content).
        result = {"status": "deferred", "reason": "plugin maintenance unavailable; inspect Hermes plugin UI", "changed": False}
    print("LATTICEVALE_PLUGIN_RESULT=" + json.dumps(result, separators=(",", ":")), flush=True)

if __name__ == "__main__":
    main()
'''


def docker(args, *, stack, timeout, input_text=None):
    env = os.environ.copy()
    for key in ("DOCKER_CONTEXT", "DOCKER_TLS", "DOCKER_TLS_VERIFY", "DOCKER_CERT_PATH", "DOCKER_API_VERSION"):
        env.pop(key, None)
    env["DOCKER_HOST"] = "unix:///var/run/docker.sock"
    return subprocess.run(["docker", *args], cwd=stack, env=env, input=input_text,
                          capture_output=True, text=True, timeout=timeout, check=False)


def safe_stack(stack):
    stack = Path(stack).absolute()
    if stack.resolve() != stack or not stack.is_dir() or not 1000 <= stack.stat().st_uid <= 65534:
        raise ValueError("unsafe stack ownership/path")
    if os.geteuid() not in (0, stack.stat().st_uid):
        raise ValueError("stack ownership differs")
    options = stack / "install-options.json"
    if options.is_symlink() or options.stat().st_uid != stack.stat().st_uid:
        raise ValueError("unsafe installer options")
    data = json.loads(options.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("invalid installer options")
    return stack, data


def profiles(stack):
    root = stack / "data/hermes"
    if root.resolve() != root or not root.is_dir():
        raise ValueError("unsafe Hermes home")
    yield "default", "/opt/data"
    marker = stack / ".installer-managed-profiles"
    if not marker.exists():
        return
    if marker.is_symlink() or marker.stat().st_uid != stack.stat().st_uid:
        raise ValueError("unsafe managed-profile roster")
    names = set(marker.read_text(encoding="utf-8").split())
    for name in sorted(names):
        if name == "default" or not PROFILE.fullmatch(name):
            raise ValueError("invalid managed-profile name")
        p = root / "profiles" / name
        if p.resolve() != p or not p.is_dir():
            raise ValueError("managed-profile home missing or unsafe")
        yield name, "/opt/data/profiles/" + name


def container(stack):
    p = docker(["container", "inspect", "hermes-agent"], stack=stack, timeout=15)
    if p.returncode:
        raise ValueError("owned Hermes container unavailable")
    data = json.loads(p.stdout)
    if not isinstance(data, list) or len(data) != 1:
        raise ValueError("ambiguous Hermes container")
    c = data[0]
    labels = c["Config"]["Labels"] or {}
    mounts = [m for m in c["Mounts"] if m.get("Destination") == "/opt/data"]
    workdir = labels.get("com.docker.compose.project.working_dir")
    if (not CID.fullmatch(c["Id"]) or c["State"]["Running"] is not True or
            labels.get("com.docker.compose.project") != "hermesstack" or
            labels.get("com.docker.compose.service") != "hermes" or not workdir or
            Path(workdir).resolve() != stack or c["Config"]["Image"] not in OFFICIAL_HERMES or
            len(mounts) != 1 or mounts[0].get("Type") != "bind" or
            Path(mounts[0]["Source"]).resolve() != stack / "data/hermes"):
        raise ValueError("Hermes container ownership, channel or home not verified")
    return c["Id"]


def honcho_runtime_observation(stack):
    """Identify runtime/tag divergence without treating the mutable tag as newer.

    A local image ID alone cannot establish build provenance; do not replace a
    live working Honcho instance on that evidence. Keep this scope separate from
    the plugin transaction and the upstream source check.
    """
    try:
        proc = docker(["compose", "config", "--format", "json"], stack=stack, timeout=20)
        if proc.returncode:
            raise ValueError("effective compose unavailable")
        model = json.loads(proc.stdout)
        if model.get("name") != "hermesstack":
            raise ValueError("compose ownership uncertain")
        services = model["services"]
        for service in ("honcho-api", "honcho-deriver"):
            if services[service].get("image") != "hermes-honcho:local":
                return "PRESERVED - custom effective image reference"
        proc = docker(["image", "inspect", "hermes-honcho:local", "--format", "{{.Id}}"], stack=stack, timeout=15)
        tag = proc.stdout.strip()
        if proc.returncode or not re.fullmatch(r"sha256:[0-9a-f]{64}", tag):
            raise ValueError("local image unknown")
        proc = docker(["container", "inspect", "hermes-honcho-api", "hermes-honcho-deriver"], stack=stack, timeout=15)
        if proc.returncode:
            raise ValueError("runtime image unknown")
        values = json.loads(proc.stdout)
        if not isinstance(values, list) or len(values) != 2:
            raise ValueError("ambiguous Honcho container identity")
        seen = set()
        ids = []
        for c in values:
            labels = c["Config"]["Labels"] or {}
            service = labels.get("com.docker.compose.service")
            workdir = labels.get("com.docker.compose.project.working_dir")
            if (service not in {"honcho-api", "honcho-deriver"} or service in seen or
                    labels.get("com.docker.compose.project") != "hermesstack" or not workdir or
                    Path(workdir).resolve() != stack or c["State"]["Running"] is not True or
                    not re.fullmatch(r"sha256:[0-9a-f]{64}", c["Image"])):
                raise ValueError("runtime ownership unknown")
            seen.add(service)
            ids.append(c["Image"])
        if any(i != tag for i in ids):
            return "UNVERIFIED - local tag and running image IDs differ; no build provenance proves which is current; no automatic replacement"
        return "CURRENT - running image IDs match local tag (source/build provenance not asserted)"
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError):
        return "UNVERIFIED - effective image or container ownership could not be established"


def worker(stack, cid, name, home, mode, seconds):
    # Docker client timeout alone does not terminate a process in a container.
    # GNU timeout is the inner execution bound; an unsupported image defers.
    p = docker(["exec", "-i", "-u", "hermes", "-e", "HERMES_HOME=" + home, cid,
                "timeout", "--kill-after=5s", str(seconds)+"s",
                "python", "-B", "-", name, mode], stack=stack, timeout=seconds+15, input_text=WORKER)
    lines = [line[len(RESULT):] for line in p.stdout.splitlines() if line.startswith(RESULT)]
    if p.returncode or len(lines) != 1:
        raise ValueError("bounded Hermes plugin probe failed or timed out")
    result = json.loads(lines[0])
    if (not isinstance(result, dict) or result.get("status") not in
            {"available", "current", "updated", "preserved", "deferred"} or
            type(result.get("changed")) is not bool or not isinstance(result.get("reason"), str)):
        raise ValueError("unrecognized Hermes plugin response")
    return result


def activation_path(stack):
    parent = stack / "data/latticevale"
    if parent.resolve() != parent or not parent.is_dir() or parent.stat().st_uid != stack.stat().st_uid:
        raise ValueError("unsafe activation journal directory")
    p = parent / "managed-plugin-activation-pending.json"
    if p.is_symlink() or (p.exists() and (not p.is_file() or p.stat().st_uid != stack.stat().st_uid)):
        raise ValueError("unsafe activation journal")
    return p


def read_pending(stack):
    p = activation_path(stack)
    if not p.exists():
        return set()
    value = json.loads(p.read_text(encoding="utf-8"))
    if (not isinstance(value, dict) or value.get("schema") != 1 or
            not isinstance(value.get("profiles"), list) or
            any(not isinstance(n, str) or not PROFILE.fullmatch(n) for n in value["profiles"])):
        raise ValueError("invalid activation journal")
    return set(value["profiles"])


def write_pending(stack, pending):
    p = activation_path(stack)
    if not pending:
        p.unlink(missing_ok=True)
        return
    fd, tmp = tempfile.mkstemp(prefix=p.name + ".", dir=p.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"schema": 1, "profiles": sorted(pending)}, f)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, p)
    finally:
        Path(tmp).unlink(missing_ok=True)


def maintain_stack(stack, mode):
    stack, opts = safe_stack(stack)
    if mode == "clear-activation":
        # Invoked only after the installer successfully reloads and verifies the
        # managed gateway. Validate the journal instead of deleting arbitrary files.
        read_pending(stack)
        write_pending(stack, set())
        return 0
    if opts.get("honcho") is not True:
        print("Managed plugin maintenance: no independently maintained selected plugin")
        return 0
    runtime_observation = honcho_runtime_observation(stack)
    print("Managed Honcho runtime: " + runtime_observation, flush=True)
    names = list(profiles(stack))
    cid = container(stack)
    pending = read_pending(stack) if mode == "apply" else set()
    deferred = runtime_observation.startswith("UNVERIFIED")
    changed = False
    deadline = time.monotonic() + (240 if mode == "check" else 1200)
    for name, home in names:
        try:
            if container(stack) != cid:
                raise ValueError("Hermes container replaced during plugin maintenance")
            remaining = int(deadline-time.monotonic())-15
            if remaining < 10:
                raise ValueError("plugin maintenance time budget exhausted")
            r = worker(stack, cid, name, home, "check", min(remaining, 45))
            if mode == "apply" and r["status"] == "available":
                remaining = int(deadline-time.monotonic())-15
                if remaining < 10 or container(stack) != cid:
                    raise ValueError("plugin update deadline or container changed")
                # Durable evidence that publication/activation may have been
                # interrupted. The upstream transaction owns the actual plugin tree.
                already_pending = name in pending
                pending.add(name)
                write_pending(stack, pending)
                r = worker(stack, cid, name, home, "apply", min(remaining, 240))
                if not already_pending and (r["status"] in {"updated", "current", "preserved"} or
                        (r["status"] == "deferred" and not r["changed"] and r["reason"] in
                         {"capability review required", "security scan blocked or requires review", "user hold preserved"})):
                    pending.discard(name)
                    write_pending(stack, pending)
            print(f"Managed plugin {name}/honcho: {r['status'].upper()} - {r['reason']}", flush=True)
            deferred |= r["status"] == "deferred"
            changed |= r["changed"]
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
            print(f"Managed plugin {name}/honcho: UNVERIFIED - probe unavailable or ownership changed", flush=True)
            deferred = True
    if pending:
        print("Managed plugin activation: pending or interrupted; verify managed gateway reload before clearing journal", flush=True)
        return 3
    if changed:
        return 5 if deferred else 4
    return 2 if deferred else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("check", "apply", "clear-activation"))
    parser.add_argument("--stack", required=True)
    args = parser.parse_args()
    if args.mode != "check" and os.geteuid() == 0:
        print("Managed plugin maintenance: UNVERIFIED - apply must run as stack owner")
        return 2
    try:
        return maintain_stack(Path(args.stack), args.mode)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        print("Managed plugin maintenance: UNVERIFIED - stack, roster or running Hermes unavailable; normal repair can retry")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
