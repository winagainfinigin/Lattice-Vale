# LatticeVale v14.7.5 — Stable

> **v14.7.5 plugin maintenance and research candidate (stable release line, qualification pending):** The v14.7.5 source remains a pre-test candidate, not a fully qualified public release. See [Testing](TESTING.md) for the outstanding deterministic, Windows/WSL and live qualification gates.  See [Security](SECURITY.md), [Changelog](CHANGELOG.md) and [Testing](TESTING.md). Manifest-built release artifacts and opt-in live Windows/WSL qualification are available; target hardware qualification remains separate.

- **Honcho compatibility:** the adaptive transport timeout is written to each eligible managed profile's supported `config.yaml` `honcho.timeout` fallback rather than the removed legacy JSON key. Preserve explicit YAML/environment settings and migrate only a provable former local timeout without touching host identities. An upstream schema-2 backup may provide the former setting; ambiguous or custom selections defer.
- **Managed plugin verification:** `python3 -B ./managed-plugins.py verify --stack "$PWD"` as the stack owner separates catalog availability, generated manifest identity, live dependency activation, fresh-profile effective timeout, and Honcho HTTP readiness. It does not update plugins, grant consent, clear journals, restart services, or assert actual memory I/O. Existing active chats may retain their original configuration.
- **Kanban research:** the existing generated policy declares `provides_hooks: [pre_tool_call]`. Strongly identified exhaustive research created through supported Hermes tool calls gets workload-bounded goal mode and an append-only evidence contract, subject to explicit goal-mode opt-out. The completion/review hook reconciles source pages, dates, unique document IDs/URLs, attachment digests, and reviewed/untruncated item records. It does not guarantee the truth of remotely reported totals or the model's reading, or intercept direct operator CLI/dashboard transitions. No new upstream plugin, package, or global update authority is introduced.
- **Preservation:** install-options schema 24 and runtime policy schema 13 are unchanged; a consistent 14.7.4 -> 14.7.5 repair stages the updated integration revision without forcing unrelated software refresh. Retain backups and verify live Windows/WSL, gateway, and research workloads separately.

See [the historical 14.7.0 release review](RESOURCE-POLICY-14.7.0-REVIEW.md), [optional audit tools](TOOLS.md), and [Windows/WSL qualification matrix](WINDOWS-INTEGRATION-TEST-MATRIX.md).

> **14.6.7 same-version budget-aware repair and Element/Adlice triage (2026-11-13):** If a verified Compose replacement restores a previously lent memory ceiling, the bounded-burst controller can recover the small resulting overage from unchanged, safely measured donors. It preserves valid leases and fails closed when reclaimable cgroup headroom is insufficient. An optional read-only Element Desktop file/signature/hash audit assists Adlice detection triage but cannot declare an alert false or modify antivirus exclusions. See [Resource Policy](RESOURCE-POLICY.md), [Repair](REPAIR.md), [Diagnostics](DIAGNOSTICS.md), [Security](SECURITY.md), and [Testing](TESTING.md). Live Windows/WSL and a new CI run remain separate verification gates.

> **v14.6.5:** Windows Tailscale setup validates the local relay, Serve listener, and Matrix client API without a second-device page challenge. Permitted tailnet devices use the displayed service URL; exact matching Serve rules remain in place without a restart. Existing Synapse identity stays authoritative; Matrix ID domains, Element URLs, and Tailscale hostnames remain separate. The same-version patch keeps speculative repair probes quiet, waits boundedly for shared-gateway convergence before migration decisions, and accepts migration timeout/nonzero status only after strict live convergence succeeds. Existing-stack repairs include pre-install backup progress with a per-run skip, planned Ubuntu APT refresh progress with a per-run skip, streamed cleanup output, and a fast path that skips unnecessary cache/staging cleanup when the WSL root has at least 2 GiB free. Schema 24 remains compatible.

