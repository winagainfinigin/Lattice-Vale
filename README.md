# LatticeVale v14.7.0

## Current source and same-version hotfixes (consolidated)

The **14.7.0** version number and persistent data schemas remain unchanged. The current
`main` source incorporates the original canonical resource planner, the v14.6.6
CPU/RAM burst controller, later transaction/repair fixes, and the following same-version
corrections. Historical patch-by-patch details are in [CHANGELOG](docs/CHANGELOG.md),
[resource policy](docs/RESOURCE-POLICY.md), and [security](docs/SECURITY.md), rather
than repeated through this README.

- **Whole-stack CPU delegation:** independent CPU/RAM idleness, responsive priority-aware
  CPU borrowing/reclaim, fairer simultaneous demand handling, and unchanged aggregate
  CPU/RAM envelopes and memory/rollback protections. This is a source-level change;
  verify real throughput and latency separately.
- **Resource diagnostics:** `./manage.sh resources --explain` or `--json` provides
  verified limits, Docker/cgroup pressure, and timestamped historical decisions.
- **v14.7.0 Ollama GPU-verification hotfix (same version):** request-scoped keep-alive prevents the offload verifier
  from measuring an already-unloaded model; results still require live device proof.
- **Local-service security:** the selected DirectML gateway requires an installer-owned
  bearer credential; only minimal unauthenticated health is exposed. QMD uses a dedicated
  bridge shared with Hermes and its indexer, retaining model-download egress.
- **Option 1 — Resume / repair:** installs the latest source scripts even without a
  version bump, provisions/retains DirectML client credentials, and reconciles QMD
  networking and the dynamic controller. **Hermes gateway recovery:** if upstream
  registration of a missing exact s6 slot fails with `PermissionError`, retry only
  that registration through the image's root-assisted API; continue ordinary
  gateway lifecycle as `hermes`, preserve existing profiles, and verify the exact
  slot before declaring success. Never recursively chmod/chown the service tree.
  **Resource recovery:** Option 1 also resumes identity-verified replacement
  journals with CPU/RAM donation checks applied only to the resource actually
  being reduced. Restored canonical values for an unrelated borrowed resource
  no longer falsely block recovery; unverified state still fails closed.
  No unrelated upstream updates are forced without a verified availability change;
  preserve backups, user overrides, Matrix identities, models and managed data.

**Important:** A changed-files ZIP is a repository overlay, **not** a live WSL patch.
Apply it only to the matching full GitHub source tree, regenerate/verify its source
manifest, and run the normal Windows installer Option 1. The project uses manifest-built release archives. CI and fixture passes do not
prove target Windows/WSL/Docker/DirectML performance or security in production.

## Current documentation and historical compatibility

See [QUICKSTART.md](docs/QUICKSTART.md), [REPAIR.md](docs/REPAIR.md),
[GPU-BACKENDS.md](docs/GPU-BACKENDS.md), [DIAGNOSTICS.md](docs/DIAGNOSTICS.md),
[RESOURCE-POLICY.md](docs/RESOURCE-POLICY.md), and
[ARCHITECTURE.md](docs/ARCHITECTURE.md) for the current operational details.
Read-only diagnosis includes `./manage.sh repair --plan`; the secret-free
`resource-policy-report.txt` records derived resource budgets. Derivation proceeds
**options → hardware → backend capability/health → resource policy → generated runtime configuration**.

For **any recognized older installer-managed LatticeVale installation**, use a complete, verified v14.7.0 installer source release and choose **Resume / repair installation**.
Changed-files ZIPs are **source-tree overlays**; never extract it directly into a live `~/hermes-stack`.
Historical hotfix archives are **not a v14.7.0 installation requirement**.
The v14.6.2 upstream-availability check runs **without an elapsed-day gate**;
a **bundle-version change by itself** does not trigger an unrelated managed software refresh.

## Historical v14.6.x release context

The v14.6.2 bootstrap staging correction, v14.6.6 CPU/RAM demand scheduler,
v14.6.7/8 transaction/rebind protections and v14.6.9 memory-pressure safeguards
are inherited by v14.7.0. Their individual patch instructions belong in
[CHANGELOG.md](docs/CHANGELOG.md), not this current-release guide.

The earlier **Ubuntu Pro integration removed** policy does not uninstall an
independently installed or attached Ubuntu Pro account. Existing Linux-user
remote management still targets the selected account:

