# LatticeVale v14.7.5 — Complete Features and Install Options Reference

**v14.7.4 pre-test corrective overlay:** safer source retirement and strict committed-tree validation; direct Tailscale HTTPS probes ignore automatic curl configuration and restrict protocol to HTTPS. No installer option, schema or resource allocation change. See [Testing](TESTING.md) and [Security](SECURITY.md).

> **14.6.7 same-version maintenance note (2026-11-13):** Bounded-burst resource management now includes strict budget-aware recovery for independently verified canonical Docker container replacements while preserving valid dynamic leases. An optional read-only Element/Adlice diagnostic reports Windows executable provenance; it neither modifies malware protection nor guarantees a false-positive result. No new user-selected install component, version/schema change, antivirus integration, or persistent-data migration is introduced. See [Resource Policy](RESOURCE-POLICY.md), [Security](SECURITY.md), and [Testing](TESTING.md).

> **v14.6.6 update policy:** Existing-install Option 1 checks current supported Ubuntu/Docker package candidates, installer-owned Docker image registry digests, the QMD npm release, and the official Honcho stable tag on every run, without a 30-day delay. It performs the existing compatibility-bounded managed refresh only when an update/missing managed component is established; otherwise it uses the local-first recovery path. Remote errors are reported as unverified and do not trigger a speculative refresh. Option 6 remains the explicit forced refresh. Selected user overrides, database major limits, native Windows Ollama ownership, and persistent state remain preserved. The deprecated `MANAGED_REPAIR_REFRESH_DAYS` value is retained for older metadata compatibility but is not a refresh trigger.

> **v14.6.6 Tailscale correction (carried forward from the v14.6.5 corrective overlay):** Dashboard and Matrix remote HTTPS may validate over IPv4, IPv6, or both. Certificate validation and direct-IP/no-proxy testing remain enabled. Windows listener enumeration is advisory when an authenticated HTTPS path and the selected application checks succeed; successful Serve mappings are retained rather than removed after a listener-only false-negative.


> **v14.6.5:** Installer validation checks Windows Tailscale prerequisites, the local relay, Serve listener, and Matrix client API without requiring a second-device page challenge. Any permitted tailnet device can use the configured service URL after installation. Exact matching Serve routes are adopted without restarting them. Existing Synapse identity is preserved, and managed Hermes profiles migrate to the shared gateway without changing user-owned standalone settings. Mutating existing-stack runs show progress during the pre-install managed-stack backup and let you skip it for that run. Ubuntu package-index refresh shows elapsed progress and can be skipped for a run when a refresh is planned. Healthy repairs skip unnecessary pre-maintenance cache and stale-staging cleanup; low-space repairs retain the cleanup path. Installer-options schema 24 remains compatible with interim state; obsolete relay-limit data is ignored and not rewritten.