> **v14.6.2 Patch:** fixes the original v14.6.2 Linux bootstrap staging typo that duplicated an `install -m 0644 ... \` command immediately before the `compatibility.conf` copy. The defect could stop Resume / repair or Update / repair with `install: target .../compatibility.conf: Not a directory`. The patch changes no schema, data layout, managed-update policy, database-major bounds, DirectML/PyTorch compatibility envelope, or explicit user overrides. Apply the patch and rerun the installer; no uninstall or data reset is required.


> **v14.6.6 update policy:** Existing-install Option 1 checks current supported Ubuntu/Docker package candidates, installer-owned Docker image registry digests, the QMD npm release, and the official Honcho stable tag on every run, without a 30-day delay. It performs the existing compatibility-bounded managed refresh only when an update/missing managed component is established; otherwise it uses the local-first recovery path. Remote errors are reported as unverified and do not trigger a speculative refresh. Option 6 remains the explicit forced refresh. Selected user overrides, database major limits, native Windows Ollama ownership, and persistent state remain preserved. The deprecated `MANAGED_REPAIR_REFRESH_DAYS` value is retained for older metadata compatibility but is not a refresh trigger.


> **Current documentation set:** v14.7.5. Repository/release packaging rules are documented in [GITHUB-REPOSITORY.md](GITHUB-REPOSITORY.md); historical v13 notes are repository-only archives.


**Current source candidate:** v14.7.5 retains the canonical architecture and latest-supported managed upstream resolution while preserving hardware discovery, backend capability/health/selection, resource-policy calculation, canonical validation, diagnostics, and repair dependency tracking. Start with [QUICKSTART.md](QUICKSTART.md); task-oriented current docs are now separate from historical changelog material.

**Architecture:** durable choices stay in `install-options.json`; generated Windows/WSL hardware, backend, health, and resource-policy state lives under `data/latticevale/` with explicit schemas and fingerprints. DirectML, CUDA, ROCm, Vulkan, native-Windows Ollama, and CPU are capabilities rather than vendor assumptions.

**Historical 14.5.47 repair patch lineage:** the revised 14.5.47 package accepted its schema-21 repair state and used one canonical policy-v11 host-memory calculation for both generation and verification. DirectML host reserve is derived from WSL-visible RAM independently of Linux-native GPU enumeration, while managed Ollama continues to resolve Auto among CUDA, ROCm, Vulkan, and CPU based on the devices it can actually use.

**GPU paths:** managed Ollama supports Auto, CPU, NVIDIA CUDA, AMD/ROCm, and Vulkan; DirectML remains an optional WSL-host text backend with Ollama fallback; native Windows Ollama remains user-owned. Vulkan requires an existing WSL `/dev/dri/renderD*` device and real `ollama ps` offload proof before GPU execution is trusted. LatticeVale never installs/replaces Windows/vendor display drivers.

**Release qualification:** the current v14.7.5 release requires exactly 154 deterministic fixtures across six shards, both resume simulations, source-tree contamination checks, the 14.6.2 and 14.6.4 upgrade baselines, exact declarative release-content/source-manifest verification, and fresh-extraction ZIP byte equivalence before artifacts are publishable.

**Resource diagnostics:** `~/hermes-stack/resource-policy-report.txt` remains the secret-free explanation of resource policy v13, GPU/offload state, generated ceilings, and hardware/policy fingerprints; `./manage.sh audit` independently verifies the same state.

**Managed-upstream visibility:** `./manage.sh status` reports the configured stable channels and channel age without performing a network freshness check; Option 6 or a due managed-refresh cycle performs the actual upstream resolution.

> **v14.5.2:** historical cleanup/recovery release. It added the isolated Option 7 cleanup/reclaim path and a low-space recovery gate that permits only Verify or Cleanup for a recognized managed stack below the ordinary repair floor. It otherwise inherited v14.5.1 resource policy v9, OOM-aware audit/repair detection, model-aware managed-Ollama sizing, and live Docker CPU/RAM convergence unchanged. Current installs and repairs should use the verified v14.6.7 full installer; Option 7 remains available there.

> **v14.4.85:** prior direct-install release. It promotes the accumulated pre-release reliability fixes into a normal versioned release, retaining the v14.4.84 WSL lifecycle repair while adding startup-aware reconcile/post-gateway readiness, exact checked gateway lifecycle handling, a bundle-owned Option 6 pre-update safety backup that can safely read container-owned persistent files, and a useful Option 3 read-only verification report. Existing v14.4.84 installs should run the full v14.4.85 release and choose Resume / repair.

> **v14.4.84 Patch 1:** same-version public patch. Existing v14.4.84 installs should run the Patch 1 full release and choose Resume / repair. It waits for Synapse/Docker DNS from inside `hermes-agent` before Matrix gateway reconciliation and makes audit detect false-running disconnected gateways. Fresh installs use the same ordering.

> **v14.4.84:** prior lifecycle-repair release. It removes targeted `wsl --terminate` from the Windows Shut Down shortcut and adds a Resume / repair migration that detects the exact legacy installer-owned helper, performs bounded `wsl --shutdown` + `WslService` transport recovery, verifies the same distro, and rewrites the shortcut. It retains v14.4.83 resource policy v4, Redis/Valkey overcommit, Ubuntu Pro removal, and canonical public launchers. Its WSL lifecycle protections are inherited by v14.4.85. See [`PATCH-NOTES.md`](PATCH-NOTES.md) and [`SUPPORT.md`](SUPPORT.md).

**Unofficial, inspectable WSL2-native self-hosted Hermes Agent platform with a Windows bootstrap/host-integration layer.**

LatticeVale deploys and repairs Hermes Agent inside an **existing supported Ubuntu WSL2 distro** using Docker Engine/Compose; core runtime and lifecycle operation remain in WSL. Optional integrations include the Hermes Dashboard, named profiles, Kanban orchestration, Matrix/Synapse, SearXNG, QMD/Obsidian, Honcho memory, managed or native-Windows Ollama, private Windows Tailscale access, adaptive container resource ceilings, Ubuntu/WSL maintenance policy, and Windows lifecycle helpers.

**v14.4.6 corrects adaptive-resource audit fingerprinting when WSL is processor-limited below the Windows host and avoids version-only managed refreshes.** The audit now uses the process-visible CPU set, matching the `nproc` semantics used to generate and refresh policy v3. Resume / repair no longer pulls/rebuilds managed components merely because `VERSION.txt` changed; refresh is driven by the managed-refresh revision, 30-day age gate, missing legacy state, or explicit Option 6. This means 14.4.5→14.4.6 can apply the audit fix without rebuilding healthy images, while 14.4.2→14.4.6 still adopts the cumulative component/runtime changes because its refresh revision and adaptive-policy version are older.

**v14.4.5 introduced the current repair-convergence mechanics over v14.4.4.** It makes adaptive RAM policy v3 an explicit repair obligation instead of relying on a possibly completed `prepare_config` checkpoint, reconciles changed Compose resource policy into running containers, and prevents final success while runtime policy is stale. v14.4.85 retained those mechanics and the v14.4.83 migration of enabled policy-v3 state to policy v4; v14.5.1 advanced enabled adaptive state to policy v9; v14.5.2 retained that policy unchanged while adding cleanup/recovery; v14.5.4 advanced the DirectML/low-memory branch to policy v10; and v14.5.42 advanced enabled adaptive state to policy v11; v14.5.47 retained policy v11 and the v14.5.44 DirectML/v14.5.43 migration work; current v14.6.7 retains canonical policy v13 while retaining those repair-convergence, Hermes/web maintenance, and managed-refresh guarantees.

For detailed history, use `CHANGELOG.md`. Detailed implementation/audit notes for the v14.x patch line are consolidated in `PATCH-NOTES.md`; the v13 archive remains under `legacy-patch-notes/`.

### Release layout (v14.4.1+)

The extracted release root is intentionally kept clean:

- `installer/` — public PowerShell entry points and `SOURCE-SHA256SUMS.txt`;
- `docs/` — operator, security, release, feature, support, and patch documentation;
- `LatticeVale-Core/` — installer/runtime implementation;
- `tools/` — maintenance/release helper scripts;
- `.github/`, `.gitattributes`, `.gitignore` — Git/GitHub metadata kept at repository root;
- `README.md` and `LICENSE` — conventional GitHub landing/legal files kept at repository root.

Run public entry points from the repository root using `./installer/...` as shown below.

### Inherited v14.4.3 RAM-efficiency policy

When adaptive container resource limits are enabled, current policy v13:

- CPU ceilings scale from processors actually visible to WSL (`nproc` semantics): Hermes about 75%, managed Ollama 100%, medium services about 50%, light stores about 25%, with a one-CPU minimum. Hermes may rise toward 100% when additional Matrix-enabled profile workload or Kanban concurrency above 3 increases in-container work; this workload signal does not imply one resident gateway process per shared profile.
- Memory minima are computed only from enabled services and configured Hermes workload. The compatibility-named `MATRIX_PROFILE_GATEWAYS` policy input counts Matrix-enabled secondary profile workload, including adapters served by the shared host gateway; it is not a count of independent resident gateway processes. The 1024 MiB Hermes baseline covers the common profile load and Kanban concurrency up to 3; additional profile/Kanban pressure adds bounded headroom, capped at a 4096 MiB topology floor. If those minima cannot fit inside the post-reserve container budget, policy refuses the plan instead of shrinking containers into implausibly small hard limits.
- Clean/repair/start reconciliation verifies effective Compose `mem_limit` and `cpus` against live Docker `HostConfig.Memory` and `HostConfig.NanoCpus`; user `compose.override.yaml` remains final and authoritative.


- derives host reserve, DirectML host reserve, container budget, and service ceilings continuously from CPU/RAM actually visible inside WSL, with bounded safety floors/caps rather than fixed host-size bands;
- applies `MALLOC_ARENA_MAX` to long-lived glibc/Python services to limit allocator arena growth;
- derives Synapse cache and PostgreSQL `shared_buffers` tuning from live WSL resources plus the actual generated service allocations while preserving Honcho PostgreSQL's existing `max_connections=200`;
- keeps user `compose.override.yaml` last and authoritative.

The policy is applied on clean install and regenerated on repair/start when an older resource-policy revision or changed WSL CPU/RAM fingerprint is detected. LatticeVale does not set a global WSL memory cap or `autoMemoryReclaim`; current WSL memory-reclaim behavior remains host/user-owned.

### Inherited v14.4.3 uninstall hardening

Normal uninstall now refuses to continue if stack metadata indicates Docker runtime may still exist but the Docker daemon cannot be inspected. This avoids deleting Windows integration/state while restartable containers are left behind. It also preserves stack-specific helpers/configs still referenced by a retained task or shortcut, restores installer-owned `OLLAMA_HOST` state with a Windows environment-change broadcast, and removes shared Linux dockerd logging only when no other recognizable LatticeVale stack remains in the distro.

## Major capabilities

- Hermes Agent with the default profile plus optional named profiles and profile-specific provider/model choices.
- Optional Kanban orchestration with triage, profile-aware dispatch, concurrency controls, review, and durable task results.
- Agent-managed reusable skills. Fresh installer-managed profiles default `skills.write_approval` to `false` when no explicit setting exists, allowing automatic skill writes; repair/update preserves an explicit existing choice.
- Optional Matrix/Synapse with PostgreSQL, encrypted managed rooms, and optional dedicated profile Matrix identities/rooms.
- Optional SearXNG, QMD, Windows-local Obsidian integration, Honcho memory, and Hermes Dashboard.
- Managed WSL/Docker Ollama or integration with a separately installed native Windows Ollama backend.
- Optional Auto/CPU/NVIDIA/AMD-ROCm/Vulkan managed-Ollama acceleration when prerequisites are verified.
- Optional adaptive per-container CPU/RAM ceilings based on WSL-visible resources.
- Optional Windows Tailscale Serve exposure for selected private services; public Funnel is not the managed path.
- Preservation-first Resume/repair, scoped component changes, read-only verification, provider/profile reconfiguration, advanced recovery, controlled latest-supported update/repair, backup, and lifecycle tooling.
- Separate dry-run-first clean-host reset tooling for an intentionally destructive WSL/LatticeVale rebuild.

See **`FEATURES.md`** for the complete current feature and installer-option reference, **`Instructions.txt`** for procedures, **`Installer Description.txt`** for capability/configuration explanations, and **`SECURITY.md`** for trust and privilege boundaries.

### GPU acceleration and resource ceilings

When **LatticeVale-managed WSL/Docker Ollama** is selected, LatticeVale can use **Auto**, **CPU**, **NVIDIA**, **AMD/ROCm**, or **Vulkan** acceleration. v14.3.5 probes the **selected Ubuntu distro** before a forced GPU mode is accepted; Windows GPU presence alone is not treated as container readiness. Auto enables an accelerator only after its WSL/Docker prerequisites pass and otherwise falls back to CPU. Forced NVIDIA requires `/dev/dxg` plus a working WSL `nvidia-smi` probe before selection and may then install/configure the tested NVIDIA Container Toolkit 1.20.0 package set; a complete newer toolkit is preserved. The managed Ollama Docker AMD/ROCm path requires x86_64 plus `/dev/kfd` and `/dev/dri`; `/dev/dxg` alone is not assumed to satisfy that path. On repair, an unusable saved forced mode is explicitly reconciled before bootstrap.

**Native Windows Ollama is an optional advanced integration.** It crosses Windows/WSL/Docker networking and firewall boundaries; users who prefer the smallest integration surface should select LatticeVale-managed WSL/Docker Ollama instead. See `NATIVE-OLLAMA-INTEGRATION.md` and `WINDOWS-INTEGRATION-TEST-MATRIX.md`.

Alternatively, if native Windows Ollama is installed, LatticeVale detects the installation separately from its runtime state. If the local API is stopped, setup clearly states that native Ollama must be running, and selecting the native option can explicitly launch that existing installation and re-probe it. Once a Windows-local API and a safe relay topology are both verified, the questionnaire offers **native Windows Ollama**. The selected models do **not** need to be downloaded manually first: LatticeVale queries Ollama's model list, pulls missing selected models through the native API when needed, verifies the requested embedding capability directly through that already-verified API path, and routes Hermes/Honcho to it. It does **not** install/update native Ollama or choose its Windows GPU backend. Its preferred private transports do not change `OLLAMA_HOST`; only the explicitly accepted v14.3.18 direct-WSL fallback changes that bind setting, with installer-owned firewall scoping and rollback. Native Ollama therefore retains its own Windows GPU/Vulkan/ROCm behavior and Windows model store. If either the API or relay path is not verified, this option is not offered.

`./manage.sh status` reports detected VRAM/loaded-model evidence for the managed backend; native mode instead reports the reachable Windows Ollama runtime as externally owned.
The configured managed-channel **policy age** shown by status/verify remains an offline visibility signal and does not itself query upstream registries. Periodic repair refreshes are driven by the installer-managed refresh timestamp, not by that displayed pin-age value.

New installs can enable adaptive Docker CPU/RAM ceilings derived from the resources visible to WSL. These are **per-container ceilings**, not reservations or a global cap on aggregate WSL memory use; Windows/WSL global resource policy remains separate. Repairs of pre-v14.2 installs default to their prior unrestricted behavior, and a user-maintained `compose.override.yaml` is merged last so deliberate local overrides win.

## Security and review before running

This project intentionally ships as **plain-text PowerShell, Bash, Python, YAML, and configuration files**. The release contains no compiled installer executable, no Python bytecode, no encoded PowerShell payload, and no `curl | bash` bootstrap path. You can inspect every installer action before execution.

Recommended review flow:

```powershell
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File .\installer\verify-release.ps1
```

Then inspect at minimum:

- `installer\Install-LatticeVale.ps1`
- `LatticeVale-Core\Install-LatticeVale.ps1`
- `LatticeVale-Core\linux\bootstrap.sh`
- `LatticeVale-Core\stack\configure-stack.sh`
- `LatticeVale-Core\stack\compose.yaml`
- `docs\SECURITY.md`

`installer\SOURCE-SHA256SUMS.txt` records hashes for every shipped release file except the manifest itself. For a GitHub release, also compare the **ZIP SHA-256** shown on the release page with `Get-FileHash` before extracting/running it.

The supported launch command uses a **single isolated child PowerShell process** with an execution-policy override:

```powershell
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File .\installer\Install-LatticeVale.ps1
```

`-ExecutionPolicy Bypass` applies only to that spawned `powershell.exe` process; it does not change LocalMachine or CurrentUser policy. It is a convenience for running reviewed unsigned source, **not** a trust or malware-verification mechanism. Review the files and hashes first.

See [SECURITY.md](SECURITY.md) for privileges, network exposure, secret handling, supply-chain boundaries, and vulnerability reporting.

### Evidence and release-history note

Current LatticeVale release history is consolidated in `CHANGELOG.md`. The original granular pre-LatticeVale v13 patch notes from the v13.16.6 bundle are also preserved verbatim under `docs/legacy-patch-notes/hermes-wsl-foundry-v13/` as an explicitly archival reference. That history is **not** a substitute for an independently verifiable Git commit/release history. Claims about prior live troubleshooting come from the project handoff/history that produced this source bundle and should be treated as project-reported unless independently reproduced. The current release should be judged by its inspectable source, reproducible tests, published hashes, CI results, and real-platform smoke testing.

## Requirements

- Windows 10/11 **x64/AMD64**, build 19041+
- Windows PowerShell 5.1 or PowerShell 7.x
- Microsoft WSL already installed and working
- Existing Ubuntu **22.04, 24.04, or 26.04** distro running as **WSL2**
- Selected Ubuntu distro architecture must be **amd64/x86_64** for the distributed LatticeVale bundle
- Normal non-root Ubuntu user with sudo access and Linux home under `/home/...`
- Windows Administrator access
- Internet access for packages/images/models selected during installation
- If native Windows Ollama is selected, enough free space in its Windows model store for any selected models that are not already present; LatticeVale can pull those missing models automatically through the native Ollama API
- Fresh installs: the Windows volume backing the chosen WSL distro must be **over 50 GiB total capacity and have at least 50 GiB free**

LatticeVale **does not install, import, unregister, convert, move, or repair WSL itself**. Fix a broken WSL installation separately before running LatticeVale. If a selected option needs a global `.wslconfig` change, LatticeVale detects other running WSL distros and asks before performing the required global WSL shutdown.

## Local customization and forks

LatticeVale's own source and documentation are released under the **MIT License**. You may inspect, copy, modify, fork, publish, redistribute, and adapt the installer for your own system or environment, subject to the MIT license notice requirements. System-specific forks are allowed; the published compatibility policy is the tested baseline for the official bundle, not a restriction on what you may change in your own copy.

If you customize the installer:

- Clearly identify the build as modified/downstream when sharing it; do not represent a changed bundle as an unmodified official LatticeVale release.
- Keep secrets, generated WSL data, backups, tokens, recovery keys, and machine-specific private state out of source control.
- If you change a file covered by `installer\SOURCE-SHA256SUMS.txt`, regenerate the manifest with `tools\New-SourceManifest.ps1` after all edits and run `installer/verify-release.ps1` before distribution.
- If you expand OS/version/architecture support, update `LatticeVale-Core/compatibility.conf` and the related tests instead of merely bypassing a preflight blocker. Verify every affected container image, package source, networking path, and GPU/runtime assumption for the new target.
- Third-party software fetched or built by LatticeVale retains its own license and terms. The MIT license for LatticeVale does not relicense those projects; see `THIRD-PARTY-NOTICES.md`.

Upstream contributions should remain portable and preservation-first, but a private or downstream fork may intentionally contain system-specific defaults as long as the maintainer understands and documents the resulting compatibility boundary.

## Quick start

1. Download the versioned release ZIP from GitHub and extract it. The ZIP filename may include the release version, but its single top-level folder is always named `Lattice-Vale`.
2. Open the extracted `Lattice-Vale` folder.
3. Optionally verify source hashes:

```powershell
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File .\installer\verify-release.ps1
```

4. Open **PowerShell as Administrator** in that folder and run:

```powershell
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File .\installer\Install-LatticeVale.ps1
```

To target a distro explicitly:

```powershell
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File .\installer\Install-LatticeVale.ps1 -DistroName Ubuntu-24.04
```

`installer/Install-LatticeVale.ps1` verifies the included source manifest by default, then invokes the full readable installer at `LatticeVale-Core\Install-LatticeVale.ps1`.

## What the installer asks

A fresh install uses an **explicit questionnaire**. LatticeVale does not silently choose optional host/system-affecting settings: Y/N, numeric, menu, and Tailscale-port choices require input. **Suggested values are guidance only** and are shown inline for applicable questions; pressing Enter alone does not select a suggested host/system choice. For Tailscale HTTPS exposure the standard suggestions are **9443 for Dashboard** and **443 for Matrix**. Where machine state can be safely detected (for example the Ubuntu distro timezone), it is shown and may be accepted rather than guessed. Existing saved LatticeVale choices remain reusable during Resume / repair or Change installed components.

The saved questionnaire records the desired system state so clean install and later repair use the same intent. Choices include:

Before the Honcho/local-AI questions, the installer now states the Ollama ownership boundary explicitly: **managed WSL/Docker Ollama can be installed by LatticeVale**, while **native Windows Ollama must already be installed on Windows**; if it is installed but stopped, setup can explicitly launch that existing copy before deciding whether it can be offered. LatticeVale never installs or updates the native Windows application.


- Dashboard
- named Hermes profiles and role descriptions
- whether each profile clones the default provider/model or selects its own
- Kanban and concurrency limits
- Matrix/Synapse
- whether each named profile gets its **own Matrix bot/room**
- Windows Tailscale remote exposure
- SearXNG
- QMD
- **Windows-local Obsidian vault path**
- Honcho / local Hermes AI
- Ollama backend ownership (managed WSL/Docker or verified existing native Windows Ollama when available)
- Ollama text/embedding model choices and managed acceleration policy
- optional adaptive per-container CPU/RAM ceilings
- WSL service lifetime policy
- optional Windows logon startup
- optional per-install Windows **Start / Shut Down desktop shortcuts**
- container timezone

If a profile is named `coder`, `researcher`, or anything else valid, Matrix provisioning follows **that exact profile**, not a hard-coded `assistant` name. Its Matrix gateway starts only after that profile's actual configured model is verified, whether the model was cloned from `default` or selected independently.

## Clean install, Resume / repair, and Update / repair

**v14.3.38 integration-policy migration:** clean installs write the current managed Kanban/skill policy immediately. Existing managed stacks re-run the integrations stage on the next mutating installer run even if an older integrations checkpoint was complete. This migration edits only the default profile plus profiles recorded as LatticeVale-managed; user-created profile configuration files are not rewritten, although valid user-created profile names remain eligible routing targets.

**Fresh install** creates a new LatticeVale-managed stack in the chosen user's Linux home.

Before starting a Windows **Resume / repair** or **Update / repair** install, use the v14.4.84 **Shut Down LatticeVale** shortcut to stop the managed stack when available. Do not target-terminate the distro. If the installer detects an older installer-owned shutdown helper that still contains `wsl --terminate`, it performs a bounded `wsl --shutdown` + `WslService` recovery/re-probe and then replaces that helper during the repair run.

**Resume / repair** is preservation-first, but it is not guaranteed to be update-free. It reconciles generated configuration, ownership, Compose state, selected services, Matrix/Tailscale integration, bounded maintenance, and health checks while preserving persistent application state. Option 1 checks supported installer-owned upstream package/image/source updates on every run and remains local-first when it confirms no managed update is available. It performs a compatibility-bounded refresh when an update or required managed component is established; unverified remote status does not trigger speculative pulls. Explicit user-owned overrides and unrelated Ubuntu packages remain untouched.

**Update / repair installer-managed software** is the controlled on-demand updater for an existing managed stack. Choose it when you want to force the **latest supported stable upstream** software now, irrespective of Option 1's on-availability result. It first requires a verified **bundle-owned pre-update safety backup** that is independent of the currently installed `manage.sh`, then forces the managed refresh and runs the normal repair/verifier sequence. The backup helper can read container-owned persistent files, validates its database dumps/archive, restores the previously-running containers, and fails before refresh with step-specific diagnostics if the backup is not trustworthy. This is the recommended way to use a newer LatticeVale release as an updater.

The controlled updater covers the installer-managed layer: LatticeVale prerequisite/Docker packages, stable application image channels (Hermes, Matrix/Synapse, SearXNG, Ollama), QMD's stable npm channel, the newest stable Honcho semver tag when its checkout is proven installer-owned, and supporting references. Stateful database majors and the DirectML/PyTorch ABI remain compatibility-bounded. Persistent Matrix/Honcho databases, Hermes profiles/memory/sessions, credentials, Ollama models, vault/workspace files, and explicit custom image/source overrides are preserved. Separately owned **native Windows Ollama is not updated by LatticeVale**.

`./manage.sh update` uses the same latest-supported managed-upstream resolver as Option 6, including override preservation, stable-tag Honcho selection, compatibility-bounded stateful majors, exact artifact recording, and verification.

## Profile-specific Matrix

When Matrix and named profiles are enabled, each selected Matrix-enabled profile can receive:

- its own `@<profile>:hermes.local` account
- its own access token and stable device ID
- its own encrypted room or an explicitly adopted existing encrypted room
- installer-created rooms pinned and verified at Matrix room version **10**
- its own E2EE/recovery state
- its own room/user allowlists
- routing through the shared Hermes host gateway by default, verified through `served_profiles` plus the namespaced `<profile>:matrix` adapter state; an explicit user-owned `gateway.standalone: true` choice retains its own exact Docker/s6 gateway and `matrix` adapter state

Existing Matrix identities, including `@hermes:hermes.local`, are preserved. Fresh local-only installs use `hermes.local`; fresh remote-capable installs resolve the authenticated Tailscale hostname before creating accounts. Element's homeserver URL remains a separate client setting, and existing `.local` identities require manual URL entry for remote clients. If an older LatticeVale release created a managed room at another version, Resume / repair preserves that room and creates a replacement encrypted v10 room; it does not attempt an in-place downgrade. LatticeVale does not use an invented `matrix2` configuration namespace. Installer-managed Hermes profiles converge to the shared host gateway after provisioning while preserving explicit standalone choices.

## Obsidian/QMD

When Obsidian is selected, the installer asks for the **Windows-local vault path during the initial questionnaire**. The selected Windows drive path is translated through WSL's configured Windows-drive mount root (normally `/mnt`, but custom `wsl.conf` roots are supported), verified as Windows-backed storage with `findmnt`, and mounted into Hermes/QMD as `/vault`.

Do not point native Windows Obsidian at `\\wsl.localhost\...` for this LatticeVale vault design.

## Everyday management

If the optional Windows shortcuts are selected, LatticeVale creates two current-user desktop shortcuts named for the chosen distro/Linux user:

- **Start LatticeVale** — starts that distro, ensures Docker is available, then runs `./manage.sh start`, so only the services selected for that exact LatticeVale install are started.
- **Start LatticeVale / Shut Down LatticeVale** — invoke the stack lifecycle directly with WSL `--cd <stack> -- ./manage.sh start|stop`, avoiding the older nested `bash -lc` positional-argument wrapper that could fail with exit 127.
- **Shut Down LatticeVale** — if that distro is running, runs `./manage.sh stop` (including its managed Windows relay) and intentionally leaves the WSL distro running. It never uses targeted `wsl --terminate` or global `wsl --shutdown`.

The shortcut launcher is plain-text source at `LatticeVale-Core\windows\LatticeVale-Shortcut.ps1`; the installer copies it to the current user's `%LOCALAPPDATA%\LatticeVale` when the feature is enabled. Same-name shortcuts that are not provably LatticeVale-owned are left untouched.

From Ubuntu WSL:

```bash
cd ~/hermes-stack
./manage.sh start
./manage.sh stop
./manage.sh restart
./manage.sh verify
./manage.sh profiles
./manage.sh matrix-info
```

`./manage.sh status` and successful `verify` output include the configured image pins with the **LatticeVale pin date/age** (offline visibility only—no update check), plus a hardware/resource summary. When Ollama is selected, that summary includes GPU VRAM when it can be measured, a soft fit warning when the model artifact is already close to detected VRAM, and the `ollama ps` loaded-model runtime line when available.

`./manage.sh backup` creates a local backup with restrictive permissions and now reminds you that the archive may contain API keys, Matrix credentials, and other sensitive state. Encrypt or otherwise protect copies before putting them in cloud storage or on another system.

The Dashboard normally remains on `http://localhost:9119`. Matrix/Synapse is local unless the Windows Tailscale exposure option is enabled.


