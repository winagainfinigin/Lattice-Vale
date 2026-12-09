#!/usr/bin/env python3
"""Read-only Docker deployment identity, distinct from registry/build provenance.

Docker's containerd store can expose config, index and manifest digests in
Image/Id fields. Compare the container's actual OCI manifest to the local
image selected for that platform. Never infer equivalence from version,
creation time, mutable tag, filesystem layer list or image labels.
"""
from __future__ import annotations
import json
import re
import subprocess

DIGEST = re.compile(r"sha256:[0-9a-f]{64}")
MANIFEST_TYPES = {"application/vnd.oci.image.manifest.v1+json",
                  "application/vnd.docker.distribution.manifest.v2+json"}


def valid_digest(value):
    return isinstance(value, str) and DIGEST.fullmatch(value) is not None


def platform_name(value):
    if not isinstance(value, dict):
        return None
    os, arch, variant = value.get("os"), value.get("architecture"), value.get("variant", "")
    if not all(isinstance(x, str) and re.fullmatch(r"[a-z0-9][a-z0-9_.-]*", x) for x in (os, arch)):
        return None
    if not isinstance(variant, str) or (variant and not re.fullmatch(r"[a-z0-9][a-z0-9_.-]*", variant)):
        return None
    return "/".join(x for x in (os, arch, variant) if x)


def compare_container_image(row, local_id, inspect):
    """Return (ALIGNED/MISMATCH/UNVERIFIED, evidence kind).

    `inspect` accepts a Docker argv list and returns CompletedProcess. Callers
    own daemon selection, time budgets and container/Compose ownership checks.
    The local ID is the immutable result of a prior tag inspection. Inspect it
    rather than a mutable tag, so an intervening pull cannot change the target.
    Legacy classic-store containers lack a manifest descriptor and use exact
    image/config IDs. A present but malformed/unresolvable descriptor never
    falls back to comparing unlike digests or authorizes recreation.
    """
    if not isinstance(row, dict) or not valid_digest(row.get("Image")) or not valid_digest(local_id):
        return "UNVERIFIED", "invalid image identity"
    descriptor = row.get("ImageManifestDescriptor")
    if descriptor is None:
        # A migrated/partially observable containerd container may lack the
        # descriptor. Known containerd evidence must not trigger legacy drift.
        storage = row.get("Storage")
        rootfs = storage.get("RootFS") if isinstance(storage, dict) else None
        if row.get("Driver") == "overlayfs" or (isinstance(rootfs, dict) and rootfs.get("Snapshot")):
            return "UNVERIFIED", "containerd manifest descriptor unavailable"
        return ("ALIGNED" if row["Image"] == local_id else "MISMATCH"), "legacy image ID"
    if (not isinstance(descriptor, dict) or not valid_digest(descriptor.get("digest")) or
            descriptor.get("mediaType") not in MANIFEST_TYPES):
        return "UNVERIFIED", "invalid manifest descriptor"
    manifest = descriptor["digest"]
    # If the ordinary tag lookup already returned the exact manifest digest,
    # content identity is proven without a platform API call (including older
    # engines which expose descriptors but do not support --platform yet).
    if manifest == local_id:
        return "ALIGNED", "platform manifest"
    platform = platform_name(descriptor.get("platform"))
    try:
        if platform is None:
            # Older descriptors may omit platform; inspect the immutable actual
            # manifest, not an index whose default platform could be different.
            p = inspect(["docker", "image", "inspect", manifest])
            rows = json.loads(p.stdout) if p.returncode == 0 else None
            if not isinstance(rows, list) or len(rows) != 1 or rows[0].get("Id") != manifest:
                return "UNVERIFIED", "running manifest platform unavailable"
            meta = rows[0]
            platform = platform_name({"os": meta.get("Os"), "architecture": meta.get("Architecture"), "variant": meta.get("Variant") or ""})
        if platform is None:
            return "UNVERIFIED", "running manifest platform unavailable"
        # Docker API >= 1.49 selects the exact platform and returns the target
        # manifest digest on the containerd store (not the parent index ID).
        p = inspect(["docker", "image", "inspect", "--platform", platform, local_id])
        rows = json.loads(p.stdout) if p.returncode == 0 else None
        if not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict):
            return "UNVERIFIED", "local platform manifest unavailable"
        meta = rows[0]
        target = meta.get("Descriptor")
        selected_id = meta.get("Id")
        if not valid_digest(selected_id):
            return "UNVERIFIED", "local platform manifest identity unavailable"
        if target is not None and (not isinstance(target, dict) or target.get("mediaType") not in MANIFEST_TYPES or
                not valid_digest(target.get("digest")) or selected_id != target["digest"]):
            return "UNVERIFIED", "local platform manifest identity unavailable"
        actual = platform_name({"os": meta.get("Os"), "architecture": meta.get("Architecture"), "variant": meta.get("Variant") or ""})
        # OCI descriptors may omit a variant which the config records. Require
        # OS/architecture and any explicitly selected variant to agree.
        if actual is None or actual.split('/')[:2] != platform.split('/')[:2] or (platform.count('/') == 2 and actual != platform):
            return "UNVERIFIED", "local platform differs from container platform"
        # Descriptor is an experimental field. Equal digest is proof even
        # when the CLI does not expose it. A differing ID without a manifest
        # descriptor is not sufficient to classify drift.
        if selected_id == manifest:
            return "ALIGNED", "platform manifest"
        if target is None:
            return "UNVERIFIED", "local platform manifest descriptor unavailable"
        return "MISMATCH", "platform manifest"
    except (OSError, ValueError, TypeError, AttributeError, KeyError, subprocess.SubprocessError):
        return "UNVERIFIED", "bounded platform inspection unavailable"
