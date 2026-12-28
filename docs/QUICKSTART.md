# LatticeVale 14.7.4 Quickstart

For a same-version source overlay, apply the matching changed-files ZIPs to the complete repository root, not the installed WSL stack. Run the source-patch finalizer, review and stage any retired tracked files, and verify the resulting source manifest. See [Release](RELEASE.md#source-overwrite-patch-cleanup) for the exact procedure. A full verified release does not require historical overlays. The corrected v14.7.4 source remains a pre-test candidate, not a fully qualified public release. See [Testing](TESTING.md) for the outstanding deterministic, Windows/WSL and live qualification gates.

LatticeVale services do not need to be running before launching the Windows installer. The existing WSL distro and installation can be started or repaired by the installer.

> **14.6.7 cumulative patch overlay (2026-11-13):** Extract the changed-files-only ZIP into the **matching complete repository** (not `~/hermes-stack`), verify source integrity, commit/push and check the **new** CI run before Option 1 Resume/repair. Accept the safety backup. The patch preserves verified dynamic resource leases after container replacement and safely reclaims only replacement-explained budget excess. Optional Windows Element/Adlice evidence: `powershell.exe -NoLogo -NoProfile -File .\tools\Audit-LatticeVale-Element-Adlice.ps1`. This script never disables scanning or whitelists Element. See [Repair](REPAIR.md), [Resource Policy](RESOURCE-POLICY.md), and [Security](SECURITY.md).

> **v14.6.6 update policy:** Existing-install Option 1 checks current supported Ubuntu/Docker package candidates, installer-owned Docker image registry digests, the QMD npm release, and the official Honcho stable tag on every run, without a 30-day delay. It performs the existing compatibility-bounded managed refresh only when an update/missing managed component is established; otherwise it uses the local-first recovery path. Remote errors are reported as unverified and do not trigger a speculative refresh. Option 6 remains the explicit forced refresh. Selected user overrides, database major limits, native Windows Ollama ownership, and persistent state remain preserved. The deprecated `MANAGED_REPAIR_REFRESH_DAYS` value is retained for older metadata compatibility but is not a refresh trigger.

> **v14.6.6 Tailscale correction (carried forward from the v14.6.5 corrective overlay):** Dashboard and Matrix remote HTTPS may validate over IPv4, IPv6, or both. Certificate validation and direct-IP/no-proxy testing remain enabled. Windows listener enumeration is advisory when an authenticated HTTPS path and the selected application checks succeed; successful Serve mappings are retained rather than removed after a listener-only false-negative.


> **v14.6.2 Patch:** fixes the original v14.6.2 Linux bootstrap staging typo that duplicated an `install -m 0644 ... \` command immediately before the `compatibility.conf` copy. The defect could stop Resume / repair or Update / repair with `install: target .../compatibility.conf: Not a directory`. The patch changes no schema, data layout, managed-update policy, database-major bounds, DirectML/PyTorch compatibility envelope, or explicit user overrides. Apply the patch and rerun the installer; no uninstall or data reset is required.


> **v14.6.6 update policy:** Existing-install Option 1 checks current supported Ubuntu/Docker package candidates, installer-owned Docker image registry digests, the QMD npm release, and the official Honcho stable tag on every run, without a 30-day delay. It performs the existing compatibility-bounded managed refresh only when an update/missing managed component is established; otherwise it uses the local-first recovery path. Remote errors are reported as unverified and do not trigger a speculative refresh. Option 6 remains the explicit forced refresh. Selected user overrides, database major limits, native Windows Ollama ownership, and persistent state remain preserved. The deprecated `MANAGED_REPAIR_REFRESH_DAYS` value is retained for older metadata compatibility but is not a refresh trigger.


## Current local-AI choice

When prompted, choose whether to use GPU acceleration. If DirectML is selected, also choose its Ollama **text** fallback: native Windows, managed WSL/Docker, or none (fail closed). This does not control Honcho's separate embedding role. Adaptive resource policy v13 automatically divides only the resources visible to WSL among the services you enabled.

LatticeVale installs into an **existing supported Ubuntu WSL2 distribution**. It does not create, import, convert, unregister, update, or repair WSL distributions, and it does not install or replace Windows display drivers.

## 1. Before running the installer

- Use a supported Windows/WSL configuration and a supported Ubuntu release listed by `LatticeVale-Core/compatibility.conf`.
- Make sure the chosen Ubuntu distribution launches normally.
- Keep sufficient free space on the Windows partition that stores the WSL distribution.
- For GPU acceleration, install/maintain the appropriate Windows/vendor driver outside LatticeVale. GPU acceleration is optional; qualified systems may run the local inference path on CPU.

## 2. Start LatticeVale

From PowerShell in the extracted release root:

```powershell
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File .\installer\Install-LatticeVale.ps1
```

Choose an existing supported Ubuntu WSL2 distribution and Linux user. Review the configuration summary before confirming installation.

## 3. Existing installation

For an existing installer-managed LatticeVale stack, use the **full current release** and choose **Option 1 — Resume / repair installation**. Do not layer the repository patch ZIP over `~/hermes-stack`; the installer owns migration, backup, permissions, generated state, and checkpoint reconciliation.

For an immediate software refresh, choose **Option 6 — Update / repair installer-managed software**. Option 6 offers the pre-install safety backup choice and explicitly forces the compatibility-bounded managed refresh. Option 1 checks supported upstream candidates on every run and refreshes when required; a bundle-version change alone does not force refresh. Retain the safety backup for qualification.

## 4. GPU/backend behavior

v14.6.2 retains the v14.6.0 separation of durable user preference from derived capability state. The installer records Windows hardware into a derived snapshot, WSL probes its own live devices, and the canonical backend engine classifies DirectML, CUDA, ROCm, Vulkan, native-Windows Ollama, and CPU independently. A missing Linux-native GPU does not automatically invalidate WSL-host DirectML. DirectML memory admission uses runtime capacity when available, otherwise bounded canonical Windows adapter evidence; unknown capacity fails safely to fallback rather than loading an unbounded model.

See [GPU-BACKENDS.md](GPU-BACKENDS.md) for the capability model and [RESOURCE-POLICY.md](RESOURCE-POLICY.md) for memory admission.

## 5. Verify

After installation or repair:

```bash
cd ~/hermes-stack
./manage.sh status
./manage.sh verify
./manage.sh diagnose
```

The installer also exposes a read-only **Diagnostics / compatibility test** for existing managed installations.

## 6. If something fails

Use Option 1 again after addressing the reported prerequisite or invariant. LatticeVale repair is resumable and preservation-first. Do not delete the WSL distribution or persistent stack data as a first troubleshooting step.

See [REPAIR.md](REPAIR.md), [DIAGNOSTICS.md](DIAGNOSTICS.md), and [TROUBLESHOOTING.md](TROUBLESHOOTING.md).