## Repair-state authority

Repair checkpoints are recorded in `.installer-state.json`, but they never override live validation. **The state file is only a hint**: repair stages still verify the components they own and rerun required migrations when the installed release changes.

In v14.4.5, adaptive runtime/RAM policy is reconciled outside the old `prepare_config` checkpoint. If policy v13 is missing/stale, the WSL-visible CPU/RAM fingerprint changed, or the Matrix-profile/Kanban topology changed, repair regenerates the installer-owned overlay, marks infrastructure/full-stack reconciliation pending, and requires a final live policy verification before declaring success.

Managed software refresh is policy-aware rather than version-number-driven. Normal Resume / repair checks supported upstream candidates on every run, without an elapsed-day gate, and refreshes only when required by confirmed updates, missing managed components or compatibility/recovery state. Option 6 explicitly forces the managed refresh; a bundle-version change alone does not.

## Uninstall

Open **PowerShell as Administrator** in the extracted LatticeVale folder and run:

```powershell
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File .\installer\Uninstall-LatticeVale.ps1
```

The uninstaller verifies the same release source manifest as `installer/Install-LatticeVale.ps1`, then asks which existing LatticeVale WSL stack to remove. Its default mode stops/removes the runtime and installer-owned Windows integrations while preserving `~/hermes-stack` for a later reinstall/recovery. **Full purge** permanently deletes that stack directory only after you type `PURGE`.

