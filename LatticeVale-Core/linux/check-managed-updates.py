#!/usr/bin/env python3
"""Read-only remote software inventory for existing-stack Option 1.

The only intentional write is Ubuntu's downloaded APT package metadata. This
check never installs packages, pulls Docker images, updates Git, or changes
LatticeVale state. A failed remote check is UNKNOWN, not proof of currency.
"""
from __future__ import annotations

from http.client import HTTPException
import json
import os
import pwd
from pathlib import Path
import re
import subprocess
import sys
from urllib.request import Request, urlopen

import runpy

_identity_source = Path(__file__).resolve().with_name("latticevale_image_identity.py")
if not _identity_source.exists() and Path(__file__).resolve().parent.name == "linux":
    _identity_source = Path(__file__).resolve().parents[1] / "stack/latticevale_image_identity.py"
if os.geteuid() == 0 and (_identity_source.is_symlink() or _identity_source.stat().st_uid != 0):
    raise PermissionError("untrusted elevated image identity helper")
compare_container_image = runpy.run_path(str(_identity_source))["compare_container_image"]

PACKAGES = (
    "ca-certificates", "curl", "git", "gnupg", "jq", "openssl", "procps",
    "python3", "python3-yaml", "sudo", "tzdata", "uidmap",
    "docker-ce", "docker-ce-cli", "containerd.io", "docker-buildx-plugin",
    "docker-compose-plugin",
)
IMAGES = (
    ("HERMES_IMAGE", "hermes", "nousresearch/hermes-agent:latest"),
    ("SYNAPSE_IMAGE", "matrix", "matrixdotorg/synapse:latest"),
    ("SEARXNG_IMAGE", "searxng", "searxng/searxng:latest"),
    ("POSTGRES_IMAGE", "matrix", "postgres:16-alpine"),
    ("PGVECTOR_IMAGE", "honcho", "pgvector/pgvector:pg15"),
    ("REDIS_IMAGE", "honcho", "redis:8-alpine"),
    ("VALKEY_IMAGE", "searxng", "valkey/valkey:8-alpine"),
    ("OLLAMA_IMAGE", "ollama", "ollama/ollama:latest"),
)
SEARCH_IMAGES = {"VALKEY_IMAGE": "searxng-valkey", "SEARXNG_IMAGE": "searxng"}
OTHER_REGISTRY_SERVICES = {"SYNAPSE_IMAGE": "synapse", "POSTGRES_IMAGE": "synapse-db", "PGVECTOR_IMAGE": "honcho-db", "REDIS_IMAGE": "honcho-redis", "OLLAMA_IMAGE": "ollama"}
DIGEST = re.compile(r"^Digest:\s*(sha256:[0-9a-f]{64})\s*$", re.MULTILINE)
VERSION = re.compile(r"\b(\d+)\.(\d+)\.(\d+)\b")


def command(args: list[str], timeout: int = 30, *, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["LC_ALL"] = "C"
    if args[0] == "docker":
        for key in ("DOCKER_CONTEXT", "DOCKER_TLS", "DOCKER_TLS_VERIFY", "DOCKER_CERT_PATH", "DOCKER_API_VERSION"):
            env.pop(key, None)
        env["DOCKER_HOST"] = "unix:///var/run/docker.sock"
    return subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout, check=False)