```powershell
$LinuxUser = Read-Host "Enter the Linux user selected for LatticeVale"
wsl -d $Distro -u $LinuxUser -- bash -lc './manage.sh status'
```

### v14.5.1 — adaptive CPU/RAM/OOM reliability patch (historical)

The previous resource policy **v9** tracked `HostConfig.Memory`,
`HostConfig.NanoCpus`, and `OOMKilled=true`, with a 4608 MiB example and
model-aware admission. These historical cases remain in regression coverage;
policy v13 and the 14.7.0 controller are authoritative today.

## Release history

| Release | Status | Architectural milestone |
| --- | --- | --- |
| **v14.5.1** | Release | Resource policy v9; adaptive CPU/RAM/OOM checks |
| **v14.5.2** | Release | v14.5.2 — cleanup / reclaim disk space maintenance release, Option 7 |
| **v14.6.0** | Release | Canonical backend-aware resource policy v13 |
| **v14.6.6** | Release | Dynamic CPU/RAM borrowing |
| **v14.6.8** | Release | Verified CPU/RAM replacement recovery |
| **v14.6.9** | Release | Pressure telemetry and historical RAM cap regression |
| **v14.7.0** | Current | Resource delegation, runtime diagnostics, source verification and same-version security hardening |

## What LatticeVale manages

A typical installation looks like this:

```text
Windows 11
├─ LatticeVale installer and lifecycle tooling
├─ Start / Shutdown shortcuts
├─ optional Tailscale integration
├─ optional Obsidian integration
└─ WSL2
   └─ supported Ubuntu distribution
      ├─ Docker Engine / Compose
      └─ ~/hermes-stack
         ├─ Hermes Agent
         │  ├─ API + Dashboard
         │  ├─ default + optional additional profiles
         │  └─ Kanban orchestration
         ├─ Matrix / Synapse + PostgreSQL
         ├─ SearXNG + Valkey
         ├─ QMD + indexer
         ├─ Honcho + PostgreSQL/pgvector + Redis
         └─ optional managed Ollama
```

Depending on the selected installation options, LatticeVale can provide:

- Hermes installation, configuration, gateways, providers/models, skills, and memory integration
- multi-profile Hermes with shared host-gateway service by default, explicit standalone gateway opt-outs, and independent Matrix identities
- Kanban triage, decomposition, dispatch, review, dependencies, and concurrency controls
- Matrix/Synapse provisioning and cross-signing persistence
- Honcho local contextual-memory infrastructure
- SearXNG search plus keyless public-page extraction for Hermes research
- Hermes Local Browser / Chromium support using the runtime supplied by the selected managed Hermes image
- QMD indexing, including optional Windows Obsidian vault access
- LatticeVale-managed or supported Windows-native Ollama integration
- adaptive Docker/WSL resource policy
- Windows/Tailscale relays and remote exposure
- coordinated Start / Shutdown behavior
- verification, audit, repair, update, backup, and controlled uninstall

Persistent Hermes profiles, sessions, memory, Matrix state, Honcho data, Ollama models, QMD data, credentials, backups, Obsidian data, and explicit Compose overrides are preserved during normal repair and update operations.

---

## Lifecycle management

LatticeVale is not only an installer. It manages the ongoing lifecycle of the stack, including:

- fresh installation
- configuration and reconfiguration
- startup and shutdown
- status reporting
- health verification
- state-aware auditing
- Resume / repair
- release migrations
- controlled component refresh
- Windows integration repair
- backup and recovery workflows
- controlled uninstallation

Its repair model is deliberately conservative:

1. inspect live state;
2. identify the failing or stale component;
3. repair the smallest necessary managed layer;
4. reconcile affected configuration and services;
5. verify the resulting state.

Completed installer checkpoints are not blindly trusted when live verification shows that managed state has drifted or failed.

---

## Resume / repair

**Option 1 — Resume / repair installation** is the normal upgrade and repair path.

It:

- reuses existing component selections;
- preserves persistent state;
- repairs incomplete or stale managed stages;
- applies required release migrations;
- regenerates stale runtime policy;
- reconciles affected containers where necessary;
- refreshes the managed package/image/source layer only when its normal refresh conditions require it.

A new LatticeVale bundle version alone does not automatically require a complete Docker image or source refresh.

### Storage requirements

LatticeVale intentionally distinguishes clean installs from existing managed repairs:

```text
Fresh installation:
  host partition > 50 GiB total
  at least 50 GiB free

Existing installer-managed Resume / repair:
  at least 10 GiB free
```

The lower repair threshold is used only after LatticeVale has confirmed an existing installer-managed installation. A recognized managed stack that has fallen below the normal repair free-space floor may still enter **Option 3 — Verify installation only** or **Option 7 — Cleanup / reclaim disk space**. Mutating repair/update modes remain blocked until the normal managed-repair floor is restored; this exception never applies to a fresh or unrecognized stack.

---

## Forced managed update

**Option 6 — Update / repair installer-managed software** explicitly forces convergence of the installer-managed software layer to the **latest supported stable upstream** software available at that time. The installer asks whether to skip the full **bundle-owned** pre-install safety backup for this run; by default it creates and verifies the backup before refresh, so a stale or broken installed `manage.sh` cannot prevent the updater from repairing that same managed layer. Backup progress covers persistent configuration/data, running PostgreSQL dumps, and archive creation; only currently running LatticeVale containers are briefly stopped for a consistent snapshot, then restored. Mutating existing-stack modes (Options 1, 2, 4, 5, and 6) offer the same backup choice. A separate Ubuntu APT index-refresh choice appears when refresh is planned or uncertain; targeted package installs still run if the refresh is skipped. Application channels advance to current stable upstream releases; stateful database/cache majors and the PyTorch/DirectML ABI remain compatibility-bounded, explicit user overrides remain authoritative, and exact resolved image/source identities are recorded after reconciliation.

Depending on the enabled components, this can include:

- prerequisite packages
- Docker packages
- managed images and builds
- audited source dependencies
- installer-owned runtime layers

Persistent application data and explicit user configuration remain preserved.

Use Option 6 when an actual managed-software refresh is desired. It is not required merely because the LatticeVale bundle version changed.

---

## Cleanup / reclaim disk space

**Option 7 — Cleanup / reclaim disk space** is an isolated, existing-install maintenance path. It asks which cleanup categories to run, supports selecting several or all of them, requires a final confirmation, then exits without entering normal install/repair/provider/update stages. It is also reachable for a recognized managed stack when the host partition is below the normal 10 GiB managed-repair free-space floor, so cleanup can recover enough physical storage for a subsequent repair.

The offered categories are deliberately bounded:

1. verified LatticeVale **Option 6 pre-update safety backups** for this exact stack;
2. stale root-owned LatticeVale installer/audit staging and incomplete `.partial` pre-update residue;
3. downloaded APT package archives (`apt-get clean` only);
4. Docker **dangling images only** (`docker image prune -f`, never `-a`);
5. Docker default-builder **dangling build cache only** (`docker builder prune -f`, never `--all`);
6. WSL root-filesystem TRIM (`fstrim -v /`) to expose already-freed ext4 blocks to the virtual-disk layer where supported.

Option 7 never removes/stops LatticeVale containers, Docker networks or volumes, tagged images, configured Ollama models, Hermes/Matrix/Honcho/QMD persistent state, databases, vault/workspace files, credentials, or user-created backups. It does not resize, move, mount, compact, or otherwise manipulate the WSL VHDX. Docker's engine may be shared with unrelated workloads, so LatticeVale intentionally does not expose `docker system prune`, container/network/volume prune, or `docker image prune -a` here. Build-cache cleanup can make a later rebuild slower but does not remove runtime state.

Deleting data inside WSL and running TRIM may not immediately reduce the Windows-visible VHDX file length on every WSL/storage configuration. VHDX compaction is therefore kept outside Option 7 rather than making a Windows storage mutation part of an install-preserving cleanup path.

---

## Verification and health checks

After installation or repair, use the exact WSL distribution name selected for LatticeVale. If needed, list registered distributions first, then set `$Distro` once for the commands below:

```powershell
wsl --list --verbose
$Distro = Read-Host "Enter the exact WSL distro name used by LatticeVale"
$LinuxUser = Read-Host "Enter the Linux user selected for LatticeVale"
wsl -d $Distro -u $LinuxUser -- bash -lc 'cd "$HOME/hermes-stack" && ./manage.sh verify'
```

A successful installation reports:

```text
LatticeVale verification: HEALTHY
```

For the detailed state-aware audit:

```powershell
wsl -d $Distro -u $LinuxUser -- bash -lc 'cd "$HOME/hermes-stack" && ./manage.sh audit'
```

For a status snapshot:

```powershell
wsl -d $Distro -u $LinuxUser -- bash -lc 'cd "$HOME/hermes-stack" && ./manage.sh status'
```

`manage.sh` belongs to the installed Linux stack and should therefore be invoked through WSL when running from Windows PowerShell.

---

## Adaptive RAM and resource policy

LatticeVale resource policy **v13** keeps hard per-container ceilings while conserving one WSL-visible CPU envelope across all enabled Docker services and a bounded aggregate managed-container RAM budget. Host reserve, DirectML host reserve, container RAM budget, per-service memory, CPU quotas, model/context limits, and runtime tuning are derived continuously from the CPU/RAM WSL actually exposes plus enabled services and backend/model evidence. Hermes retains its topology-aware safety floor; managed Ollama uses a provisional model allowance derived from current RAM/context and replaces it with measured model-artifact sizing after download. Policy v13 also inventories eligible NVIDIA/AMD GPU topology, coordinates same-vendor Ollama/DirectML VRAM with per-GPU `OLLAMA_GPU_OVERHEAD`, and verifies post-load GPU offload before keeping GPU-sized resource assumptions. If selected service/model minima cannot fit inside the current budget, v13 refuses the unsafe plan and reports the constraint instead of silently overcommitting the VM.
When DirectML is selected, current v13 raises WSL-host RAM headroom smoothly to about 30% (bounded by an affordable 2 GiB floor and an 8 GiB cap) without fixed RAM tiers; the container budget is monotonic as WSL RAM increases. The managed Qwen2/Qwen2.5 DirectML path also carries a version-gated `torch.where` mask compatibility shim and reports a bounded gateway-log tail when the model self-test terminates before returning HTTP.

Depending on the enabled services, it can apply:

- adaptive per-container CPU and memory ceilings
- continuous WSL-aware host/container budgeting from the RAM actually visible to WSL, with bounded safety floors/caps and a separate adaptive DirectML WSL-host reserve when that backend is configured
- reduced glibc allocator arenas
- Synapse cache tuning
- reduced PostgreSQL fixed `shared_buffers`
- protected managed-Ollama memory headroom within the aggregate WSL container budget, including RAM/context-derived provisional sizing and measured model-aware post-download sizing
- RAM/CPU hardware profiles plus NVIDIA/AMD GPU topology metrics (count, minimum, maximum, aggregate VRAM)
- per-GPU `OLLAMA_GPU_OVERHEAD` and same-vendor DirectML/Ollama VRAM coordination
- bounded post-load `ollama ps` verification so Auto GPU fallback is re-budgeted as CPU and forced GPU modes fail closed when offload is not proven
- controlled Ollama model residency
- bounded Ollama parallelism
- short Ollama model keep-alive behavior
- OOM-aware runtime auditing for selected running containers
- live Docker CPU/RAM-ceiling verification during reconciliation so stale quotas cannot survive clean/repair convergence

Clean installs generate policy v13 before first container creation. Existing adaptive policy-v2 through policy-v12 installs regenerate through normal Resume / repair or managed start-time resource reconciliation. Policy v13 fingerprints resource-relevant hardware/topology plus durable backend intent; transient DirectML runtime-health/fallback evidence has a separate fingerprint so safe gateway fallback does not falsely stale an otherwise valid policy. Hardware changes or resource-relevant CUDA/ROCm/Vulkan/CPU execution changes still invalidate dependent generated ceilings. Final reconciliation compares effective merged Compose `mem_limit`/`cpus` with Docker's live `HostConfig.Memory`/`HostConfig.NanoCpus`. Explicit user `compose.override.yaml` configuration remains authoritative and is applied after generated LatticeVale resource policy. LatticeVale does not write global WSL `memory` or `autoMemoryReclaim` settings. Generated root/Windows-start helpers evaluate current CPU, RAM, enabled-limit state, profile topology, Kanban concurrency, and acceleration state when the helper runs rather than freezing install-time values.

---

## Ownership and safety boundaries

LatticeVale does not automatically treat the following as disposable:

- the WSL distribution itself
- its VHDX
- unrelated Docker containers, images, volumes, or networks
- global WSL networking configuration
- Windows-native Ollama
- Windows Tailscale
- user-modified Windows shortcuts or scheduled tasks
- Obsidian vault contents
- unrelated user documents
- user-owned Hermes configuration
- persistent application data