> **v14.6.2 Patch:** fixes the original v14.6.2 Linux bootstrap staging typo that duplicated an `install -m 0644 ... \` command immediately before the `compatibility.conf` copy. The defect could stop Resume / repair or Update / repair with `install: target .../compatibility.conf: Not a directory`. The patch changes no schema, data layout, managed-update policy, database-major bounds, DirectML/PyTorch compatibility envelope, or explicit user overrides. Apply the patch and rerun the installer; no uninstall or data reset is required.


## v14.6.5 gateway migration recovery

Resume/repair and normal stack start first give a just-started shared gateway a bounded chance to prove it is already converged before asking Hermes to migrate it again. The verifier accepts shared state only when the default s6 slot is up, the s6 and Hermes gateway-state PIDs match, the state heartbeat is fresh, every installer-managed non-standalone profile is present in `served_profiles`, and the s6 PID remains stable through verification. For Matrix-enabled routes, the default `matrix`, shared `<profile>:matrix`, or standalone `matrix` adapter must also report `connected`; an already connected gateway is preserved without an unnecessary restart. The LatticeVale ownership marker is never health proof by itself. A nonzero migration result—including safety-timeout exit 124—is recoverable only after a bounded settle window and the same proof; missing profiles, stale or malformed state, PID mismatch, disconnected adapters, or ambiguous ownership remain failures. The default host's nested `gateway.multiplex_profiles: true` is expected steady state, while worker/top-level/disabled overrides remain repair findings.

## v14.6.3 installer progress, run-level skips, and remote Matrix continuity

- Mutating existing-stack modes (Options 1, 2, 4, 5, and 6) ask whether to skip the full managed-stack safety backup for the current run; the default path creates and verifies that backup before installer-managed files are replaced. Progress reports database-dump and archive activity.
- When Ubuntu APT metadata refresh is due or cannot be ruled out, the installer offers a one-run skip choice. It omits that question when no package-index refresh is planned, and targeted package installs remain separately reported.
- Routine repair with at least 2 GiB free on the WSL root skips disposable-cache purging and stale temporary-directory scans. Low-space or unknown-space repair retains the bounded pre-maintenance cleanup and reports its progress.
- Option 7 streams its selected cleanup scopes and progress, and explains that it reclaims Ubuntu/Docker space without compacting the Windows-side WSL VHDX.
- Option 6 forces the newest supported stable upstream software now; due/revision-triggered Option 1 refresh uses the same resolver.
- Application channels float to stable upstream (`latest`/stable package channel), while database majors and PyTorch/DirectML remain compatibility-bounded and explicit user overrides are preserved.
- Exact resolved image IDs/digests, Honcho tag/commit, channels, and DirectML requirements hash are recorded in `data/latticevale/managed-upstreams.json`.
- Same-version repair refreshes canonical hardware/backend-derived state before runtime-policy reconciliation, so stale fingerprints/CPU/RAM policy cannot survive behind an older completed checkpoint.
- DirectML host-gateway recovery is isolated from healthy Docker infrastructure; `/health` remains responsive during model-load locking, the supervisor confirms misses before replacement, and installer self-test uses bounded readiness convergence.
- Missing ephemeral Hermes `gateway-default` / profile s6 slots can be re-registered from preserved profile state through Hermes' runtime service-manager API instead of forcing profile recreation.
- For recognized older stacks, mutating Options **1, 2, 4, 5, and 6** perform cumulative preservation-first migration before their mode-specific action. Options **3** and **8** remain read-only; Option **7** remains isolated cleanup.
- The current v14.7.5 release deterministic contract is **154 fixtures** across six shards, including live Hermes gateway-convergence and Matrix identity/route regressions for the 14.6.2 and 14.6.3 upgrade baselines.

## v14.6.0 schema-23 / policy-13 additions

- Durable GPU acceleration opt-in/opt-out, including supported CPU-only local inference.
- Three DirectML text-fallback policies: native Windows Ollama, managed WSL/Docker Ollama, or fail-closed none.
- Independent Ollama roles for normal text, DirectML text fallback, and Honcho embeddings.
- Conserved automatic CPU allocation: system/DirectML reservations are removed before enabled Docker services share one aggregate envelope.
- DirectML generation uses `torch.no_grad()`; no-fallback mode cannot create or retain forced-Ollama fallback markers.

> **Current managed software/source policy (v14.7.5):** installer-owned application references resolve to latest-supported stable upstream channels during a due/forced refresh. Stateful majors and the DirectML ABI remain compatibility-bounded; explicit overrides remain user-owned.

> **v14.6.0 architecture:** canonical hardware/backend/resource state separates durable user intent from machine-derived capability. Current task docs: `QUICKSTART.md`, `INSTALLATION.md`, `REPAIR.md`, `GPU-BACKENDS.md`, `DIAGNOSTICS.md`, `RESOURCE-POLICY.md`, and `ARCHITECTURE.md`.

> **v14.6.0 same-version GPU portability hardening:** DirectML capacity can come from runtime reporting or canonical selected-adapter Windows DXDiag/64-bit registry evidence; lower-bound legacy telemetry cannot cap stronger measurements. UMA/shared memory is bounded by live WSL RAM. DirectML fallback health is fingerprinted separately from resource topology, so safe Ollama fallback does not invalidate an otherwise correct policy. Generic `other` DirectX 12 adapters can reach DirectML runtime qualification instead of being rejected by vendor name alone.

> **v14.5.47 WSL GPU recovery:** DirectML exports the selected Windows adapter at the WSL D3D12 layer before importing `torch_directml`, records selected-adapter DXDiag dedicated VRAM as a guarded runtime fallback, fingerprints hard-fallback state so changed runtimes retry once, and exposes read-only `diagnose`/Windows GPU audit tooling. Managed Ollama adds a Vulkan option for WSL DRM-render devices and accepts it as GPU execution only after real `ollama ps` offload proof.

> **v14.5.46 GPU-aware onboarding:** when local AI/Honcho requires local inference, the questionnaire inventories recognized Windows GPUs plus selected-distro WSL capability state and marks a recommended backend. NVIDIA + verified WSL `nvidia-smi` recommends managed Ollama NVIDIA; AMD + `/dev/kfd` + `/dev/dri` recommends managed Ollama ROCm; otherwise a healthy DirectML bridge recommends DirectML for AMD/Intel/Qualcomm/other recognized DX12 hardware. Selected DirectML/NVIDIA WSL prerequisites are reused or provisioned idempotently. A recommendation never substitutes for runtime proof.

> **v14.5.45 PowerShell compatibility patch:** all LatticeVale PowerShell generic collections now use direct `.NET ::new()` construction instead of `New-Object`. Generic-list helper returns use explicit `.ToArray()` where appropriate, preventing the PowerShell 7.6 `Argument types do not match` binder failure without requiring users to patch scripts or downgrade PowerShell.

> **v14.5.44 DirectML preflight patch:** DirectML now checks `/dev/dxg` directly inside the selected WSL2 distro, retries the read-only check as root after a normal-user miss/failure, reports D3D12/DXCore bridge-library projection separately, and optionally runs a real tensor probe when an existing installer-owned DirectML environment is available. Probe failure is no longer treated as proof that `/dev/dxg` is missing.

> **v14.5.43 universal repair migration:** the full installer can directly repair/migrate any older recognized installer-managed stack without intermediate releases. It proves ownership, checks version/schema/downgrade safety, takes a verified rollback backup, refreshes installer-owned files and managed pins, replays cumulative checkpoint migrations, and regenerates policy v11. Same-version repair stays local-first; unrecognized/corrupt stacks fail closed.
> **Migration preservation rule:** v14.5.43 introduced cumulative preservation-first migration. v14.6.0 normalizes recognized historical/versionless durable choices to current schema 23 while application/user state is preserved; legacy managed Ollama with no acceleration setting remains safely adoptable as explicit CPU rather than being silently switched to GPU.
> **v14.5.42 hardware-resource policy v11:** WSL RAM and CPU profiles, per-GPU NVIDIA/AMD VRAM inventory, single-GPU-first/multi-GPU-spread model-fit planning, GPU-aware context, `OLLAMA_GPU_OVERHEAD`, shared DirectML/Ollama VRAM coordination, lower GPU-backed CPU quota, and bounded `ollama ps` offload proof with safe Auto CPU fallback.
> **v14.5.42 canonical-policy diagnostics:** one finalized resource object drives Compose/state/audit; separate hardware and policy SHA-256 fingerprints plus secret-free `resource-policy-report.txt` explain exactly why each CPU/RAM/VRAM/context limit was chosen. v14.5.42 used a six-shard 135-fixture deterministic suite; v14.5.43 extended that contract to 136 fixtures; v14.5.44 extended it to 137 fixtures; v14.5.45 extended it to 138 fixtures; v14.5.46 extended it to 139 fixtures; v14.5.47 extended it to 140 fixtures; v14.6.1 extended the deterministic contract to 144 fixtures with canonical-architecture and release-content-policy gates.

> **v14.5.4 local-AI hardening:** DirectML adds developer-managed dedicated-VRAM admission, context reduction, low-memory model loading, and automatic Ollama fallback; WSL allocations of 12 GiB or less use a tighter supporting-service profile while preserving the Hermes safety floor.

> **v14.5.3 local-AI addition:** the questionnaire can explicitly select **Ollama** or the experimental **PyTorch DirectML gateway** for local text inference. DirectML routes Hermes + Honcho text through a WSL-host OpenAI-compatible endpoint; Ollama remains required for Honcho embeddings and fallback.

> **v14.5.2:** adds the isolated Option 7 cleanup/reclaim maintenance path and low-space Verify/Cleanup recovery gate while retaining v14.5.1 adaptive resource policy v9, live CPU/RAM convergence, low-memory viability guards, and running-container OOM detection unchanged. The normal mutating reconciliation architecture remains unchanged.

> **v14.4.85:** retains the v14.4.84 WSL lifecycle repair and adds startup-aware reconcile/post-gateway readiness, a bundle-owned Option 6 pre-update safety backup with root-scoped archive access for container-owned state, and an explicit Option 3 read-only verification report.


## v14.5.0 read-only architecture boundary

- `install-options.json` remains authoritative for installer-selected options.
- `.env`, generated Compose policy, and generated Hermes/service configuration remain derived runtime files.
- `compose.override.yaml` remains user-owned, applies after generated policy, and is intentionally treated as opaque by the v14.5.0 planner.
- `.installer-state.json` remains advisory checkpoint/history state.
- `checkpoint-metadata.json` exposes the existing checkpoint revision numbers/descriptions to read-only tooling; it does not introduce a parallel migration engine.
- `latticevale_readonly.py`, `repair-plan.py`, and `audit-free.py` are read-only WSL-side tools. They do not write configuration or apply repair.
- Mutating repair remains `Install-LatticeVale.ps1` → existing WSL bootstrap/configure/reconcile path.
- Windows-side code remains for Windows-only host responsibilities: WSL selection/recovery, shortcuts/Task Scheduler, Windows Tailscale integration, and optional native-Windows Ollama bridging.

## Purpose and source basis

This file consolidates the **current, available LatticeVale v14.6.7 capabilities and installer choices** scattered across the release documentation. The source basis was the complete audited v14.3.43 runtime release tree promoted to v14.4.0 without runtime behavior changes: 61 Markdown/text documentation files (28 current/release documents and 33 explicitly archival v13 documents), plus the current installer/configuration source used to resolve historical or ambiguous documentation.

Historical v13 notes are treated as compatibility lineage only. A feature is described here as current only when it is retained by the v14.6.7 documentation/source. Superseded behavior is called out separately rather than presented as an available current option.

---

# 1. What LatticeVale is

LatticeVale is a preservation-first Windows + WSL2 installer and lifecycle manager for a self-hosted Hermes Agent stack. It deploys into an **already existing, working Ubuntu WSL2 distribution** and manages selected Linux/Docker services plus narrowly scoped Windows integrations.

The normal installer does **not** create, import, move, unregister, convert, or replace a WSL distribution. A separate clean-host reset utility exists for administrators who deliberately want a destructive WSL/LatticeVale reset.

Core managed layers include:

- Hermes Agent
- Docker Engine / CLI / containerd / Buildx / Compose inside the selected Ubuntu distro
- generated configuration, secrets files, permissions, health checks, staged checkpoints, backup/verify/lifecycle tooling
- optional Hermes Dashboard
- optional named Hermes profiles
- optional Hermes Kanban orchestration
- optional Matrix/Synapse messaging
- optional Windows Tailscale private access
- optional SearXNG + Valkey
- optional QMD indexing/MCP
- optional Windows Obsidian integration
- optional Honcho persistent memory
- optional managed WSL/Docker Ollama or integration with separately installed native Windows Ollama
- optional adaptive per-container CPU/RAM ceilings
- optional supported WSL service-lifetime policy
- optional Windows logon auto-start
- optional per-install Windows Start / Shut Down shortcuts

---

# 2. Supported installation envelope

## Windows

- Windows 10 or Windows 11
- x64 / AMD64
- build 19041 or newer
- Administrator access
- Windows PowerShell 5.1 or PowerShell 7.x supported by the release entry points

## WSL / Ubuntu

LatticeVale requires WSL to already be installed and functional.

Supported distributed Ubuntu targets:

- Ubuntu 22.04 WSL2
- Ubuntu 24.04 WSL2
- Ubuntu 26.04 WSL2
- amd64 / x86_64 distro architecture
- normal non-root sudo user
- Linux home under `/home/...`

## Storage

For a fresh install, the Windows volume backing the selected WSL distro must satisfy the compatibility policy:

- **more than 50 GiB total capacity**, and
- **at least 50 GiB free**

Existing installer-managed repair has a lower managed-repair threshold when the installer explicitly accepts it (10 GiB free in the current compatibility policy).

## Other prerequisites

- Internet access for selected packages, images, models, authentication, and integrations
- native Windows Ollama must already be installed separately if that backend is selected
- supported GPU acceleration requires the relevant live WSL/container prerequisites; Windows GPU presence by itself is not sufficient

---

# 3. Fresh-install questionnaire — every current user-facing choice

Fresh installs use the **explicit questionnaire**. Suggested choices are guidance; host/system-affecting Y/N, menu, numeric and Tailscale-port questions require explicit input rather than silently accepting a suggestion.

## 3.1 Select the existing Ubuntu WSL2 distro

v14.4.81 additionally handles the bounded host-level case where an existing registered distro is visible to WSL but fails to cold-launch with `Wsl/Service/E_UNEXPECTED`. If that distro is needed or explicitly requested, LatticeVale can restart WSL and retry it in the same installer run; a persistent failure on explicitly mirrored networking can receive an explicit backed-up NAT compatibility fallback. The distro itself is never recreated or rewritten.

LatticeVale inventories registered WSL distributions and checks:

- WSL2 version
- ability to launch
- Ubuntu release compatibility
- architecture
- host backing volume/storage eligibility
- Linux filesystem state
- available non-root Linux users

If only one eligible distro exists, the installer still explicitly asks whether to use it.

**Normal installer behavior:** never creates, imports, unregisters, moves or converts a distro.

## 3.2 Select the existing Linux user

Choose the existing non-root sudo user that will own the LatticeVale stack.

The stack is installed under that user's actual Linux home, normally:

`~/hermes-stack`

LatticeVale does not invent a Linux user/home path.

## 3.3 Hermes Dashboard

**Prompt:** Install Hermes Dashboard?

- Suggested on fresh install: **Yes**
- Yes: enables the browser UI for profiles, chat, config, sessions and Kanban
- No: Hermes remains usable without the Dashboard
- Default local Dashboard port target: **9119**, with collision-aware allocation on fresh installs

## 3.4 Multiple Hermes profiles

**Prompt:** Create multiple Hermes profiles?

- Suggested: **Yes**
- No: only `default` is installer-managed
- Yes: create **1–8 additional profiles**

For every additional profile:

- name must be 1–32 characters
- lowercase letters, numbers, `_` and `-`
- first character must be alphanumeric
- name cannot be `default`
- name must be unique
- first fresh suggestion is `assistant`; later suggestions are `workerN`
- role description is user-supplied, maximum **240 characters**
- choose whether to clone the default provider/config or run independent Hermes provider/model setup for that profile

Named profiles are generic; LatticeVale does not require an `assistant`, `coder`, `researcher`, or other hard-coded secondary name.

## 3.5 Provider/model configuration

Hermes's provider setup remains the authority for provider/model credentials and choices.

For the default profile—and for named profiles that do not clone default config—the user can choose/configure the supported provider/model through Hermes setup.

LatticeVale preserves profile/provider settings on repair unless provider/profile reconfiguration is explicitly selected.

External provider availability, quota, authentication, region restrictions, pricing and deprecation remain outside LatticeVale's control.

## 3.6 Hermes Kanban

**Prompt:** Enable Hermes Kanban?

- Fresh suggestion: enabled when multi-profile mode is selected; otherwise disabled
- Existing cards are preserved when enablement/config changes

If enabled, choose:

### Global concurrency

- `max_in_progress`
- allowed range: **1–8**
- fresh suggestion: **2**

### Per-profile concurrency

- `max_in_progress_per_profile`
- allowed range: **1 through the selected global limit**
- fresh suggestion: **1**

Managed Kanban behavior includes:

- shared task board
- user-originated substantive/multi-step work can enter triage
- simple chat remains direct
- automatic decomposition
- automatic dispatch
- dependency-aware work
- creator-session wakeups/subscription behavior
- completed task results/attachments retention
- profile-aware routing
- real task-context requirements for worker lifecycle operations
- prevention/repair of literal fake `HERMES_KANBAN_TASK` placeholders when a real worker binding exists
- valid user-created profiles can remain routing targets without becoming installer-owned

Current managed defaults/policy include:

- dispatcher interval: **30 seconds**
- `auto_decompose: true`
- `auto_decompose_per_tick: 1`
- `auto_subscribe_on_create: true`
- gateway dispatch enabled
- review-dispatch behavior retained/initialized by managed policy
- orchestrator/default assignee preserved when valid, otherwise reconciled to valid installed profiles

The policy plugin is a correctness/context guard, **not a security sandbox**.

## 3.7 Agent-managed skill creation/writes

LatticeVale installs managed skill-authoring/recovery guidance for the default and installer-managed profiles.

Behavior includes:

- normalize human-facing names to valid skill slugs
- require complete/closed YAML frontmatter
- enforce current Hermes skill-description constraints
- view/load current skill state before patching when required
- treat validation errors as corrective data
- change strategy after repeated failures rather than repeating the same rejected operation
- verify successful writes
- keep Hermes tool-loop hard stops enabled

### Fresh skill-write approval behavior

For an installer-managed profile where the setting is absent, LatticeVale initializes:

`skills.write_approval: false`

Therefore fresh managed profiles can perform agent-managed skill writes **without a separate approval gate** unless the user changes that setting.

On repair/update/reconfigure, an explicit existing boolean choice is preserved.

Users who want a human approval boundary should explicitly enable Hermes skill-write approval.

## 3.8 Matrix / Synapse

**Prompt:** Install Matrix/Synapse?

- Fresh suggestion: **No**
- Installs a private self-hosted Matrix/Synapse service plus PostgreSQL
- local Synapse port target: **8008**, collision-aware on fresh install
- default Matrix identity remains `@hermes:hermes.local`
- managed rooms use encryption
- installer-managed room version is pinned/verified at **Matrix room version 10**

Managed Matrix state can include:

- Synapse configuration/database
- default Hermes bot identity
- bot token/device metadata
- stable E2EE state
- encrypted room
- allowlists
- reaction support
- sender-restricted approval/model-picker reactions
- recovery/cross-signing state

Current managed Matrix environment behavior includes:

- `MATRIX_REACTIONS=true`
- `MATRIX_APPROVAL_REQUIRE_SENDER=true`
- required E2EE topology for installer-managed rooms

### Named-profile Matrix identities

If Matrix and named profiles are enabled, each named profile can be given its own Matrix/Element bot and room.

Each selected Matrix-enabled named profile can receive:

- `@<profile>:hermes.local` account
- independent access token
- stable device ID
- E2EE/recovery state
- room/user allowlists
- its own encrypted room, or an explicitly adopted existing encrypted room when allowed
- service through the shared Hermes host gateway by default, with live state recorded under `<profile>:matrix`; an explicitly user-owned `gateway.standalone: true` profile keeps its own exact supervised gateway and `matrix` runtime state

Profile Matrix routing follows the **actual profile name and verified model**, not a hard-coded `assistant` profile.

Existing unknown/manual Matrix identities are preserved unless installer ownership is proven.

Secondary profile activation can remain a protected `pending-manual` state and later be completed with:

`./manage.sh matrix-profile-finish <profile>`

Pending activation alone is not grounds to rebuild a valid identity.

## 3.9 Windows Tailscale private remote access

**Current v14.7.5 remote-health contract:** installation verifies Windows Tailscale client/authentication prerequisites, the Windows-native relay, deterministic Serve listeners, and the Matrix client/API path locally. It deliberately does **not** require or create a second-device page challenge, so installer `PASS` means the managed local Tailscale/Serve path is configured and responding; actual reachability from another tailnet device remains a separate integration qualification test.


**Prompt:** Use Windows Tailscale for private remote access?

- Fresh suggestion: **No**
- Tailscale remains **Windows-native**, not a WSL/Docker service
- LatticeVale reuses a working Windows Tailscale installation when found

If Tailscale is requested but not installed:

**Prompt:** Install Tailscale for Windows if needed?

- suggested: Yes in that conditional path
- acquisition uses the official Windows client path with verification/fallback policy described in `SOURCES.md`
- if user declines, LatticeVale remote exposure is disabled and local stack installation continues

If Tailscale is installed but offline/unauthed, LatticeVale can explicitly offer normal login / `tailscale up` handling.

### Dashboard through Tailscale

Available only when Dashboard and Tailscale are selected.

- expose Dashboard privately through Windows Tailscale: Yes/No
- fresh suggestion: **No**
- suggested HTTPS port: **9443**
- user can select another valid TCP port

### Matrix through Tailscale

Available only when Matrix and Tailscale are selected.

- expose Matrix privately through Windows Tailscale: Yes/No
- fresh suggestion: **No**
- suggested HTTPS port: **443**
- user can select another valid TCP port distinct from another selected Serve listener

LatticeVale uses **Tailscale Serve**, not public Funnel.

The v14.6.1 validation retained in v14.6.2 treats remote Matrix as a client path, not only a transport path: the Synapse `public_baseurl` update must succeed, `/_matrix/client/versions` must be reachable, `/.well-known/matrix/client` must advertise the exact Tailscale HTTPS URL, and the login endpoint must expose at least one flow. If those checks fail, the installer-owned Serve mapping is removed and the advertised base URL is rolled back to localhost.

The managed Matrix stack keeps its existing authentication ownership. The inherited v14.6.1 behavior does **not** install or migrate Matrix Authentication Service (MAS), change `server_name`, or rewrite existing Matrix IDs; the patch is limited to making the already-selected public client URL verifiable and convergent.

Windows loopback relay ports normally target:

- Dashboard bridge: **19119**
- Matrix bridge: **18008**

Fresh allocation reclaims only proven stale LatticeVale-owned bridge state and otherwise uses a safe available port rather than killing an unknown listener.

Existing Tailscale rules are preserved unless they are proven matching/owned or the user explicitly accepts adoption/replacement of the exact conflicting Serve listener.

Tailnet ACLs/grants/tags/device policy remain the user's responsibility.

## 3.10 SearXNG + Valkey

**Prompt:** Install SearXNG + Valkey?

- Fresh suggestion: **Yes**
- installs self-hosted SearXNG plus Valkey
- Hermes managed web configuration switches its search backend to SearXNG when selected
- v14.4.7 pairs that search backend with the keyless `latticevale-local` public-page extractor unless an explicit extraction/shared provider is already configured
- fresh and repair-managed profiles use Hermes Local Browser / Chromium only when no explicit browser backend/provider, gateway route, or recognized browser environment selection already owns that choice
- a missing `auxiliary.web_extract.timeout` is filled with `360`; an explicit timeout is preserved
- these are installer/runtime defaults only; LatticeVale does not manage `SOUL.md`, prompts, or model policy
- local port target: **8888**, collision-aware on fresh install
- upstream engine availability remains external: a locally healthy SearXNG request can occasionally return zero usable results when search engines rate-limit, CAPTCHA, or suspend automated traffic
- a zero-result search alone is therefore not proof that LatticeVale, Hermes, SearXNG, or Valkey is broken; known public URLs can still be read independently through `web_extract`
- removing/disabling the feature removes the managed active service selection while preserving appropriate persistent state

## 3.11 QMD

**Prompt:** Install QMD?

- Fresh suggestion: **No**
- installs QMD plus its indexer service
- exposes local Markdown/note retrieval to Hermes through MCP
- managed Hermes MCP endpoint: `http://qmd:8181/mcp`
- current managed MCP timeout: 30 seconds
- built-in QMD indexing default: **7200 seconds / 2 hours**
- an explicit user-set non-default QMD index interval is preserved
- legacy duplicate `HERMES_QMD_REINDEX` cron guidance is removed by current reconciliation

