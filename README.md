# LatticeVale v14.7.0

> **Same-version repair isolation and evidence follow-up:** Option 1 separates confirmed Ubuntu prerequisite-only updates from full managed refreshes, preserving existing application images unless live repair or an interrupted/full refresh requires work. Honcho checkout metadata is inspected as the stack owner rather than granting root Git trust. API failure diagnostics capture bounded, classified evidence before the existing exact recovery attempt; management readiness uses the Hermes JSON identity check. Completed shared Matrix profiles are reconciled through their verified host rather than restarted as independent s6 services; unchanged healthy profiles are preserved. These changes do not establish the cause of an API outage or qualify a new Hermes release. See [repair](docs/REPAIR.md) and [diagnostics](docs/DIAGNOSTICS.md).

> **Same-version Hermes image-identity follow-up:** Option 1 distinguishes the official locally tagged image from the image actually used by the owned Hermes container, honors an effective custom Compose image, and treats unverifiable observations as unknown. The completed installer records actual container identity separately from the declared image tag; the state audit displays this as historical evidence. This is not a fix for Hermes worker-persistence code, a qualified prerelease, or a live Kanban success claim. See [diagnostics](docs/DIAGNOSTICS.md).

> **Same-version bounded-resource and verification hotfix:** Keep the established allocation formulas; pair ordinary finite RAM/swap updates to retain the inspected swap-only allowance, recover authenticated interrupted transactions without replaying an incompatible legacy plan, and count only verified committed decisions as transfer evidence. Failed backup service discovery no longer reports success. Effective ROCm selection, explicit GPU opt-out, disposable qualification and Kanban export destination checks are corrected. The web-extraction hotfix is retained. Source qualification is not live Windows/WSL/Docker/GPU validation.

> **Same-version web-extraction compatibility hotfix:** The managed `latticevale-local` plugin no longer requires the missing Hermes v0.23.5 `sensitive_query_param_name` export. The generated provider retains Hermes URL normalization, destination checks, and connect-time SSRF protection, with inherited proxies explicitly disabled. Resume / repair regenerates the obsolete managed plugin; a fresh Hermes process must load the corrected plugin. Stop the managed stack normally before repair and verify `web_extract` with a known public URL afterward. Search, resource policy, and other components are unchanged.

> **v14.7.0 current source:** Adds manifest-built release archives, opt-in live qualification, and sanitized resource-controller decision history. Hosted CI validates the packaged source but does **not** prove behavior on a specific Windows/WSL/GPU host. See [v14.7.0 review](docs/RESOURCE-POLICY-14.7.0-REVIEW.md).

> **v14.7.0 Ollama GPU-verification hotfix (same version):** A temporary 60-second *request-scoped* model keep-alive prevents the normal `OLLAMA_KEEP_ALIVE=0s` DirectML coexistence policy from unloading a test model before `ollama ps` can inspect its CPU/GPU placement. The verifier checks the exact requested model, reports failed inference or processor queries, and unloads the test model afterward. Auto-selected acceleration re-budgets as CPU only when Ollama positively reports CPU execution; unknown status still fails closed. This is a source-level fix, **not** proof that Vulkan or DirectML works on the host. See [hotfix notes](docs/HOTFIX-14.7.0-OLLAMA-OFFLOAD.md).


> **v14.7.0 same-version resource observability follow-up:** `./manage.sh resources --explain` and `--json` expose verified live Docker limits, cgroup charges, safely reclaimable idle-donor headroom, current WSL pressure, controller timer state, and *timestamped historical* decision reasons. The controller now records reason codes from the actual allocation routine; no independent allocator is added. Optional disposable-stack live qualification can exercise bounded Hermes CPU demand and report whether real borrow/return events occurred; absence of such events is explicitly **not demonstrated**, never silently PASS. Protected DirectML host-memory reserves are unchanged because reversible host-memory lending lacks adequate runtime proof. See [resource policy](docs/RESOURCE-POLICY.md).

## Historical v14.6.x release context

The versioned notes below document earlier fixes carried into v14.7.0. They do not make an older release, overlay ZIP, or previously required verification procedure the current installation method.

**Inherited 14.6.8 hotfix context:** The RAM fixture tests simulated low/high RAM without changing the production admission guard; the read-only state audit lists stored digest evidence for managed floating `:latest` image tags. [Function/danger-zone index](docs/FUNCTION-INDEX.md) documents high-risk monolith code without moving it. Windows PowerShell 5.1/7, actual Ubuntu-D/Docker, and antivirus behavior require live validation before calling this release fully qualified.

> **14.6.7 same-version budget-recovery / Element security-triage overlay (2026-11-13):** A verified Docker Compose container replacement can restore its canonical memory ceiling while other containers retain safe, previously borrowed allocations. The controller now reconciles only the proven aggregate excess using an eligible unchanged donor and measured cgroup headroom, with exclusive locking, a recovery journal and fail-closed checks; it does not reset the entire stack. The optional read-only `tools/Audit-LatticeVale-Element-Adlice.ps1` inspects Element Desktop provenance for an Adlice alert without excluding files or disabling protection. **This ZIP is a source overlay, not a live-runtime success claim.** See [Resource Policy](docs/RESOURCE-POLICY.md), [Repair](docs/REPAIR.md), [Security](docs/SECURITY.md), and [Testing](docs/TESTING.md).

> **Historical v14.6.7 source overlay:** The original changed-files overlay applied to commit `74050427` (v14.6.6); it was never a standalone installer. For a current installation, extract the complete, verified **v14.7.0** release source as one `Lattice-Vale/` folder, then run `installer/Install-LatticeVale.ps1` and choose preservation-first **Resume / repair** for an existing managed WSL stack.

> **Downstream portable-performance resource hotfix (same 14.6.6 version):**
> Canonical CPU quotas now prioritize Hermes and CPU/Vulkan Ollama within the
> WSL-derived aggregate Docker envelope, scaling with enabled services,
> acceleration mode, profiles, and worker concurrency. The optional bounded
> resource controller can be enabled alongside a *verified image-only*
> Hermes Compose override; CPU-quota-induced stall pressure no longer blocks
> in-envelope borrowing. This 14.6.6 hotfix is already incorporated in the
> v14.7.0 source; do not reapply its historical ZIP. For a live managed
> stack, launch the complete current installer and choose Option 1 —
> Resume / repair. Live Windows/WSL/Docker performance qualification remains required.
> See [Resource Policy](docs/RESOURCE-POLICY.md) and
> [Release Verification](docs/RELEASE.md).

> **14.6.6 resource-usage hotfix:** Optional bounded-burst controller
> reallocates unused CPU and memory headroom among selected LatticeVale
> containers using live Docker/cgroup/WSL pressure evidence. Canonical
> conservative fallback, QMD/model safety floors, DirectML host reserves, and
> `compose.override.yaml` ownership are preserved. Installer Option 1
> reconciles it; see [Resource Policy](docs/RESOURCE-POLICY.md).

> **v14.6.6 update policy:** Existing-install Option 1 checks current supported Ubuntu/Docker package candidates, installer-owned Docker image registry digests, the QMD npm release, and the official Honcho stable tag on every run, without a 30-day delay. It performs the existing compatibility-bounded managed refresh only when an update/missing managed component is established; otherwise it uses the local-first recovery path. Remote errors are reported as unverified and do not trigger a speculative refresh. Option 6 remains the explicit forced refresh. Selected user overrides, database major limits, native Windows Ollama ownership, and persistent state remain preserved. The deprecated `MANAGED_REPAIR_REFRESH_DAYS` value is retained for older metadata compatibility but is not a refresh trigger.

