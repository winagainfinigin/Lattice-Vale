# LatticeVale Installation Guide

> **Qualification admission:** The explicitly approved candidate trial handles idle gateway memory reclamation and native DirectML adapter-name padding automatically. Finish model work first; if the gateway cannot be verified idle or memory remains insufficient, the trial defers safely. A completed supporting stack with incompatible/unverified local context is not reported as full installation success.

> **DirectML context:** In fresh install and Option 1, type `QUALIFY` at the explicit compatibility prompt to test and authorize the pinned long-context replacement. A passing trial continues normal installation; a failed or declined trial retains the prior selection. See [GPU backends](GPU-BACKENDS.md#directml-64k-candidate-qualification).

## v14.7.4 source update and qualification

For a same-version source overlay, apply the matching changed-files ZIPs to the complete repository root, not the installed WSL stack. Run the source-patch finalizer, review and stage any retired tracked files, and verify the resulting source manifest. See [Release](RELEASE.md#source-overwrite-patch-cleanup) for the exact procedure. A full verified release does not require historical overlays. The corrected v14.7.4 source remains a pre-test candidate, not a fully qualified public release. See [Testing](TESTING.md) for the outstanding deterministic, Windows/WSL and live qualification gates. Use the verified full installer or verified corrected source and retain the pre-install safety backup for controlled existing-stack testing.

LatticeVale services do not need to be running before launching the Windows installer. The existing WSL distro and installation can be started or repaired by the installer.

> **14.6.7 same-version source overlay (2026-11-13):** On an existing installation, merge the cumulative changed-files-only ZIP into the **matching full LatticeVale repository**, not directly into the running WSL stack. Run the Windows `installer/verify-release.ps1` manifest verifier, commit/push and confirm a new GitHub Actions result before launching Option 1 Resume/repair. Accept its safety backup. This correction safely reconciles verified Docker replacement budget drift without wholesale resource resets. The separate read-only Element/Adlice helper inspects a suspect Windows binary; it does not disable antivirus or establish an alert as false. See [Release](RELEASE.md), [Repair](REPAIR.md), and [Security](SECURITY.md).

> **v14.6.6 update policy:** Existing-install Option 1 checks current supported Ubuntu/Docker package candidates, installer-owned Docker image registry digests, the QMD npm release, and the official Honcho stable tag on every run, without a 30-day delay. It performs the existing compatibility-bounded managed refresh only when an update/missing managed component is established; otherwise it uses the local-first recovery path. Remote errors are reported as unverified and do not trigger a speculative refresh. Option 6 remains the explicit forced refresh. Selected user overrides, database major limits, native Windows Ollama ownership, and persistent state remain preserved. The deprecated `MANAGED_REPAIR_REFRESH_DAYS` value is retained for older metadata compatibility but is not a refresh trigger.

> **v14.6.6 Tailscale correction (carried forward from the v14.6.5 corrective overlay):** Dashboard and Matrix remote HTTPS may validate over IPv4, IPv6, or both. Certificate validation and direct-IP/no-proxy testing remain enabled. Windows listener enumeration is advisory when an authenticated HTTPS path and the selected application checks succeed; successful Serve mappings are retained rather than removed after a listener-only false-negative.


> **v14.6.2 Patch:** fixes the original v14.6.2 Linux bootstrap staging typo that duplicated an `install -m 0644 ... \` command immediately before the `compatibility.conf` copy. The defect could stop Resume / repair or Update / repair with `install: target .../compatibility.conf: Not a directory`. The patch changes no schema, data layout, managed-update policy, database-major bounds, DirectML/PyTorch compatibility envelope, or explicit user overrides. Apply the patch and rerun the installer; no uninstall or data reset is required.


> **v14.6.6 update policy:** Existing-install Option 1 checks current supported Ubuntu/Docker package candidates, installer-owned Docker image registry digests, the QMD npm release, and the official Honcho stable tag on every run, without a 30-day delay. It performs the existing compatibility-bounded managed refresh only when an update/missing managed component is established; otherwise it uses the local-first recovery path. Remote errors are reported as unverified and do not trigger a speculative refresh. Option 6 remains the explicit forced refresh. Selected user overrides, database major limits, native Windows Ollama ownership, and persistent state remain preserved. The deprecated `MANAGED_REPAIR_REFRESH_DAYS` value is retained for older metadata compatibility but is not a refresh trigger.


## Historical v14.6.1 Tailscale remote-access behavior

Earlier releases required a second-device proof even after local service checks passed. Current v14.7.4 source inherits the removal of that page challenge. They verify the Windows Tailscale client, inbound preference/system policy, tailnet IPv4, MagicDNS hostname, HTTPS capability, Windows-to-WSL relay, Serve listeners, and selected service through the final HTTPS hostname while connecting directly to the Tailscale 100.x address.

No second-device challenge is requested during v14.6.5 installation. Local route checks establish installer status; permitted remote devices use the displayed service URL after installation.

The installer does not rewrite tailnet-wide Admin Console DNS policy. If another device reports DNS unavailable, repair the tailnet/client DNS configuration and rerun Resume / repair.


## v14.6.2 existing-install convergence

For a recognized older installer-managed stack, cumulative migration is not tied only to Option 1. Mutating Options **1, 2, 4, 5, and 6** first perform the required preservation-first migration, then continue with their own purpose. Option **3 (Verify)** and Option **8 (Diagnostics / compatibility)** remain read-only, while Option **7 (Cleanup / reclaim)** remains an isolated bounded maintenance path. **Resume / repair** is still the recommended general recovery choice.

Same-version Resume / repair also treats stale canonical runtime-policy state, transient DirectML gateway readiness, and missing ephemeral Hermes s6 gateway slots as recoverable installer-owned drift when the underlying preserved configuration is intact.

## v14.6.6 current schema-24 local-AI choices (inherited from v14.6.0)

Local-AI setup now records whether GPU acceleration is wanted before backend selection. CPU-only is fully supported. DirectML users explicitly choose native-Windows Ollama fallback, managed WSL/Docker Ollama fallback, or no text fallback. These choices are durable and are preserved during Resume / repair. Honcho embeddings can use Ollama independently of the DirectML text-fallback choice.

## Installation model

LatticeVale is a Windows-driven installer for an existing Ubuntu WSL2 distribution. Windows performs host discovery/integration; the selected Linux user owns the WSL stack; narrowly scoped root operations install system prerequisites and manage the installer-owned Docker Engine.

The installer preserves these boundaries:

- no automatic WSL distro creation/import/unregister/convert;
- no Windows display-driver installation or replacement;
- no implicit destructive reset of an existing managed stack;
- explicit confirmation before installation-changing actions;
- user-owned `compose.override.yaml` is applied last and remains opaque to the installer planner.

## v14.6.2 generated-state architecture (inherited from v14.6.0; hardened in v14.6.1)

Durable user intent remains in `install-options.json`. Machine-derived state is generated separately under `data/latticevale/`:

- `windows-hardware.json` — installer-supplied Windows snapshot;
- `hardware-capabilities.json` — canonical Windows + live WSL hardware inventory;
- `backend-capabilities.json` — backend availability, health, selection, adapter identity, reason codes;
- `backend-health.json` — fingerprinted runtime proof/failure state;
- `runtime-policy.json` — canonical resource-policy document.

Generated files are fingerprinted and validated before being trusted. A repair may regenerate derived state when Windows/WSL hardware, driver/runtime state, options, or policy schema changes without rewriting durable user intent.

## Fresh install

Run `installer/Install-LatticeVale.ps1`, select an eligible existing Ubuntu distribution and Linux account, select components, review the summary, and explicitly confirm. The installer validates the selected distro again immediately before mutating it.

## Backend selection

GPU acceleration is selected by capability rather than vendor name alone. DirectML, CUDA, ROCm, and Vulkan are distinct capabilities and may coexist. CUDA/ROCm retain their vendor/runtime requirements, while DirectML may qualify any selectable DirectX 12 adapter that passes the actual WSL bridge/runtime checks. CPU remains a first-class fallback. Explicit adapter/backend preferences remain durable; if current hardware cannot satisfy them, effective runtime selection fails safely or falls back without silently rewriting the saved preference. Windows/WSL GPU projection and display drivers are prerequisites; LatticeVale manages the selected backend environment and safe admission/fallback above that boundary.

## Post-install verification

Run `./manage.sh verify` and `./manage.sh diagnose`. The diagnostic output states what was detected, what backend was selected, and why a candidate backend was rejected or deferred.

### Applying the 14.6.6 bounded-resource patch

Replace the changed source files inside an **extracted matching public 14.6.6
release**, retaining paths, then run the normal Windows installer and select
**Option 1 — Resume / repair**. The bootstrap validates and copies the new
controller into the managed WSL stack, restores any prior dynamic ceilings,
recreates the canonical resource state, and enables the optional user-owned
systemd timer when local Docker and systemd are available. Preserve the
per-run safety backup. The ZIP is a *release-source overlay*, not a set of
files to copy directly into a live stack. See [RESOURCE-POLICY.md](RESOURCE-POLICY.md).

Current package: v14.6.8. For safety and release details see [CHANGELOG](CHANGELOG.md) and [FUNCTION-INDEX](FUNCTION-INDEX.md) where applicable.