QMD can operate without Windows Obsidian by using the Linux stack vault manually.

## 3.12 Windows Obsidian integration

**Prompt:** Install/configure Obsidian for Windows?

- fresh suggestion follows QMD selection: suggested Yes when QMD is selected, otherwise No
- Obsidian can be installed through WinGet using exact package ID `Obsidian.Obsidian`
- if WinGet is unavailable or install fails, the Linux stack can still complete with the Windows add-on marked partial

If Obsidian is selected, the installer requires an explicit **Windows-local drive path** for the vault.

Accepted design:

- normal Windows local drive path such as `D:\Documents\Obsidian Vault`
- converted through the selected distro's actual Windows-drive mount root
- verified as Windows-backed storage
- mounted into Hermes/QMD as `/vault`

Not accepted for the managed vault path:

- `\\wsl.localhost\...`
- `\\wsl$\...`
- SMB/UNC/network paths

The vault is treated as user data and is preserved by normal uninstall/purge semantics described by the release.

## 3.13 Honcho persistent memory

**Prompt:** Install fully self-hosted Honcho memory?

- Fresh suggestion: **No**
- adds a persistent memory layer to Hermes
- managed Hermes memory provider is set to Honcho when selected
- local Honcho health/API port target: **8000**, collision-aware on fresh install