> **v14.6.6 Tailscale correction (carried forward from the v14.6.5 corrective overlay):** Dashboard and Matrix remote HTTPS may validate over IPv4, IPv6, or both. Certificate validation and direct-IP/no-proxy testing remain enabled. Windows listener enumeration is advisory when an authenticated HTTPS path and the selected application checks succeed; successful Serve mappings are retained rather than removed after a listener-only false-negative.


> **v14.6.5 corrective hotfix:** Matrix ID domains, Element homeserver URLs, and Tailscale hostnames are stored separately; existing Synapse identities stay authoritative. Tailscale setup validates the local relay, Serve listener, and Matrix client API without a second-device page challenge, and keeps exact matching Serve routes in place. Installer-managed non-standalone Hermes profiles converge to the shared host gateway while explicit `gateway.standalone: true` profiles remain independent. Repair and normal start preserve an already healthy gateway instead of restarting or remigrating it, but only after exact s6 PID, fresh gateway state, complete `served_profiles`, stable-PID, and Matrix-adapter checks pass. The post-release 14.6.5 hotfix keeps speculative checkpoint probes silent, gives a just-started shared gateway a bounded settle window before migration, and treats an upstream migration timeout as recoverable only when strict live convergence subsequently proves the gateway healthy. Current resource diagnostics describe Matrix-enabled secondary profiles as shared-gateway workload rather than implying one resident gateway per profile. Existing-stack runs include backup progress and a per-run backup skip; planned Ubuntu APT refresh includes elapsed progress and a per-run skip. Schema 24 remains compatible.