def honcho_checkout_command(stack: Path, repo: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    """Read user-owned Git metadata as the actual stack owner, never grant root Git trust."""
    if repo.is_symlink() or (repo / ".git").is_symlink() or repo.resolve() != stack.resolve() / "vendor" / "honcho":
        raise OSError("Unsafe Honcho checkout path")
    uid = stack.stat().st_uid
    if repo.stat().st_uid != uid or (repo / ".git").stat().st_uid != uid:
        raise OSError("Honcho ownership differs from the stack owner")
    if os.geteuid() == uid and uid != 0:
        return command(["git", "-C", str(repo), *args], 10)
    if os.geteuid() != 0 or not 1000 <= uid <= 65534:
        raise OSError("No eligible Honcho checkout owner")
    account = pwd.getpwuid(uid)
    # Use a clean environment and the owner's UID. No global safe.directory
    # change, no root execution of user Git configuration or hooks.
    return command(["/usr/sbin/runuser", "-u", account.pw_name, "--", "/usr/bin/env", "-i",
                    "HOME=" + account.pw_dir, "PATH=/usr/bin:/bin", "LC_ALL=C",
                    "/usr/bin/git", "-C", str(repo), *args], 10)


def update_scope(updates: list[str]) -> str:
    """Only a known prerequisite-only change can bypass the full managed refresh."""
    if not updates:
        return "none"
    prerequisites = PACKAGES[:PACKAGES.index("docker-ce")]
    prerequisite_updates = {prefix + package for package in prerequisites
                            for prefix in ("Missing managed Ubuntu package: ", "Ubuntu package update: ")}
    return "prerequisites" if all(item in prerequisite_updates for item in updates) else "full"


def load_env(path: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            result[key] = value.strip()
    return result


def latest_apt() -> tuple[list[str], list[str]]:
    updates: list[str] = []
    errors: list[str] = []
    # Updating indexes is not installing/upgrading software. It ensures the candidate
    # comparison is meaningful even when the previous refresh marker is recent.
    try:
        refresh = command(["apt-get", "-o", "Acquire::Retries=1", "-o", "Acquire::http::Timeout=20", "-o", "Acquire::https::Timeout=20", "update", "-qq"], 160)
        if refresh.returncode != 0 or "failed to fetch" in refresh.stderr.lower() or "some index files failed" in refresh.stderr.lower():
            errors.append("Ubuntu package index refresh was incomplete")
            return updates, errors
    except (OSError, ValueError, subprocess.TimeoutExpired):
        errors.append("Ubuntu package index refresh was unavailable")
        return updates, errors
    for package in PACKAGES:
        try:
            p = command(["apt-cache", "policy", package], 10)
            installed = re.search(r"^\s*Installed:\s*(\S+)", p.stdout, re.MULTILINE)
            candidate = re.search(r"^\s*Candidate:\s*(\S+)", p.stdout, re.MULTILINE)
            if p.returncode or not installed or not candidate or candidate.group(1) == "(none)":
                errors.append(f"Cannot verify package candidate: {package}")
                continue
            current, proposed = installed.group(1), candidate.group(1)
            if current == "(none)":
                updates.append(f"Missing managed Ubuntu package: {package}")
            else:
                comparison = command(["dpkg", "--compare-versions", proposed, "gt", current], 5)
                if comparison.returncode == 0:
                    updates.append(f"Ubuntu package update: {package}")
                elif comparison.returncode != 1:
                    errors.append(f"Cannot compare package versions: {package}")
        except (OSError, ValueError, subprocess.TimeoutExpired):
            errors.append(f"Cannot compare package versions: {package}")
    return updates, errors


def owned(env: dict[str, str], key: str, desired: str) -> bool:
    current = env.get(key, "")
    previous_auto = env.get("LATTICEVALE_" + key + "_AUTO", "")
    return not current or current == desired or (bool(previous_auto) and current == previous_auto)


def selected(options: dict, service: str) -> bool:
    if service == "hermes":
        return True
    if service == "ollama":
        if options.get("ollamaBackend") == "windows-native":
            return False
        honcho = options.get("honcho") is True
        local = honcho or options.get("hermesLocalAI") is True
        directml = (options.get("useGpuAcceleration") is not False and
                    options.get("localTextBackend") == "directml")
        fallback = options.get("directmlFallbackPolicy")
        if fallback not in ("none", "managed", "windows-native"):
            fallback = "managed" if directml else "none"
        return honcho or (local and (not directml or fallback != "none"))
    return bool(options.get(service))


def official_hermes_ref(ref: object) -> bool:
    return isinstance(ref, str) and ref in {
        "nousresearch/hermes-agent:latest", "docker.io/nousresearch/hermes-agent:latest",
        "index.docker.io/nousresearch/hermes-agent:latest",
    }


def hermes_effective_channel(stack: Path) -> str:
    """Distinguish an installer-owned channel from an effective Compose override."""
    proc = command(["docker", "compose", "config", "--format", "json"], 30, cwd=stack)
    if proc.returncode:
        return "unknown"
    data = json.loads(proc.stdout)
    if not isinstance(data, dict) or data.get("name") != "hermesstack":
        return "unknown"
    services = data.get("services")
    if not isinstance(services, dict) or not isinstance(services.get("hermes"), dict):
        return "unknown"
    ref = services["hermes"].get("image")
    if not isinstance(ref, str) or not ref:
        return "unknown"
    return "managed" if official_hermes_ref(ref) else "override"


def hermes_container_drift(stack: Path, local_id: str) -> str:
    """Compare an exact owned container with the local tag, not with its mutable name."""
    proc = command(["docker", "container", "inspect", "hermes-agent"], 20)
    if proc.returncode:
        return "absent" if re.search(r"(?im)\bno such (?:container|object):\s*hermes-agent\s*$", proc.stderr) else "unknown"
    rows = json.loads(proc.stdout)
    if not isinstance(rows, list) or len(rows) != 1:
        return "unknown"
    row = rows[0]; cfg = row.get("Config") or {}; labels = cfg.get("Labels") or {}
    image_id, ref = row.get("Image"), cfg.get("Image")
    project, workdir, service = (labels.get("com.docker.compose." + key) for key in ("project", "project.working_dir", "service"))
    if (row.get("Name") != "/hermes-agent" or project != "hermesstack" or service != "hermes" or not isinstance(workdir, str)
            or not workdir or Path(workdir).resolve() != stack.resolve()
            or not official_hermes_ref(ref) or not isinstance(image_id, str)
            or not re.fullmatch(r"sha256:[0-9a-f]{64}", image_id)):
        return "unknown"
    return image_drift(row, local_id)


def image_drift(row, local_id):
    relation, _ = compare_container_image(row, local_id, lambda argv: command(argv, 10))
    return {"ALIGNED": "current", "MISMATCH": "stale", "UNVERIFIED": "unknown"}[relation]


def search_image_drift(stack: Path, service: str, ref: str, local_id: str) -> str:
    proc = command(["docker", "container", "inspect", "hermes-" + service], 20)
    if proc.returncode:
        return "absent" if re.search(r"(?im)\bno such (?:container|object):", proc.stderr) else "unknown"
    rows = json.loads(proc.stdout)
    if not isinstance(rows, list) or len(rows) != 1:
        return "unknown"
    row = rows[0]; cfg = row.get("Config") or {}; labels = cfg.get("Labels") or {}
    if (row.get("Name") != "/hermes-" + service or cfg.get("Image") != ref or
            labels.get("com.docker.compose.project") != "hermesstack" or
            labels.get("com.docker.compose.service") != service or
            not labels.get("com.docker.compose.project.working_dir") or
            Path(labels["com.docker.compose.project.working_dir"]).resolve() != stack.resolve() or
            not re.fullmatch(r"sha256:[0-9a-f]{64}", str(row.get("Image")))):
        return "unknown"
    return image_drift(row, local_id)


def image_updates(env: dict[str, str], options: dict, stack: Path) -> tuple[list[str], list[str]]:
    updates: list[str] = []
    errors: list[str] = []
    for key, feature, desired in IMAGES:
        if not selected(options, feature):
            continue
        if key == "OLLAMA_IMAGE":
            # The installed resolved acceleration takes precedence over the requested
            # mode (which may be auto or may have fallen back to CPU).
            acceleration = env.get("LATTICEVALE_OLLAMA_ACCELERATION")
            if not acceleration:
                acceleration = options.get("ollamaAcceleration")
                if acceleration not in ("amd", "cpu", "nvidia", "intel"):
                    acceleration = "amd" if env.get("LATTICEVALE_OLLAMA_IMAGE_AUTO") == "ollama/ollama:rocm" else "cpu"
            if acceleration == "amd":
                desired = "ollama/ollama:rocm"
        # Never query or replace an explicitly user-owned image reference.
        if not owned(env, key, desired):
            continue
        current = env.get(key) or desired
        if current != desired:
            updates.append(f"Installer-owned image channel changed: {key}")
            continue
        try:
            if key in SEARCH_IMAGES:
                model = command(["docker", "compose", "config", "--format", "json"], 30, cwd=stack)
                if model.returncode:
                    errors.append(f"Cannot verify effective Compose image channel: {key}")
                    continue
                data = json.loads(model.stdout)
                if data.get("name") != "hermesstack":
                    errors.append(f"Cannot verify Compose ownership: {key}")
                    continue
                row = data.get("services", {}).get(SEARCH_IMAGES[key], {})
                if row.get("image") != current or row.get("build"):
                    continue
            if key in OTHER_REGISTRY_SERVICES:
                effective = command(["docker", "compose", "config", "--format", "json"], 30, cwd=stack)
                model = json.loads(effective.stdout) if effective.returncode == 0 else {}
                service = OTHER_REGISTRY_SERVICES[key]
                row = model.get("services", {}).get(service, {})
                if model.get("name") != "hermesstack" or not row:
                    errors.append(f"Cannot verify effective Compose image channel: {key}")
                    continue
                if row.get("image") != current or row.get("build"):
                    continue
            if key == "HERMES_IMAGE":
                channel = hermes_effective_channel(stack)
                if channel == "override":
                    continue
                if channel != "managed":
                    errors.append("Cannot verify effective Hermes Compose image channel")
                    continue
                fmt = "{{json .Id}}\n{{json .RepoDigests}}"
            elif key in SEARCH_IMAGES:
                fmt = "{{json .Id}}\n{{json .RepoDigests}}"
            else:
                fmt = "{{json .RepoDigests}}"
            local = command(["docker", "image", "inspect", current, "--format", fmt], 20)
            if local.returncode:
                if not re.search(r"(?im)\bno such (?:image|object):", local.stderr):
                    errors.append(f"Cannot inspect locally imported Docker image: {key}")
                else:
                    updates.append(f"Managed Docker image not installed: {key}")
                continue
            if key == "HERMES_IMAGE" or key in SEARCH_IMAGES:
                lines = local.stdout.splitlines()
                if len(lines) != 2:
                    raise ValueError("Malformed Hermes image observation")
                local_id, digests = (json.loads(line) for line in lines)
                if not isinstance(local_id, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", local_id):
                    raise ValueError("Invalid Hermes image ID")
            else:
                digests = json.loads(local.stdout)
            if not isinstance(digests, list) or not digests or not all(
                    isinstance(d, str) and re.fullmatch(r"[^@\s]+@sha256:[0-9a-f]{64}", d) for d in digests):
                errors.append(f"Cannot verify locally imported Docker image digest: {key}")
                continue
            if key in OTHER_REGISTRY_SERVICES:
                local_image = command(["docker", "image", "inspect", current, "--format", "{{.Id}}"], 20)
                local_id = local_image.stdout.strip()
                if local_image.returncode or not re.fullmatch(r"sha256:[0-9a-f]{64}", local_id):
                    errors.append(f"Cannot verify local image identity: {key}")
                else:
                    drift = search_image_drift(stack, OTHER_REGISTRY_SERVICES[key], current, local_id)
                    if drift == "stale":
                        errors.append(f"Managed container image differs from local tag: {key}; local deployment review required")
                    elif drift == "unknown":
                        errors.append(f"Cannot verify owned container image ID: {key}")
            registry = command(["docker", "buildx", "imagetools", "inspect", current], 30)
            match = DIGEST.search(registry.stdout)
            if registry.returncode or not match:
                errors.append(f"Cannot verify registry digest: {key}")
                continue
            remote = match.group(1)
            if not any(d.rsplit("@", 1)[-1] == remote for d in digests):
                updates.append(f"Newer managed Docker image digest: {key}")
            elif key == "HERMES_IMAGE":
                drift = hermes_container_drift(stack, local_id)
                if drift == "stale":
                    updates.append("Managed Hermes container image ID differs from the local channel image")
                elif drift == "unknown":
                    errors.append("Cannot verify owned Hermes container image ID")
            elif key in SEARCH_IMAGES:
                drift = search_image_drift(stack, SEARCH_IMAGES[key], current, local_id)
                if drift == "stale":
                    updates.append(f"Managed search container image differs from local tag: {key}")
                elif drift == "unknown":
                    errors.append(f"Cannot verify owned search container image ID: {key}")

        except (OSError, RuntimeError, subprocess.TimeoutExpired, ValueError, TypeError, KeyError, AttributeError):
            errors.append(f"Cannot compare image digests: {key}")
    return updates, errors


def latest_honcho_stable_commit(output: str) -> str | None:
    """Select the same stable tag as managed-upstreams.py, using its peeled commit.

    The checker runs from a private bundle-owned stage and does not import the
    stack reconciler. Keep the stable grammar and (version, tag) tie-break identical;
    regression fixtures exercise both with the same Git ref inventory.
    """
    refs: dict[str, str] = {}
    versions: dict[str, tuple[int, int, int]] = {}
    peeled_refs: dict[str, str] = {}
    for line in output.splitlines():
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) != 2 or not parts[1].startswith("refs/tags/"):
            return None
        sha, ref = parts
        name = ref[len("refs/tags/"):]
        peeled = name.endswith("^{}")
        tag = name[:-3] if peeled else name
        match = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", tag)
        if not match:
            continue
        if not re.fullmatch(r"[0-9a-f]{40}", sha):
            return None
        target = peeled_refs if peeled else refs
        if tag in target and target[tag] != sha:
            return None
        target[tag] = sha
        versions[tag] = tuple(map(int, match.groups()))
    if not refs or not peeled_refs.keys() <= refs.keys():
        return None
    tag = max(refs, key=lambda name: (versions[name], name))
    return peeled_refs.get(tag, refs[tag])


def optional_sources(stack: Path, env: dict[str, str], options: dict) -> tuple[list[str], list[str]]:
    updates: list[str] = []
    errors: list[str] = []
    if options.get("qmd") and owned(env, "QMD_VERSION", "latest"):
        try:
            local = command(["docker", "run", "--rm", "--pull", "never", "--network", "none", "--entrypoint", "qmd", "hermes-qmd:local", "--version"], 20)
            if local.returncode:
                if re.search(r"(?im)\bno such image:\s*(?:docker.io/library/)?hermes-qmd:local(?:\s|$)", local.stderr):
                    updates.append("QMD image missing or its installed version is unreadable")
                else:
                    errors.append("Cannot determine installed QMD version")
            else:
                match = VERSION.search(local.stdout + local.stderr)
                if not match:
                    errors.append("Cannot determine installed QMD version")
                else:
                    request = Request("https://registry.npmjs.org/@tobilu%2Fqmd/latest", headers={"User-Agent": "LatticeVale-update-check/14.7.2"})
                    with urlopen(request, timeout=15) as response:
                        payload = json.load(response)
                    release = payload.get("version") if isinstance(payload, dict) else None
                    proposed = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", release) if isinstance(release, str) else None
                    if not proposed:
                        errors.append("Cannot determine current QMD stable release")
                    elif tuple(map(int, proposed.groups())) > tuple(map(int, match.groups())):
                        updates.append("Newer QMD npm release")
                # Compare both actual deployments separately from npm currency.
                effective = command(["docker", "compose", "config", "--format", "json"], 30, cwd=stack)
                model = json.loads(effective.stdout) if effective.returncode == 0 else {}
                if model.get("name") != "hermesstack":
                    errors.append("Cannot verify effective QMD Compose selection")
                else:
                    image = command(["docker", "image", "inspect", "hermes-qmd:local", "--format", "{{.Id}}"], 20)
                    local_id = image.stdout.strip()
                    for service in ("qmd", "qmd-indexer"):
                        row = model.get("services", {}).get(service, {})
                        if row.get("image") != "hermes-qmd:local":
                            continue
                        if image.returncode or not re.fullmatch(r"sha256:[0-9a-f]{64}", local_id):
                            errors.append("Cannot verify QMD local image identity")
                            break
                        drift = search_image_drift(stack, service, "hermes-qmd:local", local_id)
                        if drift in ("stale", "unknown"):
                            errors.append(f"QMD deployment {service}: {drift}; local deployment review required")
        except (OSError, ValueError, HTTPException, RecursionError, subprocess.TimeoutExpired):
            errors.append("Cannot compare QMD npm versions")
    if options.get("honcho"):
        repo = stack / "vendor" / "honcho"
        previous_auto = env.get("LATTICEVALE_HONCHO_SOURCE_AUTO", "")
        try:
            if not (repo / ".git").is_dir():
                updates.append("Managed Honcho source missing")
            else:
                head = honcho_checkout_command(stack, repo, ["rev-parse", "HEAD"])
                origin = honcho_checkout_command(stack, repo, ["remote", "get-url", "origin"])
                current = head.stdout.strip()
                official = origin.stdout.strip() in ("https://github.com/plastic-labs/honcho.git", "https://github.com/plastic-labs/honcho")
                installer_owned = official and (bool(previous_auto) and current == previous_auto or
                    not previous_auto and current in {"444897975c95393b0d48024470ece03c025d3aa4"})
                if (head.returncode or origin.returncode or not re.fullmatch(r"[0-9a-f]{40}", current)
                        or not origin.stdout.strip()):
                    errors.append("Cannot inspect Honcho checkout")
                elif installer_owned:
                    remote = command(["git", "ls-remote", "--tags", "https://github.com/plastic-labs/honcho.git"], 30)
                    if remote.returncode:
                        errors.append("Cannot determine latest Honcho stable tag")
                    else:
                        latest = latest_honcho_stable_commit(remote.stdout)
                        if latest is None:
                            errors.append("Cannot determine latest Honcho stable tag")
                        elif current != latest:
                            updates.append("Newer or different official Honcho stable source")
        except (OSError, KeyError, RuntimeError, ValueError, subprocess.TimeoutExpired):
            errors.append("Cannot compare Honcho source")
    return updates, errors


def check(stack: Path, *, skip_apt_refresh: bool = False) -> tuple[list[str], list[str]]:
    if not stack.is_dir() or stack.is_symlink():
        return [], ["Managed stack directory is absent or unsafe"]
    try:
        options = json.loads((stack / "install-options.json").read_text(encoding="utf-8"))
        env = load_env(stack / ".env")
        if not isinstance(options, dict):
            raise ValueError("invalid options")
    except (OSError, ValueError, TypeError):
        return [], ["Managed options or environment cannot be read"]
    updates, errors = ([], ["APT availability not verified: per-run package-index refresh skipped"]) if skip_apt_refresh else latest_apt()
    for probe in (image_updates,):
        available, unknown = probe(env, options, stack)
        updates.extend(available)
        errors.extend(unknown)
    available, unknown = optional_sources(stack, env, options)
    updates.extend(available)
    errors.extend(unknown)
    return updates, errors


def main() -> int:
    if len(sys.argv) not in (2, 3) or (len(sys.argv) == 3 and sys.argv[2] not in ("refresh-apt", "skip-apt-refresh")) or os.geteuid() != 0:
        print("Managed update check requires a stack path and root privileges", file=sys.stderr)
        return 2
    updates, unknown = check(Path(sys.argv[1]), skip_apt_refresh=len(sys.argv) == 3 and sys.argv[2] == "skip-apt-refresh")
    for item in updates:
        print("UPDATE: " + item)
    for item in unknown:
        print("UNVERIFIED: " + item)
    verdict = "available" if updates else ("unknown" if unknown else "none")
    print("LATTICEVALE_MANAGED_UPDATE_STATUS=" + verdict)
    print("LATTICEVALE_MANAGED_UPDATE_SCOPE=" + update_scope(updates))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