Honcho selection adds:

- Honcho API
- Honcho deriver
- PostgreSQL/pgvector database
- Redis
- local LLM path through the selected Ollama backend
- local embedding model path

Honcho persistent state is preservation-first across normal repair/update.

The current stack uses 1536-dimensional vectors for the managed embedding configuration.

Honcho is upstream AGPL-3.0 software and retains its upstream license obligations.

## 3.14 Use Ollama as the default Hermes AI provider

**Prompt:** Use Ollama as the default Hermes AI provider?

- Fresh suggestion: **Yes**
- Yes: Hermes default profile is configured around the selected local Ollama backend/model path
- No: Hermes retains upstream interactive provider setup for an external/other provider

Ollama configuration is also required when Honcho is selected, even if Ollama is not the main Hermes provider.

## 3.15 Ollama backend ownership

When Honcho or Hermes local AI is enabled, the installer explicitly asks where Ollama should run.

### Option A — native Windows Ollama

Native Windows Ollama:

- must already be installed separately
- is not installed or updated by LatticeVale
- remains Windows-owned
- must have a working Windows-local API
- must have a safe WSL access/relay path verified before LatticeVale accepts it
- can be explicitly started/rechecked by setup if installed but stopped
- can have missing selected models pulled through its native API
- keeps models in the Windows Ollama model store
- owns its own Windows GPU/CPU backend selection

The preferred integration uses narrowly scoped/private relay paths. Current normal installer flows do **not** set or switch WSL `networkingMode`.

If safer private/localhost paths cannot verify, an explicit direct-WSL fallback can be offered with narrowly scoped firewall/bind handling. LatticeVale does not silently switch to the managed backend.

### Option B — LatticeVale-managed WSL/Docker Ollama

LatticeVale can:

- deploy the managed Ollama container
- store models inside the selected WSL distro
- pull selected models
- configure/verify selected acceleration policy
- integrate it with Hermes and/or Honcho

### Backend suggestion

The suggestion is capability/state-aware:

- safely verified native Windows Ollama may be suggested when available
- otherwise managed WSL/Docker Ollama is suggested
- user selection remains explicit

## 3.16 Local Ollama text model

Shown when Honcho or Hermes local Ollama is selected.

- fresh suggestion: `qwen3.5:4b`
- user can enter another valid Ollama model/tag
- missing selected models are pulled through the selected backend when supported

## 3.17 Honcho embedding model

Shown when Honcho is selected.

- fresh suggestion: `qwen3-embedding:4b`
- expected to support the stack's 1536-dimensional embedding configuration
- user can enter another syntactically valid model/tag, subject to later capability validation

## 3.18 Managed Ollama acceleration

Shown only for the managed WSL/Docker Ollama backend.

Choices:

1. **Auto-detect supported acceleration; CPU fallback** — fresh suggestion
2. **CPU only**
3. **NVIDIA GPU**
4. **AMD GPU via ROCm**

### NVIDIA gate

A forced NVIDIA selection is accepted only after the selected WSL distro verifies the required NVIDIA WSL path, including `/dev/dxg` and working `nvidia-smi`. LatticeVale may configure the tested NVIDIA Container Toolkit package set when needed.

### AMD/ROCm gate

The distributed Docker Ollama AMD path requires:

- x86_64
- `/dev/kfd`
- `/dev/dri`

`/dev/dxg` alone is not treated as AMD/ROCm container readiness.

### Auto

Auto uses a supported accelerator only after its live prerequisites pass; otherwise it falls back to CPU.

Saved forced modes that become invalid after hardware/driver changes are reconciled explicitly during repair rather than silently accepted.

## 3.19 Adaptive per-container CPU/RAM ceilings

**Prompt:** Apply adaptive CPU/RAM ceilings to LatticeVale containers?

- Fresh suggestion: **Yes**

When enabled LatticeVale:

- measures CPU/RAM actually visible inside WSL
- reserves WSL/Docker/Windows-facing headroom adaptively from the live WSL RAM envelope
- computes a safe managed container memory budget
- assigns ceilings only to enabled services
- applies conservative allocator tuning (`MALLOC_ARENA_MAX`) to long-lived glibc/Python services
- derives Synapse cache and PostgreSQL `shared_buffers` tuning from live resources and generated service allocations while retaining Honcho PostgreSQL `max_connections=200`
- recalculates when relevant WSL-visible resources change or an older adaptive-policy revision must be migrated