The uninstaller never unregisters the WSL distro. It also preserves shared/general prerequisites and applications that may predate LatticeVale or be used elsewhere, including Docker Engine/packages, native Windows Ollama, Windows Tailscale, Obsidian, Ubuntu Pro, and unrelated Windows firewall/tasks/settings. A separately selected Windows-backed Obsidian vault is outside `~/hermes-stack` and is never deleted by the purge.

For an intentionally **clean WSL/LatticeVale rebuild**, use `tools\Reset-LatticeVale-CleanHost.ps1` instead of making `installer\Uninstall-LatticeVale.ps1` more destructive. The clean-host reset is dry-run by default and, only when explicitly selected, can remove proven LatticeVale/legacy Foundry Windows integrations, unregister WSL distributions, remove global `.wslconfig*` state, uninstall the Store/MSI WSL app, and delete a verified LatticeVale source tree. It does not disable shared Hyper-V/VirtualMachinePlatform infrastructure or uninstall Tailscale/Obsidian. See `Instructions.txt` before using it.

## Repository layout

```text
installer/
  install.ps1                       Friendly verified install/repair entry point
  uninstall.ps1                     Verified conservative uninstall/purge entry point
  verify-release.ps1                Read-only source hash verifier
  SOURCE-SHA256SUMS.txt             Exact release-tree manifest
docs/
  README.md                         Complete project documentation
  SECURITY.md                       Security model and reporting
  SOURCES.md                        Official runtime download/source inventory
  RELEASE.md                        Maintainer release/audit checklist
  SUPPORT.md                        Public support/reporting guidance
  PATCH-NOTES.md                    Consolidated detailed v14.x patch/audit notes
  Instructions.txt                  Full setup + everyday-use guide
  Installer Description.txt         Concise project description
LICENSE                             MIT license for LatticeVale source
tools/New-SourceManifest.ps1        Deterministic release-manifest generator
tools/Reset-LatticeVale-CleanHost.ps1 Explicit dry-run-first clean WSL/LatticeVale host reset
LatticeVale-Core/
  Install-LatticeVale.ps1           Main Windows installer
  linux/bootstrap.sh                WSL bootstrap/recovery entry
  stack/configure-stack.sh          Stack configuration/reconciliation
  stack/compose.yaml                Docker Compose model
  stack/manage.sh                   Lifecycle/backup/verify/update tool
  stack/state-audit.py              Read-only state audit
  windows/LatticeVale-Shortcut.ps1 Inspectable Start/Shutdown shortcut launcher
  windows/LatticeVale-WindowsNativeServiceRelay.ps1 Optional WSL-only bridge to verified native Windows services
  tests/                             Regression/static fixtures
  AUDIT.md                             General audit/security invariants
  (CHANGELOG.md is canonical history; PATCH-NOTES.md preserves detailed v14.x implementation notes)
```