> **Historical v14.6.2 Hotfix (included in v14.7.0):** fixed the original v14.6.2 Linux bootstrap staging typo that duplicated an `install -m 0644 ... \` command immediately before the `compatibility.conf` copy. The defect could stop Resume / repair or Update / repair with `install: target .../compatibility.conf: Not a directory`. The hotfix changes no schema, data layout, managed-update policy, database-major bounds, DirectML/PyTorch compatibility envelope, or explicit user overrides. Do not reapply the old hotfix ZIP to v14.7.0; use the complete current installer and Resume / repair.


> For **any recognized older installer-managed LatticeVale installation**, use a complete, verified v14.7.0 installer source release and choose **Resume / repair installation**. The source-only patch ZIP does not update an installed runtime on its own. v14.6.2 changes managed software refresh from bundle-fixed application pins to **latest-supported stable upstream channels** while retaining preservation-first migration, explicit override ownership, compatible stateful database majors, and the tested PyTorch/DirectML compatibility envelope.

Changed-files ZIPs are **source-tree overlays**, not standalone installers or universal Git diffs. Apply one only over its documented matching repository revision; never extract it directly into a live `~/hermes-stack`. For an installed LatticeVale stack, use complete, manifest-verified v14.7.0 source and **Resume / repair**, preserving ownership, backups, migrations, and checkpoint reconciliation.


## v14.6.3 - Matrix/Tailscale and gateway hotfix

Installer-managed Matrix identities use the Synapse `server_name`. The installer displays that ID domain separately from the HTTPS or localhost URL to enter in Element. Existing `hermes.local` accounts are preserved and need manual URL entry for remote clients because automatic discovery cannot route `.local` identities.

Named profiles use temporary standalone gateways only while LatticeVale provisions them. At finalization and stack start, the installer restores only standalone flags it recorded as temporary, then asks Hermes to migrate the managed topology to its shared host gateway. A `gateway.standalone: true` choice already present on a profile remains in place and Hermes leaves that profile standalone. Migration pauses if an active non-standalone gateway belongs to an unowned profile, so Resume / repair does not alter its topology.

The installer does not require another device to open a temporary validation page. It validates the Windows Tailscale prerequisites, local relay, Serve listener, and Matrix client API; any permitted tailnet device can then use the displayed service URL. Exact existing Serve routes that already target the expected LatticeVale bridge are adopted without stopping or recreating them.

Existing Synapse `server_name` remains authoritative, while the Matrix identity domain, Element homeserver URL, and authenticated Tailscale hostname are stored separately. Installer-managed Hermes profiles migrate to the shared gateway; user-owned standalone choices are preserved. A saved interim `tailscaleMatrixMaxConnections` field is accepted for schema-24 compatibility but ignored and omitted from newly written options. The unattended-upgrades option remains removed, with only ownership-proven legacy cleanup retained. Routine repairs with at least 2 GiB free on the WSL root skip unnecessary pre-maintenance cache purges and stale staging scans; low-space repairs keep that recovery path.

## v14.6.2 — latest-supported managed software updates

Option 6 now forces an online latest-supported refresh of LatticeVale-owned software instead of reapplying versions frozen into the LatticeVale release. Option 1 checks availability on every run without an elapsed-day gate; it refreshes only when an update or missing managed component is verified. Hermes, Synapse, SearXNG, Ollama, QMD, and other stateless application channels track their stable upstream channels; installer-owned Honcho advances to the newest stable semantic-version tag rather than repository HEAD. Docker/prerequisite packages and NVIDIA Container Toolkit refresh from their official stable repositories.

Compatibility-sensitive state is intentionally bounded: Synapse PostgreSQL remains on major 16, Honcho pgvector/PostgreSQL remains on pg15, Redis/Valkey remain on major 8, and PyTorch + `torch-directml` remain a qualified compatibility envelope until a newer compatible pair is validated. Explicit user image/source overrides are preserved. Each successful reconciliation records exact image IDs/digests, Honcho commit/tag, selected channels, and the DirectML requirements hash in `data/latticevale/managed-upstreams.json`.

The v14.6.2 Hotfix deterministic release contract is **146 fixtures** across six shards, including the v14.6.2 latest-supported-upstream fixture plus the Hotfix bootstrap-staging regression, while retaining the 144-fixture v14.6.1 historical contract.


## v14.6.1 — same-version runtime-policy / DirectML repair convergence hotfix

A same-version **Resume / repair** run now refreshes canonical WSL hardware and backend-derived state before runtime-policy reconciliation even when the older `prepare_config` checkpoint is still valid. Runtime-policy generation consumes CPU/RAM only from that canonical hardware snapshot, and canonical validation rejects CPU, RAM, or hardware-fingerprint disagreement with classified diagnostics instead of the former opaque post-write failure.

DirectML recovery is also isolated from Docker infrastructure recovery: a stopped or unhealthy WSL-host DirectML gateway no longer makes otherwise healthy local Docker services trigger broad image pull/build repair. LatticeVale repairs the installer-owned DirectML environment/gateway independently and preserves `directmlFallbackPolicy=none` as fail-closed. Existing profiles, Matrix identities, Honcho data, Obsidian, Tailscale configuration, provider settings, and other persistent data remain preservation-first.

The deterministic release contract is now **144 fixtures**, including the exact 3-CPU / ~9946-MiB WSL / RX 6700 XT DirectML repair regression plus a cross-version eight-option baseline regression anchored to v14.5.2 (Options 1-7) and v14.6.0 (Option 8).

**Same-version gateway-slot repair hardening:** Resume / repair now treats a missing `/run/hermes-service/gateway-default` or installer-managed `/run/hermes-service/gateway-<profile>` directory as recoverable ephemeral s6 supervisor state. LatticeVale first allows Hermes' boot reconciler a bounded registration window, then uses Hermes' own `S6ServiceManager.register_profile_gateway()` API to recreate only the exact missing slot from the preserved profile and verifies that slot before normal start/restart. Persistent profile files, Matrix identities, credentials, sessions, and provider configuration are not recreated or rewritten. The `reconcile` and final `kanban_gateway` checkpoint revisions advance to 5 so existing same-version installs replay this corrected lifecycle path.

## v14.6.1 — Matrix/Tailscale client-discovery validation hotfix

v14.6.1 fixes a false-positive health path in Windows Tailscale Matrix exposure. The installer now requires the Synapse `public_baseurl` update/restart to succeed, validates the public `/_matrix/client/versions` endpoint, verifies `/.well-known/matrix/client` advertises the exact Tailscale URL, and verifies the Matrix login endpoint before retaining the Serve mapping. Failed client discovery disables the installer-owned Matrix Serve listener and rolls `public_baseurl` back to localhost instead of advertising a remote endpoint that browser transport probes alone made look healthy.

The hotfix remains authentication-neutral: it does not add or migrate Matrix Authentication Service (MAS). It validates the Synapse client-discovery and login path that LatticeVale already manages, without changing the immutable `server_name` or existing Matrix user IDs.

**Historical behavior superseded in v14.6.3:** The v14.6.1 remote-access hardening treated host-local Tailscale Serve checks as local evidence rather than proof that another device could connect. The installer verifies Windows Tailscale client/authentication state, a valid 100.x address and MagicDNS hostname, HTTPS capability, inbound-connections policy, relay health, exact Serve listeners, and the Matrix client path. A final **PASS** requires a one-time token to be opened and confirmed from a second Tailscale device during the current run; skipped validation is **PARTIAL**, and classified DNS/transport/TLS/Serve/Matrix failures are **FAIL**. Existing Windows Tailscale DNS preference was preserved rather than rewritten, while DNS health was tested independently. **The second-device challenge described here was removed in v14.6.3 and is not a v14.7.0 installation requirement.**

## v14.6.0 — Canonical hardware, backend, and resource architecture

v14.6.0 consolidates the hardware/backend/resource-policy layers introduced and hardened across 14.5.x. Durable user choices remain in `install-options.json`; machine-derived Windows/WSL hardware, backend capability/health/selection, and runtime policy are stored separately under `data/latticevale/` with schemas, fingerprints, atomic writes, and canonical validation. Repair now follows the dependency chain **options → hardware → backend capability/health → resource policy → generated runtime configuration** instead of independently recreating the same assumptions in multiple components.

GPU qualification is capability-driven and cross-vendor: DirectML, CUDA, ROCm, Vulkan, native-Windows Ollama, and CPU are classified independently. WSL-host DirectML remains valid independently of Linux-native GPU enumeration, explicit adapter intent is preserved across hardware changes, and runtime failures are fingerprinted rather than treated as permanent machine identity. CPU remains a first-class safe backend for otherwise-qualified systems.

**Same-version 14.6.0 compatibility hardening:** Windows GPU memory is now derived from PNP-correlated DXDiag dedicated/shared-memory data plus the 64-bit display-driver registry value, with legacy WMI/DWORD values accepted only as conservative lower bounds. The selected adapter receives a bounded DirectML admission capacity even when `torch_directml.gpu_memory()` is unavailable. UMA/integrated adapters keep shared memory distinct from dedicated VRAM and receive an adaptive WSL-RAM-bounded admission ceiling rather than a discrete-GPU assumption. Transient DirectML model/runtime failure can activate Ollama fallback without changing the resource-policy backend fingerprint, so a safe fallback no longer makes an otherwise valid repair fail final policy verification. Installer Option 8 stages the current canonical validator and a fresh Windows hardware snapshot even when auditing a pre-14.6 managed stack.

LatticeVale owns the installer-managed DirectML Python environment, backend probes, adapter correlation, admission/fallback policy, and derived runtime policy. Windows/WSL itself and the installed vendor display driver remain host prerequisites outside LatticeVale ownership. Microsoft-supported WSL DirectML is evaluated independently from CUDA/ROCm/Vulkan; an AMD, Intel, NVIDIA, Qualcomm, discrete, integrated, single-GPU, or multi-GPU system is never accepted or rejected solely by vendor/model name.

Start here: [Quickstart](docs/QUICKSTART.md) · [Installation](docs/INSTALLATION.md) · [Repair](docs/REPAIR.md) · [GPU backends](docs/GPU-BACKENDS.md) · [Diagnostics](docs/DIAGNOSTICS.md) · [Resource policy](docs/RESOURCE-POLICY.md) · [Architecture](docs/ARCHITECTURE.md) · [GitHub packaging](docs/GITHUB-REPOSITORY.md). Historical v13 patch-note archives remain in the repository but are repository-only under the 14.6 release-content policy and are omitted from normal end-user release ZIPs.

### v14.5.47 — WSL GPU recovery and cross-vendor fallback

**Same-version Hotfix 1 (2026-09-04):** fixes an Option 1 **Resume / repair installation** abort introduced by the initial 14.5.47 package. The Windows installer correctly normalizes managed options to schema 21, but the Linux `configure-stack.sh` validator was accidentally left capped at schema 20, so repair could reject the installer's own newly written `install-options.json`. The validator now accepts current schema 21 (and `repairOriginSchema` through 21) while continuing to reject future schema 22+. The release identity remains **14.5.47**. Users of the initial 14.5.47 ZIP should replace it with this revised full release and rerun Option 1; no uninstall, distro recreation, or data reset is required.

**Same-version Hotfix 2 (2026-09-04):** fixes a later Option 1 **Resume / repair** failure in resource-policy reconciliation. The policy writer used the current DirectML host-memory rule (25% of WSL RAM, bounded to 2-4 GiB) while the verifier still re-derived an older fixed-tier reserve, so it could reject the policy it had just generated. Generation and verification now use one canonical `resource_host_memory_budget()` calculation and verify the total host reserve plus container budget as well as the DirectML sub-reserve. This is topology-driven: DirectML through `/dev/dxg` remains valid independently of Linux-native CUDA/ROCm/DRM GPU enumeration, and CPU, Vulkan, NVIDIA, AMD/ROCm, zero-Linux-GPU, and multi-GPU managed-Ollama cases retain their own safe paths. Version remains **14.5.47**.

v14.5.47 makes the selected Windows GPU identity authoritative earlier in the DirectML startup path. The WSL-host DirectML probes and worker now export `MESA_D3D12_DEFAULT_ADAPTER_NAME` before importing `torch_directml`, then retain the existing exact Python-side adapter check. The installer records dedicated VRAM from Windows DXDiag for the selected adapter and the gateway uses that value only when the runtime cannot report usable dedicated memory; model admission remains fail-closed when neither source is trustworthy.

DirectML hard-fallback state is now tied to a WSL/GPU/runtime fingerprint. A legacy v14.5.46 marker or a changed kernel/bridge/adapter/runtime fingerprint receives one fresh DirectML retry, while repeated failures on the same runtime shape continue using Ollama rather than hot-looping. `directml-gateway.sh diagnose` and the new read-only `LatticeVale-Core/tools/Audit-LatticeVale-Gpu.ps1` expose the selected adapter, WSL bridge, tensor probe, fallback state, and Docker-to-host routing without modifying the installation.

Managed WSL/Docker Ollama also gains an explicit **Vulkan** acceleration path for systems that expose `/dev/dri/renderD*` but do not have a verified NVIDIA CUDA or AMD ROCm container path. LatticeVale passes the existing DRM devices to the standard pinned Ollama image with `OLLAMA_VULKAN=1` and accepts GPU-sized execution only after real model offload is proven through `ollama ps`. NVIDIA CUDA, AMD ROCm, DirectML, native-Windows Ollama, and CPU fallback remain available; LatticeVale still does not install or replace Windows display drivers.

For the historical v14.5.47 release, the options schema was 21, managed repair refresh revision was 3, and the release contract was **140 deterministic fixtures**. LatticeVale no longer offers or manages Ubuntu Pro for WSL; unrelated external Ubuntu Pro state remains untouched.

### v14.5.46 — GPU-aware onboarding and prerequisite provisioning

v14.5.46 made GPU acceleration part of the normal installer questionnaire instead of assuming users already know which WSL runtime path fits their hardware. It inventories recognized Windows AMD/NVIDIA/Intel/Qualcomm adapters, directly checks WSL DirectML and managed-Ollama GPU prerequisites, reports which installer-owned WSL components already exist, and marks the recommended local text backend/managed-Ollama acceleration option without removing explicit user choice.

### v14.5.45 — PowerShell 7.6 generic-collection compatibility hotfix

v14.5.45 fixes a Windows installer crash that could occur after a successful DirectML preflight on affected PowerShell 7.6 builds: `Argument types do not match`. LatticeVale no longer constructs .NET generic collections through `New-Object`; installer, uninstall, repair/reset, and Windows relay paths use direct `.NET ::new()` constructors instead. Public helpers that return generic lists convert them explicitly with `.ToArray()` where appropriate, avoiding the problematic binder/coercion path.

This is a LatticeVale compatibility fix, not a user workaround. Users do not need to edit PowerShell source or downgrade PowerShell. v14.5.44's dedicated `/dev/dxg`/D3D12/DXCore DirectML preflight, v14.5.43 cumulative Resume / repair migration, policy v11, and all existing preservation/fallback rules are inherited unchanged.

### v14.5.44 — DirectML WSL preflight false-negative hotfix

v14.5.44 decouples DirectML selection from the managed-Ollama GPU prerequisite parser. The questionnaire now probes `/dev/dxg` with a direct read-only WSL `test -e`, retries as root after any normal-user miss/failure, and separately reports the WSL-projected `libd3d12.so`, `libd3d12core.so`, and `libdxcore.so` bridge libraries. A failed probe is explicitly distinguished from a confirmed missing GPU bridge, so a transient or user-context probe cannot be mislabeled as "DirectML unsupported."

On Resume / repair, when the installer-owned DirectML virtual environment already exists, v14.5.44 also performs a real `torch_directml.device()` tensor addition as an additional execution signal. Fresh installs are not blocked merely because that venv has not been created yet. AMD, NVIDIA, Intel, and Qualcomm DirectX 12 adapters remain eligible; Ollama fallback, policy v11, v14.5.43 universal repair migration, and v14.5.4 VRAM admission remain unchanged.

### v14.5.43 — cumulative universal Resume / repair migration

v14.5.43 turns the current full installer into the cumulative migration engine for prior recognized LatticeVale-managed stacks. Managed-stack ownership must first be proven by current or retained historical installer markers. Resume / repair then compares saved installer version/schema with the bundle, rejects newer-than-bundle downgrade attempts or unsupported future schemas, and treats older/versionless recognized formats as migration candidates. A migration forces the same bundle-owned verified rollback backup used by controlled Update / repair before installer-managed software is refreshed.

The migration installs the current bundle-owned management layer, replays stale checkpoint revisions through the existing preservation-first verifiers, refreshes the current declared package/image/source layer, and performs the uncheckpointed resource-policy-v11 reconciliation. Existing Hermes profiles/provider settings, Matrix identities/rooms, Honcho databases/memories, QMD/SearXNG data, Ollama models, DirectML selections, vault/workspace content, user overrides, and recoverable installer choices remain preservation-first. Historical managed Ollama state that predates an acceleration field is normalized to explicit CPU ownership during migration rather than silently opting the installation into GPU execution; GPU Auto/forced modes remain an explicit later choice.

Same-version Resume / repair remains local-first: v14.5.43 does **not** turn every routine repair into an image/source refresh. Migration provenance fields are excluded from checkpoint fingerprints so a completed one-time migration does not replay solely because it remembers its origin.

### v14.5.42 — hardware-aware resource policy v11

v14.5.42 completes the hardware-resource work that followed v14.5.4. Managed Ollama now profiles WSL RAM as compact (<=8 GiB), balanced (>8-16 GiB), or large (>16 GiB), and CPU capacity as compact (<=4), balanced (5-8), or high (>8). Compact CPU-backed Ollama uses a 4096-token automatic context and a 4096 MiB provisional floor; downloaded model size and context remain authoritative and can raise the floor or reject an impossible topology.

NVIDIA CUDA and supported AMD/ROCm managed-Ollama paths now inventory individual GPUs (count, smallest, largest, and aggregate VRAM) instead of treating all VRAM as one interchangeable pool. The planner accounts for Ollama's single-GPU-first / multi-GPU-spread behavior, uses the smaller RAM/usable-VRAM context recommendation, reduces managed Ollama CPU quota when GPU-backed, and persists GPU topology in the adaptive fingerprint so repair/start can recalculate after hardware changes.

When DirectML and managed Ollama target the same GPU vendor, v14.5.42 coordinates their VRAM envelopes instead of allowing both backends to assume most of the same adapter. `OLLAMA_GPU_OVERHEAD` is generated as an installer-owned per-GPU reserve and `DIRECTML_VRAM_LIMIT_PCT` is reduced when required, including heterogeneous multi-GPU layouts. DirectML no longer silently raises a low policy-selected percentage to a 1 GiB budget: if the resulting envelope is below its safe minimum, DirectML admission fails closed and Ollama remains available.

GPU device presence is not accepted as proof of acceleration. After the selected managed Ollama text model is loaded, LatticeVale performs a bounded `ollama ps` PROCESSOR check. Auto-selected GPU acceleration that actually executes on CPU is fingerprinted and re-budgeted as CPU; explicitly forced NVIDIA/AMD acceleration that executes on CPU fails installation rather than retaining GPU-sized assumptions. A changed driver/kernel/VRAM fingerprint allows Auto to retry acceleration later.

Native Windows Ollama remains externally owned. LatticeVale recommends one loaded model, one parallel request, conservative keep-alive, and documents `OLLAMA_GPU_OVERHEAD`, but does not silently change global Windows Ollama settings. Intel/Vulkan is not introduced as a managed WSL Ollama acceleration mode in this patch; DirectML remains the broader optional DX12 path.

### v14.5.42 — canonical policy + release integrity

Resource policy v11 is finalized once into a canonical installer-owned policy object. Generated Compose CPU/RAM limits, `.latticevale-resource-state`, audit expectations, and the human-readable `resource-policy-report.txt` consume that same finalized object instead of independently recalculating ceilings. The state records separate hardware and policy SHA-256 fingerprints, so audit/repair can distinguish a hardware/topology change from policy/configuration drift. The report contains no credentials and records the RAM/CPU profile, acceleration/offload status, GPU topology, DirectML/Ollama coordination, context/model floor, and generated service ceilings.

Current v14.6.7 release qualification requires exactly 151 deterministic fixtures across six shards, both resume simulations, PowerShell parsing under Windows PowerShell 5.1 and PowerShell 7, exact source-manifest verification, and a fresh release ZIP whose extracted files match the qualified source tree. Historical v14.5.42 qualification used a 135-fixture suite and its own patch-lineage reconstruction; those historical numbers do not describe the current release gate.

### v14.5.4 — DirectML VRAM guard + 16 GB-class RAM efficiency

v14.5.4 makes DirectML GPU-memory safety a LatticeVale responsibility rather than an end-user tuning task. `torch-directml` does not expose a stable allocator-level VRAM quota, so LatticeVale enforces the strongest portable boundary available: before any model is moved to the DirectML device, the gateway requires measurable dedicated VRAM and proves that exact fp16 parameter bytes plus a conservative activation/runtime reserve and KV-cache estimate fit inside 75% of the detected adapter memory. The effective context is automatically reduced in 256-token steps when needed; if even a 1024-token context cannot fit, DirectML is rejected and the request goes through Ollama instead. Runtime OOM/operator failures retain the same automatic fallback.

The release also targets ordinary 16 GB Windows PCs. On WSL allocations up to 12 GiB, resource policy v10 keeps the real-world-proven 1 GiB Hermes floor but tightens supporting database/cache/indexer minima and useful ceilings. DirectML's host-memory requirement now acts as a floor on the existing non-container reserve instead of being added on top of it, eliminating several GiB of double-counted headroom on common 8-12 GiB WSL VMs. DirectML model loading uses Transformers' low-CPU-memory path; managed Ollama uses a 4096-token emergency-fallback context and `0s` keep-alive while DirectML is primary, so the fallback/embedding model does not remain resident unnecessarily. Model-aware post-download checks still raise the Ollama floor or refuse the plan when an actually selected model cannot fit.

### v14.5.3 — experimental DirectML hybrid local-AI backend

v14.5.3 adds a shared OpenAI-compatible text gateway on the WSL host for PyTorch DirectML. Hermes and every Honcho text-generation section use that gateway only when the user explicitly selects DirectML; Honcho embeddings continue to use Ollama directly so the existing 1536-dimensional pgvector store remains compatible. The gateway performs a real DirectML tensor probe, uses a conservative default `Qwen/Qwen2.5-1.5B-Instruct` model, serializes generation to bound memory spikes, and automatically retries failed text requests through the configured managed-WSL or native-Windows Ollama backend. Existing v14.5.2 installs default to `localTextBackend=ollama` during repair unless the user deliberately changes the backend.

The DirectML environment is kept outside the Hermes/Honcho Python environments and uses pinned compatibility dependencies. Startup, repair, update, verification, backup, state audit, Windows autostart, and safe uninstall all understand the new host-side gateway. DirectML never replaces Ollama entirely: Ollama remains required for Honcho embeddings and provides the failure fallback.

### v14.5.2 — cleanup / reclaim disk space maintenance release

v14.5.2 adds a seventh existing-install maintenance option without broadening normal repair/update behavior. The user explicitly chooses one, several, or all bounded cleanup categories and confirms before deletion. Cleanup is limited to LatticeVale-owned Option 6 pre-update backups proven by exact metadata, stale LatticeVale staging residue, APT package-download cache, Docker dangling images, Docker dangling default-builder cache, and WSL root TRIM. It does not stop/remove containers, prune networks or volumes, delete tagged images/configured models, touch persistent Hermes/Matrix/Honcho/QMD/vault/workspace/credential state, or manipulate the WSL VHDX.

A recognized managed stack may enter **Option 3 — Verify installation only** or **Option 7 — Cleanup / reclaim disk space** when the host partition is below the ordinary managed-repair free-space floor. Mutating Options 1/2/4/5/6 remain blocked until the normal floor is restored, and fresh/unrecognized stacks do not inherit the exception.

### v14.5.1 — adaptive CPU/RAM/OOM reliability patch

v14.5.1 corrects adaptive resource-policy failures found by real full-stack WSL audits. Policy v4 could protect managed Ollama so aggressively that the central `hermes-agent` container received only 544 MiB on a roughly 9.7 GiB WSL VM, causing repeated cgroup OOM kills even while WSL still had multiple GiB available. The initial v14.5.1 policy-v6 balance fixed Hermes but left CPU-backed managed Ollama at only 4128 MiB; a subsequent live run held Ollama at ~98% of that hard ceiling and recorded more than 15,000 cgroup `memory.max` pressure events. That release's final resource policy **v9** kept the bounded aggregate-budget model and user-owned `compose.override.yaml`, preserves the 1024 MiB Hermes and 512 MiB Honcho API preferred floors, and gives CPU-backed managed Ollama a real **4608 MiB viability floor**. On >6-12 GiB WSL allocations with CPU-backed managed Ollama selected, v9 uses a 10% non-container reserve; other >6-24 GiB shapes retain 20%, <=6 GiB remains 30%, and >24 GiB remains 15%. Policy v9 is topology-aware for public multi-profile setups: its 1024 MiB Hermes baseline covers the default gateway plus up to one secondary Matrix gateway and Kanban concurrency up to 3; each additional persistent secondary Matrix gateway adds 192 MiB to the Hermes minimum and each Kanban slot above 3 adds 96 MiB, capped at a 4096 MiB topology floor. Hermes CPU keeps the ordinary ~75% ceiling for common topology but can rise toward 100% of WSL-visible CPUs under additional gateway/worker pressure.

`state-audit.py`, `./manage.sh verify`, and the v14.5 read-only planner now treat a running selected container with Docker `OOMKilled=true` as a repairable runtime-policy problem instead of allowing recovered endpoints to produce a false `HEALTHY` result. Existing policy-v2/v3/v4/v5/v6/v7/v8 fingerprints automatically become stale and are regenerated/reconciled by normal Resume / repair or the existing start-time resource refresh. The policy fingerprint also persists each generated service ceiling, and final reconciliation compares those values with Docker's live `HostConfig.Memory`; an existing v14.5.0 container that still has the old 544 MiB Hermes cgroup cannot be accepted merely because the current YAML/state files were rewritten. LatticeVale still does not write global WSL `memory` or `autoMemoryReclaim` settings.

Policy v9 also closes the last model-selection generalization gap for the public repository. Managed Ollama no longer assumes every local model has the same RAM requirement: once the selected text/embedding manifests exist, the allocator fingerprints their artifact sizes and the persisted context length, derives a larger CPU/GPU-aware floor when necessary, and performs a second bounded reconciliation after model download. The text and embedding sizes are not summed because LatticeVale constrains managed Ollama to one loaded model. If the model-aware minimum plus enabled services cannot fit, installation/repair fails with an actionable resource message. Self-hosted Honcho now receives an adaptive supported request timeout while preserving explicit user timeout values, and `./manage.sh status` distinguishes historical `memory.max` counters from new pressure by sampling deltas.

### v14.5.0 — read-only planning foundation

v14.5.0 is a deliberately small architectural release. It adds a WSL-native, standard-library Python reader for existing installer selections, derived runtime environment, checkpoint state, and the presence/hash of the user-owned `compose.override.yaml` without making any of those files a new write target. `./manage.sh repair --plan` (or `./manage.sh plan`) produces a read-only repair plan by combining the existing checkpoint/revision state with the existing `state-audit.py`; applying repair still requires the Windows installer **Resume / repair** path. The existing checkpoint engine is not replaced or made dependent on the new metadata: its current hardcoded revisions are mirrored in `checkpoint-metadata.json` for read-only tooling and CI verifies that the mirror stays synchronized.

The release also adds `./manage.sh audit-free`, which reports whether the current installation has an installer-declared free/local default Hermes path, separately identifies whether that AI path is fully WSL-native (managed Ollama), and separates optional Windows/external/proprietary integrations without promising that third-party free tiers will remain free. CI regression fixtures are now auto-discovered so adding a `tests/*-fixtures.py` file automatically adds it to the deterministic suite.

**WSL-native boundary:** all core LatticeVale runtime, state inspection, planning, Docker/Hermes lifecycle, and reconciliation remain inside the selected Ubuntu WSL2 distro. Windows PowerShell remains the bootstrap/host-integration layer for functionality that genuinely requires Windows APIs, including WSL registration/launch recovery, shortcuts/Task Scheduler, Windows Tailscale integration, and the optional native-Windows Ollama bridge. No persistent Windows helper is required for the normal managed WSL/Docker stack unless the user selected a Windows-host integration.

### v14.4.85 — reconcile/readiness and maintenance reliability

v14.4.85 promoted the accumulated pre-release reliability candidate into a normal versioned release. It fixed startup-aware reconcile and post-gateway readiness ordering; verified Synapse/Docker DNS from inside `hermes-agent`; waited boundedly for managed Ollama, Hermes API, Dashboard, and Matrix readiness after the final gateway lifecycle mutation; and reported the exact component that failed. It also made Option 6 self-repairing with a bundle-owned pre-update safety-backup helper and made Option 3 print a fresh Linux/Docker/Hermes plus Windows-side read-only verification report.

### v14.4.84 Hotfix 1 — Matrix gateway startup readiness

If you already downloaded the initial public v14.4.84 release, use the **Hotfix 1 full release** and choose **Resume / repair installation**. The version remains 14.4.84. Hotfix 1 fixes a restart/startup race where Hermes gateways could start while Synapse/Docker DNS was not yet reachable from inside `hermes-agent`; the gateway process could remain running while Element messages stopped reaching the default or named Matrix profile. The hotfix waits for Synapse, verifies `synapse:8008` from inside the Hermes container, then reconciles the default and selected profile gateways. It also makes the state audit treat an internally unreachable Matrix backend as broken instead of reporting a false healthy gateway. Fresh installs use the same ordering automatically. Internal reconciliation checkpoint revisions are advanced so Resume / repair on an already-installed initial 14.4.84 copy cannot skip the hotfix.

LatticeVale is an MIT-licensed **WSL2-native self-hosted Hermes Agent platform with a Windows bootstrap/host-integration layer**. Core runtime and lifecycle operation live inside the selected Ubuntu WSL2 distro; Windows-side code exists for bootstrap and integrations that genuinely require Windows APIs.

It installs into an **existing supported Ubuntu WSL2 distribution**, provisions Docker and Hermes, and can integrate Matrix, multi-profile Kanban orchestration, Honcho memory infrastructure, SearXNG, QMD indexing, Ollama/local AI, Obsidian, Windows lifecycle shortcuts, and Tailscale remote access.

A normal core installation is designed to remain usable without a required paid API, subscription, or proprietary hosted service. Optional external providers and Windows-host integrations may have their own licenses, accounts, or pricing; they are not requirements for the free/local managed path.

LatticeVale is intentionally **recovery-aware and ownership-conscious**. It manages the Hermes stack without treating the user's WSL installation, Docker environment, Windows applications, Tailscale configuration, or persistent data as disposable.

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

## v14.4.84 — WSL shutdown lifecycle and host-transport repair

v14.4.84 fixes a LatticeVale-created Windows shortcut behavior that could trigger a current WSL 2.7.x hvsocket/session failure. The pre-v14.4.84 **Shut Down LatticeVale** shortcut stopped the managed stack and then ran targeted `wsl.exe --terminate <distro>`. On affected Windows/WSL builds, targeted termination can leave the distro reported as **Running** while every new WSL session fails with `Wsl/Service/E_UNEXPECTED` and the Linux journal records `UtilAcceptVsock ... accept4 failed 110`.

v14.4.84 changes the lifecycle contract:

- **Start/Shut Down now invoke `manage.sh` directly through WSL `--cd` instead of the older nested `bash -lc` positional-argument wrapper that could return exit 127 (`./manage.sh: No such file or directory`).**
- **Shut Down LatticeVale stops the managed LatticeVale stack only. It no longer terminates the WSL distro.**
- The shortcut never substitutes global `wsl --shutdown`; users who intentionally want to stop all WSL2 distros may run that Microsoft command separately with awareness of its global impact.
- Existing-install **Resume / repair** detects the exact installer-owned legacy shortcut helper containing targeted `wsl --terminate` behavior. When found, it cleanly stops the managed stack, performs a bounded global WSL shutdown (with confirmation if other distros are running), restarts `WslService`, verifies the same registered distro can create a new session, and then replaces the legacy shortcut helper/configuration.
- The bounded WSL launch-recovery helper also restarts `WslService` after its clean WSL shutdown when elevation is available, so stale Windows-side session transport is discarded before the same distro is re-probed.
- This repair does **not** unregister/import/move/convert/recreate the distro, edit/delete its VHDX, automatically restart HNS/vmcompute, or change `.wslconfig` networking settings as part of the legacy-shortcut migration.
- Shortcut configuration schema advances to 4 so repair can distinguish and replace older/broken lifecycle helpers and verify the direct WSL `--cd` launcher contract.
- **Fresh installs use the same corrected schema-4 helper immediately:** when Windows shortcuts are selected, the installer copies the fixed launcher and creates Start/Shut Down shortcuts during the normal final Windows reconciliation; no legacy-helper detection or repair-only migration is required.

This release retains the v14.4.83 resource-policy v4, Redis/Valkey overcommit, Ubuntu-Pro-removal, and canonical launcher fixes.

---

## v14.4.83 Hotfix 2 — public launcher correction

Hotfix 2 corrects the documented public Windows entry-point filenames without changing the v14.4.83 runtime/resource policy. The primary repository/release commands are now:

```powershell
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File .\installer\Install-LatticeVale.ps1
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File .\installer\Uninstall-LatticeVale.ps1
```

The lowercase `installer\install.ps1` and `installer\uninstall.ps1` launchers remain shipped and manifest-verified for backward compatibility with existing automation, but current documentation and helper guidance use the canonical `Install-LatticeVale.ps1` / `Uninstall-LatticeVale.ps1` names. `installer\verify-release.ps1` is unchanged.

---

## v14.4.83 resource/runtime repair patch

v14.4.83 is a narrow reliability patch based on real WSL runtime evidence. It preserves the existing LatticeVale architecture and ownership boundaries while correcting three managed behaviors:

- **Adaptive resource policy v4:** managed WSL/Docker Ollama receives additional protected memory headroom when the existing aggregate container budget can safely support it. The overall WSL-visible container budget and non-container reserve remain bounded; LatticeVale still does not write global WSL `memory` or `autoMemoryReclaim` settings.
- **Redis/Valkey prerequisite:** clean install and Resume / repair persistently ensure `vm.overcommit_memory=1` through the root-owned `/etc/sysctl.d/99-latticevale-redis-valkey.conf` drop-in whenever LatticeVale-managed SearXNG/Valkey or Honcho/Redis is selected. The effective value is verified by the state-aware audit.
- **Ubuntu Pro integration removed:** LatticeVale no longer offers, stores, installs, verifies, or manages Ubuntu Pro for WSL. Existing Ubuntu Pro packages, attachment, or external configuration are not uninstalled or altered by this migration.

Policy v4 is a repair/start migration. Existing adaptive policy-v3 installations are regenerated through the existing uncheckpointed runtime-policy reconciliation path, and affected containers are reconciled through Compose before repair can report success.

The installer completion output and this README now use the **selected Linux user explicitly** for `manage.sh` commands. This avoids accidentally resolving `~` to the wrong WSL account on distros whose default user differs from the account selected for LatticeVale.

---

## v14.4.82 hotfix

v14.4.82 fixes a Windows PowerShell return-channel bug in the bounded WSL launch recovery introduced in v14.4.81.

The v14.4.81 recovery helper could successfully recover a distro after:

```powershell
wsl --shutdown
```

while simultaneously writing diagnostic text to the PowerShell success stream. The installer could therefore capture both the helper's console output and its native exit code instead of receiving the scalar exit code `0`.

This caused a successful recovery to be treated as unsuccessful and prevented the installer from immediately re-probing the recovered distro.

v14.4.82 separates those channels:

- helper diagnostics remain visible to the user;
- the installer receives only the native process exit code;
- exit code `0` triggers a fresh probe of the same registered distro;
- normal Ubuntu, architecture, user, storage, and existing-installation eligibility checks then run again;
- a recognized installer-managed installation can continue through the existing **10 GiB Resume / repair storage floor**;
- a true clean installation continues to require the existing **50 GiB free-space reserve**.

No distro is recreated, imported, moved, converted, unregistered, or replaced by this recovery.

---

## v14.4.81 WSL launch recovery

v14.4.81 added bounded recovery for WSL host/service launch failures such as:

```text
Catastrophic failure
Error code: Wsl/Service/E_UNEXPECTED
```

When this failure prevents an otherwise registered distro from launching, LatticeVale can:

1. verify whether stopping WSL could affect other running distributions;
2. perform a clean `wsl --shutdown` recovery when safe or explicitly approved;
3. wait for WSL to settle;
4. re-probe the same registered distro;
5. continue the installer in the same run if the distro becomes healthy.

If persistent `E_UNEXPECTED` coincides with an explicitly configured global mirrored-networking mode, LatticeVale can separately offer the existing backed-up NAT fallback.

Normal LatticeVale configuration does **not** create, reapply, or require mirrored mode.

The bounded recovery does not:

- unregister the distro;
- import or recreate the distro;
- move or convert the distro;
- modify or delete its VHDX;
- automatically run DISM;
- automatically enable or disable Windows features;
- silently change global WSL networking.

Deeper Windows/WSL component repair remains an explicit operation through the included repair helper.

---

## v14.4.7 web extraction and Hermes reliability

v14.4.7 closed the default Hermes research gap present in the v14.4.6 stack.

SearXNG remains the local, keyless `web_search` backend while LatticeVale supplies a small keyless `web_extract` provider for public HTTP(S) text pages.

The provider runs inside the existing Hermes container and adds no additional:

- service
- image
- daemon
- port
- API key
- package installation
- resource reservation

For installer-managed profiles using the LatticeVale defaults, the normal free web-research stack is:

```text
Search:      SearXNG
Extraction:  LatticeVale local extraction provider
Browser:     Hermes Local Browser / Chromium
```

A missing Hermes auxiliary web-extraction timeout is repaired to the supported `360` second default.

Explicit user/provider choices remain authoritative. LatticeVale does not replace deliberately configured Browserbase, Browser Use, Camofox, CDP, browser-gateway, custom browser/provider, credential, or explicit timeout settings merely to enforce its defaults.

LatticeVale also does **not** modify `SOUL.md`, prompts, model policy, or other user-owned AI behavior as part of this integration repair.

### Search availability

A healthy local SearXNG/Hermes integration can occasionally return **zero search results** when upstream search engines rate-limit, CAPTCHA, suspend, or otherwise limit automated requests.

That condition is external to LatticeVale and does not by itself mean the installation needs repair.

When an authoritative URL is already known, Hermes can use `web_extract` independently of search discovery.

Repair investigation is appropriate when the local SearXNG API/provider path itself fails, rather than merely because one successful search request returned an empty result set.

### Extraction safety

The LatticeVale extraction provider:

- supports public HTTP(S) text-oriented resources;
- rejects credential-bearing URLs;
- rejects private/internal targets through Hermes URL-safety handling;
- keeps cloud-metadata targets blocked;
- revalidates redirects;
- uses Hermes's SSRF-safe HTTP client;
- guards connect-time DNS resolution;
- bounds downloaded and returned content.

See [docs/PATCH-NOTES.md](docs/PATCH-NOTES.md) for detailed implementation and historical patch notes.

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

## v14.4.6 highlights

### Correct WSL CPU resource fingerprinting

Previous resource auditing could use `os.cpu_count()` and observe the Windows host's logical CPU count rather than the processor count actually available to WSL.

For example:

```text
Windows host:      8 CPUs
WSL allocation:    4 CPUs
nproc:             4
saved policy:      4
old audit result:  8
```

This could falsely mark a valid adaptive resource policy as stale.

v14.4.6 aligns resource auditing with the WSL-visible CPU allocation by preferring:

1. process-visible CPU affinity;
2. `nproc`;
3. `os.cpu_count()` only as a fallback.

### Refined repair/update triggering

v14.4.6 separates:

```text
LatticeVale version changed
```

from:

```text
managed runtime payload requires refresh
```

A bundle-version change by itself no longer forces package, image, build, or source refresh.

Historically, v14.4.6 considered runtime state, managed-refresh policy/revision, periodic conditions, migrations, and explicit forced updates. **Current v14.7.0 Option 1 checks latest-supported managed software availability on every run without an elapsed-day gate**; only verified availability or missing managed components triggers its normal managed refresh. Option 6 remains the explicit forced refresh.

This allows:

- **v14.4.5 → v14.4.6:** the audit fix without unnecessarily rebuilding healthy managed images solely because the version changed.
- **v14.4.2 → current:** the required cumulative migrations from the older public baseline.

Intermediate v14.4.3–v14.4.6 installations are not required when upgrading from the supported public baseline through the normal Resume / repair path.

---

## Release history

| Version | Type | Primary change |
| --- | --- | --- |
| **v14.4.1** | Patch | Repository/release layout cleanup |
| **v14.4.2** | **Main Release** | Public v14.4.x baseline |
| **v14.4.3** | Patch | RAM efficiency and uninstaller hardening |
| **v14.4.4** | Patch | Repair-time SQLite/metadata race hardening |
| **v14.4.5** | Patch | Runtime-policy and repair convergence |
| **v14.4.6** | **Main Release** | CPU fingerprinting and managed-refresh refinement |
| **v14.4.7** | Patch | Keyless web extraction and conservative Hermes web/browser defaults |
| **v14.4.81** | Hotfix | Bounded same-run recovery for WSL `E_UNEXPECTED` launch failures |
| **v14.4.82** | Hotfix | Correct successful WSL-recovery exit-code handling |
| **v14.4.83** | Patch / Hotfix 2 | Ollama policy v4, Redis/Valkey overcommit prerequisite, Ubuntu Pro integration removal, canonical public launcher correction |
| **v14.4.84** | Release / Hotfix 1 | WSL lifecycle transport repair plus Matrix gateway startup-readiness hotfix |
| **v14.4.85** | Release | Startup-aware reconcile/post-gateway readiness, self-repairing pre-update backup, and explicit read-only verification output |
| **v14.5.0** | Release | Read-only WSL-native repair planning/config-state foundation and free/local-path audit |
| **v14.5.1** | Release | Adaptive resource policy v9, OOM-aware health, low-RAM viability guards, and live Docker CPU/RAM convergence for clean/repair |
| **v14.5.2** | Release | Install-preserving Option 7 cleanup/reclaim path plus low-space Verify/Cleanup recovery gate; v14.5.1 runtime policy inherited unchanged |
| **v14.5.3** | Release | Experimental DirectML hybrid text backend with Ollama fallback/embeddings, host-RAM reserve, and lifecycle integration |
| **v14.5.4** | Release | DirectML VRAM admission guard, low-CPU-memory loading, and <=12 GiB WSL resource-policy v10 |
| **v14.5.42** | Release | Hardware-aware resource policy v11, multi-GPU/shared-VRAM coordination, and runtime managed-Ollama GPU-offload proof |
| **v14.5.43** | Prior install release | Universal cumulative Resume / repair migration for recognized older managed installs; policy v11 retained |
| **v14.5.44** | Prior install release | DirectML `/dev/dxg` preflight + root retry/library diagnostics; v14.5.43 universal repair and policy v11 retained |
| **v14.5.45** | Prior install release | PowerShell 7.6 generic-collection compatibility hotfix; v14.5.44 DirectML preflight retained |
| **v14.5.46** | Prior install release | GPU-aware backend recommendation plus selected-path prerequisite reuse/provisioning; all v14.5.42-v14.5.45 safety and repair behavior retained |
| **v14.5.47** | Prior install release | DirectML adapter/VRAM recovery, fingerprinted fallback retry, read-only GPU diagnostics, and verified managed-Ollama Vulkan fallback |
| **v14.6.0** | Prior install release | Canonical hardware/backend/resource architecture, adaptive cross-vendor qualification, structured diagnostics, schema-21/schema-22 migration to schema 23, durable GPU opt-out, and conserved CPU allocation |
| **v14.6.1** | Prior install release | Preservation-first eight-option migration continuity, same-version canonical runtime-policy repair, bounded/nonblocking DirectML readiness, exact Hermes s6 gateway-slot recovery, and hardened Matrix/Tailscale remote validation |
| **v14.6.2 Hotfix** | Prior install release | Latest-supported managed upstream resolution for Options 1/6, stable Honcho tag tracking, compatible stateful-major bounds, exact resolved-artifact recording, and inherited preservation-first repair |
| **v14.6.3** | Prior install release | Matrix identity/route hotfix and managed Hermes profile migration to the shared gateway while preserving standalone choices |
| **v14.6.4** | Prior install release | Local Tailscale/Matrix route validation without a second-device challenge, backup and Ubuntu refresh progress with run-level skips, streamed cleanup, and schema-24 compatibility |
| **v14.6.5** | Previous release | Shared-gateway idempotency, live s6/gateway-state/served-profile convergence proof, route-aware Matrix adapter verification, explicit standalone preservation, and no unnecessary healthy-gateway restart/remigration |
| **v14.6.6** | Previous source | Update-on-availability Option 1, retired refresh age gate, verified IPv4/IPv6 HTTPS without listener-only rollback; same schema 24 |
| **v14.6.7** | Prior source | Correct installer staging, process-birth-safe gateway readiness, Matrix audit, standalone preferences, strict Docker ownership cleanup; schema 24 retained. |
| **v14.6.8** | Prior source | Test reliability, audit transparency, function indexing, bounded resource-budget rebind recovery, and Windows relay recovery hardening. |
| **v14.6.9** | Prior source | Canonical resource-policy consolidation and bounded CPU donation under verified memory/I/O pressure constraints; full host qualification remained separate. |
| **v14.7.0** | **Current source and same-version hotfix** | Manifest-built release packaging, optional live qualification, resource-controller auditability, and request-scoped keep-alive for accurate Ollama GPU-verification diagnostics. Live host qualification remains separate. |

### v14.4.1

Repository and release-layout cleanup, including organization of installer, documentation, release metadata, tests, and supporting files. No intended runtime behavior change.

### v14.4.2 — Main Release

Established the primary public v14.4.x baseline and finalized release-layout, documentation, version, regression, and source-manifest consistency.

### v14.4.3

Introduced adaptive resource policy v3 and additional RAM-efficiency tuning, including allocator, Synapse, PostgreSQL, and Ollama improvements. Also hardened uninstall behavior to better preserve modified, shared, or user-owned resources.

### v14.4.4

Hardened repair against transient SQLite files such as:

```text
kanban.db-shm
kanban.db-wal
```

Files that genuinely disappear during live traversal are tolerated while actual permission, mount, ownership, and filesystem failures remain errors.

### v14.4.5

Added explicit runtime-policy convergence so stale adaptive configuration cannot be skipped merely because an older installer checkpoint is marked complete.

When required, LatticeVale regenerates the policy, invalidates affected repair state, reconciles Compose, and recreates affected containers so new runtime settings become live.

### v14.4.6 — Main Release

Includes the v14.4.3–v14.4.5 fixes plus corrected WSL CPU resource fingerprinting and refined managed-update triggering.

### v14.4.7

Added the keyless local public-page extraction provider and conservative Hermes Local Browser / extraction-timeout reconciliation.

### v14.4.81

Added bounded same-run recovery for WSL host/service `E_UNEXPECTED` launch failures while preserving distro registration, VHDX data, and the existing clean/repair storage policy.

### v14.4.82

Corrects the helper return-channel handling so a successful v14.4.81 WSL recovery is recognized as successful and the installer immediately re-probes the recovered distro.

### v14.4.83

Advances adaptive runtime policy to v4 with protected managed-Ollama headroom, persistently manages the Redis/Valkey `vm.overcommit_memory=1` prerequisite, removes the LatticeVale-owned Ubuntu Pro option/integration without uninstalling external state, and makes the documented/final `manage.sh` commands explicitly target the selected Linux user.

### v14.4.84

Removes targeted `wsl --terminate` from the Windows shutdown shortcut. Existing installations should use the full v14.4.84 release and choose **Resume / repair installation** so LatticeVale resets WSL/WslService transport when it detects its exact legacy unsafe shortcut helper, then rewrites the shortcut to stack-stop-only behavior.

### v14.4.85

Promotes the accumulated startup/reconcile and maintenance reliability fixes into a normal versioned release. Existing v14.4.84 installations should use the full v14.4.85 release and choose **Resume / repair installation** so internal lifecycle checkpoints replay the corrected gateway/readiness ordering without recreating persistent identities or data.

```text
v14.4.1   release-layout patch
    ↓
v14.4.2   MAIN RELEASE / public baseline
    ↓
v14.4.3   RAM + uninstall patch
    ↓
v14.4.4   repair-race patch
    ↓
v14.4.5   runtime-policy repair patch
    ↓
v14.4.6   MAIN RELEASE
    ↓
v14.4.7   web extraction + Hermes reliability
    ↓
v14.4.81  WSL E_UNEXPECTED recovery
    ↓
v14.4.82  WSL recovery return-channel hotfix
    ↓
v14.4.83  resource/runtime repair patch + Hotfix 2 launcher correction
    ↓
v14.4.84  WSL lifecycle transport repair + Matrix readiness Hotfix 1
    ↓
v14.4.85  reconcile/maintenance reliability / historical v14.4.x milestone
```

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