Current policy v13 retains bounded host-headroom/OOM protections while replacing historical RAM-size tiers with continuous canonical calculations. Host reserve scales from the RAM WSL actually exposes, DirectML receives its own bounded WSL-host reserve when configured, and the remaining container budget is water-filled only across enabled services. Hermes topology, Kanban concurrency, actual model/context inputs, backend type, and measured GPU/UMA capability feed the same canonical planner. CPU quotas scale from visible CPUs and workload pressure; allocator/Synapse/PostgreSQL tuning derives from live resources and the generated service allocations rather than fixed small/large-host buckets. If selected services cannot meet safety floors inside the current budget, policy v13 refuses the plan instead of crushing every service proportionally. These are **ceilings, not reservations**, and are not a global WSL memory cap.

DirectML capacity is derived independently from Linux-native GPU inventory. The selected Windows adapter is correlated by stable identity; high-confidence dedicated/full-capacity evidence outranks legacy 32-bit lower bounds, and UMA/shared-memory admission is conservatively bounded by live WSL RAM. CUDA, ROCm, Vulkan, native-Windows Ollama, DirectML, and CPU are qualified independently. GPU memory is never blindly aggregated across devices unless the backend/resource path explicitly supports that topology. Runtime-health state has a separate fingerprint: transient DirectML failure can activate Ollama fallback without invalidating the stable DirectML resource topology, while resource-relevant managed-Ollama acceleration changes can trigger rebudgeting.


The revised v14.5.47 package makes host-memory budgeting canonical across generation and verification. The same calculation covers WSL RAM size, resolved managed-Ollama acceleration, whether managed Ollama is enabled, and whether DirectML is selected; verification checks total reserve, DirectML host reserve, and resulting container budget. DirectML budgeting is intentionally independent of Linux-native GPU enumeration because `/dev/dxg`/D3D12 is a separate WSL-host execution path.

Clean installs generate policy v13 before first container creation and verify the resulting live Docker CPU and memory ceilings. The resource fingerprint includes the compatibility-named Matrix-enabled secondary-profile workload count, Kanban concurrency, the derived Hermes topology floor, RAM/CPU profile, selected managed-Ollama acceleration, GPU topology, per-GPU overhead, DirectML percentage, and shared-vendor state. The generated root/Windows-start helper evaluates current CPU, RAM, enabled-limit state, profile topology, Kanban concurrency, and acceleration state at helper runtime so auto-start paths do not retain an install-time resource snapshot. Resume / repair and managed start-time resource reconciliation migrate enabled policy-v2 through policy-v10 state. Final reconciliation compares effective merged Compose `mem_limit` and `cpus` with each selected container's live Docker `HostConfig.Memory` and `HostConfig.NanoCpus`. A running selected container with Docker `OOMKilled=true` is reported as a repairable runtime-policy degradation rather than accepted as healthy.

LatticeVale does not set global WSL `memory` or `autoMemoryReclaim` for this feature. Those are host/user-owned WSL policies. A user `compose.override.yaml` is applied last and remains authoritative; live-limit verification therefore checks the effective merged Compose value rather than blindly enforcing the generated base value.

## 3.22 WSL service lifetime policy

Available only when the installed Store/MSIX WSL version supports the managed policy (current code checks the supported WSL 2.5.4+ path).

**Prompt:** Prevent WSL from auto-shutting down this running server instance?

When enabled:

- manages `[general] instanceIdleTimeout=-1`
- is a WSL service-instance lifetime policy
- is not a fake keepalive loop
- is not Windows logon auto-start
- does not itself start the stack

The fresh suggestion is context-sensitive (notably whether persistent Matrix/Tailscale service availability was selected).

This is one of the limited global `.wslconfig`-related policies; current LatticeVale does **not** use it to set WSL networking mode.

## 3.23 Windows logon auto-start

**Prompt:** Start the stack automatically at Windows logon?

- Fresh suggestion: **No**
- creates an installer-owned scheduled task when enabled
- starts the selected distro/stack after sign-in through the managed startup path

The small Windows relay used for selected integrations is separate and is designed not to wake WSL unless full-stack auto-start is enabled.

## 3.24 Windows Start / Shut Down desktop shortcuts

**Prompt:** Create Windows desktop shortcuts to start and shut down this LatticeVale install?

- Fresh suggestion: **No**
- shortcuts are bound to the exact selected distro, Linux user and stack

### Start LatticeVale

- launches the selected distro
- ensures Docker availability
- runs managed stack startup according to saved install options

### Shut Down LatticeVale

- stops the selected LatticeVale services and managed relay
- intentionally leaves the selected WSL distro running
- never uses targeted `wsl --terminate`
- does not use global `wsl --shutdown`

Non-LatticeVale same-name shortcuts are not overwritten/removed without ownership proof.

## 3.25 Container timezone

The installer detects the Ubuntu timezone when possible.

- user can accept a detected/saved value
- otherwise an explicit IANA timezone name is required
- examples: `America/Los_Angeles`, `Europe/London`

Timezone is persisted as part of the managed installation intent.

## 3.26 Final confirmation

Before package/stack changes begin, the installer presents the selected distro/storage/component configuration and requires an explicit **Proceed with installation?** confirmation.

---

# 4. Conditional safety/ownership prompts

In addition to the normal questionnaire, LatticeVale can ask conditional questions when real existing state requires a decision.

These include:

- confirm the only eligible WSL distro
- confirm the only eligible Linux user
- allow replacement of conflicting distro-provided Docker/containerd packages while preserving Docker data directories
- reuse an existing unrecognized `~/hermes-stack` after preservation safeguards
- detach an exact legacy vault symlink without deleting its source
- detach an exact legacy installer-owned vault mount with fstab backup/preservation
- start/recover an already-installed native Windows Ollama so its API can be rechecked
- choose how repair should handle an unavailable previously selected native Ollama backend
- change an unavailable saved GPU acceleration mode
- adopt an existing exact-matching Tailscale Serve listener
- explicitly replace only an exact conflicting Tailscale Serve listener
- sign into/bring up an existing Windows Tailscale client
- make supported global WSL service-lifetime changes with global-impact awareness

These prompts are intended to prevent LatticeVale from silently taking ownership of unrelated state.

---

# 5. Existing-install menu — all eight modes

Lifecycle shortcuts in v14.4.84 invoke `./manage.sh start|stop` directly with WSL `--cd`; repair treats older/broken shortcut runtime contracts as drift and rewrites them. Before using **Resume / repair installation** or **Update / repair installer-managed software**, use **Shut Down LatticeVale** to stop the managed stack if the shortcut is available. Do not use targeted `wsl --terminate`. If v14.4.84 detects the installer-owned legacy targeted-termination helper, the repair run performs its own bounded global WSL shutdown + `WslService` transport reset before replacing the helper.

When a recognized installer-managed stack exists, LatticeVale offers eight top-level modes.

For a proven older managed stack whose saved version/schema requires cumulative migration, every **mutating** choice—Options **1, 2, 4, 5, and 6**—first performs the same verified preservation-first migration to the current schema and managed layer, then continues with that option's own semantics. Options **3, 7, and 8** remain read-only or isolated maintenance and do not migrate the stack. This keeps the v14.5.2 option roles intact while preventing a non-Option-1 mutating path from operating on only-partially-migrated durable state.

## 5.1 Resume / repair installation

Recommended for interrupted, incomplete, stale or unhealthy managed installations.

Behavior:

- reuses saved choices
- audits live state
- repairs/reconciles failed, incomplete or stale stages
- preserves persistent application/user data
- can apply required managed integration-policy migrations
- explicitly reconciles stale/missing adaptive runtime/RAM policy and applies changed Compose settings to live containers
- checks supported upstream candidates on each Option 1 run; refreshes installer-owned package/image/source state when required by confirmed updates, missing components or compatibility/recovery state, or explicit Update / repair
- performs scoped or compatibility-bounded managed refresh as applicable; the former 30-day age gate is historical
- does not blindly rerun unrelated healthy stages just because the installer version changed

Current managed refresh policy: **check supported upstream updates on every Option 1 run, with no 30-day age gate**. `MANAGED_REPAIR_REFRESH_REVISION` remains the compatibility trigger for required refreshes, and Option 6 forces a refresh. A bundle-version change alone does not force a refresh.

