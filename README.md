# LatticeVale v14.7.5

Matrix E2EE preflight supports the Hermes vodozemac shim and legacy python-olm. Existing crypto stores and profiles are preserved.

**DirectML dependency repair:** The approved Qwen3.5 qualification now uses Transformers 5.10.2 in a separate versioned environment, replacing withdrawn 5.10.0 (whose lazy model import can fail with `ParallelStyle` on DirectML's PyTorch 2.4.1). The installer checks the real model loader before inference; old venvs, model caches, authentication, and hardware budgets remain intact. The bundled Windows audit now stages the context-policy module as well. Run Option 1 and approve `QUALIFY`; a real 64K GPU trial and Matrix conversation are still needed.

### v14.7.4 DirectML / Hermes compatibility correction

Hermes versions requiring a 64,000-token context cannot use the legacy DirectML gateway's 32,768-token-or-less limit. A valid key, reachable provider and short GPU response do not establish compatibility. Do not set a fictitious context or disable authentication.

With Hermes local AI and DirectML selected, a fresh install or **Option 1 Resume / repair** offers `QUALIFY` to explicitly approve an isolated Qwen3.5-0.8B replacement. The installer provisions the pinned runtime, checks the detected adapter and existing adaptive budgets, tests bounded long-context generation and tool calls, and on success continues normal infrastructure, provider, cloned-profile and gateway reconciliation. The supported published context is 64,000 tokens, not the model's theoretical maximum. Without approval or successful qualification the previous selection remains intact, and an incompatible local provider is reported separately. Existing Ollama embedding/fallback selections, credentials and model caches are retained. See [GPU backends](docs/GPU-BACKENDS.md#directml-64k-candidate-qualification) and [Testing](docs/TESTING.md). Live hardware qualification is required; not every PC supports this model.

### v14.7.4 DirectML qualification repair

The installer now handles WSL native adapter names with trailing NUL padding and requires a unique exact adapter for the long-context candidate, including in production. When an idle managed gateway retains memory needed for qualification, the approved installer trial waits for verified idle/unloaded state, stops only that owned gateway, and remeasures available memory against the unchanged reserve. It attempts to restore the prior gateway on exit and reports restoration failures explicitly; the installer does not stop a busy or unowned gateway on the basis of an idle inference observation. Finish all active local requests before approving the trial. Windows reports a qualified (not fully ready) completion if the selected Hermes context remains incompatible or unverified. Run Option 1 and approve `QUALIFY`; the 64K GPU trial must still pass on the actual PC.

### v14.7.4 gateway diagnostic overlay

This gateway-readiness overlay identifies the individual failed final gateway verification check during fresh installation or Option 1 repair. It retries selected gateway-state readiness failures after the final gateway action while retaining all checks. It does not establish the underlying cause of the reported failure. Apply only to the verified v14.7.4 source and run the source verifier before testing; preserve local changes and data. See [Troubleshooting](docs/TROUBLESHOOTING.md).


LatticeVale services do not need to be running before launching the Windows installer. The existing WSL distro and installation can be started or repaired by the installer.

> **Qualification status:** The corrected v14.7.4 source remains a pre-test candidate, not a fully qualified public release. See [Testing](docs/TESTING.md) for the remaining qualification gates.

## What’s new in 14.7.5 — Matrix E2EE compatibility

The Matrix preflight accepts the Hermes vodozemac shim and legacy olm. Existing crypto stores and profiles are preserved. This source correction aligns release documentation and regression checks.

- **Pre-test corrective overlay:** strict committed-tree validation, safer source-patch cleanup, and HTTPS-only direct Tailscale curl probes insulated from user curl configuration. For repository updates, follow [source overlay cleanup](docs/RELEASE.md#source-overwrite-patch-cleanup); patch ZIPs are not standalone installers.

- **Security and networking:** preserves private build contexts, authenticated services, application-control-aware relay checks, WSL NAT/VirtioProxy compatibility and verified Matrix delegation.
- **Resource recovery:** carries forward transactional policy and replacement recovery; checks live allocation bounds independently of snapshot matching and distinguishes transient hardware observations from identity.
- **Maintenance:** retains dependency-lock deferral, mount-aware storage measurement, exact shortcut checks and platform-aware Honcho runtime verification.
- **Windows relay:** preserves verified matching running relays rather than competing for their instance mutex.
- **Diagnostics and releases:** clearer lifecycle outcomes, optional embedding verification, consistent patch terminology and manifest-verified cumulative release packaging.

See [CHANGELOG](docs/CHANGELOG.md), [PATCH-NOTES](docs/PATCH-NOTES.md), [resource policy](docs/RESOURCE-POLICY.md), [security](docs/SECURITY.md) and [release identity](docs/RELEASE.md). Native Windows/WSL, remote-device and inference qualification remain separate from source tests. Changed-files ZIPs are source-tree overlays.

## Release history — major features and their introduction

Selected feature-bearing milestones in the development of LatticeVale, newest first. The version identifies when a capability was introduced or substantially expanded, not its current support or availability status. Many of these capabilities are carried forward in v14.7.4; later releases may change their implementation, defaults, or prerequisites. Routine bug fixes, documentation-only releases and maintenance-only releases without major capabilities are omitted. Same-version feature overlays are included under their release number. For current behavior, see [Features](docs/FEATURES.md); for the full release record, see the [Changelog](docs/CHANGELOG.md).

| Introduced or expanded in | Major feature improvement |
| --- | --- |
| **v14.7.4** | Cumulative patches: policy and replacement recovery, dependency/storage/shortcut reliability, relay and WSL/Matrix compatibility, resource verification and diagnostics. |
| v14.7.3 | Security hardening, alternate-donor resource recovery, WinGet classification and optional Honcho embedding verification. |
| v14.7.2 | Automatic official Honcho catalog plugin maintenance with profile-level activation checks; scoped Valkey/SearXNG, Honcho and QMD reconciliation; exact build receipts, deployed-image alignment audit, QMD indexing records, structured Windows phase/Linux operation logs, timed audit probes, manifest-based QC and statistics-based database maintenance; eligible catalog updates protect user pins and upstream consent, with activation assessed separately. |
| v14.7.1 | **New Dashboard: upstream gateway-hosted Hermes Webapp**, with authenticated migration, preserved ports/credentials/public URL/Tailscale routes and guarded rollback; upstream Kanban and multi-agent surfaces, with possible re-sign-in, no legacy parity guarantee, deferred customized layouts and no native Webapp-only bootstrap; PostgreSQL collation maintenance with validated logical backups; private QMD network and authenticated DirectML gateway. |
| v14.7.0 | Reproducible manifest-built release archives with commit provenance and checksums; resource decision history (`resources --explain` / `--json`); redacting Hermes/Kanban audit tools and opt-in disposable-stack live qualification. |
| v14.6.9 | Pressure-aware resource borrowing using cgroup memory-limit events and bounded CPU donation during memory/I/O pressure; later releases refine the burst policy. |
| v14.6.8 | Recorded registry digests in state audits; generated installer function/danger-zone index; atomic CPU/RAM replacement-budget recovery. |
| v14.6.7 | Journaled, ownership-checked resource rebalancing recovery after Compose container replacement, with bounded rollback and interrupted-transaction recovery; read-only Windows Element executable/signature audit. |
| v14.6.6 | Demand-driven CPU/RAM borrowing within conserved budgets, per-container CPU priorities and soft memory reservations; automatic update-on-availability checks on every Option 1 run. |
| v14.6.5 | Shared/standalone Matrix gateway-aware auditing and preservation of healthy gateways; model-aware QMD server/indexer memory floors. |
| v14.6.3 | Shared Hermes profile gateway with standalone opt-outs; separate Matrix identity, client URL and Tailscale hostname; preserved matching Serve routes; pre-install backup, APT and cleanup progress with per-run controls. |
| v14.6.2 | Latest-supported stable upstream convergence for managed applications and Honcho stable tags; compatible database/cache major versions, ABI-bounded DirectML dependencies, official NVIDIA toolkit channel and recorded resolved identities. |
| v14.6.1 | Direct certificate-validated Tailscale HTTPS checks, Matrix client discovery/login verification and dedicated remote-access diagnostics (installer-time second-device challenge superseded in v14.6.3). |
| v14.6.0 | Canonical hardware/backend-aware architecture and unified adaptive resource budgeting (policy v13); independent CPU, CUDA, ROCm, Vulkan, DirectML and native Ollama capability classification; GPU opt-out, DirectML fallback policies and read-only architecture diagnostics. |
| v14.5.46 | DirectML host-RAM admission, bounded supervisor backoff and hardware-aware inference threads. |
| v14.5.44 | Dedicated DirectML WSL/device preflight, including execution checks for existing managed environments. |
| v14.5.43 | Universal cumulative Resume / repair for recognized older managed stacks, with verified pre-migration backup and no required intermediate installer releases. |
| v14.5.42 | Multi-GPU inventory, VRAM-aware context and shared DirectML/Ollama GPU budgets; actual offload verification; fingerprinted resource-policy reports and six-shard regression runner. |
| v14.5.4 | DirectML VRAM admission, adaptive context reduction, low-memory model loading and safe fallback when the selected model cannot fit. |
| v14.5.3 | Opt-in experimental DirectML local text inference through a WSL-host OpenAI-compatible gateway, isolated dependencies, bounded inference and idle unload; Ollama text fallback and separate Ollama embeddings. |
| **v14.5.2** | v14.5.2 — cleanup / reclaim disk space maintenance release: isolated Option 7 for safe storage reclamation, selectable cleanup categories and recovery access below the ordinary repair free-space threshold. |
| **v14.5.1** | Model- and profile-topology-aware resource admission, adaptive CPU/RAM ceilings (resource policy **v9**), startup-time hardware reassessment, live quota convergence and OOM-aware repair diagnostics. |
| v14.5.0 | Read-only WSL-native repair planning (`manage.sh plan` / `repair --plan`), local/free-path auditing and checkpoint/override inspection without granting new mutation authority. |
| v14.4.85 | Bundle-owned pre-update recovery backups with PostgreSQL dumps and quiesced file snapshots; fresh combined Windows/Linux verify-only report; transactional default Matrix identity rebuild preserving secondary profiles. |
| v14.4.83 | Protected Ollama memory floor; managed Redis/Valkey host-memory prerequisite; canonical public install/uninstall launchers; Ubuntu Pro removed from managed setup choices. |
| v14.4.81 | Bounded WSL launch recovery with same-distro re-probing and explicitly approved NAT compatibility recovery; no distro/VHDX mutation. |
| v14.4.8 | Managed Local Browser/Chromium defaults and web extraction timeout, preserving explicit user-selected providers. |
| v14.4.7 | Keyless public-page extraction alongside SearXNG through a lightweight built-in provider; bounded requests, redirect validation and private-address/SSRF protections. |
| v14.4.3 | RAM-aware allocator, Synapse cache and PostgreSQL buffer tuning; ownership-aware uninstall preserving shared infrastructure and referenced Windows helpers. |
| v14.3.42 | Separate dry-run-first clean-host reset utility with explicit destructive confirmations; normal install/repair/uninstall remains separate. |
| v14.3.41 | Host-owned WSL networking, support for existing NAT/mirrored configurations without automatic global mode changes, and separate opt-in host recovery tooling. |
| v14.3.38 | Managed Kanban routing and task-context guards, real profile-roster validation, durable artifact guidance and skill-authoring/recovery policy with preserved user approvals. |
| v14.3.37 | Dedicated controlled software update/repair option (Option 6), backed by recovery backups and ownership-scoped package/image/source refresh; persistent state and custom overrides preserved. |
| v14.3.35 | Retryable pending secondary Matrix activation during repair/start without blocking otherwise verified stack setup. |
| v14.3.30 | Unified NAT/mirrored compatibility for native Ollama and Tailscale, dynamic WSL target discovery and topology-aware relay bindings; later releases leave global networking host-owned. |
| v14.3.21 | First-party safe uninstaller preserving stack data by default, separately confirmed full purge, exact Windows integration ownership checks and optional WSL configuration restoration. |
| v14.3.9 | Provision-now, activate-later secondary Matrix profiles with explicit `matrix-profile-finish` completion command. |
| v14.3.5 | Optional Windows-native Ollama backend via a scoped Windows-to-WSL relay; Hermes/Honcho routing without a second managed Ollama instance; selected-distro GPU preflight. |
| v14.3.4 | Explicit host/system-affecting installation questionnaire, confirmed distro/user selection and user-controlled WSL lifetime and vault choices. |
| v14.3.0 | Read-only hardware/resource and loaded-model CPU/GPU offload diagnostics, plus configured-image age reporting. |
| v14.2.0 | Explicit Ollama CPU/NVIDIA/AMD acceleration choices with automatic fallback; adaptive per-service CPU/RAM limits and unified exact source-manifest validation. |
| v14.1.1 | LatticeVale rebrand with backwards-compatible migration of managed artifacts; exact source-tree verification and multi-distro safety checks. |
| v14.0 | Independent Matrix identities, encrypted rooms, credentials and supervised gateways for named profiles; credential-safe profile cloning, selectable Obsidian vault, per-install Windows Start/Shutdown shortcuts and source-verified public installer. |
| v13.16.6 | Automatic Kanban orchestration, configurable worker caps, Windows-local Obsidian/QMD integration, two-hour default indexing and sender-scoped Matrix reaction approvals. |
| v13.16.0 | Preservation-aware repair maintenance, storage reporting, bounded container logs and normal database maintenance. |
| v13.15.0 | Standard private Matrix HTTPS on port 443, retained cross-signing recovery material and passive logon relay independent of full stack auto-start. |
| v13.14.0 | Separate WSL service-instance lifetime and Windows logon auto-start choices, with persistence verification and on-demand stack lifecycle. |
| v13.13.0 | Persistent native Windows Tailscale TCP relay replacing portproxy; encrypted Matrix rooms from creation and stable bot device identity. |
| v13 | Version-aware recovery checkpoints, live verification before resuming, targeted QMD diagnostics/index recovery and recovery tied to the existing stack owner. |

## Current documentation and upgrade compatibility

See [QUICKSTART.md](docs/QUICKSTART.md), [REPAIR.md](docs/REPAIR.md),
[GPU-BACKENDS.md](docs/GPU-BACKENDS.md), [DIAGNOSTICS.md](docs/DIAGNOSTICS.md),
[RESOURCE-POLICY.md](docs/RESOURCE-POLICY.md), and
[ARCHITECTURE.md](docs/ARCHITECTURE.md) for the current operational details.
Read-only diagnosis includes `./manage.sh repair --plan`; the secret-free
`resource-policy-report.txt` records derived resource budgets. Derivation proceeds
**options → hardware → backend capability/health → resource policy → generated runtime configuration**.

For **any recognized older installer-managed LatticeVale installation**, use a complete, verified v14.7.5 installer source release and choose **Resume / repair installation**.
Changed-files ZIPs are **source-tree overlays**; never extract it directly into a live `~/hermes-stack`.
Historical patch archives are **not a v14.7.5 installation requirement**.
The v14.6.6 update-on-availability policy uses the v14.6.2 upstream resolver **without an elapsed-day gate**;
a **bundle-version change by itself** does not trigger an unrelated managed software refresh.

## Historical v14.6.x release context — inherited capabilities

The v14.6.2 bootstrap staging correction, v14.6.6 CPU/RAM demand scheduler,
v14.6.7/8 transaction/rebind protections and v14.6.9 memory-pressure safeguards
are inherited by v14.7.4. Their individual patch instructions belong in
[CHANGELOG.md](docs/CHANGELOG.md), not this current-release guide.

The earlier **Ubuntu Pro integration removed** policy does not uninstall an
independently installed or attached Ubuntu Pro account. Existing Linux-user
remote management still targets the selected account:

```powershell
$LinuxUser = Read-Host "Enter the Linux user selected for LatticeVale"
wsl -d $Distro -u $LinuxUser -- bash -lc './manage.sh status'
```

### v14.5.1 — adaptive CPU/RAM/OOM reliability patch (policy evolution)

The earlier resource policy **v9** introduced model-aware admission and tracked
`HostConfig.Memory`, `HostConfig.NanoCpus`, and `OOMKilled=true` (including
a 4608 MiB regression case). The earlier policy has evolved into policy v13
and the inherited 14.7.0 controller, which are authoritative today. The
underlying adaptive resource capability remains part of LatticeVale.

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

Structured installer phase logs are written under `%LOCALAPPDATA%/LatticeVale/logs/` and `~/hermes-stack/logs/installer-events.jsonl`. See [REPAIR.md](docs/REPAIR.md) for qualification boundaries.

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
- Ollama GPU-verification using bounded post-load `ollama ps` evidence so Auto GPU fallback is re-budgeted as CPU and forced GPU modes fail closed when offload is not proven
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
