## v14.7.4 source candidate support

For a same-version source overlay, apply the matching changed-files ZIPs to the complete repository root, not the installed WSL stack. Run the source-patch finalizer, review and stage any retired tracked files, and verify the resulting source manifest. See [Release](RELEASE.md#source-overwrite-patch-cleanup) for the exact procedure. A full verified release does not require historical overlays. The corrected v14.7.4 source remains a pre-test candidate, not a fully qualified public release. See [Testing](TESTING.md) for the outstanding deterministic, Windows/WSL and live qualification gates. For a retired-source validation failure, reconcile the intended tracked deletions; never delete runtime stack data to resolve a repository-only error.

## Same-version 14.6.7 resource repair and Element/Adlice support (2026-11-13)

If Resume/repair reports `replacement allocation exceeds canonical memory envelope`,
check the controller's read-only `--verify` result, snapshot identity, effective
Compose limits and live aggregate memory budget as described in [Diagnostics](DIAGNOSTICS.md).
On the observed 12-container installation, Honcho DB returned from 192 to
208 MiB after replacement, exceeding a 10,512-MiB budget by 16 MiB. The
current source correction tries a verified donor reduction within measured
cgroup safety margins; failure to find a donor is not permission to delete
state or force a memory limit. Use Option 1 with a pre-install backup only
after validating the matching 14.6.7 source and new CI.

For Adlice reports concerning Element Desktop, run the optional read-only
`tools/Audit-LatticeVale-Element-Adlice.ps1` from Windows PowerShell in the
repository root, and collect the exact detection name, flagged path, engine
version, file signature and SHA-256. Element is a separate client, not a
LatticeVale-managed install. Do not disable antivirus, restore a quarantined
file or add blanket exclusions based only on a suspected false positive;
see [Security](SECURITY.md) and [Troubleshooting](TROUBLESHOOTING.md).

## v14.6.5 architecture support

> **v14.6.5:** Windows Tailscale setup validates the local relay, Serve listener, and Matrix client API without a second-device page challenge. Permitted tailnet devices use the displayed service URL; exact matching Serve rules remain in place without a restart. Existing Synapse identity stays authoritative; Matrix ID domains, Element URLs, and Tailscale hostnames remain separate. Existing-stack repairs include pre-install backup progress with a per-run skip, planned Ubuntu APT refresh progress with a per-run skip, streamed cleanup output, and a fast path that skips unnecessary cache/staging cleanup when the WSL root has at least 2 GiB free. Schema 24 remains compatible.

> **v14.6.2 Patch:** fixes the original v14.6.2 Linux bootstrap staging typo that duplicated an `install -m 0644 ... \` command immediately before the `compatibility.conf` copy. The defect could stop Resume / repair or Update / repair with `install: target .../compatibility.conf: Not a directory`. The patch changes no schema, data layout, managed-update policy, database-major bounds, DirectML/PyTorch compatibility envelope, or explicit user overrides. Apply the patch and rerun the installer; no uninstall or data reset is required.


> **v14.6.6 update policy:** Existing-install Option 1 checks current supported Ubuntu/Docker package candidates, installer-owned Docker image registry digests, the QMD npm release, and the official Honcho stable tag on every run, without a 30-day delay. It performs the existing compatibility-bounded managed refresh only when an update/missing managed component is established; otherwise it uses the local-first recovery path. Remote errors are reported as unverified and do not trigger a speculative refresh. Option 6 remains the explicit forced refresh. Selected user overrides, database major limits, native Windows Ollama ownership, and persistent state remain preserved. The deprecated `MANAGED_REPAIR_REFRESH_DAYS` value is retained for older metadata compatibility but is not a refresh trigger.


## Current policy-13 support note

CPU-only operation is supported and persists through repair. DirectML fallback can be native Windows Ollama, managed WSL/Docker Ollama, or disabled. Disabled text fallback is intentionally fail closed even if Honcho still uses Ollama for embeddings. Policy v13 prevents aggregate Docker CPU ceilings from exceeding the WSL-visible Docker envelope and is regenerated when relevant resources/topology change.

Use `./manage.sh diagnose`, `diagnose-gpu`, `diagnose-backends`, and `diagnose-policy` to separate Windows GPU identity, WSL topology, backend availability/health, and resource-policy problems. Existing-stack installer diagnostics are read-only. A failed optional GPU backend does not by itself make an otherwise-qualified CPU-capable installation unsupported.

## v14.5.47 WSL GPU recovery support

## v14.5.47 Resume / repair resource-policy patch

If Option 1 previously stopped at `Adaptive runtime/RAM policy regeneration completed but failed live verification`, replace the release files with the revised v14.5.47 package and rerun Option 1. The failure could be caused by an internal writer/verifier mismatch, not by insufficient hardware: DirectML policy generation used the current bounded 25% WSL-host reserve while verification used an older tier table. The revised package uses one canonical calculation.

A DirectML-selected WSL installation can legitimately report zero Linux-native GPU adapters in the managed-Ollama resource inventory. DirectML uses WSL's `/dev/dxg`/D3D12 bridge; managed Ollama separately requires the runtime appropriate to its selected acceleration (CUDA, ROCm, Vulkan/DRM, or CPU). Zero Linux-native adapters therefore means the managed Ollama path may fall back to CPU; it does not by itself invalidate DirectML.


For DirectML failures, run `cd ~/hermes-stack && ./directml-gateway.sh diagnose` when the stack is in the default location, or run `LatticeVale-Core/tools/Audit-LatticeVale-Gpu.ps1` from Windows PowerShell to discover the managed stack and collect read-only Windows/WSL/DirectML/Docker routing state. The audit never installs packages, clears markers, restarts services, or changes GPU drivers.

A legacy v14.5.46 DirectML `force-fallback` marker is retried once on v14.5.47. Thereafter the marker is tied to the relevant kernel/bridge/selected-adapter/runtime fingerprint; unchanged repeated failures stay on Ollama fallback, while a material runtime change can retry. If DirectML cannot report VRAM, the selected adapter's installer-recorded DXDiag dedicated memory may be used for admission. If neither runtime nor installer has trustworthy capacity, DirectML still refuses model placement.

Managed Ollama Vulkan is available when WSL exposes `/dev/dri/renderD*`. It is not equivalent to ROCm: LatticeVale passes the existing DRM devices to the standard Ollama image, sets `OLLAMA_VULKAN=1`, and requires `ollama ps` to prove actual GPU execution. If proof fails, Auto rebudgets to CPU and forced Vulkan fails closed.

## v14.5.46 GPU recommendation / prerequisite support

The local-AI questionnaire now prints detected Windows GPU names/vendors, the recommended backend, and the state of installer-owned WSL GPU prerequisites. If DirectML is recommended/selected, LatticeVale reuses a healthy installer-owned environment or installs missing Ubuntu base packages before rebuilding it. If NVIDIA managed Ollama is selected, LatticeVale reuses a verified NVIDIA Container Toolkit/runtime or installs/configures the tested toolkit after WSL `nvidia-smi` succeeds. AMD ROCm still requires real `/dev/kfd` + `/dev/dri`; when a Radeon system exposes only `/dev/dxg`, use the recommended DirectML path rather than trying to manufacture ROCm devices.

GPU recommendation is advisory. If runtime tensor/offload/model-admission checks later fail, preserve the fallback and use Resume / repair after fixing the host/driver condition. LatticeVale does not silently install or replace Windows/vendor display drivers.

## v14.5.45 PowerShell 7.6 compatibility support

If an older v14.5.44 checkout fails after DirectML preflight with `Argument types do not match`, upgrade the repository/full installer to the current verified installer source. v14.5.45 introduced the underlying PowerShell compatibility fix. Do not require users to hand-edit PowerShell source or downgrade PowerShell. v14.5.45 removes the unsafe generic `New-Object` collection pattern repository-wide.

## v14.5.44 DirectML preflight support note

If the installer previously claimed `/dev/dxg` was missing even though `ls -l /dev/dxg` succeeded inside the selected WSL2 distro, use the verified full current installer. v14.5.44 introduced the dedicated DirectML preflight fix inherited by current releases. DirectML now probes that path directly, retries as root, and reports D3D12/DXCore bridge libraries separately. A probe failure is no longer labeled as confirmed DXG absence. If an installer-owned DirectML venv already exists, repair also performs a real tensor probe; a failed environment remains Ollama-fallback capable and repair retries the DirectML environment.

## v14.5.43 universal repair-migration support note

For an older recognized LatticeVale installation, run the **verified full current installer** and choose **Resume / repair**. Do not install intermediate historical releases. The installer audits the existing managed stack, recovers/reads installer options, identifies its historical version/schema when available, creates a verified rollback backup, refreshes current installer-owned software/pins, replays required migrations, and regenerates canonical policy v13 from current hardware/backend/resource evidence.

If the stack cannot prove LatticeVale ownership, installer options are unrecoverably corrupt, metadata claims a newer release, or a future options schema cannot be understood, v14.5.43 fails closed and preserves the stack. Do not rename an unrelated directory to `hermes-stack` to bypass recognition. Same-version repairs remain local-first.

## v14.5.42 hardware-resource / GPU-offload support note

For an existing install, rerun the verified full current installer and choose **Resume / repair**. Current releases use canonical adaptive policy v13. It derives WSL host reserve, DirectML host reserve, container budget, CPU quotas, service memory, model/context/concurrency limits, and runtime tuning from the resources and enabled topology actually visible now; it does not select a policy from a known-PC RAM table. If Auto-selected CUDA/ROCm/Vulkan execution later proves to be CPU through `ollama ps`, LatticeVale records runtime health and safely regenerates the resource-relevant Ollama budget as CPU. A changed hardware/runtime fingerprint allows a bounded retry. If a GPU mode was explicitly forced and cannot prove execution, repair that runtime or choose Auto/CPU; LatticeVale intentionally refuses GPU-sized assumptions.

When DirectML and managed Ollama share the same GPU vendor, the installer coordinates their VRAM envelopes. A reduced DirectML percentage can make DirectML unavailable on very small VRAM budgets; this is a safety refusal and Ollama remains the fallback. Native Windows Ollama is not reconfigured globally by LatticeVale.

For resource-policy troubleshooting, inspect `~/hermes-stack/resource-policy-report.txt` first. It is secret-free and records the current policy version, RAM/CPU class, GPU/offload state, VRAM coordination, generated service ceilings, and hardware/policy fingerprints. `./manage.sh audit` recomputes those fingerprints and compares effective/live Docker limits; a mismatch should be repaired with the verified full current installer rather than hand-editing generated state.


## v14.5.4 DirectML / low-memory support note

DirectML is optional and experimental. Current v14.7.4 keeps fail-closed model admission, but capacity no longer depends on a single `torch_directml` memory API. The selected adapter is correlated to canonical Windows hardware evidence; high-confidence dedicated-memory sources are preferred, legacy 32-bit values can only fill gaps as lower bounds, and UMA/shared-memory adapters receive a WSL-RAM-bounded admission ceiling. The default DirectML percentage remains bounded and may be reduced when a resource-relevant managed-Ollama GPU path shares the same adapter/vendor envelope. If capacity cannot be bounded safely, DirectML refuses model placement and Ollama remains the text fallback; Honcho embeddings remain on Ollama. Rerun the verified full current installer and choose Resume / repair to refresh the isolated DirectML environment, hardware/backend state, and policy v13. Existing installations are not switched to DirectML automatically.

There is no supported "one-size" WSL RAM target. Policy v13 adapts from the CPU/RAM allocation WSL actually exposes, enabled services, selected model artifacts/context, backend type, and GPU/UMA capacity evidence. Genuinely impossible service/model combinations fail with an actionable safety message rather than being forced into a machine-specific low-memory profile.

# Support

## v14.5.2 cleanup / low-space recovery support note

If a recognized LatticeVale installation falls below the ordinary managed-repair host-partition free-space floor, rerun the verified full current installer and choose **Option 7 — Cleanup / reclaim disk space** (or Option 3 for read-only verification). Cleanup is user-selected and confirmation-gated. It never removes LatticeVale containers, networks, volumes, tagged images, configured models, persistent application/database/vault/workspace/credential state, unverified backups, or the WSL VHDX. Options 1/2/4/5/6 remain storage-gated until the normal free-space floor is restored.

## v14.5.1 adaptive CPU/RAM / OOM support note

Current v14.7.4 uses canonical adaptive resource policy v13. CPU ceilings come from processors actually visible inside WSL and are distributed from one conserved Docker envelope; effective Compose `cpus` is verified against Docker `HostConfig.NanoCpus`. Managed Ollama receives RAM/context-derived provisional model sizing before artifacts are measurable, then measured model/context-aware sizing after download. GPU-backed managed Ollama records eligible NVIDIA/AMD topology and offload evidence; CPU execution is budgeted from the same live WSL envelope rather than a fixed host tier. Effective Compose `mem_limit` is verified against `HostConfig.Memory` in the same reconciliation pass. Changes to WSL CPU/RAM, enabled topology, model evidence, GPU coordination, or resource-relevant backend state invalidate and regenerate adaptive policy.

Policy v13 does not promise that every selected component set can run inside every RAM/VRAM size. It is feature-aware: only enabled services contribute to the minimum, but if that minimum cannot fit inside the post-reserve container budget, or if DirectML's coordinated VRAM envelope falls below its safe admission floor, LatticeVale fails the adaptive plan with an actionable message instead of generating unsafe ceilings. Increase WSL-visible RAM, choose a smaller model, deselect optional components, use native-Windows Ollama where appropriate, or disable adaptive container ceilings.

If `./manage.sh audit`, `verify`, or `repair --plan` reports `runtimePolicy PARTIAL` because a selected running container has Docker `OOMKilled=true`, use the verified full current installer and choose **Resume / repair installation**. Canonical adaptive policy v13 treats older/stale policy state or changed hardware/backend/options fingerprints as regeneration triggers and reconciles generated Compose CPU/RAM ceilings without deleting volumes, changing profiles/providers, rotating Matrix identity, or taking ownership of global WSL memory settings. Memory/CPU ceilings, host reserve, model admission, context, and concurrency derive from the resources and selected workload actually visible at repair time; no fixed WSL-RAM shape is assumed. User `compose.override.yaml` remains final/authoritative.

## v14.4.82: WSL recovered but installer still says no eligible distro

If the installer prints `WSL launch recovered after wsl --shutdown` and then warns that the bounded helper exited with a long block of helper text ending in `0`, that is the v14.4.81 return-channel bug. Use v14.4.82. The WSL recovery itself succeeded; v14.4.82 keeps the helper output visible but returns only exit code `0`, causing the installer to re-probe the same distro and continue through normal eligibility. For an existing installer-managed stack, the existing 10 GiB Resume / repair free-space floor is then evaluated normally; this patch does not lower the 50 GiB true fresh-install reserve.

## v14.4.81 WSL `E_UNEXPECTED` launch recovery

If preflight can enumerate a registered Ubuntu WSL2 distro but launch fails with **`Wsl/Service/E_UNEXPECTED` / `Catastrophic failure`**, do **not** unregister the distro or delete/replace its VHDX. v14.4.81 can handle the safe-first part during the same installer run when that distro is required or explicitly selected:

1. LatticeVale detects other currently running WSL distros. If any would be interrupted, it asks before continuing. If WSL cannot report the running-distro list reliably, LatticeVale also asks before using global `wsl --shutdown`.
2. The bounded helper runs `wsl --shutdown`, waits for WSL to settle, and retests the **same registered distro**.
3. If the same error persists and `%UserProfile%\.wslconfig` explicitly selects `networkingMode=mirrored`, LatticeVale can offer an explicit backed-up switch of **only** that key to `nat`, followed by another shutdown/retry.
4. On success, the installer re-runs the complete distro eligibility check and continues in the same run if all ordinary requirements are satisfied.
5. If bounded recovery fails, normal installation stops without automatically running DISM or changing Windows optional features. Use the printed elevated `tools\Repair-LatticeVale-WslHost.ps1` command only when deeper host repair is intended.

Microsoft documents `wsl --shutdown` as the fast WSL restart path and documents NAT as the default WSL networking mode. `E_UNEXPECTED` is a generic host failure, so the mirrored→NAT action is deliberately conditional rather than treated as a universal fix. Official references: [WSL configuration](https://learn.microsoft.com/windows/wsl/wsl-config) · [WSL troubleshooting](https://learn.microsoft.com/windows/wsl/troubleshooting).

The existing storage policy is unchanged. After WSL responds, a previously managed LatticeVale stack may Resume / repair with **at least 10 GiB free**; a genuinely fresh installation still requires **at least 50 GiB free** on a host partition over 50 GiB total.

## v14.4.8 Hermes web-research troubleshooting

With SearXNG selected, `web_search` should resolve through SearXNG and `web_extract` should resolve through `latticevale-local` unless you deliberately configured another extract-capable/shared provider.

These are separate capabilities:

- `web_search` asks the local SearXNG service to query external search engines.
- `web_extract` reads a known public HTTP(S) URL through LatticeVale's local extractor.
- Browser automation is a separate optional Hermes capability and is not required for ordinary `web_search` + public-page extraction.

A successful `web_search` call can still return **zero results** when SearXNG's upstream engines temporarily rate-limit, CAPTCHA, suspend, or otherwise refuse automated traffic. That can happen even while the SearXNG container, Valkey, JSON search API, Hermes provider configuration, and network path are all healthy. A zero-result response by itself is therefore **not** a reason to run LatticeVale repair.

For a successful search call with no usable results:

1. retry later, especially after engine suspension/rate-limit windows have expired;
2. broaden or simplify an unusually narrow query;
3. inspect SearXNG's `unresponsive_engines` response/logs to distinguish upstream blocking from a local service failure;
4. if the authoritative URL is already known, use `web_extract` directly instead of relying on search discovery.

Investigate the LatticeVale installation when the local SearXNG API itself fails, Hermes cannot resolve/use the configured SearXNG provider, managed profiles lose the expected web configuration, Valkey/SearXNG is unhealthy, or known public URLs consistently cannot be extracted after v14.4.7. Do not try to solve upstream CAPTCHA/429 behavior by repeatedly hammering blocked engines or by treating every empty result set as installation corruption.

For design, migration, and diagnostic expectations see [`PATCH-NOTES.md`](PATCH-NOTES.md).

## Official upstream troubleshooting links

For a managed stack, start in the LatticeVale stack directory with `./manage.sh status`, then `./manage.sh verify`; use `./manage.sh audit` when repair-oriented state is needed. If those checks isolate an upstream component, use that project's official documentation rather than deleting LatticeVale data or Docker volumes.

| Component | LatticeVale use | Official help |
| --- | --- | --- |
| LatticeVale | Installer, lifecycle, repair, and Windows/WSL integration | [Repository](https://github.com/winagainfinigin/Lattice-Vale) · [Issues](https://github.com/winagainfinigin/Lattice-Vale/issues) |
| Hermes Agent | Agent runtime, profiles, tools, browser, and web providers | [Docs](https://hermes-agent.nousresearch.com/docs/) · [FAQ/troubleshooting](https://hermes-agent.nousresearch.com/docs/reference/faq) · [Web search/extract](https://hermes-agent.nousresearch.com/docs/user-guide/features/web-search) · [Browser automation](https://hermes-agent.nousresearch.com/docs/user-guide/features/browser/) |
| WSL2 | Windows host for the selected Ubuntu distro | [Microsoft WSL docs](https://learn.microsoft.com/windows/wsl/) · [WSL configuration](https://learn.microsoft.com/windows/wsl/wsl-config) · [WSL troubleshooting](https://learn.microsoft.com/windows/wsl/troubleshooting) |
| Ubuntu | Linux distribution used inside WSL | [Ubuntu Server documentation](https://ubuntu.com/server/docs/) |
| Docker Engine / Compose | Runs the managed Linux services | [Docker Engine](https://docs.docker.com/engine/) · [Compose](https://docs.docker.com/compose/) · [Container logs](https://docs.docker.com/engine/logging/) |
| SearXNG | Free self-hosted Hermes search backend | [Admin docs](https://docs.searxng.org/admin/) · [Search API](https://docs.searxng.org/dev/search_api.html) |
| Valkey | SearXNG cache/state service | [Valkey documentation](https://valkey.io/topics/) |
| Matrix Synapse | Optional Matrix homeserver and Hermes messaging identities | [Synapse documentation](https://element-hq.github.io/synapse/latest/) |
| PostgreSQL | Database used by Synapse and Honcho | [PostgreSQL documentation](https://www.postgresql.org/docs/) |
| pgvector | PostgreSQL vector extension used by the optional Honcho database | [pgvector repository/docs](https://github.com/pgvector/pgvector) |
| Redis | Cache/state service used by optional Honcho | [Redis documentation](https://redis.io/docs/latest/) |
| QMD | Optional local Markdown/Obsidian indexing and retrieval | [QMD repository/docs](https://github.com/tobi/qmd) — `qmd doctor` is the upstream diagnostic command |
| Honcho | Optional self-hosted contextual-memory service | [Honcho repository/docs](https://github.com/plastic-labs/honcho) |
| Ollama | Optional local model runtime, either managed in Linux or integrated with native Windows Ollama | [Ollama docs](https://docs.ollama.com/) · [Troubleshooting](https://docs.ollama.com/troubleshooting) · [Windows](https://docs.ollama.com/windows) |
| Tailscale | Optional Windows-host remote access to selected LatticeVale services | [Troubleshooting](https://tailscale.com/docs/reference/troubleshooting) · [CLI diagnostics](https://tailscale.com/docs/reference/tailscale-cli) |
| Obsidian | Optional Windows-native vault integrated with QMD/Hermes | [Obsidian Help](https://obsidian.md/help/) |
| PowerShell | Windows installer, verification, repair, and relay scripts | [Microsoft PowerShell documentation](https://learn.microsoft.com/powershell/) |
| Playwright / Chromium | Browser runtime underlying the local-browser path in the pinned Hermes environment | [Playwright browser documentation](https://playwright.dev/docs/browsers) · [Hermes browser automation](https://hermes-agent.nousresearch.com/docs/user-guide/features/browser/) |

For the normal free LatticeVale-managed Hermes research path, the intended split is:

```text
Search:      SearXNG
Extraction:  LatticeVale local extraction provider
Browser:     Hermes Local Browser / Chromium
```

Fresh install and Resume / repair fill the local browser choice only when no explicit browser backend/provider, browser gateway route, or recognized Hermes browser environment selection already indicates another selection. They also fill `auxiliary.web_extract.timeout: 360` only when that timeout is missing. Deliberate cloud/custom browser choices and explicit timeout values remain user-owned. This is runtime setup/reconciliation only; LatticeVale does not change `SOUL.md`, prompts, or model policy.

For browser-specific problems, check the managed Hermes profile's `browser` configuration and the Hermes container logs before changing providers. For SearXNG or extraction problems, first distinguish search from extraction: SearXNG is search-only, while `latticevale-local` handles known public HTTP(S) pages.

## Repair-install preparation

v14.4.85 retains the direct WSL `--cd` lifecycle shortcut execution introduced in v14.4.84 for `manage.sh start|stop`; schema-3/broken helpers are repair drift and are rewritten by Resume / repair. Before reproducing or repairing an existing-install problem with **Resume / repair** or **Update / repair**, stop the managed stack with **Shut Down LatticeVale** if available, but do not target-terminate the distro. v14.4.85 repair automatically detects the older installer-owned targeted-termination helper and performs a bounded `wsl --shutdown` + `WslService` transport reset before replacing it.

## v14.4.84 WSL lifecycle support note

If an installation previously used the pre-v14.4.84 **Shut Down LatticeVale** shortcut and later shows `Wsl/Service/E_UNEXPECTED` while the distro still reports `Running`, use the full v14.4.85 release and choose **Resume / repair installation**. The repair recognizes only the exact installer-owned legacy helper containing targeted termination, performs bounded `wsl --shutdown` + `WslService` reset/re-probe, then replaces the shortcut. Do not unregister/recreate the distro or delete its VHDX as a first response.

## v14.4.6 adaptive resource fingerprint support note

If `./manage.sh audit` reports `runtimePolicy PARTIAL` even though `.latticevale-resource-state` matches `nproc` and `/proc/meminfo`, use v14.4.6 or newer. Earlier v14.4.5 audit code could compare the saved WSL CPU fingerprint to `os.cpu_count()`, which may reflect the Windows host logical-CPU count instead of the processor set available to WSL. v14.4.6 aligns audit with the generator/manager CPU semantics. A real CPU or RAM allocation change still marks the policy stale and triggers normal regeneration.

## v14.4.5 repair runtime-policy / update support note

If `./manage.sh audit` reports `runtimePolicy PARTIAL` after an older repair, rerun Resume / repair with v14.4.5 or newer. The installer now treats adaptive policy convergence as an explicit repair step and will not report final success until the selected policy-v3 fingerprint and RAM controls verify. When that overlay changes, affected containers are reconciled through Compose so the settings become live.

v14.4.6 refines the managed-update trigger introduced in v14.4.5: a bundle-version change alone no longer forces package/image/source refresh. Resume / repair refreshes that layer when the 30-day gate is due, the managed-refresh policy revision changes, or valid legacy refresh state is missing. Use explicit **Update / repair installer-managed software** when you intentionally want to force the current bundle's managed refresh immediately. Public 14.4.2→14.4.84 still refreshes because the managed-refresh revision advances from 1 to 2. The v14.4.7 extraction migration and v14.4.8 browser/timeout integration migration do not by themselves force that package/image/source refresh.

## v14.4.4 repair metadata-race support note

Implementation details: `PATCH-NOTES.md`.

Resume / repair no longer fails merely because a live SQLite `*-shm`/`*-wal` sidecar or rotated log disappears during root-assisted ownership reconciliation. Rerun Resume / repair with v14.4.4; the bootstrap tolerates only paths that actually vanished and will still stop on a genuine ownership/permission error for an entry that remains present.

The v14.4.3 RAM-efficiency and uninstaller behavior remains inherited. Historically, v14.4.84 retained policy v4, v14.5.1 introduced policy v9, and v14.5.2 inherited it unchanged; v14.5.4 advanced the DirectML/low-memory branch to policy v10. Current v14.7.4 uses canonical adaptive policy v13; v14.5.46 historically retained policy v11. Its Hermes floor and CPU ceiling still adapt to Matrix-enabled secondary-profile workload (including routes served by the shared host gateway) and high Kanban concurrency, while the resource fingerprint now also covers CPU/RAM profile and managed-Ollama GPU topology/coordination. Generated startup helpers probe current resources/topology at runtime. User `compose.override.yaml` remains authoritative, global WSL RAM/reclaim settings remain user-owned, and Docker-unavailable uninstall still fails closed when runtime may remain.

## v14.4.1 layout note

v14.4.1 introduced the `installer/` public-launcher layout with lowercase `install.ps1` / `uninstall.ps1`. v14.4.83 Patch 2 made `installer\Install-LatticeVale.ps1` and `installer\Uninstall-LatticeVale.ps1` the canonical documented commands while retaining the lowercase launchers for backward compatibility; `installer\verify-release.ps1` is unchanged. This naming correction does not change runtime stack or repair semantics.

## v14.4.0 stable support note

v14.4.0 is the stable promotion of the v14.3.43 runtime line. Use `FEATURES.md` for the complete current option inventory, `Instructions.txt` for procedures, and the retained v14.3.43 support note below for the Scheduled Task dry-run issue fixed in that runtime line.

## v14.3.43 clean-host dry-run note

If the clean-host reset dry run from v14.3.42 failed on a Scheduled Task action missing `Execute`, use v14.3.43. The failure occurs before destructive WSL removal; rerun the dry run and review every `WOULD:` line before using `-Execute`.

## v14.3.42 clean-host reset support

Use normal `installer/Uninstall-LatticeVale.ps1` for preservation-first removal. Use `tools\Reset-LatticeVale-CleanHost.ps1` only for an intentional fresh WSL/LatticeVale baseline. Always run it without `-Execute` first. `-RemoveWslRuntime` permanently removes every WSL distro registered to the current Windows user; shared Hyper-V/VirtualMachinePlatform, Tailscale, Obsidian and unrelated Windows networking remain outside its ownership boundary.

## v14.3.41 WSL cold-start recovery

This historical helper behavior remains available, but **v14.4.81+ attempts the bounded shutdown/re-probe recovery in the normal installer first**. If that same-run recovery cannot restore WSL, use the printed `tools\Repair-LatticeVale-WslHost.ps1` command from an **elevated** PowerShell window for deeper DISM/Windows-feature repair. Do not unregister the distro or replace its VHDX as an early recovery step.

## v14.3.40 inherited shared-Docker support note

All mutating existing-stack modes retain their prior repair/update semantics, but automatic maintenance no longer prunes Docker Engine-global images/build cache. If Docker disk usage is high, review `docker system df` and reclaim shared Docker state manually only if you intend to affect every project using that Engine.

## v14.3.38 Kanban / skill troubleshooting

Detailed v14.3.38 behavior and ownership boundaries are recorded in `PATCH-NOTES.md`.

On a v14.3.38 clean install or after any mutating repair/update path, the integrations stage should re-apply the managed Kanban/skill policy. `task_id is required` in an ordinary chat usually means a model attempted a worker-scoped operation without a dispatcher claim; do not set a fake task ID or literal `$HERMES_KANBAN_TASK`. A dispatched worker should inherit a real binding and normally omit the task id. Unknown-assignee errors should be resolved against the live profile roster, not by inventing profile names. For completed work, inspect task results/attachments before transient `kanban/workspaces` paths.

For `skill_manage`, validation errors about invalid names, unclosed frontmatter, description budget, or an unloaded current `SKILL.md` are corrective instructions. Normalize the slug, close frontmatter, shorten the description, or call `skill_view` before a patch; repeated identical failures should change strategy rather than increasing the hard-stop threshold. Repair/update preserves an explicit existing `skills.write_approval` choice. If automatic Kanban dispatch or automatic skill writing is enabled, remember that these are real agent capabilities with the profile's available tools, not a sandbox for untrusted task/prompt content.

Use GitHub Issues for reproducible LatticeVale installer, repair, documentation, or compatibility problems. Include the LatticeVale version, Windows/PowerShell version, WSL/Ubuntu version and architecture, install mode, selected relevant features, and sanitized output.

Modified/forked builds are permitted under the MIT license. For an issue involving a customized build, disclose that it is modified and summarize the relevant changes or provide a minimal diff. When practical, reproduce the issue against an unmodified release so maintainers can distinguish an upstream LatticeVale defect from a downstream customization.

Do **not** post passwords, API keys, Matrix access tokens/recovery keys, private backup contents, or other credentials. Security-sensitive reports should follow `docs/SECURITY.md` instead of a public issue.

Questions about Hermes Agent itself, Matrix/Synapse, Tailscale, Docker, Obsidian, QMD, Honcho, Ollama, Ubuntu, or other upstream products may need to be reported to their respective upstream projects when the issue is not caused by LatticeVale integration logic.

For native Windows Ollama/relay reports, include sanitized `native-ollama-relay.log` / `windows-native-service-relay.log` output, the active `wslinfo --networking-mode`, and whether the failure followed WSL restart, sleep/wake, VPN/firewall changes, or an Ollama restart. Do not post tokens or private model prompts.

## Repair versus software update

For an existing installer-managed stack, include which existing-stack action you selected:

- **Resume / repair installation** is preservation-first. It repairs incomplete/stale stages and stale adaptive runtime policy. It performs the bounded installer-owned package/image/source refresh when the periodic refresh window is due, the refresh-policy revision changed, or valid legacy refresh state is missing. A bundle-version change alone remains local-first. It converges only through explicit managed-refresh triggers; it is **not** a blanket move to arbitrary newer upstream releases.
- **Update / repair installer-managed software** is the controlled on-demand force-refresh mode. It requires a successful verified bundle-owned pre-update safety backup first (independent of the installed `manage.sh`), forces the current LatticeVale bundle's declared installer-owned package/image/source refresh immediately, and then runs the normal repair/verifier stages. Use it whenever you want a version-only bundle change to force managed component refresh before the age/revision gate is due.
- **Change installed components** changes feature selections; it is not the dedicated updater.
- `./manage.sh update` is an advanced upstream-refresh workflow and is not equivalent to the latest-supported Windows installer updater.

If **Update / repair** refuses to start because the pre-update backup cannot complete, run **Resume / repair installation** first and correct the reported health/backup problem. Do not delete the stack or its databases to get past the safeguard.


For v14.4.4 live repair metadata-race behavior, see `PATCH-NOTES.md`.

### Policy v9 model/timeout diagnostics

For managed Ollama, `.latticevale-resource-state` records `OLLAMA_TEXT_ARTIFACT_MIB`, `OLLAMA_EMBED_ARTIFACT_MIB`, `OLLAMA_CONTEXT_LENGTH`, and `OLLAMA_MODEL_FLOOR_MIB`. A model download or user context change therefore makes the policy fingerprint stale and triggers normal bounded reconciliation. `./manage.sh status` reports cgroup pressure using a two-sample delta: a lifetime `memory.max` count that is not increasing is historical information, while new `memory.max`, `oom`, or `oom_kill` events indicate current pressure. Honcho timeout defaults are LatticeVale-owned only when the corresponding `.latticevale-timeout-auto` sidecar proves ownership; editing the JSON timeout makes it user-owned and it is preserved.

### Resource scheduler v14 support

For CPU/memory performance issues after this 14.6.6 patch, collect the
`latticevale-resource-burst.service` journal and the exact verified
`resource-burst-state.json` alongside the existing resource-policy report.
Explain whether the controller was enabled, statically held, or rebudgeted;
compare `docker stats`, PSI, and cgroup OOM deltas before changing ceilings.
See `RESOURCE-POLICY.md`.