Resume/repair is preservation-first but is not guaranteed to be update-free: it performs bounded installer-owned component refresh when the age/revision/legacy-state trigger applies, while preserving explicit user-owned overrides. Option 6 forces a latest-supported stable upstream refresh immediately.

## 5.2 Change installed components

Keeps the existing stack and saved unselected settings while allowing selected scopes to change.

The exact change categories are:

1. **Optional components** — Dashboard, SearXNG, QMD, Obsidian
2. **Kanban** — enablement and concurrency limits
3. **Matrix + Tailscale** — Matrix service and Windows Tailscale exposure
4. **Local AI** — Honcho / Ollama backend / models
5. **Runtime/Windows policy** — adaptive container limits, updates, WSL lifetime, auto-start, shortcuts, timezone
6. **All categories**

Important preservation behavior:

- existing profiles are not recreated/renamed merely because another component changes
- provider credentials are preserved unless explicitly reconfigured
- Matrix identities/rooms are preserved when not explicitly targeted
- unselected ports/paths/settings are retained
- disabling a component does not deliberately delete its persistent data

## 5.3 Verify installation only

Read-only persistent-install audit.

- audits Linux/stack state
- live-audits relevant Windows integration state
- exits before normal mutating staging/bootstrap work
- makes no persistent stack/config changes

## 5.4 Reconfigure providers/profiles

Reruns the relevant Hermes provider/model/profile setup while retaining service/data selections. It intentionally operates within the saved component policy. If the default profile is selected for LatticeVale local Ollama, this option reapplies that local-AI default; use **Change installed components -> Local AI / Honcho / Ollama** to switch the default profile away from installer-owned Ollama.

Use for:

- provider authentication/model changes within the saved provider policy
- profile provider/model reconfiguration
- repairing provider/profile setup without rebuilding unrelated services

## 5.5 Advanced recovery

Exact actions:

1. **Reset installer checkpoints and re-verify/reconcile every stage** — persistent data preserved
2. **Rebuild only installer-owned Matrix bot/room identity** — narrow identity recovery path
3. **Rerun provider/profile setup and reset checkpoints**
4. **Return to read-only verification and exit**

Identity-changing Matrix recovery is intentionally narrow and uses preservation/backups for installer-owned state rather than deleting unknown/manual Matrix state. It requires shared Matrix to be enabled. The rebuild is transactional: the existing human Matrix admin and all secondary-profile identities/rooms are preserved, the current default-bot credentials and default Matrix crypto store are copied to a private recovery directory, a unique replacement default bot/device bootstrap is persisted, and only then are old installer-owned default runtime identity files retired. The replacement identity starts with a fresh crypto store; ordinary Resume / repair does not rotate or delete the existing Matrix identity/store.

## 5.6 Update / repair installer-managed software

Controlled, on-demand **latest-supported** updater.

Before a forced refresh, the installer asks whether to skip the bundle-owned pre-update safety backup for this run. The normal path creates the backup; skipping proceeds without a fresh rollback copy. The helper runs independently of the installed `manage.sh`, reports database-dump/archive progress, validates output, and restores previously-running containers. Installer runs also ask whether to skip `apt-get update` when package-index refresh is applicable; targeted package installs remain required and may fail if cached indexes are stale.

The refresh then resolves installer-owned software from official stable upstream channels, reconciles/pulls/builds those artifacts, records exact resolved identities, and continues through the normal repair/verifier sequence. Explicit user overrides are preserved.

Update policy:

- Hermes Agent, Matrix/Synapse, SearXNG, standard/ROCm Ollama, and QMD follow stable upstream channels.
- Honcho follows the newest stable semantic-version tag from the official repository; development/default-branch HEAD is not the release channel.
- Docker/prerequisite packages and NVIDIA Container Toolkit follow their official stable package repositories during the forced refresh.
- Synapse PostgreSQL stays on major 16, Honcho pgvector/PostgreSQL stays on pg15, and Redis/Valkey stay on major 8 unless LatticeVale ships an explicit tested data-major migration.
- PyTorch/`torch-directml`/Transformers remain a tested compatibility envelope and do not float independently.
- `data/latticevale/managed-upstreams.json` records exact image IDs/digests, Honcho tag/commit, configured channels, and DirectML requirements hash for diagnostics/rollback evidence.

Persistent Matrix/Synapse/Honcho data, Matrix E2EE state, Hermes profiles/memory/sessions, credentials, Ollama models, vault/workspace data, and other user/application state remain preservation-first. Native Windows Ollama remains separately owned and is not updated by LatticeVale.

## 5.7 Cleanup / reclaim disk space

Install-preserving, user-selected storage maintenance for a recognized managed stack. Cleanup is intentionally **not** part of automatic Resume / repair and exits immediately after the selected cleanup work.

Before category selection, the installer explains that cleanup reclaims selected space inside Ubuntu/Docker. It streams progress and helper output while work runs. Ubuntu may report more free space afterward and TRIM may make released blocks visible to the virtual-disk layer; Option 7 does not compact the WSL VHDX or promise more free space on the Windows drive.

The user may choose one, several, or **ALL** of these bounded categories before a final confirmation:

1. verified Option 6 `pre-update-*` backups whose metadata proves they belong to the current stack;
2. stale root-owned LatticeVale installer/audit staging plus incomplete pre-update `.partial` residue;
3. downloaded APT package archives only (`apt-get clean`);
4. Docker dangling images only (`docker image prune -f`; no `-a`);
5. Docker dangling default-builder cache only (`docker builder prune -f`; no `-a`/`--all`);
6. WSL root-filesystem TRIM (`fstrim -v /`) where supported.

Safety invariants are enforced both by the installer and the bundle-owned cleanup helper. The helper revalidates the managed stack before deletion. Option 7 does **not** stop/remove containers, prune networks/volumes, remove tagged images, remove configured models, touch Hermes/Matrix/Honcho/QMD databases/state, delete vault/workspace/credentials, delete unverified/user-created backups, or manipulate the WSL VHDX. The Docker daemon may be shared, so broad engine-global pruning commands such as `docker system prune` remain excluded.

A recognized managed installation that is below the ordinary managed-repair free-space requirement may still enter Option 3 Verify or Option 7 Cleanup. Options 1/2/4/5/6 remain storage-gated until enough host-partition space is available. A fresh or unrecognized stack cannot use that exception.

TRIM advertises already-freed filesystem blocks to the virtual-disk layer but is not treated as a promise that the Windows-visible VHDX file length will shrink immediately. Windows-side VHDX compaction/move/resize remains outside Option 7.

## 5.8 Diagnostics / compatibility test

Read-only Windows + WSL + GPU/backend + stack compatibility diagnostics. Option 8 stages the **current bundle's** `state-audit.py`, canonical architecture library, compatibility contract, and a fresh Windows hardware snapshot into a temporary WSL directory, runs the audit against the existing stack, prints the Windows GPU/backend plan plus persistent-install verification, removes the temporary staging, and exits. It does not migrate schemas, rewrite installer-owned configuration, restart services, reconcile containers, update packages/images/source, or modify application data. This makes Option 8 useful even when diagnosing a pre-14.6 managed stack before deciding which mutating repair mode to run.

---

# 6. Advanced management after installation

From `~/hermes-stack`, current documented management commands include:

- `./manage.sh start`
- `./manage.sh stop`
- `./manage.sh restart`
- `./manage.sh status`
- `./manage.sh verify`
- `./manage.sh audit`
- `./manage.sh plan [--offline]` — v14.5+ read-only repair plan
- `./manage.sh repair --plan [--offline]` — alias for the read-only plan; applying repair still uses the Windows installer
- `./manage.sh audit-free` — advisory free/local-path audit
- `./manage.sh profiles`
- `./manage.sh matrix-info`
- `./manage.sh matrix-profile-finish <profile>`
- `./manage.sh backup`
- `./manage.sh update` — advanced upstream refresh, distinct from controlled Windows Update/repair

Status/verify can report:

- configured managed image/source channels plus exact recorded image digests/commits
- last successful managed-upstream resolution age as an offline visibility signal
- hardware/resource context
- GPU VRAM evidence when measurable
- model-fit advisory information
- loaded-model `ollama ps` evidence for managed Ollama when available

Backups are permission-restricted but may contain credentials/recovery material and should be protected as sensitive data.

---

# 7. Current Docker/Compose service inventory

The current Compose definition contains **12 services**:

1. `hermes`
2. `synapse-db`
3. `synapse`
4. `searxng-valkey`
5. `searxng`
6. `qmd`
7. `qmd-indexer`
8. `ollama`
9. `honcho-db`
10. `honcho-redis`
11. `honcho-api`
12. `honcho-deriver`

Services are activated according to selected Compose profiles/options; selecting every optional feature does not mean every service is mandatory for a minimal Hermes installation.

---

# 8. Current managed software/source policy in v14.6.8

Installer-owned application defaults use stable upstream channels at refresh time:

- Hermes Agent: `nousresearch/hermes-agent:latest`
- Matrix Synapse: `matrixdotorg/synapse:latest`
- SearXNG: `searxng/searxng:latest`
- QMD: npm `latest`
- managed Ollama: `ollama/ollama:latest`; AMD/ROCm uses `ollama/ollama:rocm`
- Honcho: newest stable semantic-version tag from `plastic-labs/honcho`

Compatibility-bounded stateful/runtime references remain on their tested line: Synapse PostgreSQL 16 Alpine, Honcho pgvector pg15, Redis 8 Alpine, Valkey 8 Alpine, Node 24 build base, and the qualified DirectML/PyTorch envelope. These advance to a new major/ABI only with a tested migration/compatibility update.

Exact upstream/source policy is maintained in `SOURCES.md`.

# 9. Default local ports and exposure behavior

Fresh local ports are collision-aware. Canonical starting ports are:

| Service / bridge | Canonical port |
|---|---:|
| Hermes API | 8642 |
| Dashboard | 9119 |
| Matrix/Synapse | 8008 |
| SearXNG | 8888 |
| Honcho API | 8000 |
| Windows Dashboard bridge | 19119 |
| Windows Matrix bridge | 18008 |
| Native Windows Ollama relay | 11435 |
| Tailscale Dashboard HTTPS suggestion | 9443 |
| Tailscale Matrix HTTPS suggestion | 443 |

Existing managed ports are preserved when possible. Unknown foreign listeners are not killed merely to reclaim a canonical port.

Host-published local services are intended to remain on loopback unless an explicitly selected private integration exposes them.

---

# 10. Windows-side integrations LatticeVale can install/manage

Depending on user choices, LatticeVale can manage:

- Windows Tailscale client installation/reuse
- exact Tailscale Serve listeners for selected services
- Windows native-service relays scoped to LatticeVale
- installer-owned Windows firewall / Hyper-V firewall rules for verified native-service paths
- Windows Obsidian installation through WinGet
- Windows-local Obsidian vault path integration
- Windows-logon LatticeVale startup task
- passive relay startup task when required by selected Windows integrations
- current-user Start / Shut Down desktop shortcuts
- limited supported global `.wslconfig` lifetime policy

Current normal configuration flows **do not set or switch `[wsl2] networkingMode`**. The narrow v14.4.81 launch-recovery path may invoke the explicit host-repair helper to change only mirrored→NAT after `E_UNEXPECTED` survives a clean WSL restart and the user separately approves that backed-up compatibility action.

---

# 11. WSL networking behavior

Current v14.4.85 policy:

- discover active topology
- preserve working NAT/default/VirtioProxy-capable paths
- use dynamic/scoped relay discovery where required
- if the user/host already has healthy mirrored networking, consume it non-mutatingly as externally owned
- never create or switch global `networkingMode=mirrored` from normal install, repair, Change, Reconfigure, Advanced recovery or Update/repair

The explicit host-repair helper is separate. For the exact `E_UNEXPECTED` + mirrored condition, it can optionally:

- back up `.wslconfig`
- change only networking mode to NAT
- `wsl --shutdown`
- retest the same distro
- retain the backup and escalate diagnostics if recovery fails

This is a narrowly scoped preflight recovery path, not a general stack/networking configuration feature. Deeper host repair remains separate.

---

# 12. Repair/maintenance features

Current managed repair can perform bounded maintenance while preserving user/application state.

Current behavior includes:

- storage/stack/Docker usage reporting
- cleanup of installer-owned staging/log/config-backup residue within documented bounds
- retention control for installer-generated snapshots/history
- bounded PostgreSQL `VACUUM (ANALYZE)` where applicable
- service/config/ownership reconciliation
- managed package/image/source refresh when due

Current repair specifically **does not** perform engine-global Docker image/build-cache pruning introduced in an older historical release. v14.3.39 removed that behavior to avoid touching unrelated Docker projects sharing the same engine.

Repair does not deliberately delete:

- Hermes profiles/memory/sessions
- Matrix/Synapse/Postgres data
- Matrix E2EE/crypto state
- Honcho memory
- QMD data/source notes
- Ollama models
- vault/workspace files
- credentials
- user-created backups
- unrelated Docker projects

---

# 13. Normal uninstall

`installer\Uninstall-LatticeVale.ps1` is intentionally conservative.

It can:

- stop/remove LatticeVale runtime state
- remove installer-owned Windows integrations
- optionally perform a full stack-directory purge after explicit `PURGE` confirmation

Before removing Windows integration state, v14.4.5 requires Docker runtime cleanup to be inspectable when stack metadata indicates runtime may still exist. If Docker is unavailable in that case, uninstall stops rather than performing a partial removal.

Ownership failures are preservation boundaries: a same-name task/shortcut that no longer proves LatticeVale ownership is left untouched, and helper/config files still referenced by retained tasks/shortcuts are also preserved. Installer-owned direct-Ollama `OLLAMA_HOST` restoration broadcasts the Windows environment change.

By default/policy it preserves shared prerequisites and externally/user-owned applications such as:

- WSL distro registration
- Docker Engine/packages
- native Windows Ollama
- Windows Tailscale
- Obsidian
- unrelated Windows firewall/tasks/settings

A separately selected Windows-backed Obsidian vault is outside `~/hermes-stack` and is not deleted by stack purge.

Normal uninstall does **not** unregister WSL.

---

# 14. Intentional clean-host reset

`tools\Reset-LatticeVale-CleanHost.ps1` is deliberately separate from normal uninstall.

Safety model:

- Administrator required
- dry-run by default
- prints `WOULD:` operations
- destructive execution requires `-Execute`
- exact `CLEAN-RESET` confirmation required
- v14.3.43 safely handles heterogeneous Windows Scheduled Task action types during ownership scanning

Optional clean-reset scopes include:

- proven LatticeVale Windows tasks/helpers/firewall/shortcut/PATH state
- explicitly selected legacy pre-LatticeVale Foundry cleanup
- disabling only Tailscale Serve listeners still proven to target known LatticeVale bridge backends
- `-RemoveWslRuntime`: **all WSL distributions registered to the current Windows user**, their former registered distro storage, `.wslconfig*`, and attempted Store/MSI Microsoft.WSL application removal
- `-DeleteLatticeValeSource` with an explicitly supplied verified source-tree path

The reset deliberately does **not** disable/remove:

- Hyper-V
- HypervisorPlatform
- VirtualMachinePlatform
- HNS infrastructure
- Windows Tailscale application
- Obsidian application merely because LatticeVale used it
- unrelated firewall/HNS state
- standalone `%USERPROFILE%\.hermes`

This utility is for an intentional fresh Windows-WSL/LatticeVale baseline, not ordinary repair.

---

# 15. Security and ownership features

LatticeVale's current design emphasizes ownership proof and preservation:

v14.7.4 includes security hardening for restricted managed QMD build context, atomic private secret updates, private backup creation, credential-aware diagnostic and extraction handling, advisory exposure and negative API authentication checks, Matrix identity preservation, bounded Tailscale recovery and untrusted-content guidance. See [Security](SECURITY.md) for the precise scope and limitations.

- source manifest verification before normal entry points
- readable/plain-text installer source
- PowerShell source encoding policy for Windows PowerShell 5.1 compatibility
- restrictive permissions for generated secrets/backup state
- loopback-first host publishing
- no normal public Tailscale Funnel exposure
- narrow adoption/replacement prompts for pre-existing Tailscale Serve listeners
- no arbitrary user-created profile config takeover
- no automatic unknown/manual Matrix identity deletion
- no engine-global Docker prune during automatic repair
- no normal global WSL networking-mode mutation
- exact per-install Windows task/shortcut/relay ownership checks
- tool-loop hard stops retained
- Kanban context guard treated as correctness—not authorization/security
- user `compose.override.yaml` remains authoritative and is considered user-owned

Users remain responsible for provider keys, Matrix recovery/client trust, Tailscale ACLs/grants, profile tool permissions, approval settings, and the sensitivity of content exposed to agents/QMD/Honcho.