Where ownership cannot be safely established, repair and uninstall behavior favors preservation rather than destructive guessing.

---

## Documentation

The repository includes detailed documentation beyond this README.

Start with:

- [docs/README.md](docs/README.md) — documentation index and project overview
- [docs/Instructions.txt](docs/Instructions.txt) — installation, upgrade, repair, and operating procedures
- [docs/FEATURES.md](docs/FEATURES.md) — supported components, options, integrations, and capabilities
- [docs/Installer Description.txt](docs/Installer%20Description.txt) — installer architecture, stages, ownership boundaries, and recovery behavior
- [docs/SUPPORT.md](docs/SUPPORT.md) — diagnostics, troubleshooting, official upstream resources, and recovery guidance
- [docs/SECURITY.md](docs/SECURITY.md) — trust boundaries, networking, secrets, exposure, and ownership policy
- [docs/CHANGELOG.md](docs/CHANGELOG.md) — chronological release history
- [docs/PATCH-NOTES.md](docs/PATCH-NOTES.md) — consolidated detailed v14.x implementation and patch notes
- [docs/RELEASE.md](docs/RELEASE.md) — release validation, packaging, manifests, and maintainer requirements
- [docs/SOURCES.md](docs/SOURCES.md) — upstream source and dependency references
- [docs/THIRD-PARTY-NOTICES.md](docs/THIRD-PARTY-NOTICES.md) — third-party attribution and distribution boundaries
- [docs/WINDOWS-INTEGRATION-TEST-MATRIX.md](docs/WINDOWS-INTEGRATION-TEST-MATRIX.md) — Windows/WSL integration validation matrix

Historical one-off v14.x patch documents have been consolidated into `docs/PATCH-NOTES.md` to keep the repository easier to navigate while preserving their technical content.

**For exact behavior, use the shipped source, current documentation, compatibility metadata, source manifest, and regression tests as the authoritative reference.**

---

## Repository layout

```text
/
├─ .github/
├─ docs/
├─ installer/
├─ LatticeVale-Core/
├─ tools/
├─ .gitattributes
├─ .gitignore
├─ LICENSE
└─ README.md
```

---

## Getting started

Start with:

1. [docs/README.md](docs/README.md)
2. [docs/Instructions.txt](docs/Instructions.txt)
3. [docs/FEATURES.md](docs/FEATURES.md)

### Install

From PowerShell **with the working directory set to the complete repository/release root** (the folder containing `installer/` and `LatticeVale-Core/`). These commands use relative paths. If you instead use a `$Repo` variable in custom commands, assign it in the **current PowerShell session** first; it is not predefined. A Git checkout and a separately extracted installation-source folder do not update each other automatically:

```powershell
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File .\installer\Install-LatticeVale.ps1
```

LatticeVale requires an existing supported Ubuntu WSL2 distribution. It does not create, import, move, unregister, or convert one as part of normal installation.

### Verify release files

```powershell
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File .\installer\verify-release.ps1
```

This verifies the release/source package and checksum manifest. It is distinct from verifying the live installed stack. If PowerShell says `\installer\verify-release.ps1` does not exist, a custom command probably expanded an unset path variable; use the relative command above **from the actual release root** or an explicit absolute path to the script. Check the process exit code before treating verification as successful.

### Verify or audit an installed stack

Use the exact WSL distribution name selected during LatticeVale installation. If you are unsure of its registered name, list the distributions first:

```powershell
wsl --list --verbose
$Distro = Read-Host "Enter the exact WSL distro name used by LatticeVale"
$LinuxUser = Read-Host "Enter the Linux user selected for LatticeVale"
wsl -d $Distro -u $LinuxUser -- bash -lc 'cd "$HOME/hermes-stack" && ./manage.sh verify'
```

For the detailed state-aware audit, reuse the same `$Distro` value:

```powershell
wsl -d $Distro -u $LinuxUser -- bash -lc 'cd "$HOME/hermes-stack" && ./manage.sh audit'
```

### Uninstall

```powershell
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File .\installer\Uninstall-LatticeVale.ps1
```

For an existing installation, the installer provides state-aware verification, Resume / repair, reconfiguration, advanced recovery, and managed-update options.

---

## License

LatticeVale is licensed under the MIT License.

See [LICENSE](LICENSE).
