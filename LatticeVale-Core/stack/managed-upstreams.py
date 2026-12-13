#!/usr/bin/env python3
"""LatticeVale latest-supported managed-upstream policy.

This helper owns only non-secret software/source references and exact resolved
artifact metadata. It never reads or writes provider credentials or application
persistent state.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from urllib.request import Request, urlopen

import runpy

_identity_source = Path(__file__).resolve().with_name("latticevale_image_identity.py")
if os.geteuid() == 0 and (_identity_source.is_symlink() or _identity_source.stat().st_uid != 0):
    raise PermissionError("untrusted elevated image identity helper")
compare_container_image = runpy.run_path(str(_identity_source))["compare_container_image"]

OFFICIAL_HONCHO_ORIGINS = {
    "https://github.com/plastic-labs/honcho.git",
    "https://github.com/plastic-labs/honcho",
}
LEGACY_HONCHO_COMMITS = {"444897975c95393b0d48024470ece03c025d3aa4"}

# Floating stable channels for application components. Stateful databases stay on
# the current tested major line so an ordinary software refresh cannot perform an
# implicit on-disk major migration.
CHANNELS = {
    "HERMES_IMAGE": {
        "marker": "LATTICEVALE_HERMES_IMAGE_AUTO",
        "desired": "nousresearch/hermes-agent:latest",
        "legacy": {"nousresearch/hermes-agent:v2026.8.16"},
        "label": "Hermes Agent",
        "policy": "stable-latest",
    },
    "SYNAPSE_IMAGE": {
        "marker": "LATTICEVALE_SYNAPSE_IMAGE_AUTO",
        "desired": "matrixdotorg/synapse:latest",
        "legacy": {"matrixdotorg/synapse:v1.158.0"},
        "label": "Matrix Synapse",
        "policy": "stable-latest",
    },
    "SEARXNG_IMAGE": {
        "marker": "LATTICEVALE_SEARXNG_IMAGE_AUTO",
        "desired": "searxng/searxng:latest",
        "legacy": {"searxng/searxng:2026.8.17-374939b88", "searxng/searxng:latest", "searxng/searxng"},
        "label": "SearXNG",
        "policy": "stable-latest",
    },
    "QMD_VERSION": {
        "marker": "LATTICEVALE_QMD_VERSION_AUTO",
        "desired": "latest",
        "legacy": {"2.5.3", "latest"},
        "label": "QMD",
        "policy": "npm-latest",
    },
    "POSTGRES_IMAGE": {
        "marker": "LATTICEVALE_POSTGRES_IMAGE_AUTO",
        "desired": "postgres:16-alpine",
        "legacy": {"postgres:16-alpine"},
        "label": "Synapse PostgreSQL",
        "policy": "compatible-major-16",
    },
    "PGVECTOR_IMAGE": {
        "marker": "LATTICEVALE_PGVECTOR_IMAGE_AUTO",
        "desired": "pgvector/pgvector:pg15",
        "legacy": {"pgvector/pgvector:pg15"},
        "label": "Honcho pgvector/PostgreSQL",
        "policy": "compatible-major-15",
    },
    "REDIS_IMAGE": {
        "marker": "LATTICEVALE_REDIS_IMAGE_AUTO",
        "desired": "redis:8-alpine",
        "legacy": {"redis:8-alpine"},
        "label": "Honcho Redis",
        "policy": "compatible-major-8",
    },
    "VALKEY_IMAGE": {
        "marker": "LATTICEVALE_VALKEY_IMAGE_AUTO",
        "desired": "valkey/valkey:8-alpine",
        "legacy": {"valkey/valkey:8-alpine"},
        "label": "SearXNG Valkey",
        "policy": "compatible-major-8",
    },
}


def run(cmd: list[str], *, cwd: Path | None = None, timeout: int = 120, check: bool = True) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    if cmd and cmd[0] == "docker":
        for key in ("DOCKER_CONTEXT", "DOCKER_TLS", "DOCKER_TLS_VERIFY", "DOCKER_CERT_PATH", "DOCKER_API_VERSION"):
            env.pop(key, None)
        env["DOCKER_HOST"] = "unix:///var/run/docker.sock"
    return subprocess.run(cmd, cwd=cwd, text=True, capture_output=True, timeout=timeout, check=check, env=env)


def env_lines(path: Path) -> list[str]:
    if not path.exists():
        return []
    return path.read_text(encoding="utf-8").splitlines()


def get_env(lines: list[str], key: str) -> str:
    prefix = key + "="
    for line in lines:
        if line.startswith(prefix):
            return line[len(prefix):]
    return ""


def set_env(lines: list[str], key: str, value: str) -> list[str]:
    prefix = key + "="
    out: list[str] = []
    wrote = False
    for line in lines:
        if line.startswith(prefix):
            if not wrote:
                out.append(prefix + value)
                wrote = True
            continue
        out.append(line)
    if not wrote:
        out.append(prefix + value)
    return out


def atomic_write(path: Path, text: str, mode: int = 0o600) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=path.name + ".tmp.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp_name, mode)
        os.replace(tmp_name, path)
    finally:
        try:
            os.unlink(tmp_name)
        except FileNotFoundError:
            pass


def reconcile_value(lines: list[str], key: str, spec: dict[str, object], *, refresh: bool, fresh: bool) -> tuple[list[str], dict[str, object]]:
    marker = str(spec["marker"])
    desired = str(spec["desired"])
    legacy = set(spec["legacy"])
    current = get_env(lines, key)
    prior_auto = get_env(lines, marker)
    installer_owned = (not current) or (bool(prior_auto) and current == prior_auto) or (not prior_auto and current in legacy) or current == desired
    changed = False

    if fresh or not current:
        current = desired
        lines = set_env(lines, key, current)
        lines = set_env(lines, marker, current)
        installer_owned = True
        changed = True
    elif refresh and installer_owned:
        if current != desired:
            changed = True
        current = desired
        lines = set_env(lines, key, current)
        lines = set_env(lines, marker, current)
    elif installer_owned:
        # Preserve the current automatic value between refresh windows while keeping
        # ownership provable for the next due refresh.
        lines = set_env(lines, marker, current)
    elif not prior_auto:
        # Record the comparison point without claiming ownership of the custom value.
        lines = set_env(lines, marker, desired)

    return lines, {
        "key": key,
        "label": spec["label"],
        "policy": spec["policy"],
        "value": current,
        "desired": desired,
        "installerOwned": installer_owned,
        "changed": changed,
    }


def stable_tag_key(tag: str) -> tuple[int, int, int]:
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", tag)
    if not m:
        raise ValueError(tag)
    return tuple(int(x) for x in m.groups())


def latest_honcho_stable_tag(origin: str) -> str:
    cp = run(["git", "ls-remote", "--tags", "--refs", origin], timeout=90)
    tags: dict[str, str] = {}
    for raw in cp.stdout.splitlines():
        if not raw.strip():
            continue
        parts = raw.split()
        if len(parts) != 2 or not parts[1].startswith("refs/tags/"):
            raise RuntimeError("Malformed Honcho remote tag response")
        tag = parts[1][len("refs/tags/"):]
        try:
            stable_tag_key(tag)
        except ValueError:
            continue
        sha = parts[0]
        if not re.fullmatch(r"[0-9a-f]{40}", sha) or (tag in tags and tags[tag] != sha):
            raise RuntimeError("Invalid or conflicting Honcho stable tag identity")
        tags[tag] = sha
    if not tags:
        raise RuntimeError("Honcho has no stable semantic-version tag reachable from its official origin")
    return max(tags, key=lambda tag: (stable_tag_key(tag), tag))


def reconcile_honcho(stack: Path, lines: list[str], *, refresh: bool, fresh: bool) -> tuple[list[str], dict[str, object]]:
    options_path = stack / "install-options.json"
    try:
        opts = json.loads(options_path.read_text(encoding="utf-8"))
    except Exception:
        opts = {}
    if not bool(opts.get("honcho", False)):
        return lines, {"selected": False}

    repo = stack / "vendor" / "honcho"
    prior_auto = get_env(lines, "LATTICEVALE_HONCHO_SOURCE_AUTO")
    prior_tag = get_env(lines, "LATTICEVALE_HONCHO_TAG_AUTO")
    current_commit = ""
    origin = "https://github.com/plastic-labs/honcho.git"
    if (repo / ".git").is_dir():
        try:
            current_commit = run(["git", "-C", str(repo), "rev-parse", "HEAD"], timeout=20).stdout.strip()
            origin = run(["git", "-C", str(repo), "remote", "get-url", "origin"], timeout=20).stdout.strip()
        except Exception as exc:
            raise RuntimeError(f"Existing Honcho checkout is invalid: {exc}") from exc

    official = origin in OFFICIAL_HONCHO_ORIGINS
    installer_owned = (not current_commit) or (official and bool(prior_auto) and current_commit == prior_auto) or (official and not prior_auto and current_commit in LEGACY_HONCHO_COMMITS)
    changed = False
    resolved_tag = prior_tag

    if fresh or not current_commit or (refresh and installer_owned):
        if not official and current_commit:
            return lines, {
                "selected": True,
                "installerOwned": False,
                "changed": False,
                "commit": current_commit,
                "tag": prior_tag or None,
                "origin": origin,
                "policy": "user-override",
            }
        resolved_tag = latest_honcho_stable_tag("https://github.com/plastic-labs/honcho.git")
        repo.parent.mkdir(parents=True, exist_ok=True)
        if not (repo / ".git").is_dir():
            if repo.exists():
                raise RuntimeError("Honcho source path exists but is not a Git checkout; refusing to overwrite it")
            repo.mkdir(parents=True)
            run(["git", "-C", str(repo), "init", "-q"], timeout=20)
            run(["git", "-C", str(repo), "remote", "add", "origin", "https://github.com/plastic-labs/honcho.git"], timeout=20)
        run(["git", "-C", str(repo), "fetch", "--force", "--depth", "1", "origin", f"refs/tags/{resolved_tag}:refs/tags/{resolved_tag}"], timeout=900)
        run(["git", "-C", str(repo), "checkout", "--force", "--detach", resolved_tag], timeout=60)
        new_commit = run(["git", "-C", str(repo), "rev-parse", "HEAD"], timeout=20).stdout.strip()
        changed = new_commit != current_commit
        current_commit = new_commit
        installer_owned = True
        lines = set_env(lines, "LATTICEVALE_HONCHO_SOURCE_AUTO", current_commit)
        lines = set_env(lines, "LATTICEVALE_HONCHO_TAG_AUTO", resolved_tag)
    elif installer_owned:
        lines = set_env(lines, "LATTICEVALE_HONCHO_SOURCE_AUTO", current_commit)
        if prior_tag:
            lines = set_env(lines, "LATTICEVALE_HONCHO_TAG_AUTO", prior_tag)

    return lines, {
        "selected": True,
        "installerOwned": installer_owned,
        "changed": changed,
        "commit": current_commit or None,
        "tag": resolved_tag or None,
        "origin": origin,
        "policy": "latest-stable-semver-tag" if installer_owned else "user-override",
    }


def desired_ollama(acceleration: str) -> dict[str, object]:
    desired = "ollama/ollama:rocm" if acceleration == "amd" else "ollama/ollama:latest"
    legacy = {"ollama/ollama:0.32.14", "ollama/ollama:0.32.14-rocm", "ollama/ollama:latest", "ollama/ollama:rocm"}
    return {
        "marker": "LATTICEVALE_OLLAMA_IMAGE_AUTO",
        "desired": desired,
        "legacy": legacy,
        "label": "Ollama",
        "policy": "stable-rocm" if acceleration == "amd" else "stable-latest",
    }


def cmd_reconcile(args: argparse.Namespace) -> int:
    stack = Path(args.stack).resolve()
    env_path = stack / ".env"
    lines = env_lines(env_path)
    if not lines:
        raise SystemExit(f"Managed upstream reconciliation requires an existing .env: {env_path}")

    decisions: list[dict[str, object]] = []
    for key, spec in CHANNELS.items():
        lines, decision = reconcile_value(lines, key, spec, refresh=args.refresh, fresh=args.fresh)
        decisions.append(decision)

    ollama_spec = desired_ollama(args.ollama_acceleration)
    lines, ollama_decision = reconcile_value(lines, "OLLAMA_IMAGE", ollama_spec, refresh=args.refresh, fresh=args.fresh)
    decisions.append(ollama_decision)

    lines, honcho = reconcile_honcho(stack, lines, refresh=args.refresh, fresh=args.fresh)
    atomic_write(env_path, "\n".join(lines) + "\n", 0o600)

    print("Latest-supported managed-upstream policy:")
    for d in decisions:
        state = "managed" if d["installerOwned"] else "custom-preserved"
        suffix = "; advanced" if d["changed"] else ""
        print(f"  {d['label']}: {d['value']} ({d['policy']}; {state}{suffix})")
    if honcho.get("selected"):
        state = "managed" if honcho.get("installerOwned") else "custom-preserved"
        print(f"  Honcho: {honcho.get('tag') or honcho.get('commit') or 'unknown'} ({honcho.get('policy')}; {state})")
    return 0


def inspect_image(ref: str) -> dict[str, object] | None:
    if not ref:
        return None
    try:
        cp = run(["docker", "image", "inspect", ref], timeout=30)
        data = json.loads(cp.stdout)
        if not isinstance(data, list) or not data:
            return None
        obj = data[0]
        return {
            "declaredRef": ref,
            "imageId": obj.get("Id"),
            "repoDigests": obj.get("RepoDigests") or [],
            "created": obj.get("Created"),
        }
    except Exception:
        return {"declaredRef": ref, "unavailable": True}


def inspect_hermes_container(stack: Path, declared: object) -> dict[str, object]:
    """Record actual container identity separately from the mutable declared tag.

    This is an observation, not proof of health, upstream source, or rollback safety.
    Never record arbitrary container labels, environment, or custom image names here.
    """
    cmd = ["docker", "container", "inspect", "hermes-agent"]
    def observation():
        rows = json.loads(run(cmd, timeout=20).stdout)
        if not isinstance(rows, list) or len(rows) != 1:
            raise ValueError("ambiguous container observation")
        row = rows[0]; labels = row["Config"]["Labels"]
        return [row["Id"], row["Image"], row["State"]["Running"], labels.get("com.docker.compose.project"),
                labels.get("com.docker.compose.project.working_dir"), labels.get("com.docker.compose.service"),
                row.get("ImageManifestDescriptor")]
    unknown = {"available": False}
    try:
        raw = observation()
        container, image, running, project, directory, service, descriptor = raw
        if (not isinstance(container, str) or not re.fullmatch(r"[0-9a-f]{64}", container)
                or not isinstance(image, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", image)
                or type(running) is not bool or project != "hermesstack" or service != "hermes"
                or not isinstance(directory, str) or not directory
                or Path(directory).resolve() != stack.resolve()):
            return unknown
        data = json.loads(run(["docker", "image", "inspect", image], timeout=30).stdout)
        if not isinstance(data, list) or len(data) != 1 or not isinstance(data[0], dict):
            return unknown
        obj = data[0]
        if obj.get("Id") != image or observation() != raw:
            return unknown
        config = obj.get("Config") or {}
        labels = config.get("Labels") or {} if isinstance(config, dict) else {}
        rev = labels.get("org.opencontainers.image.revision") if isinstance(labels, dict) else None
        revision = rev if isinstance(rev, str) and re.fullmatch(r"[0-9a-f]{40}", rev) else None
        digests = obj.get("RepoDigests")
        digest_values = sorted({m.group(1) for value in digests if isinstance(value, str)
                                if (m := re.fullmatch(r"[A-Za-z0-9._:/-]+@(sha256:[0-9a-f]{64})", value))}) if isinstance(digests, list) else []
        declared_id = declared.get("imageId") if isinstance(declared, dict) else None
        relation, _ = compare_container_image({"Image": image, "ImageManifestDescriptor": descriptor}, declared_id, lambda argv: run(argv, cwd=stack, timeout=10, check=False))
        matches = {"ALIGNED": True, "MISMATCH": False, "UNVERIFIED": None}[relation]
        return {"available": True, "containerId": container, "imageId": image,
                "running": running, "matchesDeclaredImage": matches,
                "repoDigestValues": digest_values, "revisionLabel": revision}
    except (OSError, RuntimeError, ValueError, TypeError, KeyError, AttributeError, subprocess.SubprocessError):
        return unknown


def git_value(repo: Path, args: list[str]) -> str | None:
    try:
        value = run(["git", "-C", str(repo), *args], timeout=20).stdout.strip()
        return value or None
    except Exception:
        return None


HONCHO_IMAGE = "hermes-honcho:local"
HONCHO_SERVICES = ("honcho-api", "honcho-deriver")
IMAGE_ID = re.compile(r"sha256:[0-9a-f]{64}")


def managed_honcho_build_inputs(stack: Path) -> dict | None:
    """Prove the exact managed checkout and effective Compose build selection.

    Never run Git against user-owned files as root. Dirty/untracked/ignored
    build inputs, noncanonical context, custom image/build parameters and
    unknown ownership cannot be used to establish a managed build receipt.
    """
    try:
        uid = stack.stat().st_uid
        if uid == 0 or uid != os.geteuid():
            return None
        env = stack / ".env"
        repo = stack / "vendor/honcho"
        if (env.is_symlink() or env.stat().st_uid != uid or repo.resolve() != repo or
                (repo / ".git").is_symlink() or repo.stat().st_uid != uid or
                (repo / ".git").stat().st_uid != uid):
            return None
        lines = env_lines(env)
        commit = git_value(repo, ["rev-parse", "HEAD"])
        if (not commit or not re.fullmatch(r"[0-9a-f]{40}", commit) or
                commit != get_env(lines, "LATTICEVALE_HONCHO_SOURCE_AUTO") or
                git_value(repo, ["remote", "get-url", "origin"]) not in OFFICIAL_HONCHO_ORIGINS):
            return None
        tag = get_env(lines, "LATTICEVALE_HONCHO_TAG_AUTO")
        if not re.fullmatch(r"v?\d+\.\d+\.\d+", tag) or git_value(repo, ["rev-parse", "refs/tags/" + tag + "^{commit}"]) != commit:
            return None
        status = run(["git", "-C", str(repo), "status", "--porcelain=v1", "--untracked-files=all", "--ignored=matching"], timeout=30).stdout
        if status.strip():
            return None
        model = json.loads(run(["docker", "compose", "config", "--format", "json"], cwd=stack, timeout=30).stdout)
        if model.get("name") != "hermesstack":
            return None
        services = model["services"]
        if any(services[n].get("image") != HONCHO_IMAGE for n in HONCHO_SERVICES):
            return None
        build = services["honcho-api"].get("build")
        if (not isinstance(build, dict) or set(build) - {"context", "dockerfile"} or
                Path(build.get("context", "")).resolve() != repo or build.get("dockerfile", "Dockerfile") != "Dockerfile" or
                services["honcho-deriver"].get("build")):
            return None
        return {"commit": commit, "tag": tag, "buildModelSha256": hashlib.sha256(json.dumps(build, sort_keys=True, separators=(",", ":")).encode()).hexdigest()}
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, AttributeError, subprocess.SubprocessError):
        return None


def honcho_build_receipt_path(stack: Path) -> Path:
    parent = stack / "data/latticevale"
    if parent.resolve() != parent or not parent.is_dir() or parent.stat().st_uid != stack.stat().st_uid:
        raise ValueError("unsafe build receipt directory")
    path = parent / "honcho-build-receipt.json"
    if path.is_symlink() or (path.exists() and (not path.is_file() or path.stat().st_uid != stack.stat().st_uid)):
        raise ValueError("unsafe build receipt")
    return path


def honcho_compose(stack: Path, args: list[str], timeout: int) -> None:
    env = os.environ.copy()
    for key in ("DOCKER_CONTEXT", "DOCKER_TLS", "DOCKER_TLS_VERIFY", "DOCKER_CERT_PATH", "DOCKER_API_VERSION"):
        env.pop(key, None)
    env["DOCKER_HOST"] = "unix:///var/run/docker.sock"
    subprocess.run(["docker", "compose", *args], cwd=stack, check=True, timeout=timeout, env=env)


def honcho_tag_image_id(stack: Path) -> str:
    value = run(["docker", "image", "inspect", HONCHO_IMAGE, "--format", "{{.Id}}"], cwd=stack, timeout=20).stdout.strip()
    if not IMAGE_ID.fullmatch(value):
        raise ValueError("Honcho tag identity unavailable")
    return value


def cmd_build_honcho(args: argparse.Namespace) -> int:
    stack = Path(args.stack).resolve()
    if os.geteuid() == 0 or stack.stat().st_uid != os.geteuid():
        raise RuntimeError("Honcho build must run as stack owner")
    before = managed_honcho_build_inputs(stack)
    if args.require_owned and before is None:
        print("Honcho build deferred: managed source/context ownership is unverified.")
        return 2
    try:
        receipt = honcho_build_receipt_path(stack)
        # Invalidate stale evidence before a build can move the tag. A failed
        # or interrupted build never authorizes replacement with an old receipt.
        receipt.unlink(missing_ok=True)
    except (OSError, ValueError):
        if args.require_owned:
            print("Honcho build deferred: safe managed receipt location unavailable.")
            return 2
        receipt = None
    command = ["build"] + (["--pull"] if args.pull else []) + ["honcho-api"]
    # Inherit the existing installer console; do not buffer a long build.
    honcho_compose(stack, command, 3600)
    after = managed_honcho_build_inputs(stack)
    if receipt is not None and before is not None and before == after:
        try:
            image = honcho_tag_image_id(stack)
            if managed_honcho_build_inputs(stack) == before and honcho_tag_image_id(stack) == image:
                atomic_write(receipt, json.dumps({"schema": 1, **before, "imageId": image}, sort_keys=True) + "\n")
                print("Honcho managed build receipt: exact source commit and observed built image ID recorded.")
                return 0
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
            pass
    print("Honcho build completed; source/build provenance is unverified (custom or changed inputs preserved).")
    return 2 if args.require_owned else 0


def honcho_runtime_images(stack: Path, services=HONCHO_SERVICES, *, tag: str | None = None) -> dict:
    rows = json.loads(run(["docker", "container", "inspect", *("hermes-" + name for name in services)], cwd=stack, timeout=20).stdout)
    if not isinstance(rows, list) or len(rows) != len(services):
        raise ValueError("ambiguous Honcho container identity")
    out = {}
    tag = tag if tag is not None else honcho_tag_image_id(stack)
    for row in rows:
        cfg = row["Config"]
        labels = cfg["Labels"]
        service = labels.get("com.docker.compose.service")
        workdir = labels.get("com.docker.compose.project.working_dir")
        if (service not in services or service in out or
                labels.get("com.docker.compose.project") != "hermesstack" or not workdir or
                Path(workdir).resolve() != stack or cfg.get("Image") != HONCHO_IMAGE or
                row.get("Name") != "/hermes-" + service or row["State"].get("Running") is not True or
                not IMAGE_ID.fullmatch(row["Image"]) or not re.fullmatch(r"[0-9a-f]{64}", row["Id"])):
            raise ValueError("Honcho live ownership or identity unverified")
        out[service] = (row["Id"], row["Image"], compare_container_image(row, tag, lambda argv: run(argv, cwd=stack, timeout=10, check=False))[0])
    return out


def honcho_runtime_plan(stack: Path) -> tuple[int, str, dict | None]:
    """0 aligned, 10 proven tag for replacement, 11 legacy mismatch/review, 2 deferred."""
    try:
        inputs = managed_honcho_build_inputs(stack)
        if inputs is None:
            return 2, "managed source/build ownership unverified; preserving existing images", None
        tag = honcho_tag_image_id(stack)
        rows = honcho_runtime_images(stack, tag=tag)
        if honcho_tag_image_id(stack) != tag:
            return 2, "local Honcho tag changed during observation", None
        path = honcho_build_receipt_path(stack)
        receipt = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
        expected = {"schema": 1, **inputs, "imageId": tag}
        if any(value[2] == "UNVERIFIED" for value in rows.values()):
            return 2, "platform image identity unavailable; preserving existing images", None
        if all(value[2] == "ALIGNED" for value in rows.values()):
            return 0, "running Honcho image identity matches local tag" + (" and managed build receipt" if receipt == expected else " (build provenance not established)"), None
        if receipt == expected:
            return 10, "verified current managed build differs from owned running containers", {"inputs": inputs, "tag": tag, "rows": rows}
        return 11, "legacy image mismatch: clean managed checkout verified, but neither existing image has verified build provenance", None
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError, subprocess.SubprocessError):
        return 2, "image identity/build receipt unavailable; preserving existing images", None


def reconcile_honcho_replacement_resources(stack: Path) -> None:
    options = json.loads((stack / "install-options.json").read_text(encoding="utf-8"))
    if not isinstance(options, dict):
        raise ValueError("managed installation options unavailable")
    if options.get("containerResourceLimits") is True:
        # Existing controller owns donor selection, replacement journals and
        # exact live-limit verification; never recalculate or write limits here.
        subprocess.run(["python3", "-B", "resource-burst-controller.py", "--reconcile-static", "--stack", str(stack)], cwd=stack, timeout=120, check=True)
        subprocess.run(["python3", "-B", "resource-burst-controller.py", "--verify", "--stack", str(stack)], cwd=stack, timeout=60, check=True)


def cmd_honcho_runtime(args: argparse.Namespace) -> int:
    stack = Path(args.stack).resolve()
    rc, reason, plan = honcho_runtime_plan(stack)
    print("Managed Honcho runtime: " + reason, flush=True)
    if not args.apply or rc != 10:
        return rc
    # Confirm identical observations immediately before the scoped Compose action.
    again, _, checked = honcho_runtime_plan(stack)
    if again != 10 or checked != plan:
        print("Honcho replacement deferred: build or live container identity changed.")
        return 2
    # Preserve Compose's API-before-deriver health dependency without allowing
    # implicit database/cache recreation. The installer reconciles the resource
    # controller after any partial or complete replacement.
    class ReplacementError(RuntimeError):
        """Bounded diagnostic text owned by this routine (never raw Docker output)."""

    stage = "initial identity verification"
    expected_rows = dict(plan["rows"])
    expected_receipt = {"schema": 1, **plan["inputs"], "imageId": plan["tag"]}

    def verify_inputs():
        receipt = json.loads(honcho_build_receipt_path(stack).read_text(encoding="utf-8"))
        if (managed_honcho_build_inputs(stack) != plan["inputs"] or
                honcho_tag_image_id(stack) != plan["tag"] or receipt != expected_receipt):
            raise ReplacementError("managed source, tag or build receipt changed")

    try:
        command = ["up", "-d", "--pull", "never", "--no-build", "--no-deps", "--force-recreate"]
        for service in HONCHO_SERVICES:
            stage = service + " identity verification"
            verify_inputs()
            if honcho_runtime_images(stack, tag=plan["tag"]) != expected_rows:
                raise ReplacementError("owned container identity changed before scoped action")
            old_id, old_image, relation = expected_rows[service]
            if relation != "ALIGNED":
                if relation != "MISMATCH":
                    raise ReplacementError("platform image identity unavailable")
                stage = service + " forced recreation"
                # Compose may retain a container even when the mutable tag has
                # changed. Force recreation only for the verified stale service.
                honcho_compose(stack, [*command, service], 240)
                stage = service + " resource recovery"
                reconcile_honcho_replacement_resources(stack)
                stage = service + " replacement identity verification"
                rows = honcho_runtime_images(stack, tag=plan["tag"])
                new_id, new_image, relation = rows[service]
                if new_id == old_id or relation != "ALIGNED":
                    raise ReplacementError("Compose did not replace the stale container with the intended image")
                expected_rows[service] = rows[service]
                if rows != expected_rows:
                    raise ReplacementError("another Honcho container changed during scoped replacement")
            else:
                print(f"Managed Honcho {service}: intended image already running; preserving container.", flush=True)
            if service == "honcho-api":
                stage = "Honcho API health verification"
                deadline = time.monotonic() + 90
                while time.monotonic() < deadline:
                    api = honcho_runtime_images(stack, ("honcho-api",), tag=plan["tag"])["honcho-api"]
                    if api != expected_rows[service] or api[2] != "ALIGNED":
                        raise ReplacementError("Honcho API identity changed during health verification")
                    health = run(["docker", "container", "inspect", api[0], "--format", "{{.State.Health.Status}}"], cwd=stack, timeout=10).stdout.strip()
                    if health == "healthy":
                        break
                    time.sleep(2)
                else:
                    raise ReplacementError("Honcho API did not become healthy")
        stage = "final source and container identity verification"
        verify_inputs()
        rc, reason, _ = honcho_runtime_plan(stack)
        print("Managed Honcho runtime after scoped replacement: " + reason, flush=True)
        if rc != 0 or honcho_runtime_images(stack, tag=plan["tag"]) != expected_rows:
            raise ReplacementError("final containers do not match the verified replacement plan")
        return 10
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError) as exc:
        # Never print arbitrary command arguments, stderr, config or environment.
        # Preserve the actionable stage and controlled failure reason/exit status.
        detail = str(exc) if isinstance(exc, ReplacementError) else type(exc).__name__
        if isinstance(exc, subprocess.CalledProcessError):
            detail += f" (exit {exc.returncode})"
        print(f"WARNING: Scoped Honcho replacement incomplete or not verified: {stage}: {detail}; preserve data and run normal repair; resource recovery required.", flush=True)
        return 1


SCOPED_SEARCH_IMAGES = {"VALKEY_IMAGE": "searxng-valkey", "SEARXNG_IMAGE": "searxng"}


def scoped_search_model(stack: Path, key: str) -> tuple[str, str] | None:
    # Existing managed channel, selected feature, no custom effective build or
    # container-name override. Never substitute a custom image or source.
    if stack.stat().st_uid != os.geteuid() or os.geteuid() == 0:
        raise ValueError("scoped updates must run as the stack owner")
    opts = json.loads((stack / "install-options.json").read_text(encoding="utf-8"))
    if opts.get("searxng") is not True:
        return None
    lines = env_lines(stack / ".env")
    ref = CHANNELS[key]["desired"]
    if get_env(lines, key) != ref or get_env(lines, CHANNELS[key]["marker"]) != ref:
        return None
    service = SCOPED_SEARCH_IMAGES[key]
    model = json.loads(run(["docker", "compose", "config", "--format", "json"], cwd=stack, timeout=30).stdout)
    if model.get("name") != "hermesstack":
        raise ValueError("unexpected Compose project")
    row = model["services"].get(service, {})
    if row.get("image") != ref or row.get("build") or row.get("container_name") != "hermes-" + service:
        return None
    return service, ref


def scoped_search_container(stack: Path, service: str, ref: str) -> dict | None:
    p = run(["docker", "container", "inspect", "hermes-" + service], cwd=stack, timeout=20, check=False)
    if p.returncode:
        if re.search(r"(?im)\bno such (?:container|object):", p.stderr):
            return None
        raise ValueError("container inspection unavailable")
    rows = json.loads(p.stdout)
    if not isinstance(rows, list) or len(rows) != 1:
        raise ValueError("ambiguous container")
    row = rows[0]; cfg = row["Config"]; labels = cfg["Labels"] or {}
    if (row.get("Name") != "/hermes-" + service or cfg.get("Image") != ref or
            labels.get("com.docker.compose.project") != "hermesstack" or
            labels.get("com.docker.compose.service") != service or
            not labels.get("com.docker.compose.project.working_dir") or
            Path(labels["com.docker.compose.project.working_dir"]).resolve() != stack or
            not IMAGE_ID.fullmatch(row["Image"]) or not re.fullmatch(r"[0-9a-f]{64}", row["Id"])):
        raise ValueError("container ownership or identity unavailable")
    return row


def scoped_search_local_image(stack: Path, ref: str) -> tuple[str, list[str]] | None:
    p = run(["docker", "image", "inspect", ref, "--format", "{{json .Id}}\n{{json .RepoDigests}}"], cwd=stack, timeout=20, check=False)
    if p.returncode:
        if re.search(r"(?im)\bno such (?:image|object):", p.stderr):
            return None
        raise ValueError("local image inspection unavailable")
    image, digests = map(json.loads, p.stdout.splitlines())
    if not IMAGE_ID.fullmatch(image) or not isinstance(digests, list) or not all(isinstance(d, str) for d in digests):
        raise ValueError("invalid image inspection")
    return image, digests


def cmd_search_images(args: argparse.Namespace) -> int:
    stack = Path(args.stack).resolve()
    keys = args.keys.split(",")
    if not keys or len(set(keys)) != len(keys) or any(k not in SCOPED_SEARCH_IMAGES for k in keys):
        return 2
    for key in SCOPED_SEARCH_IMAGES:  # cache before search frontend
        if key not in keys:
            continue
        phase = "ownership"
        try:
            model = scoped_search_model(stack, key)
            if model is None:
                print(f"Scoped search image {key}: preserved (not selected or custom channel/build)", flush=True)
                continue
            service, ref = model
            old = scoped_search_container(stack, service, ref)
            local = scoped_search_local_image(stack, ref)
            if args.phase == "pull":
                phase = "registry availability"
                registry = run(["docker", "buildx", "imagetools", "inspect", ref], cwd=stack, timeout=40, check=False)
                match = re.search(r"^Digest:\s*(sha256:[0-9a-f]{64})\s*$", registry.stdout, re.MULTILINE)
                if registry.returncode or not match:
                    raise ValueError("registry verification unavailable")
                digest = match.group(1)
                if local and any(d.rsplit("@", 1)[-1] == digest for d in local[1]):
                    print(f"Scoped search image {key}: local registry digest current; no pull", flush=True)
                    continue
                phase = "targeted pull"
                fresh = scoped_search_container(stack, service, ref)
                if scoped_search_model(stack, key) != model or (fresh or {}).get("Id") != (old or {}).get("Id"):
                    raise ValueError("ownership changed before pull")
                honcho_compose(stack, ["pull", service], 3600)
                local = scoped_search_local_image(stack, ref)
                if not local or not any(d.rsplit("@", 1)[-1] == digest for d in local[1]):
                    raise ValueError("pulled tag does not match observed registry digest")
                print(f"Scoped search image {key}: verified targeted pull", flush=True)
            else:
                phase = "replacement identity"
                if not local or not old:
                    raise ValueError("expected infrastructure not started")
                relation, _ = compare_container_image(old, local[0], lambda argv: run(argv, cwd=stack, timeout=10, check=False))
                if relation == "UNVERIFIED":
                    raise ValueError("platform image identity unavailable")
                if relation == "ALIGNED":
                    print(f"Scoped search image {key}: runtime image current; no recreation", flush=True)
                    continue
                fresh = scoped_search_container(stack, service, ref)
                if (scoped_search_model(stack, key) != model or not fresh or fresh["Id"] != old["Id"] or
                        scoped_search_local_image(stack, ref) != local):
                    raise ValueError("replacement inputs changed")
                phase = "scoped replacement"
                honcho_compose(stack, ["up", "-d", "--pull", "never", "--no-build", "--no-deps", "--force-recreate", service], 240)
                new = scoped_search_container(stack, service, ref)
                if not new or new["Id"] == old["Id"] or compare_container_image(new, local[0], lambda argv: run(argv, cwd=stack, timeout=10, check=False))[0] != "ALIGNED" or new["State"].get("Running") is not True:
                    raise ValueError("replacement identity did not converge")
                print(f"Scoped search image {key}: runtime replacement identity verified", flush=True)
        except (OSError, ValueError, RuntimeError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as exc:
            print(f"Scoped search image {key}: {phase} failed ({type(exc).__name__}); normal repair remains resumable", flush=True)
            return 1
    return 0


QMD_IMAGE = "hermes-qmd:local"
QMD_SERVICES = ("qmd", "qmd-indexer")
# Exact audited Dockerfile; custom Dockerfiles remain outside receipt-backed
# automatic replacement. Update this digest when the managed recipe changes.
QMD_DOCKERFILE_SHA256 = "2acd3e53aacd69ace3b75e1d42772d019d6b8a1a9aad8abe902ba6c7ad9a7482"


def managed_qmd_build_inputs(stack: Path) -> dict | None:
    try:
        if os.geteuid() == 0 or stack.stat().st_uid != os.geteuid():
            return None
        opts = json.loads((stack / "install-options.json").read_text(encoding="utf-8"))
        if opts.get("qmd") is not True or any((stack / n).exists() or (stack / n).is_symlink() for n in ("compose.override.yaml", "compose.override.yml")):
            return None
        env = stack / ".env"; recipe = stack / "Dockerfile.qmd"
        context_policy = stack / "Dockerfile.qmd.dockerignore"
        if any(p.is_symlink() or not p.is_file() or p.stat().st_uid != os.geteuid() for p in (env, recipe, context_policy)):
            return None
        if hashlib.sha256(context_policy.read_bytes()).hexdigest() != "a8a534f7b2dc9376400aecd90f075da4fa86319a92af588a2aaf7bf6c8b6dd15":
            return None
        lines = env_lines(env)
        version = get_env(lines, "QMD_VERSION")
        if version != "latest" or get_env(lines, "LATTICEVALE_QMD_VERSION_AUTO") != version:
            return None
        digest = hashlib.sha256(recipe.read_bytes()).hexdigest()
        if digest != QMD_DOCKERFILE_SHA256:
            return None
        model = json.loads(run(["docker", "compose", "config", "--format", "json"], cwd=stack, timeout=20).stdout)
        if model.get("name") != "hermesstack":
            return None
        services = model["services"]
        if any(services[n].get("image") != QMD_IMAGE or services[n].get("container_name") != "hermes-"+n for n in QMD_SERVICES):
            return None
        build = services["qmd"].get("build")
        if (not isinstance(build, dict) or set(build) - {"context", "dockerfile", "args"} or
                Path(build.get("context", "")).resolve() != stack or build.get("dockerfile") != "Dockerfile.qmd" or
                build.get("args") != {"QMD_VERSION":version} or services["qmd-indexer"].get("build")):
            return None
        # Validate effective mounts too, not just historical container labels.
        for name in QMD_SERVICES:
            volumes = {v.get("target"):v for v in services[name].get("volumes", []) if isinstance(v, dict)}
            for target, source in (("/home/node/.config/qmd", "data/qmd/config"), ("/home/node/.cache/qmd", "data/qmd/cache")):
                volume = volumes.get(target, {})
                path = stack / source
                if (path.resolve() != path or not path.is_dir() or path.stat().st_uid != os.geteuid() or
                    volume.get("type") != "bind" or Path(volume.get("source", "")).resolve() != path or volume.get("read_only") is True):
                    return None
            vault = volumes.get("/vault", {})
            if vault.get("type") != "bind" or vault.get("read_only") is not True:
                return None
            if name == "qmd-indexer":
                script = volumes.get("/usr/local/bin/qmd-index-cycle", {})
                if script.get("type") != "bind" or Path(script.get("source", "")).resolve() != stack / "qmd-index-cycle.sh" or script.get("read_only") is not True:
                    return None
        return {"recipeSha256":digest, "buildModelSha256":hashlib.sha256(json.dumps(build,sort_keys=True,separators=(",", ":")).encode()).hexdigest(), "channel":version}
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError, subprocess.SubprocessError):
        return None


def qmd_receipt_path(stack: Path) -> Path:
    # Reuse the exact parent ownership contract without adopting the Honcho file.
    parent = stack / "data/latticevale"
    if parent.resolve() != parent or not parent.is_dir() or parent.stat().st_uid != stack.stat().st_uid:
        raise ValueError("unsafe QMD receipt directory")
    path = parent / "qmd-build-receipt.json"
    if path.is_symlink() or (path.exists() and (not path.is_file() or path.stat().st_uid != stack.stat().st_uid)):
        raise ValueError("unsafe QMD receipt")
    return path


def qmd_tag_image_id(stack: Path) -> str:
    value = run(["docker", "image", "inspect", QMD_IMAGE, "--format", "{{.Id}}"], cwd=stack, timeout=20).stdout.strip()
    if not IMAGE_ID.fullmatch(value):
        raise ValueError("QMD image identity unavailable")
    return value


def qmd_stable_version() -> str:
    request = Request("https://registry.npmjs.org/@tobilu%2Fqmd/latest", headers={"User-Agent":"LatticeVale-managed-build/14.7.3"})
    with urlopen(request, timeout=20) as response:
        value = json.loads(response.read(2*1024*1024+1))
    version = value.get("version") if isinstance(value,dict) else None
    if not isinstance(version,str) or not re.fullmatch(r"\d+\.\d+\.\d+",version):
        raise ValueError("QMD stable version unavailable")
    return version


def qmd_built_version(stack: Path, image: str) -> str:
    # The build probe has no network or mounts and uses the exact image ID.
    value = run(["docker","run","--rm","--pull","never","--network","none","--entrypoint","qmd",image,"--version"],cwd=stack,timeout=30).stdout
    match = re.search(r"(?m)^qmd\s+(\d+\.\d+\.\d+)(?:\s|$)",value)
    if not match:
        raise ValueError("built QMD version unavailable")
    return match.group(1)


def valid_qmd_receipt(receipt, inputs, tag) -> bool:
    if not isinstance(receipt,dict):
        return False
    version = receipt.get("resolvedVersion")
    return (isinstance(version,str) and bool(re.fullmatch(r"\d+\.\d+\.\d+",version)) and
            receipt == {"schema":1, **inputs, "imageId":tag,"resolvedVersion":version})


def cmd_build_qmd(args: argparse.Namespace) -> int:
    stack = Path(args.stack).resolve()
    if os.geteuid() == 0 or stack.stat().st_uid != os.geteuid():
        return 2
    before = managed_qmd_build_inputs(stack)
    if args.require_owned and before is None:
        print("QMD build deferred: exact managed build or mount ownership unavailable")
        return 2
    version = None
    if before is not None:
        try:
            version = qmd_stable_version()
        except (OSError, ValueError, TypeError, RuntimeError):
            print("QMD managed stable version unavailable; refusing an unverified latest build")
            return 2
    try:
        receipt = qmd_receipt_path(stack)
        receipt.unlink(missing_ok=True)
    except (OSError, ValueError):
        if args.require_owned:
            return 2
        receipt = None
    command = ["build"] + (["--pull"] if args.pull else [])
    # An exact version prevents a cached npm install for a floating 'latest'
    # build argument from masquerading as the newly available stable release.
    if version:
        command += ["--build-arg", "QMD_VERSION="+version]
    honcho_compose(stack, command+["qmd"], 3600)
    if before is not None and receipt is not None and managed_qmd_build_inputs(stack) == before:
        try:
            image = qmd_tag_image_id(stack)
            if qmd_built_version(stack,image) == version and managed_qmd_build_inputs(stack) == before and qmd_tag_image_id(stack) == image:
                atomic_write(receipt, json.dumps({"schema":1, **before, "imageId":image,"resolvedVersion":version},sort_keys=True)+"\n")
                print("QMD managed build receipt recorded (recipe, effective build and image identity; not npm signature verification)")
                return 0
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
            pass
    print("QMD build completed; managed build provenance not established")
    return 2 if args.require_owned else 0


def qmd_runtime_rows(stack: Path, *, tag: str | None = None) -> dict:
    rows = {}
    tag = tag if tag is not None else qmd_tag_image_id(stack)
    for service in QMD_SERVICES:
        row = scoped_search_container(stack, service, QMD_IMAGE)
        if not row or row["State"].get("Running") is not True:
            raise ValueError("owned QMD runtime unavailable")
        mounts = {v.get("Destination"):v for v in row.get("Mounts", [])}
        for target, source in (("/home/node/.config/qmd","data/qmd/config"),("/home/node/.cache/qmd","data/qmd/cache")):
            mount = mounts.get(target, {})
            if (mount.get("Type") != "bind" or Path(mount.get("Source", "")).resolve() != stack / source or mount.get("RW") is not True):
                raise ValueError("QMD persistent mount differs")
        vault = mounts.get("/vault", {})
        if vault.get("Type") != "bind" or vault.get("RW") is not False:
            raise ValueError("QMD vault mount differs")
        if service == "qmd-indexer":
            script = mounts.get("/usr/local/bin/qmd-index-cycle", {})
            if script.get("Type") != "bind" or Path(script.get("Source", "")).resolve() != stack / "qmd-index-cycle.sh" or script.get("RW") is not False:
                raise ValueError("QMD indexer script mount differs")
        rows[service] = (row["Id"], row["Image"], compare_container_image(row, tag, lambda argv: run(argv, cwd=stack, timeout=10, check=False))[0])
    return rows


def qmd_runtime_plan(stack: Path) -> tuple[int, dict | None]:
    try:
        inputs = managed_qmd_build_inputs(stack)
        if inputs is None:
            return 2, None
        tag = qmd_tag_image_id(stack); rows = qmd_runtime_rows(stack, tag=tag)
        if qmd_tag_image_id(stack) != tag:
            return 2, None
        path = qmd_receipt_path(stack)
        receipt = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
        if any(value[2] == "UNVERIFIED" for value in rows.values()):
            return 2, None
        if all(value[2] == "ALIGNED" for value in rows.values()):
            return 0, None
        if not valid_qmd_receipt(receipt, inputs, tag):
            return 11, None
        return 10, {"inputs":inputs,"tag":tag,"rows":rows,"receipt":receipt}
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError, subprocess.SubprocessError):
        return 2, None


def cmd_qmd_runtime(args: argparse.Namespace) -> int:
    stack = Path(args.stack).resolve()
    rc, plan = qmd_runtime_plan(stack)
    print("Managed QMD runtime: " + {0:"both image identities align (runtime indexing and build provenance separate)",2:"ownership or observations unavailable; preserved",11:"legacy mismatch without verified build receipt; review required",10:"receipt-backed local build differs from owned runtime"}[rc])
    if rc != 10 or not args.apply:
        return rc
    if qmd_runtime_plan(stack) != (10, plan):
        return 2
    expected = dict(plan["rows"])
    expected_receipt = plan["receipt"]
    def verify_receipt():
        if json.loads(qmd_receipt_path(stack).read_text(encoding="utf-8")) != expected_receipt:
            raise ValueError("QMD build receipt changed")
    try:
        # Server first, health before the indexer. Never replace a database/cache
        # dependency or move index files. Recheck unchanged services and tag.
        for service in QMD_SERVICES:
            verify_receipt()
            if managed_qmd_build_inputs(stack) != plan["inputs"] or qmd_tag_image_id(stack) != plan["tag"] or qmd_runtime_rows(stack, tag=plan["tag"]) != expected:
                raise ValueError("QMD replacement observations changed")
            old_id, old_image, relation = expected[service]
            if relation != "ALIGNED":
                if relation != "MISMATCH":
                    raise ValueError("platform image identity unavailable")
                honcho_compose(stack,["up","-d","--pull","never","--no-build","--no-deps","--force-recreate",service],240)
                reconcile_honcho_replacement_resources(stack)
                observed = qmd_runtime_rows(stack, tag=plan["tag"])
                new_id, new_image, relation = observed[service]
                if new_id == old_id or relation != "ALIGNED":
                    raise ValueError("QMD replacement identity failed")
                expected[service] = observed[service]
                if observed != expected:
                    raise ValueError("unrelated QMD identity changed")
            if service == "qmd":
                deadline = time.monotonic() + 90
                while time.monotonic() < deadline:
                    health = run(["docker","container","inspect",expected[service][0],"--format","{{.State.Health.Status}}"],cwd=stack,timeout=10).stdout.strip()
                    if health == "healthy":
                        break
                    time.sleep(2)
                else:
                    raise ValueError("QMD server readiness failed")
        verify_receipt()
        if qmd_runtime_plan(stack)[0] != 0 or qmd_runtime_rows(stack, tag=plan["tag"]) != expected:
            raise ValueError("QMD final alignment failed")
        print("Managed QMD runtime: receipt-backed image convergence verified; indexing completion remains separate")
        return 10
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError):
        print("WARNING: QMD scoped replacement incomplete; preserve index and verify resource recovery")
        return 1


# Live deployment observation is deliberately separate from registry currency and
# from build provenance. Never authorize replacement from a mutable local tag.
DEPLOYMENT_CHANNELS = {
    "hermes": ("HERMES_IMAGE", "nousresearch/hermes-agent:latest", None),
    "synapse": ("SYNAPSE_IMAGE", "matrixdotorg/synapse:latest", "matrix"),
    "synapse-db": ("POSTGRES_IMAGE", "postgres:16-alpine", "matrix"),
    "searxng": ("SEARXNG_IMAGE", "searxng/searxng:latest", "searxng"),
    "searxng-valkey": ("VALKEY_IMAGE", "valkey/valkey:8-alpine", "searxng"),
    "qmd": (None, "hermes-qmd:local", "qmd"),
    "qmd-indexer": (None, "hermes-qmd:local", "qmd"),
    "ollama": ("OLLAMA_IMAGE", "ollama/ollama:latest", "ollama"),
    "honcho-api": (None, "hermes-honcho:local", "honcho"),
    "honcho-deriver": (None, "hermes-honcho:local", "honcho"),
    "honcho-db": ("PGVECTOR_IMAGE", "pgvector/pgvector:pg15", "honcho"),
    "honcho-redis": ("REDIS_IMAGE", "redis:8-alpine", "honcho"),
}


def deployment_inventory(stack: Path, opts: dict, *, budget: float = 25) -> dict:
    """Read-only, bounded local image comparison; no raw image references or env output.

    An exact stack/project/service/name match proves container ownership, not the
    provenance of a mutable tag. Custom effective models are outside the managed
    convergence verdict. Missing evidence is never equivalent to current.
    """
    result = {"status": "UNVERIFIED", "services": {}, "scope": "local tag/container alignment only"}
    deadline = time.monotonic() + budget
    def observe(args):
        left = deadline - time.monotonic()
        if left <= 0:
            raise TimeoutError("deployment observation budget exhausted")
        return run(args, cwd=stack, timeout=min(8, left), check=False)
    try:
        lines = env_lines(stack / ".env")
        proc = observe(["docker", "compose", "config", "--format", "json"])
        if proc.returncode:
            return result
        model = json.loads(proc.stdout)
        if model.get("name") != "hermesstack" or not isinstance(model.get("services"), dict):
            return result
        services = model["services"]
        # Explicit Compose profiles are already resolved by config. Require the
        # mandatory/selected service names too; never let a missing model look current.
        ollama_selected = (opts.get("ollamaBackend", "managed") != "windows-native" and
            (opts.get("honcho") is True or (opts.get("hermesLocalAI") is True and
             (opts.get("localTextBackend") != "directml" or
              opts.get("directmlFallbackPolicy") in ("managed", "windows-native")))))
        tags = {}
        for name, (key, default, feature) in DEPLOYMENT_CHANNELS.items():
            selected = (feature is None or (ollama_selected if feature == "ollama" else opts.get(feature) is True))
            if not selected:
                continue
            row = {"status": "UNVERIFIED"}
            result["services"][name] = row
            try:
                effective = services.get(name)
                if not isinstance(effective, dict):
                    row["reason"] = "selected service absent from effective Compose model"
                    continue
                expected_name = "hermes-agent" if name == "hermes" else "hermes-" + name
                if name == "ollama" and get_env(lines, "LATTICEVALE_OLLAMA_ACCELERATION") == "amd":
                    default = "ollama/ollama:rocm"
                ref = get_env(lines, key) or default if key else default
                marker = get_env(lines, "LATTICEVALE_" + key + "_AUTO") if key else ""
                if (effective.get("image") != ref or effective.get("container_name") != expected_name or
                        (key and ref not in (default, marker)) or (key and effective.get("build")) or
                        (stack / "compose.override.yaml").exists() or (stack / "compose.override.yml").exists()):
                    row.update(status="PRESERVED", reason="custom or unproven effective Compose selection")
                    continue
                if ref not in tags:
                    p = observe(["docker", "image", "inspect", ref, "--format", "{{.Id}}"])
                    image = p.stdout.strip()
                    tags[ref] = image if p.returncode == 0 and IMAGE_ID.fullmatch(image) else None
                local = tags[ref]
                if not local:
                    row["reason"] = "local tag identity unavailable"
                    continue
                p = observe(["docker", "container", "inspect", expected_name])
                if p.returncode:
                    row["reason"] = "container inspection unavailable"
                    continue
                rows = json.loads(p.stdout)
                if not isinstance(rows, list) or len(rows) != 1:
                    raise ValueError("ambiguous container")
                obj = rows[0]; cfg = obj["Config"]; labels = cfg["Labels"]
                if (obj.get("Name") != "/" + expected_name or cfg.get("Image") != ref or
                        labels.get("com.docker.compose.project") != "hermesstack" or
                        labels.get("com.docker.compose.service") != name or
                        not labels.get("com.docker.compose.project.working_dir") or
                        Path(labels["com.docker.compose.project.working_dir"]).resolve() != stack or
                        not IMAGE_ID.fullmatch(obj["Image"]) or not re.fullmatch(r"[0-9a-f]{64}", obj["Id"]) or
                        type(obj["State"]["Running"]) is not bool):
                    row["reason"] = "container ownership or effective image selection unavailable"
                    continue
                status, evidence = compare_container_image(obj, local, observe)
                row.update(status=status, identityEvidence=evidence,
                           localImageId=local, containerImageId=obj["Image"], containerId=obj["Id"],
                           running=obj["State"]["Running"])
                if status == "UNVERIFIED":
                    row["reason"] = evidence
            except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError):
                row["reason"] = "bounded image observation unavailable"
        states = {r["status"] for r in result["services"].values()}
        result["status"] = ("MISMATCH" if "MISMATCH" in states else "UNVERIFIED" if "UNVERIFIED" in states or not states
                            else "PRESERVED" if "PRESERVED" in states else "ALIGNED")
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError):
        pass
    return result


def cmd_deployment(args: argparse.Namespace) -> int:
    stack = Path(args.stack).resolve()
    opts = json.loads((stack / "install-options.json").read_text(encoding="utf-8"))
    report = deployment_inventory(stack, opts)
    if args.json:
        print(json.dumps(report, sort_keys=True))
    else:
        print("Managed deployment alignment: " + report["status"] + " (local identities; registry currency and provenance separate)")
        for name, item in report["services"].items():
            if item["status"] == "ALIGNED" and item.get("localImageId") != item.get("containerImageId"):
                print(name + ": ALIGNED (equivalent platform manifest; top-level IDs differ)")
            elif item["status"] != "ALIGNED":
                print(name + ": " + item["status"] + " " + str(item.get("reason", "")) +
                      (" local=" + item["localImageId"] + " container=" + item["containerImageId"] if item["status"] == "MISMATCH" else ""))
    return 10 if report["status"] == "MISMATCH" else 2 if report["status"] == "UNVERIFIED" else 0


def cmd_record(args: argparse.Namespace) -> int:
    stack = Path(args.stack).resolve()
    lines = env_lines(stack / ".env")
    image_keys = ["HERMES_IMAGE", "SYNAPSE_IMAGE", "SEARXNG_IMAGE", "OLLAMA_IMAGE", "POSTGRES_IMAGE", "PGVECTOR_IMAGE", "REDIS_IMAGE", "VALKEY_IMAGE"]
    images = {key: inspect_image(get_env(lines, key)) for key in image_keys if get_env(lines, key)}
    images["QMD_LOCAL_IMAGE"] = inspect_image("hermes-qmd:local")
    images["HONCHO_LOCAL_IMAGE"] = inspect_image("hermes-honcho:local")

    honcho_repo = stack / "vendor" / "honcho"
    honcho = {
        "commit": git_value(honcho_repo, ["rev-parse", "HEAD"]),
        "tag": git_value(honcho_repo, ["describe", "--tags", "--exact-match", "HEAD"]),
        "origin": git_value(honcho_repo, ["remote", "get-url", "origin"]),
    }
    req = stack / "directml-requirements.txt"
    directml_hash = hashlib.sha256(req.read_bytes()).hexdigest() if req.is_file() else None
    payload = {
        "schema": 1,
        "installerVersion": args.installer_version,
        "resolvedAt": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "policy": "latest-supported-upstream",
        "channels": {key: get_env(lines, key) for key in [*image_keys, "QMD_VERSION"] if get_env(lines, key)},
        "images": images,
        "hermesContainer": inspect_hermes_container(stack, images.get("HERMES_IMAGE")),
        "deploymentObservation": deployment_inventory(stack, json.loads((stack / "install-options.json").read_text(encoding="utf-8"))),
        "honcho": honcho,
        "directml": {
            "policy": "LatticeVale compatibility envelope",
            "requirementsSha256": directml_hash,
        },
    }
    out = stack / "data" / "latticevale" / "managed-upstreams.json"
    atomic_write(out, json.dumps(payload, indent=2, sort_keys=True) + "\n", 0o600)
    print(f"Recorded exact managed-upstream resolution state: {out}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("build-qmd")
    p.add_argument("--stack", default=".")
    p.add_argument("--pull", action="store_true")
    p.add_argument("--require-owned", action="store_true")
    p.set_defaults(func=cmd_build_qmd)
    p = sub.add_parser("qmd-runtime")
    p.add_argument("--stack", default=".")
    p.add_argument("--apply", action="store_true")
    p.set_defaults(func=cmd_qmd_runtime)
    p = sub.add_parser("deployment")
    p.add_argument("--stack", default=".")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_deployment)
    p = sub.add_parser("reconcile")
    p.add_argument("--stack", default=".")
    p.add_argument("--refresh", action="store_true")
    p.add_argument("--fresh", action="store_true")
    p.add_argument("--ollama-acceleration", choices=["cpu", "nvidia", "amd", "vulkan", "windows-native"], default="cpu")
    p.set_defaults(func=cmd_reconcile)
    p = sub.add_parser("record")
    p.add_argument("--stack", default=".")
    p.add_argument("--installer-version", required=True)
    p.set_defaults(func=cmd_record)
    p = sub.add_parser("build-honcho")
    p.add_argument("--stack", default=".")
    p.add_argument("--pull", action="store_true")
    p.add_argument("--require-owned", action="store_true")
    p.set_defaults(func=cmd_build_honcho)
    p = sub.add_parser("honcho-runtime")
    p.add_argument("--stack", default=".")
    p.add_argument("--apply", action="store_true")
    p.set_defaults(func=cmd_honcho_runtime)
    p = sub.add_parser("search-images")
    p.add_argument("--stack", default=".")
    p.add_argument("--keys", required=True)
    p.add_argument("--phase", choices=("pull", "reconcile"), required=True)
    p.set_defaults(func=cmd_search_images)
    args = parser.parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
