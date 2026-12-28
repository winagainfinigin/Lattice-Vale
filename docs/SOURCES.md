## 14.7.5 upstream interface review

Reviewed Honcho plugin 1.3.3 at commit `cf6dc97c1a5863996815b2d78e6bc0138e6f2d55`: [client.py](https://github.com/plastic-labs/honcho/blob/cf6dc97c1a5863996815b2d78e6bc0138e6f2d55/hermes-plugin-honcho/client.py) resolves HONCHO_TIMEOUT and uses config.yaml honcho.timeout/request_timeout before the HTTP default; [host_config.py](https://github.com/plastic-labs/honcho/blob/cf6dc97c1a5863996815b2d78e6bc0138e6f2d55/hermes-plugin-honcho/host_config.py) marks legacy JSON timeout keys dead. Reviewed [Hermes v1.0.6 Kanban tool schemas](https://github.com/NousResearch/hermes-agent/blob/v1.0.6/tools/kanban_tools_schemas.py), [tool handlers](https://github.com/NousResearch/hermes-agent/blob/v1.0.6/tools/kanban_tools.py), [board comment/attachment data](https://github.com/NousResearch/hermes-agent/blob/v1.0.6/hermes_cli/kanban_db.py), and [manifest parsing](https://github.com/NousResearch/hermes-agent/blob/v1.0.6/hermes_cli/plugins_manifest.py) read-only for goal_mode, goal_max_turns, exact task/board routing, pre-tool guard and provides_hooks spelling. Research gate is not an upstream security boundary. No third-party source or dependency is bundled.

## 14.7.2 managed-plugin consent source review

Read-only reviewed Hermes revisions `2e0157dd` (reported installed version) and `7c3dac90ba6c48696de0a508ea75f8e1ef3798e4` (observed upstream main). The relevant upstream boundaries are `hermes_cli/plugins_transaction.py` (`_refresh_declared_dependencies`), `hermes_cli/plugins_cmd_update.py` (`update_one`, `dashboard_update_user_plugin`), `hermes_cli/plugins_cmd_catalog.py` (catalog re-pin and widening consent), `hermes_cli/plugins_cmd_install.py` (native dependency approval/install), `hermes_cli/plugins_auto_update.py` (update lock and explicit ref hold), `hermes_cli/memory_provider_migration.py` (provider presence/effective choice/install lock), and `hermes_cli/plugins_activation.py` (running-gateway reload evidence). Source: https://github.com/NousResearch/hermes-agent/tree/2e0157dd . The existing catalog provider is `honcho` from https://github.com/plastic-labs/honcho/tree/b36280b3f83aa12b53b81b04dd66c95a4e7a2143/hermes-plugin-honcho . Basic auth, Matrix, SearXNG and Kanban are bundled; the desktop Kanban toggle is a user UI preference. No new external dependency or provider is introduced by this patch.

## v14.6.5 latest-supported upstream source policy

> **v14.6.5:** Windows Tailscale setup validates the local relay, Serve listener, and Matrix client API without a second-device page challenge. Permitted tailnet devices use the displayed service URL; exact matching Serve rules remain in place without a restart. Existing Synapse identity stays authoritative; Matrix ID domains, Element URLs, and Tailscale hostnames remain separate. Existing-stack repairs include pre-install backup progress with a per-run skip, planned Ubuntu APT refresh progress with a per-run skip, streamed cleanup output, and a fast path that skips unnecessary cache/staging cleanup when the WSL root has at least 2 GiB free. Schema 24 remains compatible.

> **v14.6.2 Patch:** fixes the original v14.6.2 Linux bootstrap staging typo that duplicated an `install -m 0644 ... \` command immediately before the `compatibility.conf` copy. The defect could stop Resume / repair or Update / repair with `install: target .../compatibility.conf: Not a directory`. The patch changes no schema, data layout, managed-update policy, database-major bounds, DirectML/PyTorch compatibility envelope, or explicit user overrides. Apply the patch and rerun the installer; no uninstall or data reset is required.


LatticeVale no longer treats its own release bundle as the permanent application-version authority. When a managed refresh is due or Option 6 is selected, installer-owned Hermes, Synapse, SearXNG, Ollama, and QMD resolve through stable upstream channels; installer-owned Honcho resolves the newest stable semantic-version tag from the official `plastic-labs/honcho` origin. Stateful database/cache services remain on compatible major channels (PostgreSQL 16, pgvector/PG15, Redis 8, Valkey 8), and the WSL DirectML Python environment remains a tested PyTorch/torch-directml/Transformers compatibility envelope rather than floating each ABI-sensitive package independently. Explicit user-owned image/source overrides are preserved. After successful pull/build/reconciliation, LatticeVale records exact image IDs/digests, Honcho commit/tag/origin, selected channels, and the DirectML requirements hash in `data/latticevale/managed-upstreams.json`.

QMD current stable releases expose a native `--host` option, so v14.6.2 removed the historical source-rewriting listener patch used for QMD 2.5.3. The Dockerfile default and effective Compose command both pass `--host 0.0.0.0`; the Compose value is explicit because Compose's `command` overrides the Dockerfile `CMD`. Compose sets `QMD_ALLOWED_HOSTS=qmd:8181` to retain Host-header validation under QMD 2.8.3. QMD's port remains unpublished on the Windows host and is available over the private Docker networks.

## v14.6.2 canonical architecture source policy

- **No new redistributed GPU/runtime binary:** the canonical hardware/backend/resource architecture is first-party Python/PowerShell/Bash and uses standard OS/runtime interfaces already required by LatticeVale.
- **Capability evidence remains upstream-owned:** Microsoft documents PyTorch with DirectML inside WSL2 (`https://learn.microsoft.com/windows/ai/directml/pytorch-wsl`) on supported Windows 11/DirectX 12 systems; LatticeVale uses that WSL DirectX/`torch-directml` path rather than assuming AMD DirectML must run natively on Windows. CUDA uses the existing NVIDIA WSL/container path; ROCm uses existing AMD Linux devices/runtime; Vulkan uses the existing WSL DRM/Vulkan/Ollama path; CPU remains the portable fallback. LatticeVale does not install or replace Windows/vendor display drivers.
- **Derived state is local:** `hardware-capabilities.json`, `backend-capabilities.json`, backend health, diagnostics, and `runtime-policy.json` are generated from local machine/runtime state and are not fetched from or uploaded to a hosted LatticeVale service. Windows memory capacity can come from DXDiag XML/text or 64-bit display-driver registry evidence; legacy 32-bit/WMI telemetry is lower-bound-only.

## v14.5.47 GPU runtime source policy

- **Microsoft WSL GPU / D3D12 guidance:** LatticeVale uses the WSL-projected DirectX bridge and the documented `MESA_D3D12_DEFAULT_ADAPTER_NAME` adapter-selection environment for the saved Windows adapter before DirectML runtime import. No Microsoft GPU binary is redistributed.
- **Microsoft DirectML / torch-directml:** the existing isolated pinned environment remains installer-owned and fallback-preserving; DirectML is in maintenance mode upstream, so LatticeVale treats tensor/model execution as runtime proof rather than assuming support from package installation alone.
- **Ollama Vulkan:** the standard pinned Ollama image is reused. LatticeVale enables the upstream Vulkan path with `OLLAMA_VULKAN=1` only when WSL exposes DRM render devices and verifies real model offload before accepting GPU execution. No Vulkan driver package or container image is added to the repository.

## v14.5.46 GPU-onboarding source-policy note

v14.5.46 uses the existing DirectML/Ollama/NVIDIA package sources but makes their selection/reuse/provisioning explicit in the questionnaire. Current upstream references used for the capability policy include Microsoft PyTorch DirectML on WSL (`https://learn.microsoft.com/windows/ai/directml/pytorch-wsl`), NVIDIA CUDA on WSL (`https://docs.nvidia.com/cuda/wsl-user-guide/`), Ollama GPU support (`https://docs.ollama.com/gpu`), Ollama Linux installation (`https://docs.ollama.com/linux`), and Ollama Docker GPU setup (`https://docs.ollama.com/docker`). No third-party binary is newly redistributed by LatticeVale.

## v14.5.45 PowerShell compatibility source-policy note

v14.5.45 adds no dependency, binary, or network source. It replaces PowerShell generic-collection construction through `New-Object` with direct .NET constructors and explicit array conversion where appropriate. The change is entirely in repository-owned PowerShell source.

## v14.5.44 DirectML preflight source-policy note

v14.5.44 adds no new dependency or binary. The DirectML preflight follows Microsoft's WSL2 PyTorch DirectML model: DirectX 12-capable AMD/Intel/NVIDIA hardware, current vendor driver/WSL GPU integration, and a real `torch_directml.device()` tensor operation as execution proof. LatticeVale additionally checks the WSL-projected D3D12/DXCore bridge files for diagnostics. References: https://learn.microsoft.com/windows/ai/directml/pytorch-wsl and https://learn.microsoft.com/windows/ai/directml/gpu-accelerated-training .

## v14.5.43 repair-migration source policy

v14.5.43 adds no new external migration service or telemetry. Historical migration decisions use only local installer-managed files, retained finalization markers, recoverable LatticeVale backup metadata, saved installer version/schema state, current bundle compatibility metadata, and existing checkpoint/live-verification logic.

## v14.5.42 managed Ollama resource-policy sources

The generated `resource-policy-report.txt`, hardware fingerprint, and policy fingerprint are LatticeVale-owned diagnostic metadata derived only from local detected hardware, installer selections, model metrics, and generated limits; they add no external data source or telemetry. Release reproducibility additionally relies on Git patch application, SHA-256 hashing, ZIP extraction, and the repository source manifest.

- Ollama environment/configuration source and documentation for `OLLAMA_GPU_OVERHEAD`, `OLLAMA_MAX_LOADED_MODELS`, `OLLAMA_NUM_PARALLEL`, and related runtime controls: https://github.com/ollama/ollama and https://docs.ollama.com/
- Ollama context guidance and `ollama ps` PROCESSOR reporting are used only as runtime/resource evidence; LatticeVale still applies its own conservative admission policy and does not infer GPU offload from device presence alone.
- Ollama's multi-GPU scheduler behavior (prefer one fitting GPU, spread when a model does not fit one device) informs v14.5.42 topology planning; exact runtime placement remains Ollama-owned and is verified after model load.

## v14.5.4 DirectML/resource source-policy note

v14.5.4 adds no new model provider, bundled binary, container image, or paid dependency. It retains the v14.5.3 DirectML package/model sources and adds pinned `accelerate==0.34.2` inside the isolated DirectML venv so Transformers can use its low-CPU-memory loading path. VRAM capacity is read from the installed `torch-directml` adapter API (`gpu_memory`) and is used only as a fail-closed admission signal; no third-party GPU monitor or privileged Windows service is added. Microsoft documents PyTorch DirectML for WSL2/DirectX 12 GPUs; the DirectML repository is in maintenance mode. References: https://learn.microsoft.com/windows/ai/directml/pytorch-wsl and https://github.com/microsoft/DirectML .

## v14.5.3 DirectML source-policy note

v14.5.3 adds optional runtime downloads only when DirectML is explicitly selected: Microsoft `torch-directml` from PyPI plus its pinned PyTorch/torchvision compatibility generation and Hugging Face Python/model dependencies. These are downloaded from their upstream package/model sources and are not redistributed inside LatticeVale. DirectML is documented upstream as supported on Windows/WSL2 with DirectX 12 hardware, while Microsoft now treats DirectML/framework integrations as maintenance/legacy technology. References: https://github.com/microsoft/DirectML and https://learn.microsoft.com/windows/ai/directml/pytorch-wsl .

# Runtime Sources and Supply-Chain Policy

## v14.5.2 source-policy note

v14.5.2 adds only first-party installer/storage-cleanup logic, regression tests, and documentation. It adds no runtime package, image, hosted service, model, paid API dependency, or third-party pin; v14.5.1 managed software/source pins remain unchanged.

## v14.5.1 source-policy note

v14.5.1 changes only first-party resource-allocation, audit, tests, and documentation source. It adds no runtime package, image, hosted service, model, or paid API dependency; all third-party pins remain unchanged.

## v14.5.0 source-policy note

v14.5.0 adds only first-party Python/JSON source for read-only planning/auditing and introduces no new runtime package dependency: the new reader/planner use the Python standard library. Existing third-party image/application pins are unchanged. The release manifest continues to cover every shipped source/config file.

## v14.4.85 source-policy note

v14.4.85 adds no new third-party dependency or bundled binary. It promotes the accumulated reconcile/readiness and maintenance fixes into a normal versioned release: exact gateway lifecycle checks, bounded post-gateway Hermes/Matrix readiness, and a bundle-owned pre-update backup helper. Existing upstream application/image/model pins and ownership boundaries remain unchanged from the validated v14.4.84 line.

## v14.4.84 source-policy note

v14.4.84 adds no dependency or download source. It changes only local Windows lifecycle/repair behavior: the managed shutdown shortcut no longer target-terminates WSL, existing-install repair can reset WSL/WslService transport when the exact legacy owned helper is detected, and the bounded WSL launch-recovery helper also resets WslService after clean shutdown when elevated. v14.4.83 resource policy v4, Redis/Valkey sysctl ownership, Ubuntu Pro removal, and all existing upstream application pins remain unchanged.

## v14.4.81 source-policy note

v14.4.81 adds no third-party runtime package, service, container image, bundled binary, API key, or paid provider. The WSL launch-recovery patch uses only existing Windows/WSL/PowerShell capabilities already required by LatticeVale. It does not download a repair utility, change dependency pins, or add a network source. The optional NAT compatibility action edits only the user's existing global WSL configuration after an explicit prompt and creates a local backup first.

## v14.4.8 source-policy note

v14.4.8 adds no third-party runtime package, service, container image, bundled binary, paid provider, or API-key requirement. The clean/repair reliability change uses the local Chromium/Playwright runtime already supplied by the pinned Hermes Agent image and fills only missing installer-managed browser/timeout configuration. The CI portability fixes and documentation consolidation add no runtime dependency.

## v14.4.7 source-policy note

v14.4.7 added no third-party runtime package, service, container image, or bundled binary. Its generated Hermes extraction plugin uses Python standard-library parsing plus `httpx` and Hermes's existing `tools.url_safety` connect-time SSRF-safe client, all already present in the pinned Hermes Agent image. The design was checked against Hermes Agent v2026.8.16's public `WebSearchProvider` / user-plugin registration contract, canonical `plugins/web/<name>` layout, web-tool dispatch path, URL-safety helpers, and the bundled SearXNG provider's search-only capability.

## v14.4.6 source-policy note

v14.4.6 adds no third-party dependency, network source, or bundled binary. It uses Python's standard `os.sched_getaffinity()` when available and the already-required `nproc` utility as a fallback so audit CPU fingerprinting matches the existing resource generator.

## v14.4.5 source-policy note

v14.4.5 added no third-party runtime dependency or bundled binary; it changed repair convergence and introduced a temporary version-only trigger for the existing bounded managed package/image/source refresh. v14.4.6 supersedes that trigger: automatic refresh is now age/revision/legacy-state gated, while explicit Option 6 forces it. Docker Compose reconciliation still relies on documented Compose behavior that changed service configuration/image references cause affected containers to be recreated while mounted volumes are preserved.

## v14.4.4 source-policy note

v14.4.4 adds no third-party runtime dependency or bundled binary. The repair fix uses existing GNU/Linux tools already required by the Ubuntu bootstrap (`find`, `chown`, `chmod`, `mktemp`) and does not add a network, package, or binary source. v14.4.3 RAM-efficiency/uninstaller source policy remains unchanged.

## v14.4.2 source-policy note

v14.4.2 added no third-party runtime dependency or bundled binary. It updated documentation/version-validation metadata and regenerated the exact release manifest; dependency/source ownership remained unchanged from v14.4.1.

## v14.4.1 source-policy note

v14.4.1 adds no third-party runtime dependency or bundled binary. It reorganizes LatticeVale-owned source/documentation and moves the exact release manifest to `installer/SOURCE-SHA256SUMS.txt`; dependency/source ownership remains unchanged from v14.4.0.

## v14.4.0 source-policy note

v14.4.0 adds no third-party runtime dependency or bundled binary. It promotes the audited v14.3.43 runtime line unchanged and adds/updates documentation, release metadata, regression-version compatibility, and release integrity data.

## v14.3.43 source-policy note

v14.3.43 adds no third-party download, binary, package or runtime dependency. It changes only PowerShell Scheduled Task inspection plus regression/release documentation.

## v14.3.42 clean-host source-policy note

v14.3.42 adds no bundled third-party binary. The reset helper uses installed Windows/WSL/PowerShell/winget/Tailscale command surfaces when present and does not add a download source. Normal runtime acquisition pins are unchanged from v14.3.41.

## v14.3.41 WSL host-safety source-policy note

v14.3.41 adds no bundled binary dependency or new third-party source. Its runtime change removes the installer-side mirrored-networking fallback and strengthens the existing source-visible WSL repair helper. The inherited v14.3.39 runtime correction removes automatic engine-global Docker pruning from repair maintenance. v14.3.38 adds no bundled binary dependency. Its Kanban guard is generated as plain Python source inside the existing Hermes plugin surface, and its skill/agent policy is plain managed configuration/SOUL text. The implementation is aligned to the Hermes version pinned by this bundle and its documented Kanban, skills, and `pre_tool_call` hook contracts. A future Hermes pin change must re-run those compatibility fixtures rather than assuming hook/tool semantics are unchanged.

> **Audit patch 1:** the explicit WSL host repair helper uses only built-in Windows servicing/WSL commands. Its repair rationale was checked against Microsoft Learn WSL installation/troubleshooting and Windows-image repair documentation, plus current microsoft/WSL issue reports. No additional third-party binary is bundled or downloaded by the helper.

LatticeVale v14.5.4 remains distributed as source/configuration only. It does **not** redistribute third-party application installers, package archives, model blobs, or saved container images. Selected dependencies are obtained online at install/update time.

## Windows software

| Component | LatticeVale acquisition path | Official upstream |
|---|---|---|
| Tailscale | Transient download from `https://pkgs.tailscale.com/stable/tailscale-setup-latest.exe` with Authenticode verification; `winget` ID `Tailscale.Tailscale` is fallback. The downloaded EXE is deleted after use. | `https://tailscale.com/download/windows` |
| Obsidian | `winget` exact package ID `Obsidian.Obsidian`; no installer is bundled. | `https://obsidian.md/download` |

## Ubuntu / Docker packages

Docker Engine and the Compose plugin are installed from Docker's official Ubuntu APT repository and signing key:

- `https://download.docker.com/linux/ubuntu`
- `https://download.docker.com/linux/ubuntu/gpg`

Other Ubuntu packages come from the selected distro's configured APT sources. LatticeVale does not bundle `.deb` packages.

## Container images

Compose references are pulled online from their upstream registries when a clean install/update actually needs them; no image tarballs are in the repository:

| Compose image | Registry/upstream reference |
|---|---|
| `nousresearch/hermes-agent:latest` (stable rolling) | `https://hub.docker.com/r/nousresearch/hermes-agent` / `https://github.com/NousResearch/hermes-agent` |
| `matrixdotorg/synapse:latest` (stable rolling) | `https://hub.docker.com/r/matrixdotorg/synapse` / `https://github.com/element-hq/synapse` |
| `postgres:16-alpine` | `https://hub.docker.com/_/postgres` |
| `valkey/valkey:8-alpine` | `https://hub.docker.com/r/valkey/valkey` / `https://github.com/valkey-io/valkey` |
| `searxng/searxng:latest` (stable rolling) | `https://hub.docker.com/r/searxng/searxng` / `https://github.com/searxng/searxng` |
| `ollama/ollama:latest` (stable rolling) | `https://hub.docker.com/r/ollama/ollama` / `https://github.com/ollama/ollama` |
| `ollama/ollama:rocm` (AMD/ROCm stable rolling) | `https://hub.docker.com/r/ollama/ollama` / `https://github.com/ollama/ollama` |
| `pgvector/pgvector:pg15` | `https://hub.docker.com/r/pgvector/pgvector` / `https://github.com/pgvector/pgvector` |
| `redis:8-alpine` | `https://hub.docker.com/_/redis` |
| QMD build base `node:24-bookworm-slim` | `https://hub.docker.com/_/node` |

v14.6.2 introduced stable rolling channels for installer-owned application components. The historical 30-day age gate was retired in v14.6.6: current Option 1 checks supported upstream updates on every run and refreshes only on established updates, missing managed components, or required compatibility migrations, while Option 6 forces the refresh. Explicit image/source overrides remain preserved. A bundle-version change alone stays local-first. Option 6 and `./manage.sh update` use the same latest-supported resolver. Stateful storage majors and the DirectML ABI remain compatibility-bounded rather than blindly floated. Exact pulled image IDs/digests and source commits/tags are recorded after reconciliation.

## Optional NVIDIA GPU runtime

When NVIDIA acceleration is selected (or Auto detects WSL NVIDIA support and the runtime is missing), LatticeVale may install NVIDIA Container Toolkit from NVIDIA's official APT metadata only:

- `https://nvidia.github.io/libnvidia-container/gpgkey`
- `https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list`

During a due/forced managed refresh, LatticeVale installs/upgrades the complete NVIDIA Container Toolkit package set (`nvidia-container-toolkit`, `nvidia-container-toolkit-base`, `libnvidia-container-tools`, and `libnvidia-container1`) from NVIDIA's official **stable** repository. It does not use `--allow-downgrades`; outside a managed refresh an already working toolkit is reused. The installer runs NVIDIA's documented `nvidia-ctk runtime configure --runtime=docker`, backs up an existing Docker daemon configuration before changing it, verifies the NVIDIA runtime afterward, and restores the prior daemon configuration if verification fails. It does not install a Linux NVIDIA display driver inside WSL.

## Source-built / package-installed components

Honcho is fetched from the official Plastic Labs GitHub repository (`https://github.com/plastic-labs/honcho.git`). During a due/forced managed refresh, a proven installer-owned checkout advances to the newest stable semantic-version tag; development/default-branch HEAD is not selected. Custom/ambiguous checkouts are preserved. QMD is built from published package `@tobilu/qmd@latest` at refresh/build time, with upstream source at `https://github.com/tobi/qmd`.

## Local AI models

When the managed backend is selected, the WSL/Docker Ollama runtime pulls the user-selected model tags online. When a verified **native Windows Ollama** backend is selected, LatticeVale first lists the native store through `/api/tags` and requests a missing selected model through that running native Ollama server's `/api/pull` API; users do not need to pre-download the selected models manually. The model files remain in native Ollama's Windows-managed model store. Honcho's selected embedding model is capability-checked against Ollama's OpenAI-compatible `/v1/embeddings` endpoint with `dimensions=1536`; the native path performs that check directly through the already-verified WSL relay before Honcho's Compose network exists. LatticeVale does not ship, install, update, or reconfigure native Windows Ollama. Model blobs are never shipped in the LatticeVale ZIP/repository.

Current default model references are upstream Ollama model tags, not bundled assets:

- `qwen3.5:4b` — selected local text-model default where local Hermes AI is enabled.
- `qwen3-embedding:4b` — selected Honcho embedding-model default; Ollama publishes this tag as an embedding model and supports user-defined output dimensions suitable for the stack's 1536-dimensional requirement.

Official references: `https://docs.ollama.com/api/tags`, `https://docs.ollama.com/api/pull`, `https://docs.ollama.com/api/openai-compatibility`, and `https://ollama.com/library/qwen3-embedding:4b`.

## WSL native-Ollama networking references

Native Windows Ollama relay selection follows current Microsoft WSL networking behavior rather than assuming one fixed route shape. Microsoft documents Windows/WSL localhost connectivity for mirrored networking and current `networkingMode` values including NAT, mirrored, and VirtioProxy. For NAT-style transport, LatticeVale first considers the Linux default-route next hop; if that is absent/unusable, it may consider IPv4 addresses on Windows WSL/Hyper-V virtual adapters that match the selected distro subnet, but accepts a fallback only after a temporary WSL-scoped TCP reachability probe. For mirrored/local transport, Docker's documented `host-gateway` mapping is used only as a container-to-WSL-host hop; an installer-owned WSL relay then forwards to the already-verified Windows IPv4-loopback Ollama API. Topology labels and adapter names are diagnostic/discovery hints, not sufficient proof by themselves.

- `https://learn.microsoft.com/windows/wsl/networking`
- `https://learn.microsoft.com/windows/wsl/wsl-config`
- `https://docs.docker.com/reference/cli/docker/container/run/` (`host-gateway` special value)

## RAM-efficiency implementation references

The v14.4.4 tuning policy was checked against the relevant upstream configuration surfaces:

- Microsoft WSL configuration and memory reclaim: `https://learn.microsoft.com/windows/wsl/wsl-config`
- PostgreSQL resource configuration / `shared_buffers`: `https://www.postgresql.org/docs/current/runtime-config-resource.html`
- Synapse configuration / cache-factor controls: `https://matrix-org.github.io/synapse/latest/usage/configuration/config_documentation.html`
- GNU libc memory-allocation tunables / arena limits: `https://sourceware.org/glibc/manual/latest/html_node/Memory-Allocation-Tunables.html`

These are configuration references only; LatticeVale does not download software from these documentation URLs.

## Repository/source rule

Public release auditing rejects compiled installers/binaries/bytecode and opaque bootstrap patterns. All LatticeVale executable logic—including the optional desktop shortcut launcher—is present as readable `.ps1`, `.sh`, `.py`, YAML, Dockerfile, or configuration source. See `.github/workflows/validate.yml`, `SECURITY.md`, `LatticeVale-Core/AUDIT.md`, and the consolidated `CHANGELOG.md`.

LatticeVale's MIT license permits downstream modification and redistribution of LatticeVale source/documentation. A customized repository should keep its changed source inspectable, regenerate `installer/SOURCE-SHA256SUMS.txt`, identify itself as modified, and separately respect the licenses/terms of every fetched or incorporated third-party component.

## Latest-supported upstream policy

v14.6.2 resolves installer-owned application software from official stable upstream channels when a managed refresh is due or forced. Floating channel names are not treated as reproducibility evidence: after resolution LatticeVale records exact local image IDs/repository digests plus source commits/tags in `data/latticevale/managed-upstreams.json`. Explicit `.env`/source overrides remain user-owned.

Stateful/ABI-sensitive components are constrained to a supported compatibility line: PostgreSQL/pgvector/Redis/Valkey majors do not jump without an explicit tested data migration, and PyTorch/`torch-directml`/Transformers remain a qualified set. NVIDIA Container Toolkit is refreshed from NVIDIA's official stable APT channel without `--allow-downgrades`. `installer/SOURCE-SHA256SUMS.txt` authenticates LatticeVale's shipped source tree, not third-party artifacts fetched later.

## Uninstaller

`installer/Uninstall-LatticeVale.ps1` and `LatticeVale-Core/Uninstall-LatticeVale.ps1` are first-party LatticeVale source and use only Windows/WSL/PowerShell facilities already required by the installer; they add no third-party dependency.

### 14.7.2 activation-generation contract

Audited Hermes source at `2e0157dd`: `pm/environments.py` (committed environment, boot-time activation), `hermes_cli/runtime_state.py` (generation leases), `gateway/control_socket.py` (live identity), `agent/runtime_scope.py` (profile scope), `hermes_cli/plugins_loader.py` (declared dependency readiness), `plugins/memory/__init__.py` (selected provider loader) and `agent/agent_init_memory_provider.py` (agent/session loading). The Honcho catalog provider at `b36280b3f83aa12b53b81b04dd66c95a4e7a2143` declares `honcho-ai>=2.5.0,<3` and its availability check is configuration readiness, not a remote memory transaction. These audited contracts are feature-probed by the helper; missing evidence defers safely. No new runtime dependency or third-party redistribution is introduced.