## Validation

The repository includes retained historical regression fixtures plus v14.3.9 secondary-Matrix manual-handoff coverage, v14.3.8 Matrix online-order/room-v10 coverage, and all earlier v14.3.x safety regressions, along with Bash syntax checks, Python compilation/static audit, Compose parsing, and a GitHub Actions workflow that parses every shipped PowerShell entry point with both Windows PowerShell 5.1 and PowerShell 7.

Container/static tests cannot honestly prove Windows Task Scheduler, a real WSL kernel, Windows Tailscale, and live Matrix clients end-to-end. Those boundaries are called out rather than silently treated as tested.

## Project status and attribution

LatticeVale is **unofficial** and is not affiliated with or endorsed by Nous Research, Microsoft, Tailscale, Matrix.org/The Matrix.org Foundation, Canonical, Obsidian, or other integrated projects. Product names are used descriptively for compatibility.

Third-party components retain their own licenses and security policies. **Honcho is upstream AGPL-3.0 software**; operators who modify Honcho and make that modified version available for users to interact with over a network should review AGPL-3.0 Section 13 and the upstream license. LatticeVale does not relicense Honcho. See `THIRD-PARTY-NOTICES.md` and the technical README under `LatticeVale-Core`.

## Historical patch notes

The original granular pre-LatticeVale v13 patch notes from the v13.16.6 bundle are preserved verbatim under `docs/legacy-patch-notes/hermes-wsl-foundry-v13/`. They are archival and may describe superseded behavior; use the current documentation for current LatticeVale behavior.



## GitHub repository and release packaging

See [GITHUB-REPOSITORY.md](GITHUB-REPOSITORY.md) for repository-size/path constraints, community-health file locations, archive-root requirements, release-content policy, and pre-publication checks.

### 14.6.6 resource-burst patch

The bounded CPU/RAM borrowing controller retains the canonical static v13
fallback and integrates with repair/audit. [RESOURCE-POLICY.md](RESOURCE-POLICY.md)
is the authoritative description of v14 scheduling, memory/CPU safety
ceilings, verification, and optional systemd timer requirements.

Current package: v14.6.8. For safety and release details see [CHANGELOG](CHANGELOG.md) and [FUNCTION-INDEX](FUNCTION-INDEX.md) where applicable.
