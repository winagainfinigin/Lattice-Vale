
## v14.7.1 resource transfer observation (optional, disposable only)

On a dedicated Windows runner with the exact disposable stack marker, the
manual qualification workflow offers `exercise_hermes_cpu` (default false).
It starts a nonprivileged, self-terminating Python CPU loop inside the
**selected marked Compose project's Hermes container** for at most 120 s,
while continuing normal bounded service-health checks. A post-probe report
compares genuine persisted controller samples and distinguishes first
increases from later decreases of the **same** resource. It does not change
Docker limits itself, start a GPU workload or load a language model.

A stable healthy stack can PASS even when the report says no resource
transfer was demonstrated: no idle donors, no resource exhaustion, or a
static timer can make a transfer inapplicable. Use `./manage.sh resources
--explain` to distinguish those cases. Manual CPU/RAM production benchmarks,
OOM behavior, DirectML-host reserve transition, real Ollama fallback, and
subsequent Windows-side repair remain separately required.


# Windows integration test matrix

## v14.7.1 manual qualification workflow

`live-qualification.yml` is manually dispatched and restricted to a self-hosted Windows runner labeled `latticevale-qualification`. It requires a WSL distro and stack path, plus a marker file named `.latticevale-qualification-stack` containing exactly `DISPOSABLE LATTICEVALE QUALIFICATION STACK`. Do not place this marker in a production stack.

The WSL probe runs `manage.sh verify` before and after a five-minute bounded synthetic CPU container (0.50 CPU, 256 MiB RAM). It preflights the Alpine image without pulling it, does not restart or recreate LatticeVale services, records only counts, aggregate pressure, maximum container CPU, and watchdog keyword counts, and stops the probe container on exit. The JSON artifact intentionally omits container IDs, raw logs, paths, prompts, and environment values.

The optional DirectML check verifies the gateway reports a ready DirectML runtime with no forced fallback, sends one small non-streaming completion to the model already configured in the gateway, and records only pass/fail, latency, and whether adapter identity was reported. It does not save the prompt or completion. Run it only on a dedicated machine with the intended WSL DirectML adapter configured. This is a useful smoke check, not a long-duration GPU qualification.

Before dispatching, confirm Docker is running in that WSL distro, the selected stack is disposable and independently backed up, and `alpine:3.21` is already present. The workflow does not install components, resolve updates, alter user options, or change persistent application data. The new self-hosted workflow was not run as part of source patch creation.

## v14.7.1 acceptance cases

- Run the complete 153-fixture suite, both PowerShell parsers, source-manifest verification, and package construction on Windows PowerShell 5.1.
- Build from a clean `14.7.1` tag and verify source commit, manifest, one `Lattice-Vale/` root, absence of `.git` and bytecode, ZIP SHA-256, and provenance sidecar.
- On a marked disposable four-vCPU / low-RAM WSL stack, complete the manual health/pressure probe and confirm the resource decision history stays within the existing CPU/RAM envelope.
- On the intended DirectML host, verify adapter identity and complete one short model inference with forced fallback disabled. Record actual Windows build, WSL version, GPU driver, model identifier, and inference result outside the sanitized workflow artifact.
- Verify an existing non-disposable installation only through its normal backup-first installer path; do not add the qualification marker to it.

## Same-version 14.6.7 budget-rebind and Adlice live-qualification cases (2026-11-13)

- On the actual WSL host, reproduce or replay verified recreated `synapse-db`, `searxng`, and `honcho-db` with canonical limits and safe unaffected leases, including a 16-MiB excess over a 10,512-MiB budget. Confirm controller ownership/fingerprint, donor headroom and journaling, final no-overage state, 12 expected running services, healthy gateways, and no data/model loss.
- Exercise a no-safe-donor case and a pending/incomplete rebind case: recovery must stop rather than shrink loaded models or silently trust changed container IDs. Verify two successive Option 1 repairs do not churn identities, allocations, or persistent state.
- On Windows PowerShell 5.1 and 7, parse and run the optional *read-only* Element/Adlice audit. Cross-check the executable signature/hash with the exact scanner detection. Verify that it does not add exclusions, change malware-protection state or declare an unverified alert false.
- Record commit SHA, new GitHub Actions results, release-manifest verification and exact live host/build. These outcomes remain **unverified** until collected on the target system; mock fixtures cannot replace them.

> **v14.6.5 test build:** Matrix identity domain and Element homeserver URL are separate persisted values. Existing Synapse `server_name` and state stay authoritative. Tailscale installation checks the local relay, Serve listener, and Matrix API without a second-device page challenge; exact matching routes are kept in place. Managed Hermes profiles migrate to the shared host gateway. Backup and APT refresh progress/skips, streaming Option 7 cleanup, and low-space-only pre-maintenance cleanup are also included.

