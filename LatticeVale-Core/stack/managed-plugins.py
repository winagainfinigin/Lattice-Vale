#!/usr/bin/env python3
"""Maintain only independently released Hermes plugins owned by LatticeVale's choices.

The host never imports or runs plugin code as root. The same helper is sent via
stdin for preflight (before staging) and installed for the uncheckpointed repair
pass. Use the upstream catalog transaction and unattended consent gate; do not
turn on global auto-update, auto-approve, install arbitrary plugins or git pull.
Automatic maintenance never prompts. Explicit operator review remains available
through a separate opt-in command using upstream interactive consent.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

CID = re.compile(r"[0-9a-f]{64}")
PROFILE = re.compile(r"[a-z0-9][a-z0-9_-]{0,31}")
OFFICIAL_HERMES = {"nousresearch/hermes-agent:latest", "docker.io/nousresearch/hermes-agent:latest",
                   "index.docker.io/nousresearch/hermes-agent:latest"}
RESULT = "LATTICEVALE_PLUGIN_RESULT="
UPDATE_STATUS = "LATTICEVALE_MANAGED_PLUGIN_UPDATE_STATUS="
# Ownership inventory: these are the plugin surfaces actually selected/generated
# by configure-stack.sh. Bundled code is maintained with the Hermes image;
# generated code is maintained by stage_integrations, not the remote catalog.
# QMD (MCP), Ollama and the Honcho server are services, not Hermes plugins.
PLUGIN_ROLES = (
    ("honcho", "honcho", "catalog"),
    ("dashboard", "dashboard_auth/basic", "Hermes image / authenticated Webapp"),
    ("matrix", "platforms/matrix", "Hermes image / Matrix gateway verification"),
    ("searxng", "web/searxng", "Hermes image / search integration"),
    ("searxng", "web/latticevale-web-extract", "LatticeVale generated / effective extractor selection"),
    ("kanban", "latticevale-kanban-policy", "LatticeVale generated / Kanban verification"),
    ("kanban", "Kanban gateway tools / desktop board", "Hermes image / Webapp bundle; UI preference remains user-owned"),
    ("multiAgent", "Bots/Agents desktop", "Hermes Webapp bundle / user UI preference"),
)


def selected_plugin_roles(options):
    return [(name, owner) for option, name, owner in PLUGIN_ROLES if options.get(option) is True]

# This code is executed in the exact owned container as its remapped Hermes user,
# not in the host interpreter. Separate process/home per profile is important:
# upstream provenance and activation are scoped by get_hermes_home().
HONCHO_HOST_CONTRACT = r'''
# Honcho plugin 1.3.0 b36280b3f83aa12b53b81b04dd66c95a4e7a2143:
# client.py profile_host_key/_host_block; host_config.py legacy_settings/is_marked.
# This is a conservative ownership check, not a replacement for upstream migration.
def honcho_profile_key(profile):
    if not profile or profile in {"default", "custom"}:
        return "hermes"
    sanitized = "".join(c if c.isalnum() or c in "_-" else "_" for c in profile).strip("_")
    return "hermes_" + (sanitized or "profile")


def local_honcho_host(config, profile):
    """Return (classification, reason, existing key). Never mutate the config."""
    if not isinstance(config, dict) or not isinstance(config.get("hosts"), dict):
        return "deferred", "missing or invalid Honcho host configuration", None
    hosts = config["hosts"]
    if profile == "custom":
        return "deferred", "reserved upstream profile identity requires review", None
    key = honcho_profile_key(profile)
    if profile == "default" and config.get("defaultHost") not in (None, "", key):
        return "preserved", "explicit custom default Honcho host", None
    keys = [key] if profile == "default" else [key, "hermes." + key[len("hermes_"):]]
    present = [k for k in keys if k in hosts]
    if len(present) != 1:
        return "deferred", ("conflicting canonical and legacy Honcho host entries" if present else "expected Honcho host entry missing"), None
    key = present[0]
    block = hosts[key]
    if not isinstance(block, dict) or not block:
        return "deferred", "invalid Honcho host entry", key
    if block.get("enabled") is False:
        return "preserved", "explicitly disabled local Honcho host", key
    version = block.get("schemaVersion")
    marked = type(version) in (int, float) and version >= 2
    # Schema 2 reads only the marked canonical block. A marked dotted block
    # cannot be assumed to be the selected schema-2 block before migration.
    if marked and key != honcho_profile_key(profile):
        return "deferred", "marked legacy Honcho host requires upstream review", key
    if block.get("oauth"):
        return "preserved", "custom Honcho credential grant", key
    endpoint = config.get("endpoint")
    if not marked and block.get("baseUrl") and block.get("base_url") and block["baseUrl"] != block["base_url"]:
        return "deferred", "conflicting legacy Honcho endpoint aliases", key
    if marked:
        url = block.get("baseUrl")
    else:
        url = (block.get("baseUrl") or block.get("base_url") or
               (endpoint.get("baseUrl") if isinstance(endpoint, dict) else None) or
               config.get("baseUrl") or config.get("base_url"))
    # Only the exact installer-owned endpoint is in maintenance scope. Legacy
    # plugin versions strip /v3; schema 2 does not inherit top-level connection fields.
    accepted = {"http://honcho-api:8000", "http://honcho-api:8000/"}
    if not marked:
        accepted |= {"http://honcho-api:8000/v3", "http://honcho-api:8000/v3/"}
    if not isinstance(url, str) or url not in accepted:
        if not url:
            return "deferred", "effective local Honcho endpoint not established", key
        return "preserved", "custom Honcho endpoint", key
    if not marked and block.get("enabled") is None and config.get("enabled") is False:
        return "preserved", "explicitly disabled local Honcho host", key
    if block.get("enabled") not in (None, True) or ("enabled" in block and block["enabled"] is not None and block["enabled"] is not True):
        return "deferred", "Honcho host enablement is ambiguous", key
    return "eligible", "local Honcho host configuration recognized", key
'''
# Both the host-side read-only audit and streamed worker use this exact contract.
exec(HONCHO_HOST_CONTRACT)

WORKER = HONCHO_HOST_CONTRACT + r'''
import contextlib
import inspect
import hashlib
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
    # Current Hermes layers managed settings and profile config. When its
    # read-only provider-choice API exists, require the effective selection too.
    try:
        from hermes_cli.memory_provider_migration import _plugin_choice
    except ImportError:
        _plugin_choice = None
    if _plugin_choice is not None:
        choice = _plugin_choice(home)
        if {"honcho", "memory/honcho"} & set(choice.disabled):
            return "preserved", "effective Honcho provider explicitly disabled", None
        if choice.selected != "honcho":
            return "preserved", "effective provider selection differs", None
    hc = mapping(home / "honcho.json", json.loads)
    # Respect explicit profile host overrides rather than guessing their ownership.
    # Do not import a user plugin just to resolve its name before provenance is proven.
    envfile = home / ".env"
    if envfile.is_symlink():
        return "deferred", "unsafe profile environment", None
    if envfile.is_file() and any(re.match(r"^\s*(?:export\s+)?HERMES_HONCHO_HOST\s*=", line)
                               for line in envfile.read_text(encoding="utf-8-sig").splitlines()):
        return "preserved", "explicit custom Honcho host override", None
    if os.environ.get("HERMES_HONCHO_HOST", "").strip():
        return "preserved", "explicit custom Honcho host override", None
    status, reason, _ = local_honcho_host(hc, profile)
    if status != "eligible":
        return status, reason, None
    directory = home / "plugins"
    target = directory / "honcho"
    if directory.is_symlink() or target.is_symlink():
        return "preserved", "linked or shared plugin directory", None
    metadata = directory / ".install-metadata.json"
    if not target.is_dir():
        # Refuse orphaned provenance, non-directory targets, symlinks and a
        # provider that already resolves from a bundled or alternate location.
        if target.exists() or metadata.is_symlink():
            return "deferred", "unsafe or conflicting Honcho plugin target", None
        if metadata.exists():
            rows = mapping(metadata, json.loads)
            if "honcho" in rows or any(isinstance(row, dict) and isinstance(row.get("catalog"), dict)
                                      and row["catalog"].get("name") == "honcho" for row in rows.values()):
                return "deferred", "Honcho install provenance exists but its directory is missing; review required", None
        try:
            from hermes_cli.memory_provider_migration import provider_present
        except ImportError:
            return "deferred", "cannot distinguish bundled from missing Honcho on this Hermes release", None
        if provider_present("honcho", home):
            return "preserved", "Honcho resolves outside the managed catalog directory; preserve existing provider", None
        return "missing", "selected local Honcho catalog plugin is absent", None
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


def refusal(result):
    """Only surface allowlisted, bounded diagnostic fields; never raw upstream logs.

    A dependency refusal is before publication in upstream plugins_transaction.
    Other generic failures are uncertain, not proof that nothing changed.
    """
    if result.get("held"):
        return {"status": "deferred", "reason": "user hold preserved", "changed": False, "no_change": True}
    if result.get("consent_required"):
        return {"status": "review", "reason": "capability review required", "changed": False, "no_change": True}
    if result.get("scan_blocked"):
        if result.get("scan_verdict") == "caution":
            return {"status": "review", "reason": "security scan caution requires review", "changed": False, "no_change": True}
        return {"status": "deferred", "reason": "security scan blocked or requires review", "changed": False, "no_change": True}
    error = result.get("error")
    if isinstance(error, str):
        match = re.fullmatch(r"The update declares new Python dependencies \(([^\r\n]{1,512})\); run `hermes plugins update honcho` in a terminal to review them\.", error)
        if match:
            # Requirement names/operators only. Do not disclose direct URLs,
            # credentials, shell fragments, or arbitrary upstream exception text.
            deps = match.group(1)
            label = deps if re.fullmatch(r"[A-Za-z0-9_.<>=!~,*+; ()\[\]-]{1,512}", deps) and ":" not in deps else "see upstream approval prompt"
            return {"status": "review", "reason": "new Python dependencies: " + label, "changed": False, "no_change": True}
        if error.startswith("Update declined:") and error.endswith("The installed plugin and active environment are unchanged."):
            return {"status": "deferred", "reason": "dependency approval declined; installed plugin/environment unchanged", "changed": False, "no_change": True}
    return {"status": "deferred", "reason": "upstream update failed or refused (publication state uncertain); review Hermes plugin diagnostics", "changed": False, "no_change": False}


def interactive_update(target):
    """Use the upstream named update transaction with real terminal consent and
    its unattended hold check. No --force, --yes-deps or consent callback override.
    Called under the same reentrant update lock after revalidating ownership.
    """
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        return {"ok": False, "review_unavailable": True}
    from hermes_cli import plugins_cmd as pc
    from hermes_cli.plugins_cmd_update import update_one
    from hermes_cli.plugins_cmd_catalog import RepinConsentRequired
    from hermes_cli.plugins_activation import activate_plugin_now
    from hermes_cli.plugins_auto_update import HeldWithRef
    if not {"interactive", "force", "unattended"} <= set(inspect.signature(update_one).parameters):
        return {"ok": False, "review_unavailable": True}
    try:
        changed = update_one("honcho", target, pc._console(), interactive=True, force=False, unattended=True)
    except RepinConsentRequired:
        return {"ok": False, "approval_declined": True}
    except HeldWithRef:
        return {"ok": False, "held": True}
    except pc.PluginScanBlocked:
        return {"ok": False, "scan_blocked": True}
    except pc.PluginOperationError as exc:
        return {"ok": False, "error": str(exc)}
    # Mirror the supported CLI's activation path; do not reload an unrelated
    # profile or load plugins into this short-lived CLI process unnecessarily.
    active = activate_plugin_now("honcho", in_process=False) if changed else {}
    return {"ok": True, "unchanged": not changed, **active}


def recover_missing(home, profile, entry):
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        return {"status": "deferred", "reason": "no terminal for missing plugin installation approval", "changed": False, "no_change": True}
    from hermes_cli import plugins_cmd as pc
    from hermes_cli.memory_provider_migration import migrate_home
    from hermes_cli.plugins_activation import activate_plugin_now
    if not {"force", "enable", "ref", "allow_removed", "no_deps", "yes_deps"} <= set(inspect.signature(pc.cmd_install).parameters):
        raise Deferred("Hermes has no compatible interactive catalog install")
    print(f"Managed plugin {profile}/honcho: missing official catalog plugin {entry.sha}", flush=True)
    # The explicit review command requests this operation; Hermes itself owns
    # dependency/capability approval. No additional installer yes/no gate.

    def install(name):
        # migrate_home holds the upstream installation lock and rechecks the
        # effective provider selection. Verify our narrower LV ownership too.
        status, _, owned = decision(home, profile)
        if name != "honcho" or status != "missing" or owned is not None:
            return {"ok": False, "error": "managed ownership changed; no installation attempted"}
        if catalog_entry(home).sha != entry.sha:
            return {"ok": False, "error": "catalog changed; review the new release next run"}
        try:
            pc.cmd_install(name, force=False, enable=None, ref=entry.sha,
                           allow_removed=False, no_deps=False, yes_deps=False)
        except SystemExit:
            return {"ok": False, "error": "upstream installation failed or was declined"}
        after = decision(home, profile)[2]
        return {"ok": after is not None and entry.sha in after[1:]}

    installed = migrate_home(home, install=install, wait=5.0)
    after = decision(home, profile)[2]
    if installed != "honcho" or after is None or entry.sha not in after[1:]:
        return {"status": "deferred", "reason": "missing plugin installation did not verify; inspect upstream messages", "changed": False, "no_change": False}
    active = activate_plugin_now("honcho", in_process=False)
    if not activation_verified(active):
        return {"status": "deferred", "reason": "catalog plugin installed; live activation unverified", "changed": True}
    return {"status": "updated", "reason": "missing official catalog plugin installed; dependency generation verification pending", "changed": True, "activation_pending": True}


def activation_verified(result):
    if not isinstance(result, dict):
        return False
    activation = result.get("activation")
    return (isinstance(activation, dict) and activation.get("name") == "honcho" and
            not activation.get("load_error") and not activation.get("missing_dependencies") and
            not result.get("backend_error") and not result.get("restart_required") and
            result.get("gateway_reloaded") is True)


def maintain(home, profile, apply, review=False):
    from hermes_constants import get_hermes_home
    if Path(get_hermes_home()) != home or home.is_symlink() or not home.is_dir():
        raise Deferred("Hermes profile home does not match the requested home")
    status, reason, owned = decision(home, profile)
    if status == "missing":
        entry = catalog_entry(home)
        if review:
            return recover_missing(home, profile, entry)
        return {"status": "review" if apply else "available", "reason": "missing official catalog plugin requires installation approval", "changed": False, "no_change": True}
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
        result = (interactive_update(target) if review else
                  dashboard_update_user_plugin("honcho", accept_capabilities=False, force=False, unattended=True))
        if not isinstance(result, dict):
            raise Deferred("unrecognized upstream update result")
        if result.get("ok") is not True:
            if result.get("approval_declined") or result.get("review_unavailable"):
                return {"status": "deferred", "reason": "upstream approval declined or terminal review unavailable", "changed": False, "no_change": True}
            return refusal(result)
        status, reason, after = decision(home, profile)
        if after is None or entry.sha not in after[1:]:
            return {"status": "deferred", "reason": "published pin did not match verified catalog observation", "changed": True}
        if not review and result.get("sha") != entry.sha:
            return {"status": "deferred", "reason": "catalog changed during update; recheck required", "changed": True}
        changed = result.get("unchanged") is not True
        # The upstream update already requests a reload. Do not force a second
        # gateway restart here: report pending activation to the installer and
        # let its ordinary live gateway verification remain authoritative.
        if changed and not activation_verified(result):
            return {"status": "deferred", "reason": "catalog pin updated; live activation not confirmed", "changed": True}
        return {"status": "updated" if changed else "current", "reason": "verified catalog pin", "changed": changed, "activation_pending": changed}


def slot_matches_pid(slot, pid):
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,31}", slot):
        return False
    result = subprocess.run(["/command/s6-svstat", "/run/hermes-service/gateway-" + slot],
                            capture_output=True, text=True, timeout=5, check=False)
    match = re.match(r"^up \(pid ([0-9]+) pgid [0-9]+\)", result.stdout)
    return result.returncode == 0 and match is not None and int(match.group(1)) == pid


def classify_generation_lease(generation, expected, observed):
    if expected & observed:
        return "current"
    leases = generation.parent.parent / "leases" / "environments"
    stale = any(x.parent == leases and x.name != generation.name for x in observed)
    stale |= any(x.name == ".leases" and x.parent.parent == generation.parent and x.parent != generation for x in observed)
    return "stale" if stale else "unknown"


def shared_roster_matches(root, profile, pid):
    # Same durable gateway state, exact PID and heartbeat/birth criteria as
    # gateway-multiplex-verify.py. The control reply may be profile-scoped.
    from datetime import datetime, timezone
    try:
        state = json.loads((root / "gateway_state.json").read_text(encoding="utf-8"))
        served = state.get("served_profiles")
        if (state.get("gateway_state") != "running" or int(state.get("pid")) != pid or
                not isinstance(served, list) or any(not isinstance(n, str) for n in served) or profile not in served):
            return False
        heartbeat = datetime.fromisoformat(state["updated_at"].replace("Z", "+00:00"))
        if heartbeat.tzinfo is None:
            return False
        age = (datetime.now(timezone.utc) - heartbeat).total_seconds()
        if age < -30:
            return False
        if age > 120:
            raw = (Path("/proc") / str(pid) / "stat").read_text(encoding="ascii")
            ticks = int(raw[raw.rfind(")") + 1:].split()[19])
            boot = next(int(x.split()[1]) for x in Path("/proc/stat").read_text().splitlines() if x.startswith("btime "))
            birth = boot + ticks / os.sysconf("SC_CLK_TCK")
            if birth > heartbeat.timestamp() + 2:
                return False
        return slot_matches_pid("default", pid)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError, StopIteration, OverflowError, subprocess.SubprocessError):
        return False


def gateway_dependency_generation(home, profile):
    """Prove the serving gateway holds PM's committed dependency generation.

    PM activates a generation once at process boot and leases it until exit.
    A generic plugin reload is not evidence that this generation is in use.
    Read the control socket and exact process FDs; never inspect process env
    or load another profile's credentials. Missing evidence fails closed.
    """
    from gateway.control_socket import identify_gateway
    from pm.environments import committed_venv, named_install_state_dir
    from hermes_cli.runtime_state import lease_dirs
    if named_install_state_dir() is not None:
        return "unknown", "named dependency environment is not installer-owned"
    root = Path("/opt/data")
    serving = home
    if profile != "default":
        import hermes_yaml as yaml
        config = mapping(home / "config.yaml", yaml.safe_load)
        gateway = config.get("gateway") or {}
        if not isinstance(gateway, dict):
            return "unknown", "profile gateway topology unavailable"
        standalone = gateway.get("standalone")
        if not (standalone is True or str(standalone).strip().lower() in ("true", "yes", "on", "1")):
            serving = root
    # A profile-scoped control reply can still refer to the shared PID. For a
    # non-standalone profile verify the actual default s6 slot and roster.
    identity = identify_gateway(serving, timeout=5.0)
    if serving != home and (not isinstance(identity, dict) or type(identity.get("pid")) is not int or
                            not shared_roster_matches(root, profile, identity["pid"])):
        return "unknown", "profile is not verified in the shared gateway roster"
    if not isinstance(identity, dict) or identity.get("hermes_home") != str(serving):
        return "unknown", "serving gateway control identity unavailable"
    pid = identity.get("pid")
    if type(pid) is not int or pid < 2:
        return "unknown", "serving gateway PID is not verified"
    slot = "default" if serving == root else profile
    proc = Path("/proc") / str(pid)
    try:
        if not slot_matches_pid(slot, pid):
            return "unknown", "control PID does not match the exact supervised gateway slot"
        if proc.stat().st_uid != os.geteuid():
            return "unknown", "serving gateway process owner differs"
        # PID reuse is checked by comparing the live control identity again
        # after the fd observation. The shell also checks the exact s6 slot.
        generation = committed_venv(Path("/opt/hermes"))
        if generation is None:
            return "unknown", "no committed PM generation available to verify"
        selected = generation
        generation = generation.parent
        if not (generation / ".lease-managed").is_file():
            return "unknown", "committed PM generation has no lease contract"
        expected = {x.resolve() for x in lease_dirs(generation)}
        observed = set()
        for fd in (proc / "fd").iterdir():
            try:
                value = os.readlink(fd)
            except FileNotFoundError:
                continue
            if value.startswith("/") and not value.endswith(" (deleted)"):
                observed.add(Path(value).parent)
        again = identify_gateway(serving, timeout=5.0)
        if (not isinstance(again, dict) or any(again.get(k) != identity.get(k) for k in ("pid", "start_time", "hermes_home")) or
                (serving != home and not shared_roster_matches(root, profile, pid))):
            return "unknown", "serving gateway identity changed during verification"
        if not slot_matches_pid(slot, pid) or committed_venv(Path("/opt/hermes")) != selected:
            return "unknown", "supervised slot or committed generation changed during verification"
        state = classify_generation_lease(generation, expected, observed)
        if state == "current":
            return "current", "serving gateway holds committed PM dependency generation"
        # Missing evidence alone never authorizes a restart.
        if state == "stale":
            key = hashlib.sha256(str(generation).encode()).hexdigest()
            return "stale", "serving gateway holds an older PM dependency generation", slot, key
        return "unknown", "serving gateway dependency lease could not be established"
    except (OSError, RuntimeError, ValueError, TypeError, subprocess.SubprocessError):
        return "unknown", "serving gateway dependency generation unavailable"


def verify_memory_provider(home, profile, target):
    """Memory providers load per agent/session, not through the generic hook registry.

    The worker has already selected PM's boot environment. Check the official
    provider's declared dependencies and upstream provider loader in the same
    profile. Never initialize a chat, upload memories, or run inference.
    """
    from hermes_cli.plugins_loader import missing_dependencies_in
    from plugins.memory import find_provider_dir, load_memory_provider
    if missing_dependencies_in(target):
        return "deferred", "committed dependency environment does not satisfy plugin requirements", False
    selected = find_provider_dir("honcho")
    if selected is None or Path(selected).resolve() != target.resolve():
        return "deferred", "effective memory provider does not resolve to the managed plugin", False
    provider = load_memory_provider("honcho", register_skills=False)
    if provider is None or provider.name != "honcho":
        return "deferred", "managed memory provider failed to load in selected environment", False
    if not provider.is_available():
        return "deferred", "managed memory provider loaded but is not configured/available", False
    # Upstream's client resolves scoped overrides and schema-2 effective fields.
    # is_available() alone accepts cloud/custom endpoints, so prove the actual
    # route and profile home before asserting local provider readiness.
    try:
        from plugins.memory import import_provider_module
        client = import_provider_module("honcho", "client")
        if Path(client.__file__).resolve().parent != target.resolve():
            return "deferred", "effective Honcho client source differs", False
        cfg = client.HonchoClientConfig.from_global_config()
        if (cfg.host != honcho_profile_key(profile) or Path(cfg.bound_config_path()).resolve() != (home / "honcho.json").resolve() or
                cfg.enabled is not True or cfg.base_url not in {"http://honcho-api:8000", "http://honcho-api:8000/"}):
            return "deferred", "effective scoped Honcho host or endpoint differs", False
    except (ImportError, OSError, ValueError, TypeError, AttributeError):
        return "deferred", "effective scoped Honcho client configuration unavailable", False
    generation = gateway_dependency_generation(home, profile)
    state, reason = generation[:2]
    if state == "current":
        return "current", reason + "; provider loaded and available for a fresh agent (existing chats and memory I/O not tested)", None
    return "deferred", reason, generation[2:4] if state == "stale" else None


def observe_effective_honcho(home, profile, target):
    # Explicit verification only: same profile scope and audited client resolver.
    # No inference, memory upload/query, configuration writes or dependency update.
    import math
    result={"effectiveConfig":"unverified","timeoutSeconds":None,"timeoutSource":"unverified",
            "serviceReadiness":"not_tested","functionalOperation":"not_tested"}
    try:
        from plugins.memory import import_provider_module
        from hermes_cli.config import load_config
        client=import_provider_module("honcho","client")
        if Path(client.__file__).resolve().parent!=target.resolve():return result
        cfg=client.HonchoClientConfig.from_global_config()
        if (cfg.host!=honcho_profile_key(profile) or Path(cfg.bound_config_path()).resolve()!=(home/"honcho.json").resolve()
                or cfg.enabled is not True or cfg.base_url not in {"http://honcho-api:8000","http://honcho-api:8000/"}):return result
        timeout=getattr(cfg,"timeout",None)
        source="client_environment"
        if timeout is None:
            data=load_config().get("honcho",{})
            if not isinstance(data,dict):return result
            parse=getattr(client,"_resolve_optional_float",None)
            if not callable(parse):return result
            timeout=parse(data.get("timeout"),data.get("request_timeout"))
            source="profile_config"
            if timeout is None:
                timeout=getattr(client,"_DEFAULT_HTTP_TIMEOUT",None); source="plugin_default"
        if isinstance(timeout,bool) or not isinstance(timeout,(int,float)) or not math.isfinite(timeout) or timeout<=0:return result
        result.update(effectiveConfig="verified",timeoutSeconds=timeout,timeoutSource=source)
        # The worker is short-lived; a current gateway generation does not prove
        # that an already-running chat reread a changed YAML transport setting.
    except Exception:return result
    try:
        import urllib.request
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self,*args,**kwargs):return None
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
        with opener.open("http://honcho-api:8000/health",timeout=5) as response:
            result["serviceReadiness"]="ready" if 200<=response.status<300 else "unverified"
    except Exception:result["serviceReadiness"]="unverified"
    return result

def verify_existing_activation(home, profile, diagnostics=False):
    from hermes_constants import get_hermes_home
    if Path(get_hermes_home()) != home or home.is_symlink() or not home.is_dir():
        raise Deferred("Hermes profile home does not match the requested home")
    status, reason, owned = decision(home, profile)
    if status == "preserved":
        excluded = reason in {
            "another memory provider selected", "explicitly disabled",
            "effective Honcho provider explicitly disabled", "effective provider selection differs",
            "explicitly disabled local Honcho host", "explicit custom default Honcho host",
            "explicit custom Honcho host override", "custom Honcho endpoint",
            "custom Honcho credential grant", "custom catalog source", "explicit user --ref hold",
            "Honcho resolves outside the managed catalog directory; preserve existing provider",
            "not an authoritative official catalog install", "linked or shared plugin directory",
        }
        return {"status": status if excluded else "deferred", "reason": reason,
                "changed": False, "activation_excluded": excluded}
    if owned is None:
        return {"status": "deferred", "reason": "installed managed plugin cannot be verified", "changed": False}
    from agent.runtime_scope import bind_profile_scope
    with bind_profile_scope(home, hydrate_secrets=True):
        state, detail, restart = verify_memory_provider(home, profile, owned[0])
        observation=observe_effective_honcho(home,profile,owned[0]) if diagnostics else {}
    return {"status": state, **observation, "reason": detail, "changed": False,
            "pluginRevision": owned[1],
            "restart_required": isinstance(restart, tuple),
            "restart_target": restart[0] if isinstance(restart, tuple) else None,
            "restart_generation": restart[1] if isinstance(restart, tuple) else None}


class DependencyWriteDeferred(Exception):
    pass


def dependency_write_readiness():
    """Advisory upstream lock gate; never hold a lock across a PM transaction.

    Upstream owns transaction serialization. A successful observation is not a
    reservation, and a later competing writer must still be handled upstream.
    """
    try:
        from hermes_cli.runtime_state import runtime_lock
        with runtime_lock(Path("/opt/hermes"), timeout=1.0) as held:
            return "ready" if held is True else "busy"
    except Exception:
        return "unverified"


def main():
    profile, mode = sys.argv[1:3]
    home = Path(os.environ["HERMES_HOME"])
    review = mode == "review"
    try:
        # The Docker PATH points bare Python at the baked environment. Use the
        # same PM selection step as Hermes startup before importing plugin code.
        if mode in {"apply", "review"}:
            readiness = dependency_write_readiness()
            if readiness != "ready":
                raise DependencyWriteDeferred(readiness)
        if mode != "check":
            from pm.environments import activate_dependencies
            activate_dependencies(Path("/opt/hermes"))
        if mode in {"apply", "review"}:
            readiness = dependency_write_readiness()
            if readiness != "ready":
                raise DependencyWriteDeferred(readiness)
        if review:
            result = maintain(home, profile, True, review=True)
        else:
            with contextlib.redirect_stdout(sys.stderr):
                result = (verify_existing_activation(home, profile) if mode == "activate" else
                          verify_existing_activation(home, profile, diagnostics=True) if mode == "verify" else
                          maintain(home, profile, mode == "apply"))
    except DependencyWriteDeferred as exc:
        result = {"status": "deferred", "reason": "upstream dependency lock " + str(exc) + "; catalog mutation deferred", "changed": False, "no_change": True}
    except Deferred as exc:
        result = {"status": "deferred", "reason": str(exc), "changed": False}
    except Exception:
        # Unexpected exceptions may follow publication. Keep activation journal.
        result = {"status": "deferred", "reason": "plugin maintenance unavailable; inspect Hermes plugin UI", "changed": False, "no_change": False}
    print("LATTICEVALE_PLUGIN_RESULT=" + json.dumps(result, separators=(",", ":")), flush=True)
    if review:
        # TTY is inherited so upstream prompts can be answered; exit status is
        # the machine-readable channel (never parse terminal/Rich output).
        if result["status"] == "updated":
            raise SystemExit(10)
        if result["status"] == "preserved":
            raise SystemExit(13)
        if result["changed"] and result["status"] == "deferred":
            raise SystemExit(14)
        if result["status"] == "current" or result.get("no_change") is True:
            raise SystemExit(11 if result["status"] != "current" else 0)
        raise SystemExit(12)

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
        if os.geteuid() != 0:
            helper = stack / "managed-upstreams.py"
            if helper.is_file() and not helper.is_symlink():
                p = subprocess.run([sys.executable, "-B", str(helper), "honcho-runtime", "--stack", str(stack)], cwd=stack,
                                   capture_output=True, text=True, timeout=110, check=False)
                if p.returncode == 0 and any(line in {"Managed Honcho runtime: running Honcho image identity matches local tag and managed build receipt", "Managed Honcho runtime: running Honcho image IDs match local tag and managed build receipt"} for line in p.stdout.splitlines()):
                    return "CURRENT - running platform image identity matches local tag and managed build receipt"
                if p.returncode == 0 and "Managed Honcho runtime: running Honcho image identity matches local tag (build provenance not established)" in p.stdout.splitlines():
                    return "UNVERIFIED - platform identity aligned; managed build provenance not established"
                if p.returncode != 0:
                    return "UNVERIFIED - scoped Honcho runtime identity/provenance not verified; no automatic replacement from this observation alone"
        if any(i != tag for i in ids):
            return "UNVERIFIED - local tag and running image IDs differ; no automatic replacement from this observation alone; see scoped build receipt check"
        return "CURRENT - running image IDs match local tag (source/build provenance not asserted by this probe)"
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
            {"available", "current", "updated", "preserved", "deferred", "review"} or
            type(result.get("changed")) is not bool or not isinstance(result.get("reason"), str) or
            ("no_change" in result and type(result["no_change"]) is not bool) or
            (result.get("no_change") is True and result["changed"])):
        raise ValueError("unrecognized Hermes plugin response")
    return result


def review_worker(stack, cid, name, home, seconds):
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        return {"status": "deferred", "reason": "no installer terminal for upstream approval", "changed": False, "no_change": True}
    print(f"Managed plugin {name}/honcho: review upstream dependency/capability changes below. Approve only if you accept them.", flush=True)
    env = os.environ.copy()
    for key in ("DOCKER_CONTEXT", "DOCKER_TLS", "DOCKER_TLS_VERIFY", "DOCKER_CERT_PATH", "DOCKER_API_VERSION"):
        env.pop(key, None)
    env["DOCKER_HOST"] = "unix:///var/run/docker.sock"
    # The existing WSL installer inherits the Windows console and bootstrap uses
    # runuser --pty. Preserve both input and output through Docker; no piping y.
    p = subprocess.run(["docker", "exec", "-it", "-u", "hermes", "-e", "HERMES_HOME=" + home, cid,
                        "timeout", "--foreground", "--kill-after=5s", str(seconds)+"s",
                        "python", "-B", "-c", WORKER, name, "review"], cwd=stack, env=env,
                       timeout=seconds+15, check=False)
    if p.returncode in (0, 10, 14):
        # Recheck the authoritative catalog pin in a separate worker. TTY output
        # is not trusted as an update verdict and unrelated plugins are untouched.
        observed = worker(stack, cid, name, home, "check", 45)
        if observed["status"] == "current":
            if p.returncode == 14:
                return {"status": "deferred", "reason": "review published catalog pin; dependency generation and activation verification pending", "changed": True, "activation_pending": True}
            return {"status": "updated" if p.returncode == 10 else "current", "reason": "review completed; catalog pin verified", "changed": p.returncode == 10, "activation_pending": p.returncode == 10}
        return {"status": "deferred", "reason": "review completed but published pin could not be verified", "changed": True}
    if p.returncode == 13:
        return {"status": "preserved", "reason": "plugin selection or ownership changed during review; preserved", "changed": False, "no_change": True}
    if p.returncode == 11:
        return {"status": "deferred", "reason": "upstream approval declined or review refused without publication", "changed": False, "no_change": True}
    return {"status": "deferred", "reason": "interactive transaction interrupted or activation unverified", "changed": False, "no_change": False}


def activation_path(stack):
    parent = stack / "data/latticevale"
    if parent.resolve() != parent or not parent.is_dir() or parent.stat().st_uid != stack.stat().st_uid:
        raise ValueError("unsafe activation journal directory")
    p = parent / "managed-plugin-activation-pending.json"
    if p.is_symlink() or (p.exists() and (not p.is_file() or p.stat().st_uid != stack.stat().st_uid)):
        raise ValueError("unsafe activation journal")
    return p


def read_activation_journal(stack):
    p = activation_path(stack)
    if not p.exists():
        return set(), {}
    value = json.loads(p.read_text(encoding="utf-8"))
    if (not isinstance(value, dict) or value.get("schema") != 1 or
            not isinstance(value.get("profiles"), list) or
            any(not isinstance(n, str) or not PROFILE.fullmatch(n) for n in value["profiles"])):
        raise ValueError("invalid activation journal")
    restarts = value.get("restarts", {})
    if (not isinstance(restarts, dict) or any(not isinstance(k, str) or not PROFILE.fullmatch(k)
            or not isinstance(v, str) or not CID.fullmatch(v) for k, v in restarts.items())):
        raise ValueError("invalid activation restart records")
    return set(value["profiles"]), restarts


def read_pending(stack):
    return read_activation_journal(stack)[0]


def write_pending(stack, pending, restarts=None):
    p = activation_path(stack)
    if not pending:
        p.unlink(missing_ok=True)
        return
    if restarts is None:
        _, restarts = read_activation_journal(stack)
    fd, tmp = tempfile.mkstemp(prefix=p.name + ".", dir=p.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"schema": 1, "profiles": sorted(pending), "restarts": restarts}, f)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, p)
    finally:
        Path(tmp).unlink(missing_ok=True)


def record_maintenance_status(stack, phase, result, *, profiles_observed=None):
    """Publish only bounded status labels, never provider config or task content."""
    parent = activation_path(stack).parent
    path = parent / "managed-plugin-maintenance-status.json"
    if path.is_symlink() or (path.exists() and (not path.is_file() or path.stat().st_uid != stack.stat().st_uid)):
        raise ValueError("unsafe managed plugin status path")
    data = {}
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("invalid managed plugin status")
    now = int(time.time())
    prior = data.get(phase) if isinstance(data.get(phase), dict) else {}
    data[phase] = {"status": result, "observedAt": now}
    if result == "deferred":
        first = prior.get("firstDeferredAt") if prior.get("status") == "deferred" else None
        count = prior.get("consecutiveDeferrals") if prior.get("status") == "deferred" else 0
        data[phase].update(firstDeferredAt=first if type(first) is int and 0 <= first <= now else now,
                           consecutiveDeferrals=min(1000000, max(0, count if type(count) is int else 0)+1),
                           reassessment="next applicable explicit repair or activation reassessment")
    if profiles_observed is not None:
        data[phase]["profiles"] = profiles_observed
        data[phase]["scope"] = "recorded per-profile fresh-agent activation/exclusion; not live memory I/O"
    fd, name = tempfile.mkstemp(prefix=path.name + ".", dir=parent)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(data,f); f.write("\n"); f.flush(); os.fsync(f.fileno())
        os.replace(name,path)
    finally:
        Path(name).unlink(missing_ok=True)


def plugin_update_verdict(available, unknown):
    """Match linux/check-managed-updates.py: confirmed work wins over unknowns.

    This is a separate scope, never a request for a package/image refresh.
    """
    return "available" if available else ("unknown" if unknown else "none")


def generated_plugin_diagnostics(stack, opts, names):
    # Only the two installer-generated roles and their exact relative paths.
    # A bare leaf cannot identify a category-scoped plugin in Hermes doctor.
    import yaml
    overall=True
    for name,container_home in names:
        home=stack/"data/hermes" if name=="default" else stack/"data/hermes/profiles"/name
        try:
            path=home/"config.yaml"
            if path.is_symlink() or not path.is_file():raise ValueError()
            config=yaml.safe_load(path.read_text(encoding="utf-8"))
            if not isinstance(config,dict):raise ValueError()
            web=config.get("web") or {}
            roles=[]
            if opts.get("kanban") is True:roles.append(("latticevale-kanban-policy",True))
            if opts.get("searxng") is True and isinstance(web,dict) and web.get("extract_backend")=="latticevale-local":
                roles.append(("web/latticevale-web-extract",False))
            for role,hook in roles:
                directory=home/"plugins"/role
                manifest=directory/"plugin.yaml"
                OK=False
                if directory.resolve()==directory and not manifest.is_symlink() and manifest.is_file() and manifest.stat().st_size<=65536:
                    doc=yaml.safe_load(manifest.read_text(encoding="utf-8"))
                    OK=isinstance(doc,dict) and doc.get("name")==role.split("/")[-1] and (not hook or "pre_tool_call" in (doc.get("provides_hooks") or []))
                print(f"Managed generated plugin {name}/{role}: {'manifest verified' if OK else 'UNVERIFIED'}; doctor path={container_home}/plugins/{role}; functional operation not tested",flush=True)
                overall &= OK
        except (OSError,ValueError,TypeError,AttributeError,yaml.YAMLError):
            overall=False
            print(f"Managed generated plugin {name}: UNVERIFIED - profile/manifest unavailable",flush=True)
    return overall


def verify_stack(stack):
    stack,opts=safe_stack(stack)
    names=list(profiles(stack))
    generated_ok=generated_plugin_diagnostics(stack,opts,names)
    rc=maintain_stack(stack,"check")
    if opts.get("honcho") is not True:
        return 0 if rc==0 and generated_ok else 2
    cid=container(stack)
    deadline=time.monotonic()+240
    all_ok=rc==0 and generated_ok
    try:
        journal=read_pending(stack)
        print(f"Managed activation journal: {len(journal)} pending profile(s); unchanged by verify",flush=True)
        all_ok &= not journal
    except (OSError,ValueError,TypeError):
        print("Managed activation journal: UNVERIFIED; unchanged by verify",flush=True)
        all_ok=False
    for name,home in names:
        try:
            remaining=int(deadline-time.monotonic())-15
            if remaining<10 or container(stack)!=cid:raise ValueError()
            r=worker(stack,cid,name,home,"verify",min(remaining,45))
            cfg=r.get("effectiveConfig")
            ready=r.get("serviceReadiness")
            timeout=r.get("timeoutSeconds")
            source=r.get("timeoutSource")
            valid_timeout=type(timeout) in (int,float) and 0<timeout<float("inf")
            source=source if source in {"client_environment","profile_config","plugin_default"} else "unverified"
            print(f"Managed plugin {name}/honcho: activation={r['status']}; effective configuration={'verified' if cfg=='verified' else 'unverified'}; timeout={timeout if valid_timeout else 'unverified'}s ({source}); service readiness={'ready' if ready=='ready' else 'unverified'}; functional memory I/O=NOT_TESTED",flush=True)
            all_ok &= (r["status"]=="current" and cfg=="verified" and ready=="ready" and valid_timeout) or (r["status"]=="preserved" and r.get("activation_excluded") is True)
        except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError):
            all_ok=False
            print(f"Managed plugin {name}/honcho: live verification UNVERIFIED",flush=True)
    if container(stack)!=cid:all_ok=False
    print("Verification scope: catalog, generated manifests, fresh-agent dependency activation, profile config and service health. Existing chats and functional memory I/O NOT_TESTED.",flush=True)
    return 0 if all_ok else 2


def maintain_stack(stack, mode, *, review_required=False):
    stack, opts = safe_stack(stack)
    if mode in {"clear-activation", "probe-activation", "reassess-activation"}:
        # The shell already verified the gateway lifecycle, but a healthy gateway
        # is not proof that its plugin loaded. Require upstream activation evidence
        # for each still-selected, owned profile before removing its journal row.
        pending, restarts = read_activation_journal(stack)
        if not pending and mode != "reassess-activation":
            return 0
        if opts.get("honcho") is not True:
            # The user explicitly removed this component; never reactivate it.
            write_pending(stack, set())
            return 0
        roster = dict(profiles(stack))
        if mode == "reassess-activation":
            # Record all selected profiles before probing, including previously
            # cleared journals. A crash cannot turn absence into verification.
            pending.update(roster)
            write_pending(stack, pending, restarts)
        cid = container(stack)
        deadline = time.monotonic() + 240
        restart_targets = {}
        observed = {}
        for name in sorted(pending):
            observed[name] = {"status":"deferred", "observedAt":int(time.time())}
            try:
                remaining = int(deadline - time.monotonic()) - 15
                if name not in roster or remaining < 10 or container(stack) != cid:
                    raise ValueError("profile, container or verification deadline unavailable")
                result = worker(stack, cid, name, roster[name], "activate", min(remaining, 45))
                print(f"Managed plugin {name}/honcho activation: {result['status'].upper()} - {result['reason']}", flush=True)
                observed[name]["status"] = ("current" if result["status"] == "current" else
                    "excluded" if result["status"] == "preserved" and result.get("activation_excluded") is True else "deferred")
                observed[name]["containerId"] = cid if isinstance(cid,str) and CID.fullmatch(cid) else None
                revision = result.get("pluginRevision")
                if isinstance(revision,str) and re.fullmatch(r"[0-9a-f]{40}", revision):
                    observed[name]["pluginRevision"] = revision
                target = result.get("restart_target")
                generation = result.get("restart_generation")
                if (result.get("restart_required") is True and isinstance(target, str) and target in {"default", name}
                        and isinstance(generation, str) and CID.fullmatch(generation) and mode in {"probe-activation", "reassess-activation"}):
                    if restarts.get(target) == generation:
                        print(f"Managed gateway {target}: generation restart already requested; preserving journal for review", flush=True)
                    elif target not in restart_targets or restart_targets[target] == generation:
                        restart_targets[target] = generation
                    else:
                        raise ValueError("conflicting dependency generation evidence")
                if result["status"] == "current" or (result["status"] == "preserved" and result.get("activation_excluded") is True):
                    if result["status"] == "preserved":
                        print(f"Managed plugin {name}/honcho: explicitly outside managed activation scope; readiness not asserted", flush=True)
                    pending.remove(name)
                    write_pending(stack, pending)
            except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
                observed[name]["status"] = "deferred"
                print(f"Managed plugin {name}/honcho activation: UNVERIFIED - ownership or probe unavailable", flush=True)
        record_maintenance_status(stack, "activation", "deferred" if pending else "assessed", profiles_observed=observed)
        if pending and restart_targets and mode in {"probe-activation", "reassess-activation"}:
            # Record before handing off: an interrupted restart must not cause
            # an unbounded restart loop. A new generation may be tried once.
            restarts.update(restart_targets)
            write_pending(stack, pending, restarts)
            for target in sorted(restart_targets):
                print(f"LATTICEVALE_PLUGIN_RESTART={target}", flush=True)
            return 3
        return 2 if pending else 0
    for name, owner in selected_plugin_roles(opts):
        if owner != "catalog":
            print(f"Managed plugin inventory {name}: {owner} (not a separate catalog update)", flush=True)
    if opts.get("honcho") is not True:
        print("Managed plugin maintenance: no independently maintained selected catalog plugin")
        if mode == "check":
            print(UPDATE_STATUS + "none", flush=True)
        if mode == "apply":
            record_maintenance_status(stack, "catalogRuntime", "assessed")
        return 3 if mode == "apply" and read_pending(stack) else 0
    runtime_observation = honcho_runtime_observation(stack)
    print("Managed Honcho runtime: " + runtime_observation, flush=True)
    names = list(profiles(stack))
    cid = container(stack)
    pending = read_pending(stack) if mode == "apply" else set()
    deferred = runtime_observation.startswith("UNVERIFIED")
    # Image provenance is an independent runtime observation, not a catalog
    # availability verdict. An unknown profile does not block known updates.
    available = False
    unknown = False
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
            available |= r["status"] == "available"
            unknown |= r["status"] in {"deferred", "review"}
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
                if r["status"] == "review":
                    if review_required:
                        # Explicitly invoked operator review only. Normal repair
                        # and forced refresh never enter the interactive lane.
                        print(f"Managed plugin {name}/honcho: REVIEW - {r['reason']}", flush=True)
                        remaining = int(deadline-time.monotonic())-65
                        if remaining >= 15 and container(stack) == cid:
                            r = review_worker(stack, cid, name, home, min(remaining, 300))
                        else:
                            r = {"status": "deferred", "reason": "review time budget exhausted or container changed", "changed": False, "no_change": True}
                    else:
                        r = {**r, "status": "deferred", "reason": r["reason"] + "; upstream review required; automatic maintenance did not grant consent"}
                if not already_pending and not r.get("activation_pending") and (r["status"] in {"updated", "current", "preserved"} or
                        (r["status"] == "deferred" and not r["changed"] and (r.get("no_change") is True or r["reason"] in
                         {"capability review required", "security scan blocked or requires review", "user hold preserved"}))):
                    pending.discard(name)
                    write_pending(stack, pending)
            print(f"Managed plugin {name}/honcho: {r['status'].upper()} - {r['reason']}", flush=True)
            deferred |= r["status"] in {"deferred", "review"}
            changed |= r["changed"]
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
            print(f"Managed plugin {name}/honcho: UNVERIFIED - probe unavailable or ownership changed", flush=True)
            deferred = True
            unknown = True
    if mode == "check":
        print(UPDATE_STATUS + plugin_update_verdict(available, unknown), flush=True)
    else:
        record_maintenance_status(stack, "catalogRuntime", "deferred" if deferred else "assessed")
    if pending:
        print("Managed plugin activation: pending or interrupted; verify committed dependency generation and provider readiness before clearing journal", flush=True)
        return 3
    if changed:
        return 5 if deferred else 4
    return 2 if deferred else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("check", "verify", "apply", "clear-activation", "probe-activation", "reassess-activation"))
    parser.add_argument("--stack", required=True)
    parser.add_argument("--review-required", action="store_true",
                        help="explicit operator review of updates refused by upstream; never used by automatic repair")
    args = parser.parse_args()
    if args.review_required and args.mode != "apply":
        parser.error("--review-required requires apply mode")
    if args.mode != "check" and os.geteuid() == 0:
        print("Managed plugin maintenance: UNVERIFIED - apply must run as stack owner")
        return 2
    try:
        stack = Path(args.stack)
        rc = verify_stack(stack) if args.mode == "verify" else maintain_stack(stack, args.mode, review_required=args.review_required)
        return rc
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        if args.mode not in {"check", "verify"}:
            try:
                owned, _ = safe_stack(Path(args.stack))
                record_maintenance_status(owned, "catalogRuntime" if args.mode == "apply" else "activation", "deferred")
            except (OSError, ValueError, KeyError, TypeError):
                pass
        print("Managed plugin maintenance: UNVERIFIED - stack, roster or running Hermes unavailable; normal repair can retry")
        if args.mode == "check":
            print(UPDATE_STATUS + "unknown", flush=True)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