---

# 16. Features intentionally not provided by normal installation

Normal LatticeVale does not:

- install WSL itself
- create/import/move/unregister/convert WSL distros
- directly edit/compact/convert a WSL VHDX
- install or update native Windows Ollama
- choose external provider entitlement/region/quota for the user
- configure the user's tailnet ACL/grant policy
- make Kanban or agent tools a security sandbox
- delete unknown/manual Matrix state to make repair easier
- overwrite arbitrary user-created Hermes profile config
- run blanket Ubuntu upgrades as part of managed repair
- run engine-global Docker system/image/volume cleanup as automatic repair
- force mirrored WSL networking
- silently select a different Ollama backend when the chosen backend cannot verify

---

# 17. Documentation lineage / superseded historical behaviors

The retained v13 patch notes document how current behavior evolved. They are not current operator instructions.

Examples of superseded behavior that should **not** be interpreted as current features:

- historical automatic Docker dangling-image/build-cache pruning during repair — removed from automatic repair by v14.3.39
- historical explicit mirrored-network fallback that could write `networkingMode=mirrored` — removed from normal installer flows by v14.3.41
- historical guessed/default Obsidian vault locations — current fresh install requires an explicit Windows-local vault path when Obsidian is selected
- historical Quick Setup defaults for host/system-affecting choices — current fresh install uses explicit questionnaire semantics

Current primary documentation and current source take precedence over archived v13 notes.

---

# 18. Documentation files reviewed for this consolidation

## Current documentation set after v14.4.8 consolidation (retained by v14.4.85)

The v14.4.0 audit originally reviewed a larger set of one-off patch-note files. Those v14.x detailed notes are now preserved in `docs/PATCH-NOTES.md`; `docs/CHANGELOG.md` remains canonical for version history. Current user/maintainer documentation is intentionally split by purpose rather than by individual patch.

- repository-root `README.md`
- `docs/README.md`
- `docs/FEATURES.md`
- `docs/Instructions.txt`
- `docs/Installer Description.txt`
- `docs/SUPPORT.md`
- `docs/SECURITY.md`
- `docs/SOURCES.md`
- `docs/THIRD-PARTY-NOTICES.md`
- `docs/CHANGELOG.md`
- `docs/PATCH-NOTES.md`
- `docs/RELEASE.md`
- `docs/CONTRIBUTING.md`
- `docs/NATIVE-OLLAMA-INTEGRATION.md`
- `docs/WINDOWS-INTEGRATION-TEST-MATRIX.md`
- `LatticeVale-Core/README.md`
- `LatticeVale-Core/AUDIT.md`
- `.github/PULL_REQUEST_TEMPLATE.md`

## Explicitly archival v13 documentation (33)

Every file under `docs/legacy-patch-notes/hermes-wsl-foundry-v13/` was included in the audit as historical/compatibility lineage:

- `PATCH-v13.1.md`
- `PATCH-v13.2.md`
- `PATCH-v13.3.md`
- `PATCH-v13.4.md`
- `PATCH-v13.5.md`
- `PATCH-v13.6.md`
- `PATCH-v13.7.md`
- `PATCH-v13.8.md`
- `PATCH-v13.9.md`
- `PATCH-v13.10.md`
- `PATCH-v13.11.md`
- `PATCH-v13.11-RC7.md`
- `PATCH-v13.12.md`
- `PATCH-v13.12.1.md`
- `PATCH-v13.12.2.md`
- `PATCH-v13.12.3.md`
- `PATCH-v13.12.4.md`
- `PATCH-v13.13.0.md`
- `PATCH-v13.13.1.md`
- `PATCH-v13.13.2.md`
- `PATCH-v13.13.3.md`
- `PATCH-v13.13.4.md`
- `PATCH-v13.14.0.md`
- `PATCH-v13.15.0.md`
- `PATCH-v13.16.0.md`
- `PATCH-v13.16.1.md`
- `PATCH-v13.16.2.md`
- `PATCH-v13.16.3.md`
- `PATCH-v13.16.4.md`
- `PATCH-v13.16.5.md`
- `PATCH-v13.16.6.md`
- `README.md`
- `RELEASE-NOTES-v13.md`

---

# 19. Recommended role for this file

If incorporated into a future LatticeVale release, this file should be the **canonical install-capability/options catalog** and should cross-reference rather than replace:

- repository-root `README.md` — short project overview / quick start
- `docs/Instructions.txt` — procedures and commands
- `docs/Installer Description.txt` — conceptual post-install/settings guide
- `docs/SECURITY.md` — trust/ownership/security model
- `docs/SOURCES.md` — runtime acquisition channels, compatibility bounds, and supply-chain policy
- `docs/CHANGELOG.md` — historical version chronology

Keeping a single feature/options catalog would prevent current questionnaire choices from becoming scattered across several documents again.

### Policy v9 model-aware Ollama and Honcho timeout behavior

When LatticeVale-managed Ollama is selected, policy v9 fingerprints the installed text-model artifact size, Honcho embedding-model artifact size, persisted `OLLAMA_CONTEXT_LENGTH`, and the derived `OLLAMA_MODEL_FLOOR_MIB`. Before a clean install has downloaded models, CPU-backed Ollama uses the proven provisional floor; after downloads complete, LatticeVale performs a second bounded resource reconciliation before inference/embedding verification. Because managed Ollama is constrained to one loaded model, text and embedding artifact sizes are treated as alternative resident requirements rather than blindly summed. If the model-aware minimum plus the selected services cannot fit inside the managed budget, LatticeVale refuses the unsafe plan.

Self-hosted Honcho also receives an adaptive supported root request timeout. LatticeVale records ownership in a private sidecar and updates only the timeout value it previously owned; an explicit user timeout remains authoritative. `./manage.sh status` samples cgroup `memory.events` twice and distinguishes a historical lifetime `memory.max` count from new pressure during the sample window.

### 14.6.6 bounded resource bursting

For managed container limits, policy-v14 optional runtime rebalancing can
transfer unused CPU and memory quota between containers without expanding the
aggregate WSL safety budget. It uses soft CPU scheduling priorities, memory
reservations, live cgroup/PSI feedback, and an optional user-owned systemd
timer; static Compose limits and user-owned opaque `compose.override.yaml`
remain authoritative when automatic borrowing is unavailable. QMD minimums,
DirectML host headroom, existing GPU safeguards, and no-data-reset repair are
preserved. See [RESOURCE-POLICY.md](RESOURCE-POLICY.md).

Current package: v14.6.8. For safety and release details see [CHANGELOG](CHANGELOG.md) and [FUNCTION-INDEX](FUNCTION-INDEX.md) where applicable.

### Independently maintained Hermes plugins (14.7.2)

The local Honcho selection includes conditional catalog plugin maintenance in Options 1 and 6. This is distinct from the Honcho server Git tag, Docker builds and user-installed plugins.

## v14.7.5 plugin and research maintenance

- **Honcho compatibility:** the adaptive transport timeout is written to each eligible managed profile's supported `config.yaml` `honcho.timeout` fallback rather than the removed legacy JSON key. Preserve explicit YAML/environment settings and migrate only a provable former local timeout without touching host identities. An upstream schema-2 backup may provide the former setting; ambiguous or custom selections defer.
- **Managed plugin verification:** `python3 -B ./managed-plugins.py verify --stack "$PWD"` as the stack owner separates catalog availability, generated manifest identity, live dependency activation, fresh-profile effective timeout, and Honcho HTTP readiness. It does not update plugins, grant consent, clear journals, restart services, or assert actual memory I/O. Existing active chats may retain their original configuration.
- **Kanban research:** the existing generated policy declares `provides_hooks: [pre_tool_call]`. Strongly identified exhaustive research created through supported Hermes tool calls gets workload-bounded goal mode and an append-only evidence contract, subject to explicit goal-mode opt-out. The completion/review hook reconciles source pages, dates, unique document IDs/URLs, attachment digests, and reviewed/untruncated item records. It does not guarantee the truth of remotely reported totals or the model's reading, or intercept direct operator CLI/dashboard transitions. No new upstream plugin, package, or global update authority is introduced.
- **Preservation:** install-options schema 24 and runtime policy schema 13 are unchanged; a consistent 14.7.4 -> 14.7.5 repair stages the updated integration revision without forcing unrelated software refresh. Retain backups and verify live Windows/WSL, gateway, and research workloads separately.