> **v14.6.2 Patch:** fixes the original v14.6.2 Linux bootstrap staging typo that duplicated an `install -m 0644 ... \` command immediately before the `compatibility.conf` copy. The defect could stop Resume / repair or Update / repair with `install: target .../compatibility.conf: Not a directory`. The patch changes no schema, data layout, managed-update policy, database-major bounds, DirectML/PyTorch compatibility envelope, or explicit user overrides. Apply the patch and rerun the installer; no uninstall or data reset is required.


> **v14.6.6 update policy:** Existing-install Option 1 checks current supported Ubuntu/Docker package candidates, installer-owned Docker image registry digests, the QMD npm release, and the official Honcho stable tag on every run, without a 30-day delay. It performs the existing compatibility-bounded managed refresh only when an update/missing managed component is established; otherwise it uses the local-first recovery path. Remote errors are reported as unverified and do not trigger a speculative refresh. Option 6 remains the explicit forced refresh. Selected user overrides, database major limits, native Windows Ollama ownership, and persistent state remain preserved. The deprecated `MANAGED_REPAIR_REFRESH_DAYS` value is retained for older metadata compatibility but is not a refresh trigger.


> **Historical v14.6.1 remote-validation baseline:** this prior behavior required a second-device challenge. It is retained here as historical context; v14.6.3 removes that installer step. Continue to verify the Windows-native relay, IPv4/IPv6 listeners, `/versions`, client well-known, and `/login` through the final hostname locally.


> **Current source candidate: v14.7.5.** This matrix separates deterministic evidence from live qualification and requires adaptive testing across qualified resource envelopes rather than one reference PC. Live cases should vary Windows/WSL builds, WSL CPU/RAM limits, enabled-service sets, model/context requirements, GPU vendor/count/topology, and backend availability.

## v14.6.5 installer and remote-access qualification

- On a recognized managed install, select Resume / repair and confirm it asks whether to skip the pre-install backup for this run, with backup as the default. Choose NO and verify database-dump/archive progress is shown; choose YES on another run and verify the skip is explicit and not saved.
- When an APT refresh is planned or uncertain, verify the installer asks separately whether to skip package-index refresh for this run. Confirm activity progress when allowed, and that choosing skip omits `apt-get update` while still reporting targeted package installs.
- With at least 2 GiB free on the WSL root, confirm pre-maintenance reports that cache purge and stale staging scan were skipped. Below that threshold or with unknown free space, confirm the cleanup path runs and reports its stages.
- Select Option 7 cleanup and confirm helper output is visible while selected categories run; verify its documented boundaries still preserve application data and do not compact the VHDX.
- On fresh and repaired Tailscale installs, verify the installer does not ask for a second-device page challenge. Confirm Windows prerequisites, relay, expected Serve mapping, Matrix client API, and the final displayed URL are checked locally.
- With a matching but untracked Serve mapping, confirm the installer adopts it without stopping/recreating it. With a different target, confirm replacement requires explicit approval and NO leaves that target unchanged.
- Upgrade supported 14.6.2 and 14.6.4 installations with default-only, default-plus-assistant, multiple named, Matrix-enabled named profiles, and an explicit `gateway.standalone: true` profile. Confirm installed Synapse `server_name`, MXIDs, rooms, credentials, selected models, skills/profile filesystem state, and standalone user-owned profiles remain intact while non-standalone managed profiles converge to the shared multiplexer. Run Verify → Resume/repair → Verify → stop/start → Verify → second Resume/repair → Verify and confirm the second repair does not replay integrations, gateway migration, or an unnecessary default-gateway restart when the live Matrix adapter is already connected. Repeat with an intentionally delayed/settling gateway and confirm the bounded pre-migration live check waits before deciding migration is necessary; speculative checkpoint misses must not print an authoritative-looking `verification failed` diagnostic. Test a missing and stale ownership marker, nonzero migration result with live convergence, stale heartbeat, PID mismatch, and missing served profiles; only exact live convergence may be accepted without another migration/restart.
- On fresh remote-capable installs, confirm the authenticated Tailscale hostname is persisted before Matrix account creation. On local-only installs, confirm `hermes.local` remains the default. On a legacy `hermes.local` upgrade with Tailscale enabled, confirm the client URL stays reachable and audit reports `MANUAL_HOMESERVER_REQUIRED`.
- Verify `.tailscale-info` marks remote-device page validation `NOT_RUN` without treating that field as Tailscale authentication state.
- Upgrade an interim schema-24 install containing `tailscaleMatrixMaxConnections=2`; confirm repair succeeds, the obsolete value is not written into the new `install-options.json`, and the Windows relay still uses the fixed Matrix internal gate.
- Record live Windows/WSL/Tailscale evidence only when the exact release artifact was exercised. Static fixtures and PowerShell parsing do not count as remote-device proof.

## v14.6.0 confidence levels and architecture cases

Static and deterministic fixtures are Level 1/2 evidence; live WSL, Docker, physical GPU, and complete Windows installer qualification remain separate Level 3-6 evidence as described in `TESTING.md`. Required architecture cases include DirectML with zero Linux-native GPU adapters, AMD/ROCm, NVIDIA/CUDA, Vulkan/DRM, Intel/DirectML or Vulkan where the environment exposes them, CPU-only fallback, explicit missing adapter preservation, multi-GPU identity, interrupted repair, and repeated Option 1 convergence.

Same-version GPU portability qualification additionally covers: DirectML tensor/runtime availability with no usable `torch_directml.gpu_memory()` result; full-capacity Windows DXDiag/64-bit registry fallback; legacy 32-bit memory telemetry that must not cap stronger evidence; integrated/UMA shared-memory admission across irregular WSL RAM envelopes; transient DirectML model failure with Ollama fallback while the policy fingerprint remains stable; and a generic `other` DirectX 12 adapter that reaches runtime qualification without being rejected solely by vendor naming. The RX 6700 XT log that exposed the VRAM/fingerprint failure is one regression example, not a production hardware special case.

## v14.5.47 WSL GPU recovery cases

- Multi-GPU Windows host: saved DirectML adapter is exported before `torch_directml` import and the runtime must resolve the same adapter or fail closed.
- DirectML runtime with working tensor execution but missing/unusable `gpu_memory()`: selected-adapter DXDiag dedicated VRAM is used as the bounded admission source; missing both sources refuses DirectML model placement.
- Legacy v14.5.46 fallback marker: v14.5.47 performs one fresh probe; unchanged repeated failure re-latches, while a changed kernel/bridge/adapter fingerprint permits a new retry.
- WSL `/dev/dri/renderD*` present without verified NVIDIA CUDA or AMD ROCm: Vulkan may be selected/recommended, but GPU state is accepted only after `ollama ps` proves model offload.
- No `/dev/dxg`, no vendor path, and no DRM render node: CPU/native-Windows Ollama remains available and no fake GPU path is generated.
- Windows-side GPU audit discovers managed stacks outside a single hard-coded `~/hermes-stack` home and remains read-only.

## v14.5.46 GPU-aware onboarding cases

- NVIDIA Windows GPU + `/dev/dxg` + working WSL `nvidia-smi`: recommend Ollama/NVIDIA and report that NVIDIA Container Toolkit will be reused or provisioned.
- AMD GPU + `/dev/kfd` + `/dev/dri`: recommend managed Ollama ROCm.
- AMD GPU (including RX 6000-class) + healthy `/dev/dxg`/D3D12/DXCore but no verified ROCm container devices: recommend DirectML, not CPU-only and not forced ROCm.
- Intel/Qualcomm recognized DX12 GPU + healthy DirectML bridge: recommend DirectML.
- Recognized GPU with no verified WSL acceleration path: recommend stable Ollama with CPU fallback and explain the missing host condition.
- Existing DirectML Ubuntu packages/venv: reuse rather than reinstall when healthy; missing installer-owned packages are installed only after DirectML selection.
- Existing verified NVIDIA Container Toolkit/runtime: reuse; missing toolkit is installed only after NVIDIA selection and WSL NVIDIA proof.
- GPU recommendation must never bypass DirectML tensor/model admission, ROCm device checks, NVIDIA runtime verification, policy-v11 budgeting, or `ollama ps` offload proof.

## v14.5.45 PowerShell 7.6 generic-collection compatibility cases

- Successful DirectML `/dev/dxg` + bridge-library preflight followed by Windows GPU enumeration: no `Argument types do not match` exception.
- Repository scan: no PowerShell `New-Object System.Collections.Generic...` constructors remain.
- GPU inventory returns an ordinary array from a constructor-created `List[object]`.
- Repair/reset, uninstall, WSL-native relay, and Windows-native service-relay generic collections use direct constructors.
- v14.5.44 DirectML preflight outcomes remain unchanged.

## v14.5.44 DirectML WSL-preflight cases

- `/dev/dxg` exists for the selected user: DirectML proceeds without the old false-negative warning.
- Normal-user direct path probe misses/fails but root sees `/dev/dxg`: root retry wins and DirectML proceeds.
- User + root direct probes conclusively return absent: report confirmed DXG absence and offer Ollama/keep-for-later choices.
- Probe returns an unexpected error/timeout: report inconclusive probe, not "DXG missing."
- DXG present with one or more D3D12/DXCore bridge libraries missing: report the library-specific warning while preserving the runtime probe as authority.
- Existing installer-owned DirectML venv: execute a real tensor addition; success is reported, failure remains repairable with Ollama fallback.
- Fresh install with no DirectML venv: do not block selection merely because the environment has not been created yet.

## v14.5.43 universal Resume / repair migration cases

- Full v14.5.43 installer against recognized historical/versionless managed state: choose Resume / repair and verify no intermediate installer is requested.
- Historical current-core + `.install-info` and current-core + `.configured` recognition; arbitrary `~/hermes-stack` without proven core/metadata remains unrecognized.
- Saved older installer version/schema: verified safety backup occurs before managed refresh; current files/pins/checkpoints converge; policy v11 and hardware fingerprint regenerate; persistent identities/data/overrides remain.
- Newer-than-bundle metadata and future schema: fail closed without managed refresh.
- Legacy managed Ollama missing acceleration: normalize to CPU; do not silently enable GPU.
- Same-version v14.5.45 repair: remain local-first unless the ordinary age/revision/legacy refresh gates independently require refresh.

## v14.5.42 hardware-resource cases

In addition to the hardware cases below, release qualification must verify canonical-policy consistency (planner = persisted state = emitted Compose = audit/report expectation), hardware/policy fingerprint regeneration on real hardware/topology changes, preservation-first v14.5.4 and v14.5.2 upgrade/repair paths, and all six deterministic regression shards. Synthetic GPU coverage includes 4/8/12 GiB single GPU, 8+8, 12+8, 24+4, iGPU+dGPU-like heterogeneous memory, three GPUs, missing VRAM telemetry fail-closed, and simultaneous NVIDIA+AMD Auto selection without merging unlike devices.

- Clean/repair on compact (<=8 GiB), balanced (>8-16 GiB), and large (>16 GiB) WSL RAM allocations; verify policy-v11 state and no persistent-state deletion.
- Managed CPU Ollama on compact WSL; verify automatic 4096 context and 4096 MiB provisional floor, then verify measured model size can raise/reject the plan.
- NVIDIA CUDA and supported AMD/ROCm managed Ollama; verify per-GPU topology and reduced CPU quota.
- Homogeneous multi-GPU (12+8 GiB) and heterogeneous (24+4 GiB) same-vendor DirectML/Ollama cases; verify generated overhead/DirectML envelopes and no independent VRAM overcommit.
- Auto GPU selection that `ollama ps` reports as CPU; verify same-run CPU re-budget plus fingerprinted retry behavior after a simulated hardware/runtime fingerprint change.
- Forced NVIDIA/AMD that reports CPU; verify installation fails closed.
- Native Windows Ollama; verify recommendations are displayed but global Windows Ollama variables are not silently changed.

> **v14.5.3 DirectML case:** on a fresh/repair WSL2 install, verify Ollama remains the default unless DirectML is explicitly selected. With DirectML selected, verify the isolated tensor probe, host-gateway-only listener, Hermes + Honcho text routing, Ollama embedding routing, automatic Ollama fallback, serialized inference, idle unload, host-RAM reserve fingerprint, startup/restart/stop/autostart, backup preservation, and exact-owned uninstall cleanup. A failed DirectML model/operator path must not strand local text when the selected Ollama fallback is healthy.

> **v14.5.2 cleanup/low-space case:** on a recognized managed install, verify Option 7 presents bounded selectable cleanup categories plus final confirmation and exits without entering normal install/repair/update stages. Below the ordinary managed-repair host-partition free-space floor, only Option 3 Verify and Option 7 Cleanup may proceed; Options 1/2/4/5/6 remain blocked. Exercise exact-metadata pre-update backup cleanup, staging cleanup, APT cache cleanup, dangling-image cleanup, dangling default-builder cache cleanup, and root TRIM individually and through Select ALL. Confirm containers, networks, volumes, tagged images, configured models, persistent state, unverified backups, and VHDX files are untouched.

> **v14.5.1 resource-policy/OOM case:** on a full selected stack with ~9.7-10 GiB WSL-visible RAM and adaptive limits enabled, verify policy v9 gives Hermes >=1024 MiB, Honcho API >=512 MiB, and CPU-backed managed Ollama >=4608 MiB provisionally before model-aware sizing while aggregate generated ceilings remain <= the managed budget. Seed/observe Docker `OOMKilled=true` on a running selected container and verify `./manage.sh audit`, `verify`, and `repair --plan` no longer report the runtime as healthy/no-repair. Existing policy-v4 state must refresh through normal Resume / repair/start reconciliation without changing global WSL memory settings or user `compose.override.yaml`. For repair-path coverage, leave a pre-existing Hermes container at the v14.5.0 544 MiB limit while v9 desired files are present; the installer must not accept the checkpoint until Docker `HostConfig.Memory`/`HostConfig.NanoCpus` are reconciled to the generated/effective v9 values.

> **v14.5.0 WSL-native planner boundary:** verify `./manage.sh plan`, `repair --plan`, and `audit-free` run entirely inside the selected WSL distro, do not require a persistent Windows helper, and do not modify `install-options.json`, `.env`, `.installer-state.json`, `compose.override.yaml`, Matrix credentials, Docker volumes, or profiles. Confirm actual repair still requires the Windows installer.

> **v14.4.85 WSL lifecycle cases:** verify the shipped Shutdown launcher never target-terminates a distro. From an older installed helper that does contain targeted termination, choose Resume / repair and verify bounded global WSL shutdown + WslService reset/re-probe, then confirm the rewritten helper stops only the stack. Confirm other running distros require explicit global-shutdown consent and no distro/VHDX/HNS/vmcompute mutation occurs.

> **v14.4.83 runtime-policy / Redis-Valkey / Ubuntu-Pro-removal cases:** with a normal full-stack adaptive allocation near 10 GiB WSL RAM, verify policy v4 gives managed Ollama at least 4096 MiB when the aggregate budget permits while total generated limits remain within the existing container budget. Verify policy-v3 state is stale and converges during Resume / repair/start. With SearXNG or Honcho selected, verify `/etc/sysctl.d/99-latticevale-redis-valkey.conf` exists, is root-owned/mode 0644, and effective `vm.overcommit_memory=1` is reported healthy by audit. Verify fresh/change/repair questionnaires contain no Ubuntu Pro option, new `install-options.json` has no `ubuntuPro` key, and an externally installed Ubuntu Pro package/state is neither uninstalled nor modified. Verify completion commands target both selected distro and selected Linux user.

# Windows / WSL integration test matrix

> **v14.4.82 helper exit-code case:** reproduce a successful bounded WSL recovery where the child helper prints diagnostics and exits `0`. Verify the operator still sees those diagnostics, the wrapper returns one scalar integer `0` rather than an array of text plus `0`, and the installer immediately prints `Rechecking Ubuntu WSL2 eligibility after host recovery`. Confirm the recovered distro then follows the unchanged clean-vs-managed-repair storage rules.

> **v14.4.85 shortcut contract:** verify Start and Shut Down use direct WSL `--cd <stack> -- ./manage.sh start|stop`, return exit 0, and contain no nested `$manageCommand` / `bash -lc` launcher.
> **v14.4.85 repair/update precondition:** use **Shut Down LatticeVale** to stop the managed stack, but leave the selected WSL distro running. Do not use targeted `wsl --terminate`. For a legacy installer-owned helper, verify the repair run itself performs the bounded `wsl --shutdown` + `WslService` transport reset/re-probe before shortcut replacement.
> **v14.4.81 WSL launch-recovery cases:** on live Windows/Store-WSL, verify a registered selected Ubuntu distro that returns `Wsl/Service/E_UNEXPECTED` receives bounded same-run recovery. With no unrelated running distros, clean `wsl --shutdown` + retry may proceed automatically and successful launch must trigger a full eligibility re-probe. With another distro running, decline/accept the explicit shutdown confirmation and verify no configuration changes on decline. Also fixture/live-simulate failure of `wsl --list --running --quiet`; verify the installer treats running state as unknown and asks before global shutdown rather than assuming no other distro is active. For persistent E_UNEXPECTED with explicit `networkingMode=mirrored`, verify the separate NAT prompt is default-No, `.wslconfig` is backed up, only the networking-mode value changes, and the same distro is retested. Verify persistent E_UNEXPECTED without mirrored mode performs no network edit and no automatic DISM/feature repair. Verify an explicitly requested broken `-DistroName` gets recovery even when another distro is healthy. After successful recovery, confirm an existing managed stack with free space above the managed-repair floor is evaluated for Resume / repair, while a genuinely fresh install below the fresh reserve remains storage-blocked. Never unregister/recreate the distro or alter its VHDX during these cases.

> **v14.4.8 maintenance web/browser cases (inheriting v14.4.7 extraction):** with SearXNG selected and no explicit extraction provider or browser selection, verify default and installer-managed profiles retain `web.search_backend: searxng`, gain `web.extract_backend: latticevale-local`, load the `latticevale-web-extract` provider, select Hermes Local Browser / Chromium, and use `auxiliary.web_extract.timeout: 360`. Verify private/loopback extraction targets are rejected. Repeat with explicit Firecrawl/Tavily/Exa/Parallel/custom extraction and with explicit Browserbase/Browser Use/Camofox/CDP/gateway/custom browser selections and explicit timeouts; confirm LatticeVale preserves them. Resume / repair from an older integrations checkpoint must advance to revision 4 and adopt only missing installer-owned defaults without forcing managed package/image refresh. For live search testing, distinguish a transport/provider failure from a successful JSON response with zero results caused by upstream engine CAPTCHA/429/suspension; an isolated zero-result response must not be counted as proof of a broken local installation. The known-URL `web_extract` test remains independent and should still succeed for an ordinary public text page.
> **v14.4.6 resource-fingerprint/update-trigger cases:** configure/fixture a WSL-visible processor count lower than the host logical-CPU count (for example WSL=4, host/Python `os.cpu_count()`=8). Generate policy v3 with `CPUS=4`, verify `./manage.sh audit` remains `runtimePolicy CONFIGURED`, and verify a real WSL CPU or RAM allocation change still marks it stale. Also verify 14.4.5-style refresh state at revision 2 remains local-first across the 14.4.6 version-only bump, while 14.4.2-style revision-1 state triggers the required bounded managed refresh and policy-v2→v3 migration.
> **v14.4.5 repair/runtime-policy cases (inherited):** with adaptive limits enabled, verify a clean install writes the current policy; a repair from stale/missing policy regenerates it even when `prepare_config` is already complete; changed overlays force Compose reconciliation before success; and `manage.sh restart` reconciles a freshly regenerated policy before restarting. v14.4.6 supersedes the temporary version-only managed-refresh trigger; v14.4.8 retains that behavior and the inherited v14.4.6 refresh fixtures remain authoritative. `compose.override.yaml` must remain last. Inherited v14.4.4 metadata-race and v14.4.3 uninstall-preservation cases remain required.
> **v14.4.2 documentation/release consistency patch:** runtime behavior remains unchanged; release validation additionally confirms current version metadata, the `Lattice-Vale` package-root contract, inherited regression compatibility, and exact manifest verification.
> **v14.4.1 release-layout patch:** runtime behavior remains inherited unchanged from v14.4.0/v14.3.43. In addition to the Windows cases below, release validation must confirm the moved `installer/` entry points resolve the parent release root and the complete source manifest verifies after fresh extraction.

> **v14.3.43 clean-host reset cases:** dry run must enumerate only provably owned LatticeVale/explicit legacy Foundry Windows state; `-RemoveWslRuntime` must be required before any distro unregister/WSL-package removal; root-level fixed-drive shortcuts must be ownership-checked; unrelated Tailscale Serve listeners, Hyper-V/VMP/HNS infrastructure, firewall rules, Obsidian and standalone `.hermes` state must survive. After an intentional reset/reboot, reinstall WSL and verify a fresh supported Ubuntu distro boots before beginning a new LatticeVale install.

> **v14.3.41 required WSL host-safety cases:** (1) normal clean/repair/update paths on NAT/default must not modify `[wsl2] networkingMode`; (2) an already-working externally configured mirrored host remains usable without `.wslconfig` mutation; (3) after reproducing/fixture-simulating `E_UNEXPECTED` with mirrored configured, the explicit host-repair path backs up `.wslconfig`, changes only `networkingMode` to NAT, and retests before DISM/feature mutation.

This is a **target-system** checklist. Passing static/fixture tests is not equivalent to executing these rows on Windows. Release notes must identify which rows were actually exercised if they claim live integration coverage.


## Clean-host reset / Scheduled Task compatibility

- Run the reset utility without `-Execute` on a Windows host containing ordinary Exec tasks plus at least one non-Exec/COM-handler Scheduled Task action. Dry run must complete without StrictMode/property errors.
- Confirm LatticeVale/legacy Foundry tasks are reported only when task name/path or available action metadata proves ownership; unrelated non-Exec tasks remain untouched.
- Repeat with `Set-StrictMode -Version Latest` active in the caller to ensure missing action-type-specific properties remain harmless.

## Baseline capture

Record: Windows build, WSL version, selected distro/version, `wslinfo --networking-mode`, Docker version, Ollama version/backend, Tailscale version if used, Windows Firewall profile(s), Hyper-V firewall availability/policy, VPN/endpoint-security presence, and whether systemd is already active inside WSL.

## Native Windows Ollama

For each applicable networking mode (at minimum NAT and mirrored on supported Windows versions):

- Ollama already running: installer detects and verifies without duplicate process/server startup.
- Ollama stopped: installer/Start shortcut launches exactly one normal app/service path and reaches `/api/version`.
- Selected model present and selected model missing: `/api/tags` detection and `/api/pull`/post-pull verification succeed.
- Legacy targeted-termination regression: prove the old helper contains `wsl --terminate <distro>`, run v14.4.85 Resume / repair, verify the bounded host transport reset succeeds, then verify the rewritten shutdown helper contains no targeted termination and normal relay/firewall ownership remains correct.
- Global `wsl --shutdown` / later restart: no stale relay state; Start path recovers.
- Sleep/wake: relay and HTTP path recover or produce actionable logs.
- Ollama quit/relaunch while stack remains up: relay reports target loss and recovers when Ollama returns.
- Docker daemon restart: WSL-local relay re-discovers Docker host-gateway if it changes.
- Relay worker forced exit: supervisor restarts it; if systemd is active, the systemd unit also recovers supervisor failure.
- More than 64 simultaneous relay connections: excess connections are rejected/bounded without runaway process/thread growth.

## Firewall / endpoint security

- Windows Firewall enabled on Private profile.
- Windows Firewall enabled on Public profile.
- Hyper-V firewall present with default policy unchanged; installer-owned exact rules are sufficient.
- Change WSL IPv4 while relay remains alive: old installer-owned rules are replaced with new exact-address rules.
- If AV/EDR blocks PowerShell `Add-Type`, failure is visible/actionable and the installer does not advise disabling security controls.

## Tailscale interaction

- Native Windows Ollama + Tailscale selected together from NAT with a verified private/gateway relay: NAT is preserved and no `.wslconfig` edit or global WSL restart is proposed; the Windows relay uses dynamic WSL-IPv4 targeting.
- Native Windows Ollama + Tailscale selected together from a default/NAT/VirtioProxy-capable topology where the native-Ollama bridge cannot be verified: no mirrored switch is offered; verify the scoped direct-Ollama compatibility path or choose the managed WSL/Docker Ollama backend.
- Native Windows Ollama + Tailscale selected together while externally configured mirrored mode is already healthy: no `.wslconfig` mutation is proposed; the topology is recorded as host/user-owned and the relay may use its mirrored-localhost target.
- Default/NAT retained: the installer-owned policy uses refreshed WSL IPv4/topology discovery rather than proposing a global networking-mode change.
- Externally change `.wslconfig` and restart WSL: after its cached backend fails, the existing Windows relay detects the live mode and switches target policy without spawning a new relay subsystem.
- `manage.sh status` / `verify` with a native-Ollama outage while Tailscale metadata remains present: remote exposure reports degraded dependency state rather than merely "configured".
- Saved shared mode differs from live `wslinfo --networking-mode`: status reports the drift and recommends Windows repair reconciliation.
- Tailscale disabled/not installed when not selected.
- Tailscale selected with native Ollama under NAT.
- Tailscale selected with native Ollama under mirrored networking.
- Tailscale relay target changes after WSL restart/IP churn and recovers.
- Matrix over Tailscale with multiple remote clients: keep at least two Element/Matrix clients syncing concurrently, exercise media/event traffic, and verify Dashboard traffic remains responsive. Matrix and Dashboard retain independent fixed internal relay gates so long-lived Matrix traffic cannot starve Dashboard traffic; these internal gates are not user/device-count settings.
- `manage.sh stop` / Shutdown shortcut does not leave a bridge claiming healthy service when WSL is intentionally stopped.

## Startup / shutdown

- Start shortcut with native Ollama already running.
- Start shortcut with native Ollama stopped.
- Start shortcut after WSL was terminated.
- Start shortcut after Windows sign-in when auto-start is enabled/disabled as configured.
- Shutdown shortcut stops LatticeVale/selected distro but leaves user-owned native Ollama running.
- Relaunch after shutdown verifies current topology rather than cached addresses.

## Repair / uninstall

- Resume/repair preserves models, Matrix/Honcho data, profiles, and existing user configuration.
- Switching away from WSL-local native Ollama disables/stops its relay without deleting shared WSL configuration.
- Uninstall removes only the installer-owned relay systemd unit/firewall/tasks/config and does not uninstall native Ollama, Docker, Tailscale, or unregister WSL.

## Failure evidence to retain

Sanitize and retain `logs/native-ollama-relay.log`, `%LOCALAPPDATA%\LatticeVale\windows-native-service-relay.log`, relevant scheduled-task result/state, `wslinfo --networking-mode`, WSL IPv4/routes, and exact installer-owned Windows/Hyper-V firewall rules. Do not attach tokens, Matrix secrets, private prompts, or model data.

## Kanban / skill policy migration (v14.3.38)

- Fresh install with Kanban enabled: every LatticeVale-managed profile receives the policy plugin/SOUL block and the shared routing/concurrency values; the board remains usable.
- Resume / repair from an older completed `integrations` checkpoint: revision migration re-applies policy without requiring Update / repair.
- Change components, Reconfigure, Advanced recovery, and Update / repair: current policy is applied consistently.
- Arbitrary profile names: routing is validated against the real on-disk Hermes profile roster; no `assistant`-name assumption is required.
- User-created profile configured as orchestrator: routing remains valid and its config file is byte-for-byte unchanged by the managed integration stage.
- Invalid/stale default assignee: fallback prefers a different LatticeVale-managed profile when available, otherwise the valid orchestrator; an unrelated user-owned profile is not automatically conscripted.
- Ordinary gateway turn: root `kanban_create` is normalized to triage; worker-only complete/block/heartbeat/review/attach operations without a real claim are rejected.
- Dispatcher worker with real `HERMES_KANBAN_TASK`: same-task lifecycle calls still work; a literal placeholder may be shallow-repaired to the real binding; cross-task completion is rejected.
- Completed task with deleted scratch workspace: task result and durable attachment remain the preferred retrieval path.
- Existing `skills.write_approval: true`: repair/update preserves it; a fresh managed profile with no explicit setting receives the automatic-write default.
- Skill validation failure: invalid slug/frontmatter/description/unloaded-skill errors change the next call rather than repeating until the tool-loop hard stop.

> **v14.5.1 policy-v9 hardware/topology matrix:** test 1/2/4/8/16+ WSL-visible CPUs and multiple RAM/service-selection shapes. CPU quotas must scale from `nproc` and live `HostConfig.NanoCpus` must match effective Compose. Full-stack low-RAM shapes that cannot meet defined minima must be rejected rather than proportionally compressed, while lighter service selections must remain valid when their own minima fit.

> **v14.5.1 public option-topology case:** exercise 0-8 additional profiles, Matrix-enabled/disabled profiles, Kanban concurrency 1-8, managed CPU/GPU/native-Windows Ollama, optional Matrix/search/QMD/Honcho selections, adaptive limits enabled/disabled, and Windows/root startup-helper paths. The common default+one-secondary/<=3-worker topology must retain the proven 1024 MiB Hermes baseline; additional persistent Matrix gateways add 192 MiB each beyond the first and Kanban slots above 3 add 96 MiB each, capped at a 4096 MiB Hermes topology floor. The startup helper must evaluate current CPU/RAM/topology when it runs, not embed install-time values.

## v14.6.2 managed-update live qualification

On a representative existing Windows/WSL installation, Option 6 should prove backup-before-mutation ordering, network resolution of stable upstream channels, successful pull/build/recreate, preservation of explicit overrides and persistent data, exact `managed-upstreams.json` recording, and post-update `manage.sh verify`. Re-run with Option 1 before the refresh window is due to prove local-first behavior, then with a forced revision/aged marker to prove the same latest-supported resolver runs when due.

## v14.7.4 pre-test corrective cases

- On Windows PowerShell 5.1 and 7, validate cleanup in disposable source trees: existing and absent retired files, duplicate or unsafe paths, protected Git/manifest paths, directory targets and reparse points. Verify invalid lists fail before deletion.
- Verify a staged clean source tree passes syntax/manifest gates, and a tree with an obsolete tracked or untracked path fails without CI mutating it.
- Exercise the direct Tailscale HTTPS probe with benign test curl configuration present, a valid certificate, an invalid certificate and IPv4-to-IPv6 fallback; verify neither configuration nor proxy state can bypass the intended direct HTTPS checks. Use controlled test endpoints.
- Repeat the outstanding resource-policy refresh fixture and interruption/resume simulation on suitable supported environments. Record actual Windows/WSL/Docker outcomes separately from mocked fixtures.

## v14.7.5 live cases

Test ordinary 14.7.4 -> 14.7.5 Option 1 on a backed-up disposable stack; confirm adaptive per-profile YAML timeout and retained explicit overrides, nested doctor paths, fresh-agent Honcho memory I/O, existing chat behavior, and an actual eligible catalog update with upstream consent unchanged. Create exhaustive date-bounded research via kanban_create, interrupt between pages, resume from comments/attachments, and verify refusal with an omitted body or incomplete index. Test both judge availability and no judge, explicit opt-out, and normal nonresearch cards. Direct CLI/dashboard completion is outside this model-tool hook. No live Windows/WSL qualification is claimed.
