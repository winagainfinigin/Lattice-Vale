## v14.7.4 DirectML dependency repair

Incremental overwrite against `LatticeVale-Release-20261229-100459.zip` (SHA-256 `d9537938cb0fa7aa87ce2078212c103f9d2a90c02b2e32e251af46da97e397d4`). The observed qualification passed live WSL headroom and adapter admission, but failed model loading with `ParallelStyle`. Replace withdrawn Transformers 5.10.0 with 5.10.2; retain CPU PyTorch 2.4.1 and the DirectML wheel. Add a versioned private candidate environment, actual lazy-import gate, bounded failure-location diagnostics and the missing pre-bootstrap audit module. No source deletions, resource-policy changes, or credential changes. Preserve prior model and caches; requalification remains required. The upstream correction was reviewed at the source level; successful long-context GPU inference and Matrix chat must be verified on the target PC.

## v14.7.4 DirectML qualification repair follow-up

Incremental overwrite against the preceding `LatticeVale-v14.7.4-DirectML-Hermes-hotfix-overwrite.zip` (SHA-256 `882fb5daa25b653891a2841bdee287f0d00e79363e6fc5cf27b17b6b1f6bd149`). Correct the confirmed early WSL headroom rejection and native adapter-name NUL mismatch. Preserve strict unique identity and live resource admission; serialize trials, restore the prior gateway, and record pending Hermes context compatibility in same-run Windows completion. No source deletions, changes to credentials, resource budgets or dependency pins. Real GPU trial and Matrix chat remain required.

## v14.7.4 DirectML and Hermes compatibility correction

Targets the uploaded LatticeVale-Release-20261228-205256.zip (SHA-256 `eb3eef78646e48c6ac620b5657c0f5521dccecb3b7fcb6a9ca8d2e4cf0162630`). No required source deletions. Correct the swallowed provider verifier, native context limit, managed provider/clone configuration, Honcho schema-2 timeout policy and Kanban hook declaration. The installer can qualify and activate the explicitly approved pinned Qwen3.5 runtime and continue normal reconciliation. Unqualified runtime or hardware is reported rather than assigned a fabricated context. Existing resource budgets, bearer authentication, fallback/embedding roles and profile independence are retained. See [GPU backends](GPU-BACKENDS.md#directml-64k-candidate-qualification). Live Windows/WSL, GPU and Matrix verification is still required.

Supporting infrastructure: Honcho dependency startup now uses a bounded CPU-aware Compose timeout. A port-binding conflict is diagnosed without automatically stopping an unrelated instance or broadening local repair into image refresh. Container OOM evidence is reported separately from Compose exit codes.


## v14.7.4 gateway diagnostic overlay

Targets the complete v14.7.4 source manifest SHA-256 `c693d7258569b00bb818330a602cb21212d1ba8c2b1e6972617550789f6e56d1`. No retired paths. The final gateway verification now records an installer-authored failure label for the exact check while retaining all existing gates and profile ownership behavior. This patch retries only gateway-state and Matrix-adapter readiness observations after final gateway action, rerunning every gate each time; persistent or unrelated failures remain failures. The earlier failure may have been transient, but its underlying cause is not established. Live clean-install, repair, DirectML and inference operation remain unqualified. Run Option 1 only after validating the resulting source manifest.

## v14.7.4 cumulative patches and reliability

### Same-version pre-test corrective overlay

- **Source cleanup and validation:** CI validates the committed source tree without running the overwrite-patch finalizer. Retired paths must be absent from both the tree and Git index. The tracked-source syntax check still rejects missing Python/Bash files and syntax errors.
- **Overwrite safety:** the finalizer validates the entire deletion list before removing ordinary files; unsafe paths, Git metadata, duplicate paths, directory targets and reparse points are rejected.
- **HTTPS diagnostics:** the direct Windows Tailscale curl probe ignores automatic curl configuration and permits HTTPS only, retaining certificate validation, proxy bypass and address-family fallback.
- **Compatibility and scope:** existing installer-options schema 24, runtime-policy schema 13, dependency policy, data layout and resource allocation are unchanged. The 154-fixture contract is unchanged; full qualification remains outstanding.

Apply this corrective overlay to the matching complete 14.7.4 source, not to 14.7.3 or the installed WSL stack. Follow [Release](RELEASE.md#source-overwrite-patch-cleanup) and [Testing](TESTING.md).

### Cumulative source changes

- Validate resource bounds independently of saved/live equality; preserve bounded DirectML loans and reject invalid memory floors, ceilings, swap and aggregate envelopes. Journal safe above-baseline reductions for exact unchanged-topology leases under a reduced aggregate envelope; defer unsafe or unauthenticated changes.
- Normalize stable hardware identity separately from native Ollama runtime readiness and volatile probe error text. Keep backend capability observations and meaningful resource changes.
- Retain matching existing Windows relay where source and live ownership verify; avoid a competing instance self-test. Use platform-aware Honcho provenance before rejecting a top-level image-ID difference.
- Record explicit Windows lifecycle outcomes and shared Windows/Linux run identities; retain sanitized resource failure diagnostics. Track consecutive plugin maintenance deferrals for the next applicable explicit reassessment. Windows/WSL live qualification and broader topology/transaction recovery remain separate gates.
- Consistent 14.7.3 to 14.7.4 maintenance upgrades preserve schemas 24 and 13 and avoid a forced upstream refresh based on bundle version alone.

- **14.7.4 Patch — combined policy transition and replacement recovery:** admit authenticated canonical container replacements during a policy-fingerprint change; recover only proven restored CPU/RAM capacity within the new envelopes. Preserve compatible memory/swap allocations, reset historical sampling, journal the exact decrease-only target before mutation and resume verified partial application without restoring an over-budget vector. Refuse foreign drift, further replacements during an unfinished combined transaction, and unsafe reductions. Persist bounded resource failure details in Linux state and the Windows phase log without capturing interactive credentials. The observed 3,850m/3,600m CPU case is covered by simulation; live qualification remains required.

- **14.7.4 Patch — resource-policy generation recovery:** revalidate a completed, exact live CPU/RAM/swap allocation against the regenerated canonical policy before replacing its fingerprint; preserve compatible leases without Docker updates, and reject stale pending transactions, incompatible budgets, identity drift or resource-affecting overrides. Keep measured cgroup memory headroom requirements for reductions and rollbacks, report unsafe reductions as deferred, and restore a previously active owned scheduler after failed repair only if both policy and live allocation verification succeed. Read-only explanations distinguish unverified transitions and intentional static budget remainder from actual pressure; no quota, model, scheduler algorithm or configuration schema changes.

- **14.7.4 Patch — maintenance reliability:** use Hermes' upstream lock contract to defer contended or unverified catalog writes, distinguish CLI readiness from dependency synchronization, and avoid redundant profile-stage startup probes. Use shared bounded allocated-block measurements with nested-mount exclusions and an ownership-checked read-only root snapshot during authorized repair; ordinary audits may still report partial sizes. Validate exact Start/Shutdown shortcut arguments, helper/config identity and remaining references before cleanup. Verify same-tailnet Matrix identity-domain delegation over HTTPS on the standard port without changing identities, routes or DNS; unsupported/unverified delegation retains manual homeserver guidance. Upstream lock contention, remote-device behavior and live Windows qualification remain separate from source tests.

- **14.7.4 Patch — relay security diagnostics:** add opt-in read-only relay evidence to the existing Adlice helper, including local source/installed hashes, signature status, task/process observations and bounded Windows security-event metadata. Require deployed relay bytes to match the local bundle before engine testing, require an explicit successful self-test result, and stop engine selection on security refusals, compiler failures or unverified success. Reject restricted language before relay initialization and compile the native Windows service relay before writing WSL host state or firewall rules. Existing transport, task privilege and security policy are unchanged; the specific Adlice trigger and live compatibility remain unverified.
- **14.7.4 Patch — WSL networking compatibility:** accept Consomme (the current WSL name for VirtioProxy) in installer and relay detection, retain the compatible `virtioproxy` metadata spelling, and distinguish requested/saved policy from observed networking mode. Audits recognize NAT fallback, disconnected or unverified discovery without claiming transport success. Relay refresh avoids duplicate mode probes, invalidates cached targets on observed topology changes and suspends new forwarding when the backend is unverified or WSL reports disconnected networking. Prefer interface IPv4 addresses, use the hostname fallback only when necessary, exclude broadcast/invalid addresses, and constrain discovery probes to the remaining retry window. The installer now verifies selected Windows localhost HTTP routes rather than reporting a TCP listener as application readiness. Existing firewall, service-binding and host-recovery policies are unchanged. Microsoft WSL 3.0.5 Docker/socket issues require separate live qualification; this does not repair upstream WSL networking failures.
## v14.7.3 security and reliability release

- **Security hardening:** limit the managed QMD Docker build context; atomically replace installer-owned secret environment files and create private backup artifacts; redact common credential forms from Windows diagnostics and local web-extraction errors; retain SSRF-safe extraction, validate redirect destinations and reject credential-bearing URLs. Add advisory Docker exposure and negative Hermes API authentication checks, preserve authoritative Matrix identities across repair, bound transient Tailscale HTTPS retries, and strengthen managed agent guidance for untrusted content and sensitive data. See [Security](SECURITY.md) for implementation scope and residual risks.
- **Resource recovery:** use the bounded fallback to verified alternate donors when a recreated container cannot safely return a prior donation. Existing memory headroom checks, CPU/RAM envelopes and swap policy remain enforced. No model limits, resource quotas, schema or dependency pin changes.
- Classify the documented WinGet exact-list no-match HRESULT separately from errors; existing executable and registration safeguards remain. Avoid redundant starts of an already-running Windows relay, while keeping endpoint verification authoritative.
- Report inference as untested in passive health audits; add an explicit synthetic 1536-dimensional embedding check through the generated Honcho container route, with bounded execution and sanitized output. A timeout is unverified, not a diagnosis or authorization for restart/repair. Strengthen fresh/refresh embedding checks to require finite numbers and avoid an unload request after a failed probe.
- Ordinary consistent 14.7.2 to 14.7.3 maintenance upgrades preserve existing options and skip unnecessary forced upstream refresh. Native Windows/WSL, GPU, full lifecycle and application workload qualification remain required.

## 14.7.2 corrective source overlay — platform-aware Docker image identity

- Fix the confirmed Docker containerd-store false deployment mismatch: the running Synapse PostgreSQL 16.16 container and local `postgres:16-alpine` tag expose different top-level IDs but the same linux/amd64 manifest. Compare the actual container manifest against a bounded, explicit-platform inspection of the immutable local image ID. Legacy classic-store identity comparisons retain exact image-ID behavior; missing or conflicting modern evidence is unverified, not permission to replace an image.
- Use the shared comparison in deployment audits, Option 1 availability checks, Hermes recorded deployment observations, and scoped Honcho/QMD/Valkey/SearXNG convergence checks. Preserve exact registry digest, build-receipt, ownership and transaction/race guards. `manage.sh verify` distinguishes healthy service runtime with real image drift from runtime repair, and reports incomplete verification separately. No forced stateful replacement, image pull, resource-policy change or schema change is introduced by this correction.
- Include the shared helper in bundled audit, private root update-check staging, normal stack staging, backup inventory and regression coverage. This is an overwrite source overlay; an already-published release tag and its assets must remain immutable. Live Windows/WSL/Docker validation of these modified bytes remains required.

## 14.7.2 corrective candidate — final verification reporting and QC provenance

See [final qualification checklist](RELEASE-14.7.2-QUALIFICATION.md).

## 14.7.2 same-version corrective patch — conditional unattended maintenance and scoped replacement

## 14.7.2 same-version corrective overlay — deployed image and maintenance verification

- Managed runtime audits now compare effective Compose selection and owned container image IDs with local image IDs separately from registry availability. A mismatch is not proof of which image is newer. Custom selections are preserved; unknown evidence is reported separately. The repair planner surfaces deployment and activation findings instead of equating endpoint readiness with full convergence.
- QMD managed builds resolve an exact stable npm version and record recipe, effective build and image identity. The scoped repair verifies the receipt and persistent mounts, replaces only mismatched QMD services, checks server health before the indexer, and reconciles existing resource limits. Legacy mismatches without receipts require explicit approval for a new managed build. Indexer status distinguishes attempts, failed steps and completed update/embedding cycles; recorded completion is not a live semantic-query test.
- Bundled Honcho audit dependencies are staged together; historical plugin activation observations and missing dependencies are distinguished from live verification. APT refresh consent precedes the Option 1 availability phase. Routine manual database maintenance uses statistics; explicit managed refresh retains the manual maintenance path. Storage measurements report qualified partial results, and backup inventory separates additional candidate types.
- This overlay adds no forced PostgreSQL replacement. Ordinary Compose reconciliation retains its existing behavior, so create a verified full recovery backup before applying. Complete generalized scoped upstream updates, Windows relay idempotence, diagnostic-route ownership, background worker functional verification and live lifecycle qualification remain separate work. The resource allocator, schemas and public version are unchanged.


## 14.7.2 corrective overlay: stopped-stack readiness and scoped search-image maintenance

- Option 1 recognizes a confirmed Valkey/SearXNG image-only update independently from the legacy full managed refresh. It rechecks the official selected image and owned Compose container, pulls only the named service when the registry digest differs, and explicitly recreates only a stale owned container. A retained stale container is an error; a current one is left alone. An interrupted pull is rediscovered from the running container image identity. A mixed or other update class still uses the existing compatibility-bounded refresh; this overlay does not generalize every upstream update class. Explicit Option 6 and unfinished full refreshes retain their existing contract.
- Resume starts the required existing Hermes image before runtime/profile operations even when configuration checkpoints can be adopted, and uses a bounded CLI readiness check. Selected service health gates must return success. No manual pre-start is intended; actual stopped-stack Windows/WSL/Docker qualification remains required.
- A saved resource snapshot is not the same as a verified live allocation. A stopped/unavailable Hermes defers the pre-repair probe; the existing final resource controller owns verification/recovery. The audit distinguishes stopped services and unverified dynamic-vs-static differences, and retries complete snapshot verification when a controller tick may have raced the observation. The allocation algorithm is unchanged. The actual reason the previous snapshot and live limits differed is not yet established.
- The shared-gateway plugin probe checks the exact default s6 PID and the root runtime roster with the same heartbeat/process-birth requirements used by the gateway topology verifier. It preserves explicitly standalone profiles, upstream consent, and independent per-profile activation journals. Honcho build-receipt status is reused through the nonroot authoritative helper. A pending activation journal is surfaced at final completion rather than asserting fully verified plugin operation.
- The canonical runtime-policy JSON is not rewritten solely for a new generation timestamp. Bootstrap reuses a successful APT index refresh within the same run when its source inventory is unchanged. Other resource-policy/architecture generators and the existing availability-phase APT refresh remain unchanged.
- Windows writes a timestamped installer phase log beneath `%LOCALAPPDATA%/LatticeVale/logs/`; Linux records named reconciliation operations and failure function/line/status in `logs/installer-events.jsonl`. Run `python3 -B state-audit.py --stack . --strict --timings` from the stack directory for bounded probe timing/status on stderr. These are intentionally structured diagnostic logs, **not a complete console transcript**; collecting arbitrary upstream interactive output would risk recording credentials. A full redacted transcript and independent sub-operation restart checkpoints are not implemented in this overlay.


- Independent catalog maintenance uses the same `available` / `none` / `unknown` precedence as `linux/check-managed-updates.py`. A confirmed eligible update proceeds automatically and is rechecked before mutation; current or unverified pins are not updated. An unknown profile does not block another confirmed eligible update. The verdict is independent of package/image refresh and Honcho server image provenance.
- Automatic Options 1 and 6 do not open approval prompts. Upstream-required dependency, capability and security reviews are deferred without automatic consent; an explicitly invoked stack-owner `--review-required` maintenance command retains the native review workflow. This supersedes the automatic interactive handoff described below. User holds, custom sources and known unchanged refusal handling remain intact.
- Scoped Honcho image repair now force-recreates only the verified stale API or deriver, preserving an already-aligned service and using the existing build receipt and resource recovery. A retained container, unexpected identity, wrong image or failed health check fails closed with a stage-specific diagnostic. API readiness precedes deriver replacement. No database/cache recreation or broad refresh is added.
- Version 14.7.2 and schemas remain unchanged. Baseline `a7dd2fe51dfbc6656e32cce31db6db6d92ff4c8b`. Live Windows/WSL/Docker qualification remains separate.

## 14.7.2 same-version corrective patch — activation and build evidence

- A published Honcho catalog pin and successful PM dependency preparation are not the same as runtime activation. The maintenance worker selects the installed Hermes PM dependency environment before applying updates or verifying activation, then checks the selected memory provider's actual loader, declared requirements and availability. The serving gateway must prove its exact supervised identity and a lease on the selected dependency generation. A positive old-generation lease can authorize one restart per affected managed gateway and generation; shared profiles are deduplicated. Unknown evidence preserves the journal rather than repeating restarts. Fresh-agent readiness is not proof of existing chats or memory I/O.
- Managed Honcho server builds now record a private source/tag/build-model/image receipt when the official checkout is clean and build selection and image observations remain stable. A mutable legacy tag alone cannot prove which old image is correct. On a proven managed legacy mismatch, the installer offers a narrowly scoped new build for explicit approval; it does not infer provenance from timestamps. Only an evidenced current local build may replace the owned API and deriver, in API-health-first order with the existing resource controller. Custom sources/builds/images and ambiguous ownership defer. Database/cache containers are not replaced by this path.
- Kanban list checks have a consistent bounded readiness budget, audit distinguishes a timeout from a failed command, and final repair explicitly verifies the list command. The Webapp desktop preference and actual task execution remain independent. Independent preflight diagnostics no longer imply that a running gateway is necessarily missing. WSL may be stopped before launching the Windows installer; no pre-start of LatticeVale is required.
- Public version 14.7.2, install-options schema 24 and resource-policy schema 13 are unchanged. Source baseline `3e86d37d05338ca1521be7c117541cf5cbd8f422`. Live Windows/WSL/Docker qualification remains required.

## 14.7.2 same-version corrective patch — interactive managed-plugin consent

- The upstream Honcho update requiring `honcho-ai>=2.5.0,<3` is a normal pre-publication dependency-consent refusal, not a Docker-server version failure. A proven review-required refusal now routes to the upstream interactive transaction on the installer's inherited PTY, with separate profile identity and bounded time. No `--force`, `--yes-deps`, global auto-update or pre-approved capability grants are used. User declines and known unchanged refusals do not schedule new gateway recovery.
- The maintenance inventory covers the selected catalog Honcho provider; bundled basic Webapp authentication, Matrix and SearXNG adapters; generated LatticeVale Kanban policy and local web extraction provider; and image/Webapp-bundled Kanban and multi-agent desktop surfaces. Bundled and generated implementations retain their existing image-refresh/integration-verification owners. User UI toggles, user-chosen model-wizard plugins and unrelated catalog defaults are not adopted. The current audited Hermes catalog has only Honcho as an independently released plugin specifically selected by LatticeVale's integration questionnaire. Future upstream moves require explicit identity/ownership review rather than guessing from names.
- Missing selected local Honcho may be offered for interactive installation through the upstream provider-migration lock and native install transaction, only when neither existing provider resolution nor conflicting provenance exists. User disabled choices, custom/linked providers, explicit holds and orphaned metadata remain protected. The check uses the effective provider choice where the installed Hermes supports it.
- Apply is also routed through the ordinary final integration path for fresh, component-change and profile-reconfiguration runs. An unavailable terminal, unknown remote result, incompatible version or refusal remains an explicit deferred status. Pending activation is no longer cleared from gateway health alone; per-profile upstream activation/dependency evidence is required. Existing chats and end-to-end memory behavior are separate qualification gates.
- Honcho server tag/runtime image divergence remains a separate unverified observation: no complete build-to-source receipt exists for the running images. Do not replace healthy containers based solely on the mutable tag. No change to database maintenance, Webapp migration, allocator/controller, GPU/DirectML, options schema or public version. Baseline `2915298a9ba74a22855741358246fee7def99412`.

## v14.7.2 managed plugin maintenance (2026-12-08)

- Options 1 and 6 maintain the official catalog Honcho plugin for selected, installer-managed local Honcho profiles. The check is independent of server/package/image refresh. Upstream compatibility, explicit holds, security scans and expanded-capability review are respected.
- Existing user overrides, non-managed plugins and manually generated LatticeVale plugins remain outside the catalog updater. Ambiguous ownership, missing plugin, unavailable catalog or refused approval is reported as deferred, not current. The upstream bundled-to-catalog migration remains Hermes-owned.
- Retain the 14.7.1 resource controller and the database/Webapp corrections; options schema 24 and policy schema 13 remain unchanged. A consistent 14.7.1 installation can receive 14.7.2 without a version-only forced refresh.
- Honcho server tag/container divergence is reported separately; a mutable local image tag is not sufficient evidence to replace a healthy container.
- Source baseline `45152f09d1e9a772c043eecbc20f86eb416a4b36`. This is a source overlay, not a claim of completed live Windows/WSL qualification.

## v14.7.1 consolidated corrections

The inherited 14.7.0 post-tag changes are recorded in the single consolidated section
of [CHANGELOG.md](CHANGELOG.md#1471-consolidated-corrections-2026-12-08), including resource
recovery, CPU delegation, security and repair corrections. The review sources remain
available: [Ollama offload](PATCH-14.7.0-OLLAMA-OFFLOAD.md),
[development review](DEVELOPMENT-14.7.0-REVIEW.md),
[14.7.0 resource review](RESOURCE-POLICY-14.7.0-REVIEW.md) and
[14.6.9 resource review](RESOURCE-POLICY-14.6.9-REVIEW.md).
The exact 14.7.0 tag's patch notes follow unchanged. The initial 14.7.1
consolidation changed no runtime behavior. A subsequent same-version repository
patch corrects pending recovery across later canonical replacements; see
[CHANGELOG.md](CHANGELOG.md#1471-repository-patch--pending-recovery-across-later-compose-replacements-2026-12-08).
Windows/WSL/Docker/DirectML live qualification remains required.

### 14.7.1 repository candidate — upstream PostgreSQL and Hermes Webapp maintenance (2026-12-08)

- Detect database-default and explicit collation version drift independently in the selected managed PostgreSQL 15/16 clusters. Unversioned collations (including template0) are not drift. Inspect the application database plus the standard `postgres` and `template1` databases only; refuse custom bootstrap objects, unverified ownership, unrecognized images, insufficient privileges/space, unsupported dependent schema, or invalid indexes.
- Before a repair, retain a private logical custom-format database dump and SHA-256 with archive listing and full SQL-decode validation. Acquire bounded locks, rebuild affected ordinary indexes and recheck validated CHECK constraints in a transaction; only then refresh recorded versions and verify the catalogs. Unsupported cases remain warnings, not silent success or blind refresh. A dump-decode check is not an executed restore test.
- For a running authenticated installer-owned legacy Dashboard with a supported upstream Webapp renderer, attempt a journaled migration to the gateway listener on the existing internal port 9119. Preserve selected external port, bind, credentials, public URL, Windows bridge and Tailscale configuration; verify the sign-in gate, provider roster, exact served bundle and existing stack readiness gates. Recreate only Hermes, without pulls, and reconcile resource limits. Roll back managed fields and re-create the original backend if verification fails. Keep private backups and a pending rollback journal until rollback verification. User-edited or unsupported layouts are deferred. The Webapp is a different interface; sign-in may be required again and feature parity is not asserted.
- The candidate runs migration after the existing legacy Dashboard has started, including on compatible fresh installs; native Webapp-only bootstrap for future images lacking the old backend has not been qualified or implemented. No dependency pins, allocator formulas or existing option/policy schema changes. The earlier pending resource-recovery patch remains byte-identical.
- Candidate validation: 36 isolated mock/contract tests; existing historical fixture count remains 154. PostgreSQL execution, container migration, Windows/Tailscale end-to-end behavior and full regression suite remain unqualified. Do not describe this as a fully tested release.

## v14.7.0 — reproducible package and qualification tooling

- Builds the release ZIP solely from the verified source manifest, checks the exact archive root and forbidden metadata, and emits SHA-256 plus source-commit provenance.
- Pins GitHub Actions by commit SHA; updates remain manual.
- Adds a manual, disposable-stack-only Windows/WSL health and bounded load qualification; DirectML inference is checked separately without recording prompts or completions.
- Records bounded sanitized resource decisions. The canonical allocation formula, service floors, aggregate budget, user overrides, and persisted application data are unchanged.
- Adds opt-in, redacting Hermes/Kanban audit utilities.

# Archived v14.6.9 patch notes

## v14.6.9 Patch — DirectML GPU topology/admission correction (2026-11-21)

- **Scope:** same-version v14.6.9 corrective overlay over the existing CPU/RAM-bounds patch; no schema or user-option migration.
- **Observed blocker:** Option 2 selected DirectML for a Windows AMD Radeon with dedicated VRAM. The prior resource planner reserved 28% of WSL RAM for DirectML without distinguishing dedicated from shared GPU memory, leaving an 8,410 MiB Docker budget against 9,440 MiB of protected service floors and aborting `prepare_config`. This was triggered by GPU topology selection; it is not evidence that a container hit a runtime OOM limit.
- **Correction:** distinguish dedicated GPU memory from shared/UMA/unverified memory. On a canonical, dedicated-VRAM DirectML adapter, admit the full selected service topology by reclaiming only the discretionary portion of the DirectML WSL-host reserve. Always retain at least a 2,048 MiB host reserve and standard WSL/system headroom, conserve the WSL memory envelope, never reduce a service floor, and fail closed with a descriptive GPU-topology error when the selected model/services cannot safely fit. For the reproduced 11,680-MiB / 9,440-MiB-floor configuration, the new host reserve is 2,112 MiB and the Docker budget is 9,568 MiB. This is an admission calculation, not proof of sustained DirectML runtime stability.
- **Ollama backend consistency:** WSL DirectML uses `/dev/dxg` and does not imply that Linux Vulkan or ROCm is usable. Hardware discovery now requires actual `/dev/dri/renderD*` **character devices** rather than accepting sysfs-only/non-device placeholders. This matches the runtime accelerator check and prevents a false Vulkan candidacy when only DirectML is available. Managed Ollama remains CPU fallback when Linux-native devices are absent, preserving selected text fallback and embeddings.
- **Preservation:** no changes to selected GPUs/models, DirectML startup dependencies, verified Ollama fallback behavior, dynamic per-service CPU/RAM borrowing ceilings, QMD floors, user Compose overrides, Docker volumes, or Matrix/Hermes identity state. `HOST_BUDGET_ADMISSION_MIB` and `DIRECTML_MEMORY_KIND` make the new generated resource decisions auditable and verifiable against the canonical backend snapshot.
- **Qualification:** local static, GPU admission, controller and regression checks are required; Windows PowerShell parsing, GitHub Actions, and a live DirectML model-load/inference test remain separate deployment gates. Apply to a complete matching v14.6.9 source tree then run Resume / repair; never copy a source-only overlay directly into `~/hermes-stack`.

# Historical v14.6.9 patch notes

## v14.6.9 resource-consolidation candidate (2026-11-20)

The verified 14.6.8 policy-v13 static planner and bounded-v14 scheduler are retained with additional memory.max accounting and CPU-pressure isolation. See docs/RESOURCE-POLICY-14.6.9-REVIEW.md. Live rollout is not qualified.

## v14.6.8 source candidate (2026-11-13)

- Cumulative 14.6.7 budget-rebalance/verified-container-replacement and Element/Adlice diagnostic changes retained without modifications.
- Host-independent RAM fixture tests both permitted and denied memory budgets; production guard unchanged.
- Read-only state audit surfaces recorded local SHA-256 registry digests for default floating image tags, without contacting registries or altering running state.
- Corrects current release/update-policy wording and adds a monolith function/danger-zone index. The retired 30-day metadata key stays readable/validated for historical compatibility, but does not control update scheduling.
- No destructive uninstaller, backup, Tailscale, firewall, WSL, native Ollama, or user Compose logic changed. PowerShell/Docker/WSL live test coverage remains outstanding.

## 14.6.7 same-version cumulative budget-recovery + Element/Adlice patch (2026-11-13)

**Failure reproduced:** On one 12-service installation the saved bounded allocation totaled 10,512 MiB; recreated `synapse-db`, `searxng`, and `honcho-db` resumed canonical limits. Honcho DB's 192 → 208 MiB return raised live ceilings to 10,528 MiB, 16 MiB over budget. The earlier replacement rebind correctly rejected overcommit but lacked safe excess recovery. The allocation mismatch was not evidence of a broken Ubuntu account, and all 12 containers were observed running.

**Change:** The controller verifies old and new identities, exact Compose ownership, policy fingerprint, snapshot records, canonical replacement limits, memory and CPU envelopes, and controller locks. Only a replacement-explained excess is recoverable; it selects eligible unchanged donors using actual cgroup charge (including cache), at least a 20% charge margin plus 64 MiB, configured floors, and 16-MiB increments. A pending recovery journal guards Docker updates, crash resume and rollback. Missing telemetry, unsafe floors, unexpected same-ID drift, user resource overrides, or unverifiable ownership stop the operation. No unnecessary model unload or container recreation is authorized.

**Element/Adlice:** Adds `tools/Audit-LatticeVale-Element-Adlice.ps1` to inspect local Windows Element Desktop executables, signatures, file versions, and SHA-256. The script is read-only and cannot prove a detection false positive. LatticeVale does not control Adlice signatures; **no antivirus exception/disablement** is installed. Obtain the exact scanner detection first and report suspected false positives with evidence.

**Packaging:** Apply the cumulative changed-files-only archive over the matching complete 14.6.7 repository, never into the running `~/hermes-stack` directly. The manifest grows from 237 to 238 managed files because the security audit helper is new. Keep `LatticeVale-Core/VERSION.txt` at 14.6.7; no schema or persistent-data migrations. Verify release integrity; commit and run new GitHub Actions; then use Option 1 with backup and prove live WSL/Compose convergence. Focused tests passed, but the full 151-fixture suite, native Windows parser, new CI, and live repair were not proven at preparation time.

## 14.6.7 changed-files patch — 2026-11-07

Based only on GitHub commit `74050427b3c7c00b147f1dfb138b0aa674bafd05`.
Fixes staging copy, validates idle live gateways via process birth, checks Matrix
in the correct container namespace, preserves explicit quoted standalone
choices, surfaces final convergence errors and protects non-owned Docker
containers from name-based removal. Existing install-options schema 24 and
runtime-policy schema 13 remain unchanged. The patch is for a complete
14.6.6 repository source checkout, not direct deployment to a running stack.
Live Windows/WSL/Docker end-to-end qualification remains required.

> **v14.6.6 Hermes gateway runtime compatibility (2026-11-07):** Current upstream Hermes registers default and named gateways under the hermes-owned `/run/hermes-service` s6 scandir, not the static `/run/service` tree. LatticeVale now uses that exact dynamic location for state checks, bounded lifecycle control, and audits; direct s6 controls run as `hermes`. Missing-slot registration is non-starting and preserves boot-reconciler races. Registration failure diagnostics report a safe error type, not raw exception content. No Matrix identities, profiles, model settings, or resource policies are reset. Target-host Resume / repair must still verify live Matrix gateway convergence.

> **14.6.6 demand-matched resource scheduler follow-up patch:** Corrects the
> original v14 scheduler's unconditional idle-donor quota reductions by
> reassigning only capacity that a verified busy receiver can accept. Uses
> priority-aware CPU floors (65% background, 80% standard, 90% interactive),
> cgroup `memory.current` and minimum headroom for any memory cap decrease,
> and immediate CPU-only response to freshly measured quota throttling.
> Accepts a Hermes image-only Compose override after verifying full effective
> model equivalence; arbitrary user resource overrides still select static
> fallback. Keeps canonical v13 policy schema, release version 14.6.6,
> the current 10%/13%/28% host-memory reserves, selected WSL settings,
> QMD/DirectML minima, and bounded conservation rules unchanged. Includes
> portability/regression fixtures and updated diagnostics. Apply as a
> changed-files overlay to the matching complete release, verify the merged
> source manifest, and use normal Option 1 — Resume / repair. Live throughput
> improvements require target-host measurements.

> **14.6.6 bounded-resource patch (post-release):** The v14 scheduling layer
> redistributes unused CPU and memory ceilings among the managed containers
> while preserving aggregate WSL/DirectML headroom, service minima, explicit
> overrides, and runtime-policy schema 13. Canonical host reserves become
> 10%/13% (managed/non-managed Ollama) and 28% for DirectML, retaining original
> floors/caps. Docker Compose gains soft CPU priority/memory reservation and
> a host-side, user-owned 45-second systemd timer for bounded rebalancing when
> cgroup/PSI and Docker state can be verified. An exact snapshot allows honest
> repair/audit verification and safe restoration. This is a corrective-only
> **14.6.6 patch**, not a version or database migration. See
> [RESOURCE-POLICY.md](RESOURCE-POLICY.md).

## v14.6.6 — update-on-availability repair and Tailscale dual-stack fix

- Option 1 checks latest-supported, installer-owned package/image/QMD/Honcho versions on **every** run. The 30-day refresh gate is retired; normal repair stays local-first when the check proves there is no update.
- The check refreshes Ubuntu APT index metadata for candidate comparison but does not install packages, pull images, fetch source revisions, or change persistent application data. A confirmed difference invokes the existing controlled update path. Remote-check failures are explicitly marked **unverified**, not interpreted as either an update or a successful currency check. Option 6 remains the deliberate full refresh.
- Version-only 14.6.5→14.6.6 migration with unchanged schema 24 does not independently force broad software updates. Earlier upgrades still use cumulative migration when needed.
- The v14.6.5 Tailscale IPv4/IPv6 correction is included: valid HTTPS over either family is sufficient; TLS stays verified; proxy bypass and listener-only diagnostic failures do not tear down functional Serve routes.
- Existing Windows scripts/shortcuts, WSL keep-alive, Tailscale authentication, Matrix identities, QMD memory ceilings, Docker runtime/resource settings, and user-owned references retain their established behavior.
- Online checks depend on network and registry availability. A failed check leaves the running installation unchanged and reports the incomplete verification; use Option 6 to force refresh where needed. Native Windows Ollama, WSL itself, and unrelated Ubuntu packages remain outside the managed-update scope.

## v14.6.5 Tailscale HTTPS IPv4/IPv6 validation correction (same release identity)

- Accepts an available IPv4 **or** IPv6 tailnet address; if both are available, one successful certificate-validated direct HTTPS path is enough. An IPv4-first probe falls back to IPv6, using bracketed IPv6 `curl --resolve` addresses and bypassing proxies. MagicDNS validation accepts an available A/AAAA family and uses each family's Quad100 resolver.
- Windows TCP listener inventory is retained as diagnostic information, not a hard blocker when direct, certificate-validated HTTPS and Matrix API/discovery/login checks succeed. This corrects the observed HTTPS 9443 HTTP 302 with no listed listener, and HTTPS 443 HTTP 200 with an IPv4 listener but no IPv6 listener.
- Keeps existing, functioning Tailscale Serve routes and Matrix `public_baseurl` if HTTPS is verified; real HTTPS or Matrix API failures still follow the prior conservative failure path. Does not change Tailscale identities, backend ports, bridge tasks, WSL keep-alive, resources, or Docker services.
- Live Windows/second-device behavior has not been verified in this test environment. No claim of full remote connectivity is made until a live Windows check succeeds.

## v14.6.5 security-only preservation patch (unchanged release identity)

- Reduced privileges for Tailscale's passive Windows WSL relay and optional WSL autostart tasks (`RunLevel Limited`).
- Protected the elevated native Windows Ollama relay script and configuration in an administrator-controlled Program Files directory with explicit owner and ACL verification, including reparse-point rejection.
- Preserved direct-WSL Ollama state paths and existing user credentials; the uninstaller understands the protected native-bridge artifact location and the legacy path.
- Refused to adopt or disable a Tailscale Serve HTTPS listener if any observed handler forwards to an unowned backend.
- Retained the 14.6.5 resource-policy/QMD memory correction, Matrix identities, Tailscale authentication, user overrides and all selected application service configurations.
- Live Windows native relay, NTFS ACL, Tailscale devices and LAN reachability have **not** been tested in this non-Windows execution environment; complete manual validation before deployment.

# Current v14.6.8 patch notes

## 14.6.8 second recurrence correction: CPU rebind and malformed relay JSON (2026-11-16)

- A further Option 1 audit proved the 32-MiB memory recovery was no longer the blocking error: the next failure was `replacement allocation exceeds permitted CPU envelope`. Canonical recreation restores previously donated **CPU as well as RAM**; the previous fix handled RAM only. QMD Indexer can return its verified 50m CPU donation to the 3600m envelope while preserving Ollama's verified 1400m active quota. CPU+RAM changes now share one durable pending journal, per-metric identity checks and rollback. The canonical Compose/ownership, per-service floors, user overrides and memory cgroup safety checks are unchanged.
- A failed-repair Windows relay recovery produced `Invalid JSON primitive: .` when reading its previous installer-owned JSON. The fallback now accepts only a pre-existing exact-owned task, retains the malformed file as a timestamped backup, rebuilds the **installer-owned** config from validated persisted ports and the bundled relay script, then tests the live local bridges. It never changes Tailscale ACLs or Serve ownership.
- Option 1 keeps an already-running, exactly owned, correctly configured and demonstrably listening Windows relay alive during Linux repair; an ambiguous or foreign listener does not qualify and falls back to the original safe port-reconciliation logic.
- Added 12-container combined +32-MiB/+50m, CPU-only, failing Docker update, interrupted transaction and independent-drift cases to the existing fixture; no schema or fixture-count change. Mock tests do not replace Windows/WSL end-to-end verification.

## 14.6.8 same-version recurrence patch: resource rebind and relay failure recovery (2026-11-16)

- Fixed the repeated 32-MiB replacement-budget failure by permitting canonical QMD replacements to return **at most their own verified previous donation**; all cgroup safety margins, locks, journals, rollbacks and service floors remain enforced.
- Added a verified-ownership-only Windows relay restoration attempt when any terminating repair error occurs after early port reconciliation. Keeps the original failure visible; does not remove or reset Tailscale Serve or touch unowned tasks.
- Added source-level regression cases for exact 12-service/32-MiB allocations, missing telemetry, rollback and crash recovery, and recovery path checks in the existing Tailscale fixture.
- Live Windows/WSL execution and CI remain separately required; the initial cause of the containers being stopped before repair was not established.


## v14.6.6 Hermes shared-gateway parked-profile compatibility (also affects 14.6.5 upgrades)

Hermes `hermes -p NAME gateway stop` writes a persistent `gateway.parked` marker. During fresh and resume setup, LatticeVale now tracks its own temporary stop operations for **every managed profile** and removes only those installer-owned markers before shared-gateway convergence. On existing 14.6.5/14.6.6 installations, parked managed non-standalone profiles without an ownership receipt are listed and require a one-time interactive approval; a user-origin park cannot safely be distinguished retrospectively. Explicit standalone and unrelated profiles are preserved. The shared gateway must still report the complete expected served-profile roster; the verifier has not been weakened. Normal startup does not silently unpark ambiguous historical state. This is an overwrite patch for 14.6.6 source bundles, not a version upgrade; the same failure can originate in 14.6.5 state.


**Portable CPU-priority and timer activation follow-up (same release version):**
The canonical CPU split now prioritizes the interactive Hermes agent and
CPU/Vulkan Ollama inference. Quotas scale with WSL logical CPU count and the
installed service/backend topology, retaining the bounded host/system/DirectML
envelopes. An image-only Hermes Compose override is checked by the installer
and runtime using the same effective model criteria, permitting normal timer
installation without changing user-owned Compose files. In-envelope CPU
redistribution continues despite CPU PSI from hard quota throttling; high
runqueue load protects the optional additional DirectML slice. The timer
operates at 25-second intervals with a 45-second cooldown and measures fresh
throttling over enough periods to exclude isolated wake-ups. Apply this ZIP
as a **direct overwrite** of files in the extracted v14.6.6 source tree;
previous same-version patches require no rollback. Use Option 1 Resume /
repair to activate the source changes. Live performance is unverified.


## v14.6.5 same-version public-installer patch

### 14.6.5 same-version QMD CPU embedding resource allocation correction

- The canonical shared resource planner now assigns each enabled QMD role a 1024 MiB minimum: both QMD MCP/search and the background indexer. On a reported 12 GiB WSL host the previous 304 MiB indexer cgroup repeatedly killed default CPU embedding during model initialization; a successful Markdown update did not mean its ten pending vectors had been generated.
- Both floors are included in the existing conserved aggregate Docker memory budget. If a service selection cannot fit, policy generation fails explicitly rather than stealing from the Ollama model floor, Hermes or the host reserve. The resource calculator, canonical verifier, generated Compose overlay, live-limit audit, and automatic repair consume the same planner. Same-version Resume / repair detects stale service allocations and reconciles containers when policy changes.
- No policy/schema/version increment, automatic hardware tuning, user override overwrite, new package refresh, credential change, vault reset, or Tailscale authentication modification. QMD errors still need a real post-repair embedding retry to prove success.

### 14.6.5 same-version recovery-state and OOM-observability correction

- Windows integration outcomes are transported as UTF-8/base64 JSON to the existing WSL user context. The state writer reads and preserves existing Linux checkpoints, atomically replaces only the verified `windows` snapshot, and confirms it by reading the saved JSON. Unreadable existing state is not reset or overwritten.
- The optional Windows installer event-log append is no longer allowed to misclassify a successfully saved Windows state as failed. Distinct bounded `STATE_WRITE_ERROR` and `EVENT_LOG_WARNING` diagnostics replace the previous uninformative warning.
- A running container's Docker `OOMKilled` flag is historical evidence **within that running container lifecycle**, not a timestamp or measurement of ongoing pressure. Resume/repair retains valid resource ceilings, warns explicitly when the OOM signal remains, and does not restart containers merely to erase the flag. Post-repair audit must be used to evaluate unresolved OOM findings; no automatic RAM increase or schema bump is introduced.
- Includes execution-based deterministic Windows-state tests and OOM reporting fixtures. Existing Tailscale authentication, Serve mappings, gateway lifecycle, Matrix identity, profiles, data and user-owned configuration are not changed.


- Keeps release identity **14.6.5** and schema 24; no data-layout, provider, Matrix identity, credential, or user-owned configuration migration is introduced.
- Makes `run_stage` checkpoint/adoption probes quiet. A failed speculative verifier now means only that the stage must run; authoritative post-stage verification still emits diagnostics and fails the installer normally. This prevents an intentionally stopped or still-settling Hermes API from printing a misleading `Reconcile verification failed` line before reconciliation starts.
- Gives the installer reconciliation path the same bounded shared-gateway settle behavior already used by normal stack start: six two-second attempts before deciding migration is necessary, then fifteen two-second attempts after migration before declaring live convergence failed. Exact s6 PID, fresh heartbeat, complete managed `served_profiles`, stable PID, and route-specific Matrix adapter checks remain authoritative.
- Classifies upstream Hermes migration exit `124` as the command's 90-second safety timeout and explains the bounded live-convergence fallback. Timeout/nonzero status is never accepted by itself; repair/start continue only if strict live convergence succeeds afterward.
- Corrects current resource-policy diagnostics to call `MATRIX_PROFILE_GATEWAYS` a secondary Matrix **profile workload** signal rather than implying that every Matrix-enabled profile owns a resident gateway process. The persisted compatibility key and policy fingerprint schema remain unchanged.
- Extends the existing 148-fixture gateway regression without changing fixture count.
- Clears the longer APT activity-indicator line before printing completion so Windows/PowerShell log capture no longer leaves a stray `indicator)` suffix after successful package-index refresh.


### 14.6.5 corrective patch — shared-gateway idempotency and audit

The default Hermes host's nested `gateway.multiplex_profiles: true` is now treated as the valid post-migration steady state instead of a repair condition. Integration verification accepts that exact default setting while still rejecting top-level, worker-profile, disabled, malformed, and worker environment overrides. Resume/repair and normal startup prove the live default s6 PID, fresh `gateway_state.json`, complete managed non-standalone `served_profiles`, stable PID, and the expected Matrix adapter connection before treating a route as healthy; a stale/missing marker cannot substitute for that proof. A healthy connected default gateway is preserved without an unnecessary restart, while a disconnected adapter triggers the bounded recycle path only after Synapse is proven reachable. Shared named profiles require their namespaced `<profile>:matrix` adapter on the host gateway; explicit `gateway.standalone: true` profiles retain their own exact s6 gateway and `matrix` adapter. Matrix-profile audit reports those topologies distinctly. Existing profile data—including profile directories and a user-created skills symlink—is not recreated by same-version repair. The patch also retains the post-release QMD host-bind/allowed-host correction already present in current v14.6.6 source.

The v14.6.5 release retains the v14.6.3 Matrix, Tailscale, and gateway behavior. Its gateway migration recovery accepts a nonzero Hermes migration result only when the live default s6 slot is up, the supervisor and Hermes state PIDs match, the state heartbeat is fresh, and all installer-managed non-standalone profiles are served. The Windows installer validates and stages the verifier into its private WSL bundle; bootstrap then installs it in the runtime stack directory and checks it with the other installer-owned files. Invalid or incomplete state remains a failure with a specific diagnostic. Verified convergence avoids another restart and leaves Hermes migration state intact. The v14.6.5 patch also recognizes Hermes' enabled default-profile multiplexer setting as healthy during the read-only topology audit, while retaining findings for misplaced top-level keys, managed worker-profile overrides, disabled or unrecognized values, and explicit standalone-profile checks. The v14.6.5 deterministic contract was 148 fixtures across six shards; the v14.6.6 release contract is 150 fixtures. A same-version release-package correction also updates the stale upstream-channel fixture to validate the expanded staged-file set; this has no installer/runtime effect.

Historical v14.6.3 patch notes follow.


The v14.6.3 package added database/archive progress for the pre-install backup and asks whether to skip it for the current repair/migration run (backup remains the default). Managed-stack repair/update asks separately whether to skip APT package-index refresh for that run; targeted package installation is retained. Routine repairs with adequate WSL root free space skip unnecessary cache purging and stale-staging scans; low-space repairs retain that recovery path with visible progress. Option 7 streams its helper output and progress and explains its Ubuntu/Docker storage boundary: it does not compact the Windows-side WSL VHDX. Tailscale setup validates the local service route without a second-device page challenge and adopts exact matching Serve rules without restarting them.

## v14.6.3 patch — Matrix identity and gateway multiplexer (historical)

The v14.6.3 patch separated Matrix identity domains, Element homeserver URLs, and Tailscale hostnames while preserving existing Synapse state. Installer-managed Hermes profiles moved to the shared gateway multiplexer, and explicit user-owned standalone choices remained intact. The 14.6.5 release adds the live-state recovery checks for a migration command that reports failure after convergence.

Matrix identity domains, Element homeserver URLs, and Tailscale hostnames are persisted separately. Fresh remote-capable Matrix installs use a resolved Tailscale hostname before creating accounts; existing Synapse `server_name` values and Matrix state remain authoritative. Legacy `hermes.local` deployments keep their reachable Tailscale URL and receive `MANUAL_HOMESERVER_REQUIRED` guidance because `.local` IDs cannot use remote autodiscovery.

The installer no longer asks users to open a temporary challenge page on a second device. It checks the Windows Tailscale prerequisites, local relay, Serve listener, and Matrix client API, then displays the configured service URL for any permitted tailnet device. Matching Matrix or Dashboard Serve routes are retained without stop/recreate operations. Installer-managed Hermes profiles use the upstream shared gateway multiplexer after profile provisioning. LatticeVale records temporary standalone flags and restores only those flags; a preexisting `gateway.standalone: true` choice remains standalone. Stack start and Resume / repair retry the migration for managed profiles. Schema 24 remains compatible. The deterministic contract advances to the complete package's updated regression set.

## v14.6.3 — interim multi-device validation design (superseded in this test build)

An interim v14.6.3 implementation added a temporary page challenge and per-device counters. This test build removes that installer step: it validates the service path locally, avoids changing the selected HTTPS listener for a challenge, and lets permitted tailnet devices connect using the displayed Matrix URL. Existing schema-24 validation metadata is tolerated; the current installer writes remote page validation as `NOT_RUN`.

The accidental user-facing Matrix relay-session ceiling is removed. Schema 24 remains readable so interim v14.6.3 installations are not rejected, but any saved `tailscaleMatrixMaxConnections` value is ignored and no longer written. Matrix and Dashboard retain fixed independent internal relay gates. The unattended-upgrades feature remains removed from current behavior/documentation, with only ownership-proven legacy cleanup retained.

---

## v14.6.2 Patch — bootstrap staging correction

The original v14.6.2 source contained two consecutive `install -m 0644 ... \` command prefixes immediately before the `compatibility.conf` copy in `LatticeVale-Core/linux/bootstrap.sh`. Because the first prefix escaped its newline, Bash joined the commands and GNU `install` interpreted the final `compatibility.conf` path as a required directory destination.

The Patch removes the duplicate prefix and adds a dedicated regression for the exact staging stanza plus shell syntax. The Patch therefore has **146 deterministic fixtures**; the original v14.6.2 release entry below remains historical at 145. It does **not** change schemas, refresh policy revision 5, latest-supported upstream selection, database-major bounds, DirectML requirements, persistent data, profiles, Matrix identities, provider settings, or user-owned overrides.

If the original v14.6.2 installer already created a verified pre-update backup and then failed at this staging line, keep that data in place and rerun the Patch installer using Resume / repair or Update / repair.

---

> **v14.6.3 current-release update policy:** installer-managed application software now uses latest-supported stable upstream resolution when a managed refresh is due; Option 6 forces that refresh after the user chooses the per-run pre-update backup behavior (backup remains the normal choice). Explicit overrides remain preserved, stateful database/cache majors stay compatibility-bounded, and PyTorch/DirectML remains a qualified ABI envelope. Exact resolved artifacts are recorded in `data/latticevale/managed-upstreams.json`.


### v14.6.2 latest-supported managed upstreams
- Option 6 now forces latest-supported stable upstream resolution after the existing verified safety backup instead of reconverging application software to bundle-fixed pins.
- Due/revision-triggered Option 1 refreshes use the same resolver while ordinary same-version repair remains local-first between refresh windows.
- Stateful database majors and the PyTorch/DirectML ABI remain compatibility-bounded; explicit user overrides remain user-owned.
- Exact resolved image/source identity is recorded under `data/latticevale/managed-upstreams.json`.
- QMD stable/current releases are started with the upstream `--host 0.0.0.0` CLI; the obsolete v2.5.3 listener source patch is removed.
- The deterministic release contract advances from 144 to **145 fixtures** with a dedicated v14.6.2 latest-supported-upstream regression.


### v14.6.1 documentation/release-contract synchronization
- Synchronizes current-facing documentation with the qualified v14.6.1 state: 144 deterministic fixtures, v14.6.0 as the declared parent baseline, v14.6.1 as the current release, and the preservation-first eight-option migration/repair contract.
- Retains historical v14.6.0/v14.5.x release notes as historical lineage rather than rewriting their original fixture counts or architecture-attribution text.
- Regenerates `installer/SOURCE-SHA256SUMS.txt` after the final documentation changes so GitHub/PowerShell manifest verification matches the published source bytes.
- Same-version Resume / repair reconstructs a missing exact Hermes s6 gateway slot from preserved profile state through the upstream runtime registration API, then verifies and starts only that slot; no profile recreation or credential rewrite is used. Reconcile/final gateway checkpoint revisions advance to 5.

### v14.6.1 patch — canonical runtime-policy and DirectML repair convergence
- Resume / repair refreshes canonical hardware/backend-derived state before runtime-policy reconciliation even when `prepare_config` remains checkpoint-complete.
- Runtime-policy generation consumes canonical hardware CPU/RAM, canonical validation rejects CPU/RAM/hardware-fingerprint drift, and post-write verification emits classified expected/actual diagnostics.
- DirectML-only host-gateway failure is repaired independently from healthy Docker infrastructure, preventing unnecessary broad pull/build recovery while preserving `directmlFallbackPolicy=none` fail-closed behavior.
- DirectML `/health` no longer waits on the model-load lock, so long first-load inference cannot make a healthy gateway look dead to its supervisor.
- The DirectML supervisor confirms a live worker health miss before replacement, and installer repair uses bounded readiness after self-test instead of a one-shot health probe.
- Corrects the DirectML HTTP `Server` header to report the current 14.6.1 gateway version.
- Adds the dedicated v14.6.1 repair regression plus an eight-option cross-version baseline gate and raises the deterministic contract to 144 fixtures.

## v14.6.1 patch — stopped-stack Hermes API reconcile ordering

- Keeps the release identity at **14.6.1**.
- Fixes Resume / repair of a fully configured but stopped stack where `hermes-agent` and the Hermes CLI become available before the default gateway-owned API/Dashboard surfaces are ready.
- Removes the premature pre-gateway `Hermes-API`/Dashboard HTTP gate from `stage_reconcile`. The installer now reaches the exact default-gateway start/restart first, then uses the existing bounded `wait_hermes_gateway_surfaces` barrier as the authoritative API/Dashboard readiness check.
- This prevents a circular failure where repair aborted on `http://127.0.0.1:8642/health` before the lifecycle action that restores that endpoint could execute.


## v14.6.1 live Matrix/Tailscale repair convergence patch

- Fixes the Synapse post-restart readiness check using a nested `bash -lc` command whose quoting could be corrupted by the Windows/WSL process boundary, producing a false "Matrix endpoint did not become ready" result while Synapse was healthy. The installer now reads `MATRIX_HOST_PORT` and probes `/_matrix/client/versions` with direct argv calls.
- Fixes Tailscale Serve backend matching on Windows: the loopback IPv4 regex now correctly matches `127.0.0.1:<port>` instead of interpreting doubled backslashes literally. Existing correct Serve mappings are no longer misclassified as foreign/untracked.
- Preserves the original failure category during final reconciliation so a Matrix validation failure cannot be overwritten by the downstream bridge-metadata summary and mislabeled as `RELAY`.
- These fixes were derived from a real second-device PASS on cellular followed by a false local Matrix failure; version remains **14.6.1** and ordinary **Resume / repair installation** is sufficient.

## v14.6.1 true Tailscale remote-access validation repair

- Replaces the old same-host definition of Tailscale health with a layered contract: Windows client preflight, relay verification, deterministic Serve state, exact listener checks, direct-100.x HTTPS/TLS validation, Matrix client-path validation, and a second-device challenge.
- The installer normalizes only the Tailscale preferences required for the selected integration (`Shields Up` off; the Windows DNS preference is preserved and tested rather than rewritten) and refuses to override a system policy that explicitly blocks inbound traffic.
- Host-local MagicDNS is checked both through the Windows resolver and directly against Tailscale's MagicDNS resolver; a second device is still authoritative for real remote usability.
- Remote results are explicit: `PASS` requires the current run's second-device token, `PARTIAL` means local validation passed but the cross-device proof was skipped, and `FAIL` identifies DNS, transport, TLS, Serve, relay, or Matrix client-path failure.
- Existing matching installer-owned Serve mappings are rebuilt rather than adopted blindly; unrelated Serve listeners remain preserved and `tailscale serve reset` is still prohibited.
- Release identity remains **14.6.1** because 14.6.0 is already released.

## v14.6.1 Matrix/Tailscale client-discovery validation patch

- Stops ignoring `Set-SynapsePublicBaseUrl` failure when publishing Matrix through Windows Tailscale Serve.
- Validates the public Matrix versions endpoint, exact client well-known base URL, and login-flow endpoint before preserving the Serve mapping.
- Rolls the installer-owned Matrix Serve mapping and Synapse public base URL back when client-path validation fails.
- Leaves authentication ownership unchanged: no MAS deployment/migration, `server_name` change, or Matrix-ID rewrite is introduced by this patch.
- Retains schema 23, policy 13, managed-refresh revision 4, and 143 deterministic fixtures.

## v14.6.0 same-version schema-23 / policy-13 completion

- Adds durable `useGpuAcceleration` and the three-way `directmlFallbackPolicy`.
- Separates Ollama text-fallback and Honcho embedding roles.
- Changes DirectML generation from `torch.inference_mode()` to `torch.no_grad()` and makes fallback `none` strictly fail closed.
- Replaces independently oversized service CPU fractions with one conserved WSL-visible CPU envelope: about 10% system headroom, an additional about 25% DirectML host reserve when selected, and the remainder as the aggregate Docker ceiling.
- Adds schema-21/schema-22 migration coverage, 3,328 CPU/backend/topology property cases, runner process isolation, and the corrected v14.5.47 GPU-audit recovery file in repository patching.
- Corrects a fail-closed DirectML installer bug where `text_fallback_enabled` was referenced before being defined.
- Adds a process-local Transformers 4.46.3 Qwen2/Qwen2.5 DirectML mask compatibility shim using `torch.where`, avoiding known DirectML failures in the pinned causal-mask path without modifying the system Python install or upstream package files.
- Makes DirectML host-RAM budgeting continuously monotonic: about 30% of live WSL RAM, with a 2 GiB floor when the allocation can support it, an 8 GiB cap, and no 6 GiB/known-PC threshold. Impossible service/model combinations continue to fail closed.
- DirectML self-test HTTP failures now emit the curl error plus a bounded gateway-log tail before fallback/fail-closed handling.

## v14.6.0 same-version GPU portability / repair-convergence hardening

- DirectML capacity fallback now comes from canonical selected-adapter memory evidence instead of depending on `torch_directml.gpu_memory()` or one legacy DXDiag field. Windows DXDiag and the 64-bit display-driver registry are PNP-correlated; WMI/DWORD values are lower-bound only.
- Dedicated VRAM and shared/UMA memory are separate. UMA admission scales with current WSL RAM and the reported shared ceiling; no exact PC topology or GPU-name special case is used.
- A DirectML runtime/model failure records backend health and activates the existing Ollama fallback without changing resource-relevant backend identity. This prevents the observed end-of-repair `runtime-policy.json backend fingerprint is stale` abort after a safe fallback response.
- Read-only installer diagnostics stage the current 14.6 validator and Windows snapshot even when the installed stack is still 14.5.x/legacy architecture.
- The RX 6700 XT scenario is retained only as one regression example: DirectML eligibility follows WSL DirectML evidence; ROCm/Vulkan/CUDA/CPU remain independent capability routes.


## v14.6.0 — architecture consolidation

- Completes a full documentation synchronization for v14.6.0: current install/repair/GPU/resource/native-Ollama/security/support/testing/release/GitHub guidance now describes schema 23, policy v13, 142 fixtures, canonical adaptive resource ownership, and the single-root `Lattice-Vale/` archive contract; historical release notes remain explicitly historical.
- Canonicalizes Windows/WSL hardware inventory, backend capability/health/selection, and resource policy instead of allowing multiple layers to re-derive machine assumptions.
- Adds atomic, fingerprinted derived state under `data/latticevale/` and keeps durable user intent separate in schema-23 `install-options.json`.
- Preserves DirectML independence from Linux-native GPU enumeration, keeps CUDA/ROCm/Vulkan/native-Windows/CPU paths distinct, and prevents explicit adapter intent from silently drifting to another GPU.
- Moves options validation and host-memory-budget invariants into the shared architecture library so the installer cannot generate schema/policy state that a duplicate verifier rejects.
- Adds read-only architecture diagnostics, repair dependency reasoning, task-oriented docs, and a declarative release-content policy.


## v14.5.47 Patch 2 — Option 1 adaptive resource-policy verification fix

- A DirectML repair could correctly write its adaptive host reserve and then fail `repair_runtime_policy` because the verifier still calculated the pre-patch fixed-tier DirectML reserve. The historical test PC exposed the mismatch, but the fix and regression coverage operate over irregular WSL memory envelopes rather than reproducing one machine as a policy target.
- `resource_host_memory_budget()` is now the single Bash calculation used by both generation and verification. It accepts explicit RAM, resolved managed-Ollama acceleration, managed-Ollama-enabled state, and DirectML-selected state, so validation is independent of one vendor or machine.
- The verifier now validates all three persisted budget dimensions: total `RESERVE_MIB`, `DIRECTML_HOST_RESERVE_MIB`, and `BUDGET_MIB`. `state-audit.py` mirrors the same calculation so a future drift is reported as a repairable policy mismatch.
- DirectML remains a WSL-host `/dev/dxg` path and therefore does not require Linux-native GPU enumeration. Managed Ollama can independently resolve to NVIDIA CUDA, AMD/ROCm, Vulkan, or CPU. A system with a valid DirectML bridge and zero Linux-native GPU adapters is not itself a policy error.
- Safety floors are unchanged: extremely small WSL allocations still fail closed rather than shrinking DirectML host headroom merely to pass verification.
- Version remains **14.5.47**. Use the revised full release and rerun **Resume / repair installation**.

## v14.5.47 Patch 1 — Option 1 Resume / repair schema-validation fix

- The initial v14.5.47 Windows installer correctly advances managed `install-options.json` to schema 21, but the Linux `configure-stack.sh` validation block still allowed only schema 1-20. Option 1 could therefore reject the installer's own freshly normalized repair options before configuration continued.
- The validator now accepts schema 1-21 and `repairOriginSchema` 0-21 while still rejecting future schema 22+ fail-closed. No compatibility floor, migration semantics, GPU policy, checkpoint reset, distro identity, or persistent-data ownership rule is weakened.
- The current-release regression fixture executes the exact embedded validator against schema 21 and future-schema rejection cases, and older source-contract fixtures now assert the current bound instead of preserving the stale cap.
- This is a same-version source/package patch: `VERSION.txt` remains **14.5.47**. Replace the initial 14.5.47 release ZIP and rerun **Resume / repair installation**; uninstall/reinstall is not required.

## v14.5.47 — DirectML WSL GPU recovery / Vulkan fallback

- DirectML receives the saved Windows adapter name in the WSL D3D12 environment before `torch_directml` imports, reducing multi-GPU selection divergence while retaining exact runtime adapter validation.
- The installer captures selected-adapter dedicated VRAM from DXDiag. That value is a fallback only when the DirectML runtime cannot report usable dedicated memory; unknown VRAM remains a safe refusal.
- DirectML fallback markers now include a runtime fingerprint and automatically retry once after upgrade or a relevant WSL/GPU/runtime change instead of remaining permanently latched to a stale failure.
- `./directml-gateway.sh diagnose` and `tools/Audit-LatticeVale-Gpu.ps1` provide bounded read-only diagnosis for `/dev/dxg`, WSL bridge libraries, selected adapter/tensor execution, fallback markers, gateway health, and Docker host-gateway routing.
- Managed Ollama adds explicit Vulkan acceleration for existing WSL DRM render nodes. It uses the standard pinned image with `/dev/dri` + `OLLAMA_VULKAN=1`; Auto/forced handling still requires real `ollama ps` offload proof before GPU-sized assumptions are accepted.
- NVIDIA CUDA, AMD/ROCm, DirectML, native-Windows Ollama, and CPU fallback are preserved. LatticeVale does not install or replace Windows GPU drivers.
- Options schema is **21**, managed repair refresh revision is **3**, and regression coverage is **140 deterministic fixtures**.

## v14.5.46 — GPU-aware onboarding / selected-path prerequisite provisioning

### Same-version WSL stability correction

A same-version v14.5.46 repair can now resume directly at a later checkpoint without losing helper functions that were previously declared only while `prepare_config` executed. This fixes the observed `apply_honcho_timeout_policy: command not found` failure during the `integrations` stage.

DirectML is also treated as an additional WSL-host workload rather than inheriting CPU-Ollama's most aggressive <=12 GiB memory relaxation. The canonical policy retains 25% of WSL-visible RAM for host/kernel/DirectML work, bounded to 2-4 GiB, and the gateway admits model loading only while that host headroom is actually available. DirectML helper CPU threads use approximately half of WSL-visible CPUs (maximum four), and repeated hard worker startup failures back off and switch the gateway to its existing Ollama fallback path instead of repeatedly importing the failing DirectML runtime.

Persistent WSL server lifetime now writes both current WSL idle controls—`[general] instanceIdleTimeout=-1` and `[wsl2] vmIdleTimeout=-1`—only when the user selected that behavior. The installer still backs up `.wslconfig`, preserves unrelated settings, defers the global WSL restart until Linux repair work succeeds, and runs the existing 75-second persistence verification afterward.

- Detects recognized AMD/NVIDIA/Intel/Qualcomm Windows adapters and combines that with selected-distro WSL capability probes before recommending local inference.
- Recommends managed Ollama NVIDIA for verified WSL NVIDIA, managed Ollama ROCm only for real ROCm device exposure, DirectML for healthy cross-vendor DX12 fallback, or CPU-safe Ollama when no GPU path is verified.
- Reports whether DirectML base packages/venv and NVIDIA Container Toolkit are already reusable; installs missing installer-owned prerequisites only after that path is selected.
- Does not install/replace Windows GPU drivers, fabricate `/dev/kfd`, or treat a GPU vendor string as runtime proof.
- Regression coverage is **139 deterministic fixtures** with a dedicated v14.5.46 GPU-onboarding gate.

## v14.5.45 — PowerShell 7.6 generic-collection compatibility patch

- Fixes the LatticeVale-side compatibility trigger for PowerShell's `Argument types do not match` generic-list binder failure.
- Removes `New-Object System.Collections.Generic...` constructors from all PowerShell source, not only the DirectML/GPU inventory path.
- Uses direct `.NET ::new()` constructors in installer, uninstaller, WSL repair/reset tools, and Windows relay scripts.
- Uses explicit `.ToArray()` conversion for generic-list helper returns where appropriate.
- Users do **not** need to manually edit LatticeVale scripts or downgrade PowerShell.
- v14.5.44 DirectML preflight, Ollama fallback, universal Resume / repair migration, resource policy v11, and preservation rules remain unchanged.
- Regression coverage is **138 deterministic fixtures** with a dedicated v14.5.45 compatibility gate.

## v14.5.44 — DirectML WSL preflight false-negative patch

- DirectML no longer derives `/dev/dxg` availability from `Get-OllamaWslGpuPrerequisites`; it uses a dedicated direct WSL path probe.
- The installer runs read-only `test -e /dev/dxg` as the selected Linux user and retries as root after any miss/failure before reporting the bridge absent.
- D3D12/DXCore bridge files are checked separately so the installer can say "DXG present, libraries incomplete" instead of collapsing every problem into "DXG missing."
- A WSL command/probe failure is explicitly reported as inconclusive rather than as evidence that the GPU bridge is absent.
- Existing DirectML venvs receive a real tensor addition probe through `torch_directml.device()`; repair can rebuild/retry a failed environment while Ollama fallback remains available. Fresh installs remain selectable before the venv exists.
- The patch is hardware-generic across recognized DirectX 12 AMD/NVIDIA/Intel/Qualcomm adapters and contains no machine-specific exception.
- Regression coverage is **137 deterministic fixtures** with a dedicated v14.5.44 preflight gate.

## v14.5.43 — cumulative universal Resume / repair migration

- The full v14.5.43 installer can migrate any older **recognized installer-managed** LatticeVale stack directly through **Resume / repair installation**; users do not need to run intermediate LatticeVale releases first.
- Managed-stack ownership is still mandatory. Current metadata, the exact installer core-file trio plus retained historical finalization markers, or recoverable installer backup metadata must prove the stack. An arbitrary `~/hermes-stack` directory is not adopted by name.
- Repair compares saved `installerVersion` / installer-state metadata and options schema with the bundle. A stack last repaired by a newer release is rejected as a downgrade; unsupported future schemas fail closed. Historical/versionless recognized formats are migration candidates and normalize to options schema 20.
- Choosing Resume / repair for an older schema/version automatically enters a one-time cumulative migration: the bundle-owned pre-update helper creates a verified rollback backup **before** managed refresh, current installer-owned files are staged, declared managed package/image/source pins are refreshed, stale checkpoint revisions replay through their live verifiers, and the uncheckpointed policy-v11 reconciliation regenerates current CPU/RAM/GPU resource rules.
- Same-version Resume / repair remains local-first. A version/schema migration is the narrow new trigger; routine repair does not become an unconditional image/source rebuild. Migration provenance keys are excluded from checkpoint hashes so a completed migration does not trigger itself forever.
- Persistent Hermes profiles/provider settings, Matrix identities/rooms, Honcho databases/memories, QMD/SearXNG state, Ollama models, DirectML selections, vault/workspace content, saved recoverable installer choices, and user overrides remain preservation-first.
- Managed Ollama installations from before the acceleration field are normalized to explicit CPU during cumulative migration so policy v11 can safely own CPU/RAM ceilings without silently opting an old stack into GPU execution. GPU Auto/NVIDIA/AMD remains an explicit later component change.
- Regression coverage increases to **136 deterministic fixtures**; the new universal-repair fixture verifies historical marker recognition, downgrade/future-schema refusal, automatic migration refresh, mandatory safety backup ordering, legacy Ollama normalization, provenance-hash ephemerality, historical bootstrap repair recognition, and same-version local-first behavior.

## v14.5.42 — hardware-aware resource policy v11

### Canonical policy, diagnostics, and release integrity

The planner now freezes its completed CPU/RAM/GPU/model/tuning decision into a single canonical policy object. Compose generation and `.latticevale-resource-state` consume only that finalized object; state audit recomputes separate hardware and policy SHA-256 fingerprints and requires the secret-free `resource-policy-report.txt` to carry the same fingerprints. This closes the class of bug where a planner value can differ from the actual emitted container ceiling.

The regression entry point is deterministic and sharded: 01-core (1-25), 02-installer (26-50), 03-repair-update (51-75), 04-resource-policy (76-100), 05-gpu-directml (101-120), and 06-release (121-135). v14.5.42 required 135 PASS / 0 FAIL / 0 SKIP and rejects Python bytecode/cache/temp/editor artifacts before and after execution. Release qualification additionally requires exact v14.5.4 and reconstructed v14.5.2 patch round-trips and fresh ZIP/source-manifest equivalence.

- Adds WSL RAM/CPU profiles and lowers compact CPU-Ollama defaults to a 4096-token context and 4096 MiB provisional floor without overriding measured model requirements.
- Inventories per-GPU NVIDIA/AMD VRAM and fingerprints count/min/max/aggregate capacity so multi-GPU and hardware-change repair are topology-aware.
- Coordinates managed Ollama with same-vendor DirectML through per-GPU `OLLAMA_GPU_OVERHEAD` and a policy-selected DirectML VRAM percentage; heterogeneous GPU sets no longer rely on aggregate VRAM alone.
- Uses the smaller RAM/usable-VRAM recommendation for automatic Ollama context and lower CPU quota for GPU-backed inference.
- Proves GPU offload with bounded `ollama ps` after model load. Auto can safely persist a CPU fallback fingerprint; a forced GPU mode that executes on CPU is rejected.
- DirectML honors low policy-selected percentages instead of clamping them upward; admission fails below its 1 GiB safe envelope rather than exceeding the requested percentage.
- Native Windows Ollama remains user-owned. LatticeVale documents conservative settings but does not silently write its global runtime variables.

## v14.5.4 — DirectML VRAM safety + 16 GB-class memory efficiency

- DirectML is admitted only after dedicated VRAM is measurable and a 75%-of-VRAM safety budget can hold exact fp16 parameter bytes, conservative runtime/activation reserve, and the estimated KV cache. Context is reduced automatically before refusal; unsafe/unknown shapes fall back to Ollama without GPU placement.
- DirectML model loading now uses the low-CPU-memory Transformers path to avoid the former two-copy loading peak.
- Resource policy v10 merges DirectML host headroom with the existing WSL reserve instead of adding it, and uses a lower-memory supporting-service profile on <=12 GiB WSL allocations while retaining Hermes' 1024 MiB baseline.
- Managed Ollama in DirectML mode uses 4096 fallback context and `0s` keep-alive so fallback/embedding models leave memory immediately. Actual downloaded model sizes remain authoritative and can still raise the floor or fail safely.

## v14.5.3 — experimental DirectML hybrid local-AI backend

- Adds an explicitly selected PyTorch DirectML text path for WSL2. Hermes and Honcho text generation share one WSL-host gateway; Honcho embeddings remain on Ollama.
- Keeps Ollama as automatic fallback, preserving managed/native-Windows backend selection and existing model state. Existing installs stay on Ollama unless DirectML is selected.
- Uses an isolated pinned DirectML environment, a real tensor/device probe, serial inference, bounded context/output, idle unload, and a dedicated WSL-host RAM reserve outside Docker's policy-v9 budget.
- Integrates the gateway into repair/start/restart/update/autostart/audit/backup/uninstall and exposes it only through Docker's WSL host-gateway route rather than a LAN listener.
- DirectML is experimental/legacy upstream technology; unsupported model/operator combinations degrade to Ollama instead of invalidating the whole stack.

## v14.5.2 — cleanup / reclaim disk space maintenance release

- Adds an explicit **Cleanup / reclaim disk space** seventh existing-stack installer choice. Existing Options 1–6 retain their prior behavior.
- Cleanup presents a multi-select menu plus final confirmation and exits after maintenance instead of continuing into install/repair/update stages.
- Safe scopes are exact-metadata Option 6 pre-update backups, stale root-owned installer/audit staging, APT download cache, Docker dangling images, Docker dangling default-builder cache, and WSL root TRIM.
- The bundle-owned cleanup helper fail-closes unless current managed-state files validate. Backup cleanup additionally requires the exact LatticeVale backup header, strict `pre-update-<UTC>-<pid>` directory shape, and matching current-stack metadata.
- Docker cleanup deliberately avoids `-a`/`--all`, `docker system prune`, container/network/volume pruning, and any direct deletion under Docker storage. Tagged images are preserved even when no current container references them, covering freshly built LatticeVale tags awaiting recreation.
- Persistent Hermes/Matrix/Honcho/QMD/Ollama state, databases, configured models, vault/workspace files, credentials, user-created/unverified backups, and the WSL VHDX are out of scope.
- A recognized low-space managed stack can reach Verify or Cleanup below the ordinary repair floor; existing mutating modes stay gated and fresh/unrecognized stacks retain the full fresh-install storage requirements.


## v14.5.1 — adaptive resource policy v9 / model-aware Ollama + adaptive Honcho timeout

- Keeps the public release version at v14.5.1 while advancing the internal adaptive resource fingerprint to `POLICY_VERSION=9`.
- Managed Ollama sizing is model-aware when the local manifest store is measurable: LatticeVale fingerprints the selected text-model artifact, Honcho embedding-model artifact, persisted `OLLAMA_CONTEXT_LENGTH`, and the derived Ollama viability floor. Because `OLLAMA_MAX_LOADED_MODELS=1`, text and embedding artifacts are treated as alternative resident models rather than summed blindly.
- Clean installs may begin with the proven 4608 MiB CPU provisional floor before model download. Immediately after selected models are pulled, LatticeVale recalculates policy v9 and reconciles the Ollama container before embedding/inference verification. Large model selections that cannot fit with the enabled services fail safely instead of receiving undersized hard ceilings.
- CPU-backed managed Ollama on >6-12 GiB WSL allocations uses a bounded 10% non-container reserve; other reserve bands remain feature-aware. User `compose.override.yaml` is still the final authoritative layer.
- The root/Windows startup helper and `manage.sh start` delegate to the same policy-v9 verifier. Refresh is a no-op when hardware, topology, model artifacts, context, and policy fingerprint are already current.
- Self-hosted Honcho receives a hardware/backend-aware request timeout through the supported root `timeout` field. LatticeVale records ownership in a private sidecar and updates only values it previously owned; an explicit user `timeout`/`requestTimeout` remains untouched.
- `./manage.sh status` samples cgroup `memory.events` twice and reports **delta/rate** pressure. A nonzero lifetime `memory.max` count with no new events is labeled historical rather than treated as current pressure; new `oom`/`oom_kill` events remain actionable.


## Adaptive memory and delayed-gateway repair hardening

- Resource policy v9 keeps the audited Hermes/Honcho/Ollama balance, adds service- and profile-topology-aware minimum viability, verifies effective Compose CPU/RAM ceilings against Docker live `HostConfig.Memory` and `HostConfig.NanoCpus`, and makes generated startup helpers evaluate current hardware/topology at runtime.
- A selected running container with `OOMKilled=true` is a repairable runtime-policy degradation; clean install and Resume / repair both have to converge the actual live cgroup limit, not just rewrite YAML/state.
- A real v14.5.1 Resume / repair exposed a separate lifecycle race: the exact default gateway could take longer than the old 20-second s6 readiness window, causing `reconcile` to be marked broken even though the API and full stack became healthy shortly afterward.
- Exact default/profile gateway readiness is now bounded at 60 seconds, transient s6 inspection failures are treated as startup noise rather than immediate fatal errors, two consecutive `up` observations are required, and one exact proven service-slot `s6-svc -U` recovery is allowed before failure. No profile recreation, process-name kill, or unrelated container restart is introduced.
- The exact gateway log helper now uses a safe fixed `printf` format, preventing `/bin/sh` from parsing a leading `---` diagnostic string as an option.
- `./manage.sh audit` remains an instantaneous snapshot and may legitimately report `STARTING`; `./manage.sh verify 300` is the bounded wait-for-health command. A transient `STARTING` snapshot is not itself a repair failure when the bounded verifier converges.

### v14.4.85 existing-stack menu audit

Options 2, 4, and 5 were audited after Options 1, 3, and 6 were validated on a real existing installation. Change-components now deactivates Matrix runtime credentials/gateways without erasing protected profile Matrix intent, forces provider selection when leaving installer-owned Ollama, and disables only dependent LatticeVale Tailscale exposure made impossible by a selected component change. Provider/profile reconfiguration explicitly retains the saved Local AI policy. Advanced Matrix identity rebuild is rejected while Matrix is disabled, preserves/reuses the existing human admin and all secondary-profile identities/rooms, and uses a resumable backup/bootstrap/retire transaction with a fresh replacement default-bot device/crypto store.

# Historical v14.4.x patch notes

## v14.4.85 — startup-aware reconcile, post-gateway readiness, and maintenance reliability

- Fixes Option 6 safety backup on real container-owned data: the bundle-owned helper now runs as WSL root only for the backup transaction, so restricted files such as `data/ollama/id_ed25519` can be archived, then returns the completed backup ownership to the selected Linux user. Normal Compose stop/start progress is suppressed unless a lifecycle command actually fails.
- Promotes the accumulated pre-release reliability candidate into the versioned v14.4.85 release and fixes the repair/fresh-install reconcile validation races found during validation.
- Waits boundedly for managed Ollama health instead of treating Docker's normal `starting` health state as terminal failure.
- Rechecks Matrix from both the WSL host and inside `hermes-agent`, including `synapse:8008` Docker DNS/API reachability.
- Reports the exact failed reconcile component instead of only a generic live-verification failure.
- Fixes the exact `Reconcile verification failed: Hermes API health endpoint is not ready.` ordering failure: API/Dashboard readiness is now checked after the final default-gateway lifecycle mutation, not only before it.
- Applies the post-gateway API/Dashboard readiness barrier in both `reconcile` and the later `kanban_gateway` stage so the second gateway reload cannot recreate the race.
- Uses exact s6-scoped default-gateway fallback instead of silently ignoring a failed gateway restart.
- Applies the same post-gateway readiness barrier to normal Start/Restart/Update commands.
- Sets public `VERSION.txt` to `14.4.85`; internal `reconcile` and `kanban_gateway` checkpoint revisions remain 4 so existing v14.4.84 installs replay the complete corrected lifecycle during Resume / repair. Fresh installs record revision 4 immediately.

## v14.4.84 Patch 1 — Matrix gateway startup/readiness repair

- Keeps the public version at **14.4.84**; this is a same-version patch for users who already released/installed the initial v14.4.84 bundle.
- Fixes a stack Start/Restart/Update race where Hermes gateways could launch before Synapse and Docker DNS were reachable from inside `hermes-agent`. The gateway process could remain alive while Matrix initialization failed, causing Element communication loss even though `matrix-profile:<name>` appeared running.
- Matrix-enabled `manage.sh start` now brings Synapse to host readiness before the full stack, verifies the Matrix Client-Server API from inside `hermes-agent`, and then reconciles the default plus selected named-profile gateways. Already-running gateway services are restarted against the proven backend instead of being accepted solely because s6 reports them up.
- Fresh install and Resume / repair final reconciliation apply the same host-readiness -> in-container-readiness -> gateway-recycle ordering.
- Patch 1 advances only the internal `reconcile` and `kanban_gateway` checkpoint revisions so a same-version Resume / repair cannot skip the new reconnect logic on an existing initial-v14.4.84 installation.
- `state-audit.py` now probes `synapse:8008` from inside `hermes-agent`; a running gateway process is no longer sufficient for a RUNNING Matrix profile when the container cannot resolve/reach Synapse.
- Existing v14.4.84 installs should run the **Patch 1 full release** and choose **Resume / repair installation**. The installer always refreshes installer-owned `manage.sh`, `configure-stack.sh`, and `state-audit.py` on a mutating repair run, so no version-number bump is required for this source patch.

## v14.4.84 — WSL targeted-termination lifecycle repair

- Fixes both installer-created lifecycle shortcuts to launch `./manage.sh start|stop` directly with WSL `--cd <stack>`; the previous nested `bash -lc` positional-argument wrapper could return exit 127 and never reach the managed stack.
- Fixes the installer-created **Shut Down LatticeVale** shortcut so it no longer runs `wsl.exe --terminate <distro>` after `manage.sh stop`. On affected WSL 2.7.x/Windows 26200 systems, targeted termination can reproduce `Wsl/Service/E_UNEXPECTED` while the distro remains `Running`, with `UtilAcceptVsock ... accept4 failed 110` in the prior WSL boot journal.
- The shutdown shortcut now means **stop the managed LatticeVale stack**. It intentionally leaves the distro running and issues neither targeted `wsl --terminate` nor global `wsl --shutdown`.
- Mutating existing-stack repair detects the exact installer-owned legacy shortcut helper containing targeted termination. It cleanly stops the managed stack, obtains global-shutdown consent when unrelated WSL distros are running, executes `wsl --shutdown`, restarts `WslService`, waits for the same registered distro to accept a fresh session, and then continues normal repair so shortcut reconciliation installs the corrected helper/config.
- The WSL host launch-recovery helper now also restarts `WslService` after its clean global shutdown when elevation is available.
- The migration does not unregister/import/move/convert/recreate a distro, touch its VHDX, automatically restart HNS/vmcompute, or change `.wslconfig` networking. Existing explicit mirrored→NAT fallback remains a separate persistent-E_UNEXPECTED compatibility action.
- Shortcut config schema advances 2→4; repair treats any older/broken helper contract as drift and rewrites it.
- Fresh installs that select Windows shortcuts receive the same schema-4 direct WSL `--cd` helper immediately during normal final shortcut reconciliation; the fix is not repair-only.
- New installs must install the full v14.4.84 release directly; do not install v14.4.83 first and layer this patch over the live stack. Existing installs should run the full v14.4.84 release and choose **Resume / repair installation** first.


## v14.4.83 Patch 2 — canonical public launcher names

Patch 2 corrects the public release interface so the documented install/uninstall commands point to real, manifest-covered files named `installer/Install-LatticeVale.ps1` and `installer/Uninstall-LatticeVale.ps1`. Those launchers retain the same source-manifest verification and core invocation behavior as the already-tested v14.4.83 wrappers. The previous lowercase `installer/install.ps1` and `installer/uninstall.ps1` files remain included as backward-compatible entry points so scripts or automation written against v14.4.1-v14.4.83 are not broken.

Current operational documentation, clean-host recognition, WSL-host repair guidance, release-layout regression coverage, and CI now treat the capitalized descriptive filenames as the primary public commands. `installer/verify-release.ps1` remains unchanged. No clean-install, Resume / repair, resource-policy, Redis/Valkey, Ubuntu Pro migration, Docker, Hermes, networking, model, or persistent-data behavior changes in Patch 2.

## v14.4.83 resource/runtime reliability patch

The broad WSL warning/error audit showed two LatticeVale-owned runtime issues: managed Ollama was repeatedly cgroup-OOM-killed at the generated ~2.9 GiB ceiling on a roughly 10 GiB WSL VM, and both Honcho Redis and SearXNG Valkey repeatedly warned that Linux memory overcommit was disabled. The same audit also showed a noisy `wsl-pro.service` bridge even though Ubuntu Pro for WSL was not part of the desired LatticeVale configuration.

### Adaptive policy v4

Policy v4 preserves the v14.4.3-v14.4.6 aggregate budget/reserve model and existing service minima/caps. When managed Ollama is selected, the planner now computes its preferred minimum from the budget remaining after all other enabled-service minima, with a bounded target between 2048 and 4096 MiB and a 256 MiB margin. On the observed full-stack ~10 GiB WSL allocation this yields a 4096 MiB Ollama floor instead of the previous ~2944 MiB ceiling, while the aggregate generated limits still remain inside the same container budget. Constrained hosts continue through the existing proportional scaling path rather than consuming the WSL/kernel/Docker reserve.

`POLICY_VERSION=4` is enforced by clean generation, the uncheckpointed Resume / repair verifier, `manage.sh` start/restart refresh, the root stack-start helper, and `state-audit.py`. Existing adaptive policy-v3 installations therefore converge automatically without a version-only managed image/source refresh.

### Redis / Valkey overcommit prerequisite

When either SearXNG/Valkey or Honcho/Redis is selected, the root bootstrap idempotently writes `/etc/sysctl.d/99-latticevale-redis-valkey.conf` containing `vm.overcommit_memory = 1`, applies the effective value, and fails the root prerequisite stage if the value cannot be verified. The read-only state audit reports a repairable policy issue when an enabled Redis/Valkey workload sees a different effective value. If those workloads are later disabled, LatticeVale does not force-reset the kernel setting or delete external sysctl state because another application may also depend on it.

### Ubuntu Pro option removal

The current LatticeVale installer no longer prompts for Ubuntu Pro, stores an `ubuntuPro` option, installs `Canonical.UbuntuProforWSL`, or audits that Windows add-on. Current documentation and tests no longer present Ubuntu Pro as a LatticeVale option. The migration is intentionally non-destructive: pre-existing Ubuntu Pro packages, attachments, tokens, services, or externally managed state are not purged or detached.

### Post-install command correction

The installer and root README now include the selected Linux user in Windows `wsl` commands and resolve the stack from that account's `$HOME`. This avoids running `manage.sh` against the wrong home directory when the selected LatticeVale account is not the distro's default user.

# Current v14.5.x and consolidated patch notes

## v14.5.1 — adaptive resource policy v9 / CPU+RAM/topology/OOM-aware health

### Why this patch exists

A comprehensive audit of a real v14.5.0 full stack with about 9.7 GiB visible WSL RAM found that the policy-v4 allocator was internally consistent but operationally wrong for a multi-process Hermes workload. The 25% host reserve plus a protected ~4 GiB managed-Ollama floor left only enough aggregate budget for Hermes to receive **544 MiB** and Honcho API **400 MiB**. Docker/kernel evidence showed repeated Hermes cgroup OOM kills while WSL itself still had several GiB available.

### Policy v9

Policy v9 preserves the single aggregate managed-container budget and does not write host-wide WSL memory settings. It changes only the distribution/headroom policy:

- <=6 GiB WSL RAM retains the conservative 30% non-container reserve;
- <=6 GiB keeps 30%; CPU-backed managed Ollama on >6-12 GiB uses a 10% reserve; other >6-24 GiB shapes use 20%; >24 GiB remains 15%, with the existing bounded reserve floor/cap;
- Hermes preferred minimum increases 512 -> **1024 MiB** and its water-fill weight increases 5 -> **8**;
- Honcho API preferred minimum increases 384 -> **512 MiB** and weight 3 -> **4**;
- Honcho deriver remains 384 MiB;
- CPU-backed managed Ollama now has a **4608 MiB provisional floor** before model artifacts are measurable, then a model/context-aware floor after download. This follows a measured v6 run where the 4128 MiB hard ceiling sat near 98% utilization and recorded >15,000 cgroup `memory.max` events without an OOM; GPU-backed Ollama retains the lower protected-floor logic;
- selected-service minima are now hard viability requirements: lighter configurations remain valid on smaller systems, but a service set that cannot meet its minima is rejected instead of proportionally compressed; the sum of generated ceilings remains <= the managed container budget;
- user `compose.override.yaml` remains the final override layer.

For the audited ~9946 MiB full-stack CPU-backed shape, policy v9 yields about a 1491 MiB non-container reserve and 8455 MiB managed budget, with approximately Hermes 1040 MiB, Ollama 4640 MiB, Honcho API 528 MiB, and Honcho deriver 400 MiB. That common topology remains unchanged. For public multi-profile installs, the Hermes minimum starts at 1024 MiB for the default gateway plus up to one secondary Matrix gateway and Kanban concurrency up to 3, then adds 192 MiB per additional persistent secondary Matrix gateway and 96 MiB per Kanban slot above 3, capped at 4096 MiB; Hermes CPU ceilings can rise from the normal ~75% toward 100% under that additional pressure. The resulting Ollama hard-limit headroom is intentionally larger than the observed ~3.97 GiB steady working set.


### CPU and low-memory hardening

Policy v9 keeps the existing WSL-visible CPU scaling formula rather than inventing host-specific core identities: Hermes receives about 75% of available processors, managed Ollama can use all available processors, medium services about 50%, and light stores about 25%, with a one-CPU minimum. These are CFS CPU-time ceilings, not pinned cores or reservations. The generated CPU values are persisted in `.latticevale-resource-state`, and clean/repair/start reconciliation now verifies effective Compose `cpus` against Docker `HostConfig.NanoCpus` just as memory is verified against `HostConfig.Memory`. A stale live CPU quota therefore cannot survive a WSL processor-allocation change behind a current fingerprint.

The old constrained-memory proportional fallback could make a full selected stack appear valid at very small WSL allocations while emitting implausible ceilings (for example, only a few hundred MiB for Hermes). Policy v9 calculates the minimum from the enabled service set and refuses to generate adaptive hard limits when that minimum cannot fit inside the post-reserve budget. This is intentionally service-aware: a lighter Hermes-only configuration can fit on a smaller WSL VM, while a full managed-Ollama/Matrix/SearXNG/QMD/Honcho stack requires substantially more RAM. The error tells the user to increase WSL-visible RAM, deselect components, use native-Windows Ollama where appropriate, or disable adaptive container ceilings.

### OOM-aware health

Docker may keep `hermes-agent` running after the kernel OOM-kills one or more child agent/worker processes. HTTP/API probes can recover quickly, so v14.5.0 could report `HEALTHY` while the same running container was repeatedly exhausting its memory cgroup. v14.5.1 checks the current Docker lifecycle state for every selected managed container. A running container with `OOMKilled=true` makes `runtimePolicy` PARTIAL; normal audit/verify therefore requests repair, and the read-only planner reports the same drift instead of `NO REPAIR WORK DETECTED`.

### Upgrade behavior

`POLICY_VERSION=9` is enforced by the existing `configure-stack.sh`, `manage.sh` start/restart refresh, root startup helper, and `state-audit.py` fingerprint checks. The fingerprint also records Matrix-enabled secondary gateway count, Kanban concurrency, and the derived Hermes minimum; the generated root startup helper computes those values and current WSL CPU/RAM at helper runtime rather than freezing them when bootstrap writes the helper. Existing policy-v4/v5/v6/v7/v8 installs therefore migrate directly on the next full v14.5.1 Resume / repair (recommended) or existing resource-refresh path. The final v14.5.1 build also persists each generated service CPU and memory ceiling in `.latticevale-resource-state` and verifies effective Compose CPU/RAM ceilings against Docker's live `HostConfig.Memory` and `HostConfig.NanoCpus` during reconciliation. This prevents a repair from rewriting current policy files while leaving a pre-existing 544 MiB Hermes container unchanged behind a healthy checkpoint. Clean installs receive the same live-limit verification after first container creation. No checkpoint/migration-engine replacement, WSL distro change, Docker volume deletion, provider/profile rewrite, Matrix identity rotation, or global `.wslconfig` memory ownership is introduced.

## v14.5.0 — read-only planning foundation

### Scope

v14.5.0 intentionally starts the architectural cleanup with **read-only surfaces only**. It does not port the proven Bash reconciliation engine into Python, does not replace checkpoint revisions, and does not create a new write-authority configuration file.

### Repair planning

`./manage.sh repair --plan` (also `./manage.sh plan`) reads installer options/state, shared checkpoint revision metadata, and the existing state audit. It reports likely replay/verification work, live component drift, user-owned Compose override presence, and any explicit Matrix identity rebuild request. The planner itself never writes files and cannot apply a repair.

### Configuration/state ownership

`install-options.json` remains the installer-choice source; `.env` and generated service files remain derived; `compose.override.yaml` remains opaque/user-owned and applied after generated policy; `.installer-state.json` remains advisory history. The new Python reader is a consumer of those sources, not their replacement.

### Checkpoint compatibility

`checkpoint-metadata.json` records the same stage revisions/descriptions already used by `configure-stack.sh` for read-only tooling. The mutating `checkpoint_revision()` table remains hardcoded exactly as before; regression coverage verifies the metadata mirror matches it, so deleting or editing the metadata cannot change repair behavior.

### Free/local audit and CI

`./manage.sh audit-free` distinguishes a current installer-declared local Ollama default path from a user-selected external provider, reports managed Ollama as the WSL-native baseline while classifying Windows-native Ollama as an optional host integration, and labels Tailscale/Obsidian as optional external/proprietary integrations rather than required core dependencies. CI fixture execution is now auto-discovered by `tests/run-regressions.py`; the existing Windows PowerShell parse/source-manifest job remains in place.

`CHANGELOG.md` is the canonical version history. This file preserves the more detailed implementation, audit, migration, and compatibility notes that were previously split across many one-off v14.x patch-note files. Historical v13 notes remain under `legacy-patch-notes/`.

## v14.4.82 WSL recovery return-value patch

The v14.4.81 helper wrapper invoked a child PowerShell process directly and then returned `$LASTEXITCODE`. In PowerShell, success-stream output emitted by the child process also becomes output from the wrapper function. Because the helper prints diagnostics, the caller's `$exitCode` variable could therefore contain diagnostic strings plus the final integer `0` rather than one scalar integer. The recovery itself could succeed, but the caller would miss `if ($exitCode -eq 0)` and fall through to the generic no-eligible-distro failure.

v14.4.82 pipes the child helper's normal output to `Out-Host`, captures `$LASTEXITCODE` immediately afterward, and returns only that integer. The helper remains fully visible to the operator, while success now enters the existing post-recovery distro re-probe. The WSL recovery order, NAT fallback conditions, ownership rules, and 50 GiB fresh / 10 GiB managed-repair storage thresholds are unchanged.

## v14.4.81 WSL launch-recovery patch — bounded `E_UNEXPECTED` recovery

### Problem

On some current Windows/Store-WSL systems, `wsl --list` and registration metadata remain available while launching an otherwise valid Ubuntu WSL2 distro returns `Wsl/Service/E_UNEXPECTED` / `Catastrophic failure`. Earlier LatticeVale releases classified the distro as ineligible and directed the user to the separate WSL host-repair helper, so a recoverable WSL-host cold-start failure always terminated the installer run.

### Fix

v14.4.81 keeps the existing ownership boundary but connects the safe subset of that helper to preflight:

1. Recovery is considered only for an existing registered distro carrying the `WSL_HOST_E_UNEXPECTED` blocker and only when no eligible path exists **or** that broken distro was explicitly requested.
2. Before any global WSL restart, other running distros are detected; if unrelated distros are running, the user must explicitly approve stopping them. If WSL cannot reliably enumerate running distros during the fault, LatticeVale treats that state as unknown and also requires explicit approval instead of assuming the host is clear.
3. The helper runs bounded `wsl --shutdown`, waits eight seconds for WSL/HNS to settle, and re-tests the same distro with a bounded launch probe.
4. If that succeeds, no host configuration was changed. The installer performs a full fresh eligibility probe and may continue in the same run.
5. If the same E_UNEXPECTED persists and `.wslconfig` explicitly selects mirrored networking, the helper returns a distinct result so the installer can offer a second explicit choice: back up `.wslconfig`, change only `[wsl2] networkingMode` to `nat`, restart WSL, and retest.
6. The bounded shutdown/re-probe and user-profile `.wslconfig` fallback do not require elevation, so they can run from the normal installer. If bounded recovery still fails, the installer stops; it does not automatically run DISM or mutate Windows feature state. The deeper component/feature-repair phase remains an explicit Administrator action.

### Preservation and scope

The recovery never unregisters, imports, converts, moves, recreates, or deletes a distro and never edits its VHDX. The NAT fallback preserves unrelated `.wslconfig` keys and creates a timestamped backup first. NAT is not forced merely because mirrored mode exists; it is offered only when the launch failure survives a clean WSL restart and is still classified as E_UNEXPECTED. This matters because `E_UNEXPECTED` is a generic WSL host error and can have causes unrelated to networking.

v14.4.81 does not alter the v14.4.8 Hermes browser/web reconciliation, integration checkpoint, component pins, managed refresh revision, container/resource policy, or user/model configuration. It also leaves the established storage thresholds unchanged: after WSL recovery, ordinary clean-versus-managed-repair storage checks run normally.

### Upstream basis

Microsoft documents `.wslconfig` as global WSL2 configuration, NAT as the default networking mode, and `wsl --shutdown` as the fast path for restarting WSL. Reports in Microsoft's official `microsoft/WSL` issue tracker on Windows build 26200 document this same `E_UNEXPECTED` / catastrophic-failure class and cases where `wsl --shutdown` restores launch/session creation. See <https://learn.microsoft.com/windows/wsl/wsl-config>, <https://learn.microsoft.com/windows/wsl/troubleshooting>, <https://github.com/microsoft/WSL/issues/14014>, and <https://github.com/microsoft/WSL/issues/14193>.

## v14.4.8 maintenance patch — Hermes clean/repair reliability, CI portability, and documentation consolidation

v14.4.8 stays within LatticeVale-owned setup and reconciliation behavior. It does not write `SOUL.md`, alter prompts/model policy, or take ownership of user-selected Hermes providers.

- Fresh installer-managed Hermes profiles use Hermes's free local Chromium browser only when no explicit browser backend/provider, browser gateway route, or recognized Hermes browser environment selection already indicates another choice.
- Resume / repair applies the same missing-default repair while preserving explicit Browserbase, Browser Use, Camofox, CDP, gateway/custom provider, executable-path, credential, and timeout choices.
- Missing `auxiliary.web_extract.timeout` is filled with Hermes's documented 360-second default; explicit values are preserved.
- SearXNG remains the LatticeVale-managed search backend and `latticevale-local` remains the managed extraction backend. No additional search service, browser service, API key, or paid dependency is introduced.
- The integrations checkpoint advances from revision 3 to revision 4 so an existing managed stack can adopt these installer-owned defaults on the next mutating reconciliation without forcing the managed package/image/source refresh gate.
- The Linux static audit now reports a normal failed invariant when an expected installer marker is absent instead of throwing an uncaught substring exception.
- Release-manifest path resolution is normalized so Windows-style manifest paths resolve consistently across supported PowerShell environments while retaining strict missing-file/hash validation.
- Current v14.x one-off patch-note files are consolidated into this document; canonical GitHub/community documents remain separate and the v13 legacy archive is unchanged.

The detailed v14.4.7 extraction design and prior v14.x implementation notes follow below.

## Archived source: `WEB-EXTRACTION-PATCH-NOTES.md`

### v14.4.7 Web Extraction Patch Notes

#### Problem

A v14.4.6 installation with SearXNG could perform Hermes `web_search`, but Hermes `web_extract` failed because the pinned Hermes SearXNG provider is intentionally search-only. Both default and installer-managed profiles could therefore discover URLs while being unable to read ordinary web pages unless the user independently configured another extraction provider.

#### Design

v14.4.7 keeps the existing SearXNG + Valkey topology unchanged and adds a LatticeVale-owned Hermes web-provider plugin keyed `web/latticevale-web-extract` (manifest name `latticevale-web-extract`). It registers the provider name `latticevale-local` for extraction only.

When SearXNG is selected, LatticeVale sets `web.search_backend: searxng` as before. If `web.backend` is empty/SearXNG and `web.extract_backend` is empty/SearXNG/LatticeVale-local, it sets `web.extract_backend: latticevale-local`. An explicit Firecrawl, Tavily, Exa, Parallel, or custom shared/extract provider remains untouched.

The plugin is generated inside each applicable LatticeVale-managed Hermes home and enabled through that profile's normal `plugins.enabled` list. It uses the web-provider API already shipped in Hermes Agent v0.20.2 / v2026.8.16. No Hermes source tree is patched in place.

#### Stability

The patch deliberately does **not** add self-hosted Firecrawl or another extraction service. No Compose service, image, database, queue, browser process, port, systemd unit, Windows task, WSL networking setting, CPU/RAM limit, model, package installation, or API credential is added. Existing SearXNG, QMD, Honcho, Matrix, Ollama, Kanban, Tailscale, Obsidian and resource-policy behavior is inherited.

The integrations checkpoint revision advances from 2 to 3. Resume / repair therefore reconciles the new managed-profile integration, but this does not advance `MANAGED_REPAIR_REFRESH_REVISION` and does not by itself force package/image/source refresh. For v14.4.84 and newer, stop the managed stack with **Shut Down LatticeVale** but do not target-terminate the distro; the repair path handles any legacy shortcut transport migration itself.

#### Network and content safety

`latticevale-local` is for ordinary public web documents, not arbitrary network retrieval. It:

- accepts only HTTP and HTTPS;
- rejects embedded URL credentials;
- resolves the destination and rejects any loopback/private/link-local/reserved/non-global address;
- revalidates every redirect destination;
- disables environment-proxy inheritance for its HTTP client;
- caps redirects at 5;
- caps each response body at 2,000,000 bytes;
- uses bounded connect/request timeouts;
- accepts text-oriented MIME types only;
- strips script/style/noscript/template/SVG/canvas content from HTML text extraction;
- caps returned text and reports per-URL errors without crashing the provider.

This is intentionally not an authenticated browser, JavaScript renderer, file downloader, or local-network client. Sites that require JavaScript, login state, anti-bot challenges, or a full browser can still require a separately configured browser/extraction provider.

#### Search-result availability

The v14.4.7 extraction fix does not change how external search engines treat SearXNG traffic. SearXNG is hosted locally, but discovery still depends on upstream engines that can independently rate-limit, CAPTCHA, suspend, or refuse automated requests. Hermes can therefore receive a successful `web_search` response containing zero results even while the local SearXNG JSON API and provider wiring are healthy.

This is not, by itself, a LatticeVale repair condition. Retry later or broaden the query, inspect SearXNG's reported unresponsive engines when diagnosing repeated failures, and use `web_extract` directly when a trusted public URL is already known. Installation repair is appropriate when the local search/provider path itself is broken or the v14.4.7 extraction path cannot read ordinary known public pages.

#### Upgrade behavior

- **Fresh install:** applicable managed profiles receive SearXNG search + LatticeVale local extraction.
- **v14.4.6 repair/resume:** integrations revision 3 applies the same pairing without a forced managed refresh.
- **Explicit extraction provider already configured:** preserved.
- **SearXNG deselected:** LatticeVale removes only its own SearXNG search selection and local extraction selection/plugin; unrelated web-provider configuration remains.

#### Verification

Release regression coverage includes the v14.4.7 fixture, inherited fixtures, aggregate static audit, Python/shell syntax checks, mocked resume simulations, and complete source-manifest verification. Live target-system validation remains distinct from static fixture coverage; see `WINDOWS-INTEGRATION-TEST-MATRIX.md`.

---

## Archived source: `RESOURCE-FINGERPRINT-AUDIT-PATCH-NOTES.md`

### LatticeVale v14.4.6 — Adaptive Resource Fingerprint Audit Fix

#### Problem

A real v14.4.5 repair correctly generated adaptive RAM/resource policy v3 with `CPUS=4` and `MEM_MIB=9946`, then reconciled the full Compose stack. Immediately afterward, `./manage.sh audit` still reported `runtimePolicy PARTIAL` even though `nproc`, `/proc/meminfo`, and `.latticevale-resource-state` all matched. A normal `./manage.sh restart` did not clear the condition.

#### Root cause

The generator, verifier in `configure-stack.sh`, and `manage.sh` refresh path use `nproc`, which reports processors available to the WSL process. `state-audit.py` instead used `os.cpu_count()`. On a Windows host exposing 8 logical CPUs with WSL limited to 4 processors, Python can report 8 while `nproc` and the generated fingerprint correctly report 4. Audit therefore compared two different CPU concepts and falsely declared the policy stale.

#### Fix

`state-audit.py` now determines adaptive-policy CPU count in this order:

1. `len(os.sched_getaffinity(0))` — process-visible CPU affinity, matching Linux scheduler availability;
2. `nproc` — the same effective source already used by LatticeVale's generator/manager;
3. `os.cpu_count()` — last-resort fallback only.

RAM comparison remains exact. No tolerance is added because the reproduced failure showed identical live/saved RAM; hiding memory drift would be unnecessary and could mask a real `.wslconfig` allocation change.

#### Repair behavior

No new repair stage is required. v14.4.5 already correctly regenerates stale policy v3 and forces affected containers through Compose reconciliation. v14.4.6 corrects only the read-only post-repair audit so it evaluates the generated fingerprint using the same CPU semantics.

#### Managed-refresh trigger refinement

v14.4.6 also narrows the automatic component-refresh trigger introduced in v14.4.5. A change in LatticeVale's display/release version alone no longer forces APT refreshes, image pulls, or QMD/Honcho rebuilds. Resume / repair refreshes the managed package/image/source layer only when the 30-day age gate is due, `MANAGED_REPAIR_REFRESH_REVISION` changes, a legacy install has no valid refresh state, or Windows installer Option 6 explicitly forces it. The recorded `INSTALLER_VERSION` remains useful provenance but is not itself a refresh predicate.

This is deliberately compatible with the public v14.4.2 baseline. v14.4.2 uses managed-refresh revision 1 and adaptive resource policy v2; v14.4.6 uses managed-refresh revision 2 and adaptive resource policy v3. Therefore a direct 14.4.2→14.4.6 Resume / repair still performs the bounded managed component refresh and RAM-policy migration required by the cumulative patch set. By contrast, a recently refreshed v14.4.5 install already at revision 2/policy v3 can adopt the 14.4.6 audit fix without rebuilding healthy images solely because the bundle version changed.

Pending refresh markers still record their origin bundle. If their policy revision matches the current revision, repair resumes the pending user-level image/build/source phase without repeating completed root package work; if the revision differs, the bounded root phase is rerun.

#### Regression coverage

The v14.4.6 fixture reproduces `os.cpu_count()=8` with process affinity=4 and requires the audit helper to return 4. It also verifies fallback to `nproc` and then `os.cpu_count()` when affinity/nproc are unavailable. Inherited repair/runtime-update and RAM-policy fixtures remain required.

---

## Archived source: `REPAIR-RUNTIME-POLICY-UPDATE-PATCH-NOTES.md`

### LatticeVale v14.4.5 — Repair Runtime-Policy and Managed-Update Convergence

> **Current-release note (v14.4.81):** The runtime-policy convergence mechanics below remain current. v14.4.6 superseded v14.4.5's bundle-version-only managed-refresh trigger; v14.4.8 retained that managed-refresh policy while advancing the integrations checkpoint for browser/timeout reliability, and v14.4.81 leaves both policies unchanged while adding only bounded WSL launch recovery. Current Resume / repair refreshes package/image/source state when the periodic age gate is due, `MANAGED_REPAIR_REFRESH_REVISION` changes, valid legacy refresh state is missing, or Option 6 explicitly forces refresh. `INSTALLER_VERSION` remains marker provenance only.

#### Problem observed

A real Resume / repair from v14.4.4 completed successfully while `./manage.sh audit` still reported `runtimePolicy PARTIAL`. The adaptive RAM-policy generator lived inside `stage_prepare_config`, but the existing install already had a completed/current `prepare_config` checkpoint. Repair therefore skipped the action that generated policy v3.

A second issue existed in the startup helper: `manage.sh` still compared the persisted resource-policy version against `2` even though the generator writes policy version `3`.

The repair/update audit also showed that the periodic managed-refresh marker tracked time and refresh-policy revision but did not use the recorded installer bundle version as a refresh trigger. That meant a normal Resume / repair from a newer bundle could remain local-first until the age window elapsed unless the user explicitly chose Update / repair.

#### v14.4.5 behavior

- Repair has an explicit, uncheckpointed `repair_runtime_policy` reconciliation step.
- Adaptive policy verification requires policy version 3, current WSL-visible CPU/RAM fingerprint, `compose.latticevale.yaml` participation in `COMPOSE_FILE`, `MALLOC_ARENA_MAX`, selected Synapse cache tuning, and selected managed PostgreSQL `shared_buffers`; Honcho retains `max_connections=200`.
- If the overlay is regenerated, `infrastructure` and `reconcile` are marked pending. This ensures Compose applies changed limits/environment/commands to live containers instead of merely leaving a correct YAML file on disk.
- Final configuration fails rather than marking installer state complete if the adaptive policy is still stale/incomplete.
- `manage.sh` compares against policy version 3.
- v14.4.5 originally treated a different recorded installer bundle version as a managed-refresh trigger. **This specific trigger is superseded by v14.4.6**; current automatic refresh uses the periodic age gate, managed-refresh revision, or missing legacy state.
- v14.4.81 retains v14.4.6's local-first behavior whenever the periodic age gate is fresh and the managed-refresh revision is already current, regardless of a version-only bundle change. Explicit Update / repair still forces the current bundle's managed refresh immediately.
- Interrupted refresh markers record bundle version for provenance. v14.4.8 retains v14.4.6's rule: a pending refresh resumes without repeating completed root package work when its managed-refresh revision matches; a revision mismatch reruns the bounded root phase. A version-only difference does not force repetition.
- `./manage.sh restart` detects when its adaptive resource refresh regenerated the overlay and runs Compose reconciliation before the requested restart, so changed RAM/environment/command settings cannot remain disk-only.
- Explicit user-owned image/source refs and `compose.override.yaml` remain preserved; the latter remains the last Compose layer.

#### Component-update semantics

Resume / repair is not an unrestricted `latest` updater. When its age/revision/legacy-state trigger requires a managed refresh, it converges installer-owned surfaces to the versions/channels/pins declared by that bundle. Named Ubuntu prerequisite/Docker packages are refreshed through APT's targeted install path, selected registry images are pulled through Compose/Docker, QMD/Honcho buildable services are rebuilt with pull enabled, and the Hermes image is pulled when the managed refresh is pending. Unrelated Ubuntu packages and user-owned custom refs are not broadly upgraded.

#### Validation

`tests/v14.4.5-repair-runtime-policy-update-fixtures.py` asserts the explicit repair step, final fail-closed gate, live-container reconciliation checkpointing, policy-v3 startup comparison, managed component refresh paths, and user override ordering. v14.4.8 retains v14.4.6's removal of the historical version-only trigger; `v14.4.6-upgrade-refresh-gating-fixtures.py` remains the inherited guard for the 14.4.2 revision-1 and 14.4.5 revision-2 refresh paths. Inherited v14.4.3 RAM/uninstaller and v14.4.4 metadata-race fixtures remain required.

---

## Archived source: `REPAIR-METADATA-RACE-PATCH-NOTES.md`

### LatticeVale v14.4.4 repair metadata-race hardening

#### Problem

During Resume / repair, `linux/bootstrap.sh` normalizes ownership and write permissions on installer-managed user-data trees. In v14.4.3 this used recursive `chown`/`chmod`. If a live SQLite sidecar such as `data/hermes/kanban.db-shm` disappeared while that traversal was in progress, GNU `chown` returned non-zero and `set -e` aborted the entire bootstrap even though the disappearance was normal runtime behavior.

The observed failure was:

```text
chown: changing ownership of '.../data/hermes/kanban.db-shm': No such file or directory
Bootstrap failed
```

#### v14.4.4 behavior

`repair_user_tree` now:

- rejects a managed root that is a symlink or mountpoint as before;
- snapshots the current tree with `find -P -xdev -ignore_readdir_race`;
- applies ownership one entry at a time with `chown -h`;
- skips `chmod` for symlinks and never follows them;
- tolerates a failed metadata operation only when the exact entry no longer exists;
- remains fail-closed when the entry still exists, preserving detection of real permission or ownership problems;
- does not cross nested mount boundaries.

This makes repair compatible with live SQLite WAL/SHM churn and log rotation without converting genuine filesystem errors into success.

#### Install-path impact

Clean installs continue through the same bootstrap and receive the same safe metadata walker, but normally have little or no pre-existing live state to reconcile. Resume / repair is the path that materially benefits because existing Hermes services may still be active when root-assisted ownership reconciliation begins.

No WSL distribution ownership, Docker-global cleanup policy, user `compose.override.yaml`, persistent database ownership boundary, networking policy, RAM policy, or uninstaller behavior is changed by v14.4.4.

See `CHANGELOG.md` for canonical release history.

---

## Archived source: `RAM-UNINSTALL-HARDENING-PATCH-NOTES.md`

### LatticeVale v14.4.3 RAM-efficiency and uninstaller hardening

#### Scope

v14.4.3 is a targeted runtime/maintenance patch over v14.4.2. It does not add services or dependencies.

#### Adaptive resource policy v3

When `containerResourceLimits` is enabled, the generated installer-owned Compose overlay now:

- reserves more WSL/Docker/host headroom on smaller WSL VMs;
- constrains glibc allocator arena growth in long-lived Python/glibc services with `MALLOC_ARENA_MAX`;
- uses a lower supported Synapse cache factor on constrained hosts;
- uses 64 MiB PostgreSQL `shared_buffers` on <=12 GiB WSL VMs and 128 MiB above that;
- preserves Honcho PostgreSQL `max_connections=200`;
- keeps user `compose.override.yaml` as the final override layer.

The policy is generated during ordinary configuration on a clean install. Existing installs with adaptive limits enabled are regenerated when the saved policy revision is older than v3 or WSL-visible CPU/RAM changes, so repair/start adopts the new policy without deleting application data.

LatticeVale deliberately does not write global WSL `memory` or `autoMemoryReclaim` for this feature. Current host-wide WSL resource/reclaim policy remains user/Windows-owned.

#### Normal-uninstaller fixes

The preservation-first uninstaller now:

1. reads selected-stack metadata using root WSL context and aborts if required metadata cannot be read safely;
2. detects evidence that Docker runtime may still exist and refuses partial uninstall/purge if the Docker daemon cannot be inspected;
3. preserves modified/unowned scheduled tasks and shortcuts as before, but now also preserves helper/config files that those retained objects still reference;
4. checks ordinary LatticeVale firewall ownership before same-name firewall removal;
5. restores installer-owned `OLLAMA_HOST` only when the current value still matches the recorded installer value and broadcasts `WM_SETTINGCHANGE` after restoration;
6. recognizes normal users with nonstandard absolute home paths when deciding whether distro-level helper/policy/log state is shared;
7. removes `/var/log/hermes-dockerd.log` only when no other recognizable LatticeVale stack remains in the distro.

The uninstaller still does not unregister WSL, uninstall Docker, remove unrelated Docker state, uninstall native Windows Ollama/Tailscale/Obsidian, or delete an external Windows-backed Obsidian vault.

#### Clean versus repair adoption

- **Clean install:** the current `configure-stack.sh` writes policy v3 before normal Compose validation/reconciliation.
- **Repair/update:** the bundle replaces installer-owned runtime scripts while preserving data/config; normal reconciliation writes the current overlay, and the generated startup helper additionally refreshes any enabled adaptive policy whose revision/resource fingerprint is stale.
- **User overrides:** `compose.override.yaml` remains listed after `compose.latticevale.yaml`, so user policy wins.

---

## Archived source: `DOCUMENTATION-AUDIT-v14.4.0.md`

### LatticeVale v14.4.0 documentation audit and v14.4.1 layout follow-up

#### Scope

The v14.4.0 stable promotion was prepared from the audited v14.3.43 runtime tree. The documentation audit reviewed the complete Markdown/text documentation set, including current operator/release documents and the explicitly archival pre-LatticeVale v13 patch-note collection. Ambiguous or historical claims were cross-checked against the current installer/configuration source before being treated as current behavior.

v14.4.0 intentionally does **not** introduce new runtime stack behavior. It promotes the tested v14.3.43 runtime line and applies documentation, version/test metadata, and release-integrity changes.

#### v14.4.1 layout follow-up

v14.4.1 later moved substantive documentation under `docs/` and public entry points plus the source manifest under `installer/`. References below to files being at repository root describe the v14.4.0 audit state at the time of that remediation; current locations include `docs/FEATURES.md`, `docs/Instructions.txt`, `docs/Installer Description.txt`, `docs/CHANGELOG.md`, `docs/SECURITY.md`, `docs/SOURCES.md`, `docs/THIRD-PARTY-NOTICES.md`, `docs/RELEASE.md`, and `installer/SOURCE-SHA256SUMS.txt`. The repository-root `README.md` and `LICENSE` remain at root.

#### Remediated findings

| Finding | v14.4.0 remediation |
| --- | --- |
| Clean-host reset opening understated destructive WSL scope | `Instructions.txt` now states up front that `-RemoveWslRuntime` unregisters **all WSL distributions registered to the current Windows user**. |
| Fresh storage requirement was incomplete in primary docs | README and Instructions now state both conditions: backing volume **over 50 GiB total capacity** and **at least 50 GiB free**. |
| README questionnaire omitted resource ceilings and timezone | Both choices are now explicitly listed. |
| Instructions incorrectly coupled QMD-only use to a Windows Obsidian vault path | Instructions now state that the explicit Windows-local vault path is required by **Obsidian integration**; QMD alone does not require it. |
| Automatic skill-writing default was not prominent | README, Instructions, Installer Description, and `FEATURES.md` now state that fresh managed profiles default `skills.write_approval` to `false` when absent and that repair/update preserves an explicit existing choice. |
| Change-installed-components scopes were not enumerated | Instructions now lists all current scope categories. |
| Advanced-recovery actions were not enumerated | Instructions now lists all current recovery actions. |
| No canonical complete feature/options inventory | Added root `FEATURES.md` and cross-linked it from primary documentation. |
| README contained duplicated/overlong patch chronology | Primary README now leads with stable current capabilities and points detailed history to `CHANGELOG.md`/patch notes. |
| Networking patch notes duplicated v14.3.41 supersession wording | Duplicate notice collapsed while retaining the historical warning. |

#### Stable-release validation evidence

Before the v14.4.0 promotion, the v14.3.43 runtime line was exercised successfully through:

- a real-host fresh clean installation producing a working stack;
- a real-host repair/upgrade from v14.3.42 to v14.3.43 producing a working stack.

For the v14.4.0 packaging tree, inherited high-risk regression fixtures plus the new documentation-audit fixture are rerun after the version/documentation changes, followed by source syntax/static checks, release-manifest regeneration, ZIP integrity checking, and manifest verification against a freshly extracted copy.

This evidence does not imply that every future Windows build, WSL release, GPU driver, AI provider, Matrix client, Tailscale policy, or upstream dependency has been end-to-end tested. Those remain integration boundaries documented in the primary security/release material.

#### Documentation roles after remediation

- `README.md` — concise project overview, requirements, quick start, current highlights.
- `FEATURES.md` — canonical complete current features/install-options reference.
- `Instructions.txt` — procedural install, repair, operation, recovery, and reset guide.
- `Installer Description.txt` — plain-language capability/configuration guide.
- `CHANGELOG.md` — canonical version history.
- `SECURITY.md` — privilege, trust, network, secret, destructive-action, and supply-chain boundaries.
- `SOURCES.md` / `THIRD-PARTY-NOTICES.md` — upstream/source and redistribution boundaries.
- `RELEASE.md` — release engineering checklist.
- `PATCH-NOTES.md` — consolidated detailed implementation lineage from the former one-off v14.x patch-note files.
- `docs/legacy-patch-notes/hermes-wsl-foundry-v13/` — explicitly archival historical material only.

---

## Archived source: `BACKPORT-NOTES.md`

### LatticeVale 14.4.2 stable promotion / compatibility lineage

#### v14.4.2 documentation/release consistency patch

v14.4.2 preserves the v14.4.1 package layout and validated v14.4.0 stack runtime while correcting current-release documentation, version/validation metadata, regression compatibility, and release integrity data. No installer or stack-runtime behavior changes are introduced.

#### v14.4.1 release-layout patch

v14.4.1 reorganizes release files without changing the validated v14.4.0 stack runtime: public entry points and the exact source manifest move under `installer/`, substantive documentation moves under `docs/`, and conventional Git/GitHub landing/legal files remain at repository root. Launcher path resolution, clean-host release-root recognition, tests, CI, and manifest generation are updated for that layout.

#### v14.4.0 stable promotion

v14.4.0 promotes the audited v14.3.43 runtime line to the stable milestone without intended runtime behavior changes. The promotion incorporates the final documentation audit, canonical `FEATURES.md`, release metadata/test compatibility updates, and a regenerated source manifest. The v14.3.43 defensive Scheduled Task action inspection remains the most recent runtime code correction.

This custom release starts from the supplied 14.3.30 bundle. Downstream patch identifiers 14.3.31 through 14.3.43 record this local regression/stability sequence and do not claim equivalence to separately supplied/upstream releases with matching numbers. The stable downstream runtime milestone was versioned `14.4.0`; v14.4.1 is the later layout-only patch. The runtime preserves the v14.3.41 host-safety behavior, adds the explicit clean-host reset boundary, and retains the change that removes the remaining normal-installer ability to create mirrored WSL networking; the explicit host-repair helper retains a reversible NAT recovery path.

Backported behavior:
- Kanban/skill policy migration is capability/profile-roster based, re-applies on clean and repair/update paths, preserves valid user-created routing targets, and does not edit user-owned profile configs.
- Skill-management recovery responds to Hermes validation errors instead of repeating malformed calls; tool-loop hard stops remain enabled.
- scoped existing-install Change mode that begins from saved settings;
- native Windows Ollama GPU/RAM residency warning;
- managed-Ollama repair accepts inactive/blank native relay transport without persisting a fake native transport;
- aggregate adaptive container-memory budgeting across enabled services, with CPU/RAM fingerprinting;
- resource refresh occurs only when limits are enabled and the WSL-visible fingerprint changes;
- secondary Matrix profiles are automatically retried, but a failed optional profile no longer aborts the entire stack start/repair;
- Kanban policy plugin forces model-driven task creation through triage and validates named profiles against the live Hermes profile roster; direct human CLI/dashboard actions remain outside this plugin hook.

The original 14.3.30 relay architecture remains the compatibility baseline. v14.3.32 first made networking capability-first; v14.3.41 further supersedes its mirrored fallback by making global WSL `networkingMode` host/user-owned and non-mutating during normal LatticeVale operation.
#### Online compatibility audit (2026-08-19)

- Mirrored WSL networking remains an optimization, not a hard dependency. LatticeVale retains the 14.3.30 NAT/host-discovery and relay fallbacks because upstream WSL continues to have mirrored-networking regressions involving Docker-published ports and loopback connectivity.
- Secondary Matrix activation, per-profile gateway reconciliation, and per-profile cross-signing/recovery-key completion are best-effort across every retry path. Failure of an optional profile must not abort the core stack or destroy its existing identity/room state.
- Adaptive resource refresh now treats a missing/corrupt `.latticevale-resource-state` as stale state and regenerates it instead of risking an early `set -e` exit.
- The Kanban plugin is described as a runtime guard only on Hermes execution surfaces that actually invoke plugin `pre_tool_call`; prompt policy remains the fallback.
- The Hermes image remains pinned to v2026.8.16 for baseline stability. Newer upstream Hermes releases are intentionally not folded into this backport without a separate compatibility pass.


#### Online audit follow-up: WSL cold-start preflight

A repair-install failure observed on Store/MSIX WSL 2.7.12 exposed an overly aggressive
preflight assumption: the first read-only distro probe was allowed only the normal 15-second
probe window. Existing server distros may need longer during a cold start while init/systemd
and Docker restore services. The preflight now retries only the idempotent `/etc/os-release`
read with an extended 45-120 second cold-start window before declaring the distro unresponsive.
It does not automatically terminate WSL and does not retry mutating commands.

Host free space below the fresh-install reserve is also reported as DEFERRED while the distro
is unresponsive, because the installer cannot inspect the existing managed stack until Linux
starts. Once responsive, the existing 10 GiB managed-repair exception is evaluated normally.
This avoids presenting a 50 GiB fresh-install requirement as a second root cause for an otherwise
valid repair installation.

---

## Archived source: `CLEAN-HOST-RESET-PATCH-NOTES.md`

### v14.3.42 Clean-host reset patch notes

#### v14.3.43 Scheduled Task compatibility follow-up

A real Windows dry run exposed a portability bug in v14.3.42: Task Scheduler action collections are heterogeneous, but the reset scanner dereferenced Exec-only `Execute`, `Arguments`, and `WorkingDirectory` fields on every action. v14.3.43 replaces those direct dereferences with optional-property inspection and includes common Exec/COM-handler metadata only when present. Unknown/non-owned tasks remain untouched. No destructive scope was broadened.


#### Purpose

This release adds a deliberately separate clean-host reset path for administrators who want to destroy an existing WSL/LatticeVale environment and rebuild from a fresh WSL installation. It does not make normal uninstall, repair or update more destructive.

#### Ownership boundary

The reset utility removes Windows objects only when their names/actions/paths prove LatticeVale ownership, or when the administrator explicitly selects legacy pre-LatticeVale Foundry cleanup. It preserves independently installed Windows Tailscale and Obsidian, shared Hyper-V/HypervisorPlatform/VirtualMachinePlatform/HNS infrastructure, unrelated firewall/HNS state, and standalone `%USERPROFILE%\.hermes`.

#### WSL reset

`-RemoveWslRuntime` is intentionally broad and destructive: it enumerates all WSL distros registered for the current Windows user, requires explicit confirmation before execution, unregisters them, removes former registered distro storage, removes `.wslconfig*`, and attempts to uninstall the Store/MSI `Microsoft.WSL` package. It does not disable shared Windows virtualization features or manually delete HNS networks.

#### Tailscale

The tool never uses `tailscale serve reset`. It inspects current Serve JSON and disables a specific HTTPS listener only when the current configuration still references a known LatticeVale bridge backend, preserving unrelated tailnet services.

#### Release rule

The utility is dry-run by default, never invoked automatically, and source-tree deletion requires a recognizable LatticeVale release root (`installer/Install-LatticeVale.ps1` + `LatticeVale-Core/VERSION.txt`) and refuses filesystem roots.

---

## Archived source: `WSL-HOST-SAFETY-PATCH-NOTES.md`

### LatticeVale v14.3.41 detailed WSL host-safety notes

> Canonical release entry: `CHANGELOG.md` -> `14.3.41` (2026-08-19).

> **v14.4.81 supersession:** the v14.3.41 ownership rule remains authoritative for ordinary networking configuration, but v14.4.81 may invoke the same repair helper in bounded `-LaunchRecoveryOnly` mode from preflight. That safe-first mode does not require elevation; deeper DISM/feature repair still does. A mirrored→NAT edit remains separately explicit and backed up.

#### Why this correction exists

Earlier downstream LatticeVale networking compatibility work could explicitly switch the global `%USERPROFILE%\.wslconfig` `[wsl2] networkingMode` to `mirrored` after user consent when native Windows Ollama and/or Windows Tailscale integration could not verify another path. Later releases became NAT/capability-first, but an already configured mirrored value was still preserved and treated as a valid shared topology.

A global `.wslconfig` setting applies to WSL2 at the host level, not to one LatticeVale distro. A topology that appears healthy during an installation can also be exercised differently after a full Windows/WSL restart. Current Microsoft WSL documentation keeps NAT as the default mode and documents other networking modes as host-level configuration. Current microsoft/WSL issue reports show `E_UNEXPECTED` on Windows 11 build 26200; separate mirrored-networking regressions have also been reported. Together they justify conditional compatibility caution, not a claim that mirrored networking causes every `E_UNEXPECTED` failure.

The v14.3.41 policy is therefore ownership-based: normal LatticeVale operation does not choose the global WSL networking architecture.

#### Normal installer/runtime behavior

`LatticeVale-Core/Install-LatticeVale.ps1` no longer contains a normal-runtime function that writes `[wsl2] networkingMode` or a native-Ollama mirrored-mode fallback. This applies to clean install and every mutating existing-install mode.

- Default/NAT/VirtioProxy-capable networking remains supported with dynamic topology discovery, scoped relays, and exact firewall rules.
- If the user/host already has mirrored mode configured and the distro launches successfully, LatticeVale may consume that working topology without rewriting `.wslconfig`. The saved owner is `user-existing-mirrored`.
- Native Windows Ollama no longer causes LatticeVale to propose a global mirrored switch. If the current topology cannot verify a safe bridge, the remaining choices are the explicit scoped direct-Ollama compatibility path (where supported/accepted) or LatticeVale-managed WSL/Docker Ollama.
- LatticeVale may still manage the separately supported `[general] instanceIdleTimeout=-1` setting when the user selects persistent WSL services. That setting is not a networking-mode choice and is kept separate from this correction.

#### Explicit host recovery helper

`tools/Repair-LatticeVale-WslHost.ps1` remains the explicit host-recovery implementation. In v14.4.81 its bounded `-LaunchRecoveryOnly` subset can be invoked by preflight without elevation because it is limited to WSL shutdown/retry and the separately approved user-level `.wslconfig` NAT fallback. Deeper DISM/Windows-feature repair remains Administrator-only and outside normal installation.

When the selected registered distro fails its no-op launch probe with `Wsl/Service/E_UNEXPECTED` / `Catastrophic failure` and `.wslconfig` explicitly selects `mirrored`, the helper now handles that condition before DISM or Windows-feature mutation:

1. without `-ApplyNatFallback`, it reports the condition and exits without changing the host;
2. with `-ApplyNatFallback`, it backs up the current `.wslconfig`;
3. it changes only `[wsl2] networkingMode` to `nat`, preserving processor, memory, `[general]`, comments/other unrelated settings as represented by the line-preserving editor;
4. it performs `wsl --shutdown`;
5. it retests the exact same registered distro with `true`;
6. if launch succeeds, it exits successfully; a v14.4.81 installer caller immediately re-runs the complete distro eligibility probe, while a manually invoked helper returns control to the operator;
7. if launch still fails, the backup is retained and broader host diagnostics may continue.

The helper never unregisters, imports, converts, deletes, compacts, mounts, edits, or moves a distro/VHDX. With multiple registered distros it requires an exact `-DistroName`; with exactly one it may auto-select that registration.

#### Preservation and compatibility boundary

This release does not hard-code a Windows user, drive letter, WSL registration name, Linux user, profile name, model/provider, Matrix room, or storage location. The recovery operates on the current Windows user's global `.wslconfig` and an explicitly selected/exactly auto-selected registered distro.

Changing mirrored to NAT can alter networking expectations for other WSL2 workloads because `.wslconfig` is global. That is why the change remains explicit and backed up. v14.4.81 may orchestrate this helper action only from the narrow persistent-E_UNEXPECTED preflight path after separate user approval; ordinary clean/repair/update feature configuration still does not silently change networking mode.

#### Validation contract

Release regression coverage must prove:

- normal installer source has no mirrored-networking writer/fallback;
- normal modes can observe a healthy externally configured mirrored topology without claiming ownership;
- shared native-Ollama/Tailscale installer-owned policy records a non-mirrored topology;
- `E_UNEXPECTED` + mirrored is tested before DISM in the explicit helper;
- NAT recovery is opt-in, backed up, bounded, and retests the same registration;
- no distro registration/VHDX destructive operation exists in the helper;
- historical fixtures continue to describe historical behavior without reintroducing it into the current release branch.

#### Primary-source basis reviewed

- Microsoft Learn: WSL networking and `.wslconfig` configuration.
- microsoft/WSL issue tracker: current Windows 11 build-26200 mirrored-networking and `E_UNEXPECTED` reports.
- microsoft/WSL source/discussions for the independently retained instance-idle lifetime setting.

The issue evidence is used conservatively: it supports removing LatticeVale's dependency on mirrored networking, but `E_UNEXPECTED` is treated as a general host error if the narrow NAT recovery does not solve it.

---

## Archived source: `EXISTING-INSTALL-QC-PATCH-NOTES.md`

### LatticeVale v14.3.39 — Existing-Install Quality Control

> Canonical release entry: `CHANGELOG.md` → `14.3.39` (2026-08-19).

#### Scope

The final v14.3.38 archive was re-audited specifically for all six existing managed-stack installer choices: Resume / repair, Change installed components, Verify installation only, Reconfigure providers/profiles, Advanced recovery, and Update / repair installer-managed software.

The menu routing, saved-option reuse, scoped-change behavior, checkpoint controls, provider/profile force flags, Matrix recovery backup ordering, controlled-update backup ordering, persistent-data retention, and verify-only early exit were found structurally consistent.

#### Defect found and corrected

Every mutating existing-stack mode enables preservation-first repair maintenance. That maintenance previously ran `docker image prune -f` and `docker builder prune` against the selected distro's Docker Engine. Docker Engine scope is broader than the LatticeVale Compose project, so an unrelated Docker project sharing that distro could lose dangling images or old BuildKit cache.

v14.3.39 removes both automatic global prune operations. Repair still:

- reports Docker disk usage with `docker system df`;
- clears bounded APT cache and stale LatticeVale staging directories;
- prunes only installer configuration snapshots whose LatticeVale ownership marker/name pattern is proven;
- caps installer event-log history;
- performs bounded PostgreSQL `VACUUM (ANALYZE)` maintenance;
- preserves Matrix/Postgres data, Hermes profile/session/memory state, QMD data, Ollama models, vault/workspace files, credentials, user backups, and unrelated Docker state.

Administrators who intentionally want Docker Engine-wide cleanup can perform it themselves after reviewing all workloads on that Engine. LatticeVale no longer performs such cleanup implicitly.

#### No unrelated behavioral changes

No menu option, component pin, Matrix identity flow, profile behavior, Kanban policy, WSL networking policy, Tailscale mapping behavior, checkpoint revision, or update/repair pin logic was changed by this QC patch.

---

## Archived source: `KANBAN-SKILL-POLICY-PATCH-NOTES.md`

### LatticeVale v14.3.38 — Kanban / Skill Policy Reliability

> Canonical release entry: `CHANGELOG.md` → `14.3.38` (2026-08-19). This file retains detailed implementation/audit context.

#### Why this patch exists

Live Hermes diagnostics showed two separate model-facing failure classes while the underlying services remained functional:

- ordinary gateway turns could see Kanban tools and call worker-scoped lifecycle operations without a real `HERMES_KANBAN_TASK`, or pass the shell-variable name literally;
- `skill_manage` could receive an invalid human-readable name, malformed/unclosed YAML frontmatter, an over-budget description, or a patch before the current `SKILL.md` had been loaded, and some models repeated the same rejected call until Hermes' normal tool-loop hard stop fired.

A subsequent end-to-end Kanban test also demonstrated that the core shared board, dispatcher locking, dependency graph, triage/decomposition, cross-profile workers, completion flow, and durable attachments work. v14.3.38 therefore **does not replace or simplify that machinery**.

#### Kanban policy

LatticeVale generates `latticevale-kanban-policy` v1.2.0 for installer-managed gateway profiles when Kanban is enabled. It uses Hermes `pre_tool_call` behavior conservatively:

- an unbound root `kanban_create` with a valid installed assignee is shallow-modified to `triage=true`;
- a literal `HERMES_KANBAN_TASK` task-id argument is shallow-replaced only when a real worker binding exists;
- missing/invented assignees are blocked with the discovered real profile roster;
- worker-only lifecycle operations require an actual bound worker task and cannot target a different task;
- task-scoped reads/comments from normal sessions require an explicit real task id;
- worker-created child cards are not recursively forced back through root triage.

The managed SOUL policy additionally tells agents to avoid duplicate cards, respect dependencies/concurrency/review flow, use durable task results/attachments after completion, and return substantive task results when that is what the user requested.

#### Profile portability / ownership

The installer discovers every real Hermes profile directory with a readable `config.yaml` for **routing validation**. LatticeVale still edits only:

- the default Hermes configuration it manages; and
- profile names recorded in `.installer-managed-profiles`.

A valid user-created profile may remain `orchestrator_profile` or `default_assignee` without becoming installer-owned. If a saved default assignee is stale, LatticeVale prefers another managed profile; otherwise it falls back to the valid orchestrator rather than conscripting an arbitrary external profile. No username, WSL distro name, Windows drive, model identifier, Matrix room, or secondary-profile name is hard-coded by this policy.

#### Skill authoring / recovery

Managed profiles receive an installer-owned SOUL block that instructs agents to:

- normalize human-readable names to valid skill slugs;
- generate a complete closed YAML frontmatter block;
- keep descriptions within the installed Hermes validation budget;
- use `create`, `patch`, `edit`, and `write_file` for their intended scopes;
- load the current skill with `skill_view` before patching an existing skill;
- read all requested source/input coverage before authoring;
- treat validation errors as corrective data and never repeat an identical rejected call;
- change strategy after two failures instead of weakening tool-loop hard stops;
- verify the resulting skill after a successful write.

Fresh managed profiles receive `skills.write_approval: false` only when the setting is absent. Existing explicit booleans are preserved during repair/update/reconfigure. With automatic decomposition/dispatch enabled, Kanban cards can cause workers to execute the tools available to their assigned profiles; the context guard is not a sandbox for untrusted task content. Users who require an approval boundary for agent-managed skill changes should explicitly enable `skills.write_approval`.

#### Clean and repair adoption

The `integrations` checkpoint revision advances to 2. Clean installs execute the policy normally. Existing managed stacks whose older integrations checkpoint is already complete re-run the stage on their next mutating LatticeVale operation, including Resume / repair, Change components, Reconfigure providers/profiles, Advanced recovery, and Update / repair. The migration does not require a component software refresh and does not delete existing Kanban cards or persistent skill data.

---

## Archived source: `UPDATE-REPAIR-PATCH-NOTES.md`

### LatticeVale v14.3.37 — Controlled Update / Repair

This release makes update behavior explicit and separates three operations that older documentation could blur together.

#### Resume / repair

Resume / repair remains preservation-first and local-first between refresh windows. It **may update installer-managed software** when the normal managed-refresh interval is due, when an older install has no refresh marker, or when LatticeVale changes the managed-refresh policy revision. It does not broadly upgrade unrelated Ubuntu packages.

#### Update / repair installer-managed software

A new existing-stack installer choice forces the current bundle's managed software refresh immediately. The mode:

- reuses saved component/profile choices;
- requires a successful `manage.sh backup` before refresh;
- bypasses the periodic age gate for that run;
- refreshes targeted Ubuntu prerequisites and the managed Docker package set;
- reconciles/pulls the component references declared by the bundle;
- rebuilds QMD and Honcho when selected;
- advances the audited Honcho source only when the checkout is proven installer-owned;
- preserves explicit custom image/source overrides where ownership is not proven;
- preserves application databases, identities, profiles, credentials, model data, vault/workspace files, and normal persistent state;
- does not install or update separately owned native Windows Ollama;
- finishes by running the normal staged repair/live verification path.

If the update is interrupted after the refresh marker is created, a later Resume / repair continues the pending managed refresh.

#### What “update” means

The controlled updater aligns an installation with **this LatticeVale bundle's declared references**, not arbitrary internet `latest` versions. A newer fixed Hermes or Synapse tag is adopted when a newer LatticeVale bundle declares it. Floating major/channel references may resolve to a newer digest within the configured reference when pulled.

`./manage.sh update` remains available as a separate advanced upstream-refresh workflow. It pulls the current configured references and may advance Honcho to repository `HEAD`; it should not be confused with the reproducible Windows installer update mode.

#### v14.3.38 integration-policy migration

The controlled software updater remains a v14.3.37 feature, but v14.3.38 also advances the **integrations checkpoint revision**. Therefore the Kanban/skill policy update does **not** require choosing the forced software updater: a normal mutating Resume / repair will re-run the integrations stage once after adopting v14.3.38. Change components, Reconfigure, Advanced recovery, and Update / repair also receive the same current policy. Fresh installs receive it during their first integrations stage. The migration preserves explicit skill-write approval and does not rewrite user-owned profile configs.

---

## Archived source: `MATRIX-RESILIENCE-PATCH-NOTES.md`

### LatticeVale v14.3.35–v14.3.36 detailed Matrix-resilience notes

> **v14.3.38 retention note:** This historical patch remains part of the current compatibility baseline. v14.3.38 adds the Kanban/skill policy migration described in `PATCH-NOTES.md` without removing these guarantees.

> Canonical release entries: `CHANGELOG.md` → `14.3.35` and `14.3.36` (2026-08-19). This file retains detailed implementation/audit context.


This compatibility patch corrects resumable Matrix state handling for both clean installation and Resume / repair.

The initial Matrix-resilience work is downstream `14.3.35`; the installer-transaction/lifecycle-gate and pending-room-verification follow-up is downstream `14.3.36`.

#### Corrected stage semantics

- A secondary/profile Matrix account whose identity, token, encrypted room, runtime environment, and Matrix authentication have been provisioned successfully may remain `pending-manual` when Hermes-side invite acceptance or recovery-key persistence is temporarily unavailable.
- `matrix_profiles` now treats that protected pending state as a valid provisioning result instead of warning that repair will continue and then immediately failing its own verifier.
- Pending secondary profiles force the relevant checkpoint back through retry logic on Resume / repair.
- Completed profile provisioning no longer depends on the profile gateway being live at the exact instant the resource-provisioning verifier runs. Runtime gateway health remains visible and is retried by lifecycle/state-audit paths.
- `matrix-profile-finish` is now explicitly allowed during the installer transaction before the final `.configured` marker exists. Previously the installer called this recovery command during clean install/repair while `manage.sh` rejected it with `The stack has not finished configuration.`
- A `pending-manual` bot is no longer required to query live Matrix room-version metadata before it has joined its invite. The protected installer room-version marker remains mandatory while pending; after activation reaches `complete`, the live room-version lookup is strict again.

#### Exact profile gateway activation fallback

- LatticeVale still uses Hermes' normal named-profile gateway lifecycle command first.
- If that command fails while the exact profile-specific s6 service slot is proven to exist, LatticeVale falls back only to `/run/hermes-service/gateway-<profile>`.
- A stopped exact slot is activated with `s6-svc -U`, allowing a stale profile-specific persistent-down marker to be cleared without restarting or killing another profile/default gateway.
- Missing or ambiguous exact service slots fail safely; there is no profile-blind process kill/restart fallback.

#### Cross-signing / E2EE persistence

- Secondary profile cross-signing now has explicit `pending` and `complete` state so a preserved but unfinished recovery-key transaction does not contradict its stage verifier.
- Resume / repair retries pending secondary cross-signing checkpoints.
- A preserved legacy default Matrix identity may remain in the installer's existing `.matrix-cross-signing-pending` state without blocking unrelated repair work. Fresh installer-managed default identities remain strict and must complete recovery-key persistence.

#### Reporting

- Secondary Matrix handoff records now persist `Status: pending-manual` when activation is actually pending.
- Final summaries and state audit distinguish a protected/configured pending profile from a fully running profile.
- Normal stack start retries pending profile activation but does not make one secondary profile prevent the core stack from starting.

No Matrix identity, token, room, device, or crypto store is rotated merely because a retryable activation/cross-signing step is pending.

---

## Archived source: `COMPATIBILITY-PORT-RECLAIM-PATCH-NOTES.md`

### LatticeVale v14.3.34 detailed compatibility + stale bridge-port notes

> **v14.3.41 networking supersession note:** The compatibility/port-reclaim behavior remains, but the historical mirrored-fallback wording below no longer describes current networking ownership. v14.3.41 normal installer flows do not create or switch global mirrored mode.


> **v14.3.38 retention note:** This historical patch remains part of the current compatibility baseline. v14.3.38 adds the Kanban/skill policy migration described in `PATCH-NOTES.md` without removing these guarantees.

> Canonical release entry: `CHANGELOG.md` → `14.3.34` (2026-08-19). This file retains detailed implementation/audit context.


This patch is built on the functional-WSL-preflight and network-safety patches.

#### Supported envelope

The bundle intentionally remains limited to the combinations its application/container stack validates end-to-end:

- Windows 10/11 client, build 19041 or newer.
- x64/AMD64 Windows.
- An existing, working WSL2 distribution whose `/etc/os-release` identifies Ubuntu 22.04, 24.04, or 26.04 and whose package architecture is amd64.
- Windows PowerShell 5.1 or PowerShell 7 for the installer; relay tasks self-test available PowerShell engines before registration.

Unsupported operating systems, WSL1, non-Ubuntu distributions, and unverified CPU/image architectures fail before the stack is mutated rather than being guessed compatible.

#### Compatibility hardening

- Successful `wsl.exe` enumeration/version probes now parse STDOUT only. STDERR remains diagnostic, preventing WSL update/startup notices from becoming phantom distro names.
- Optional Windows WSL feature-state metadata stays advisory; actual WSL2 version and distro-launch probes decide usability.
- The WSL host-repair helper no longer defaults to `Ubuntu-24.04`. It auto-selects only when exactly one distro is registered, otherwise it requires `-DistroName` explicitly.
- WSL registry `BasePath` normalization preserves extended volume-GUID paths instead of corrupting them by stripping `\\?\` unconditionally.
- Storage resolution prefers `Get-Volume -FilePath` when available, allowing local fixed volumes mounted through a directory/volume GUID as well as ordinary drive letters; older systems retain the Win32_LogicalDisk fallback.
- Existing NAT/mirrored networking policy remains capability-first: working NAT is preserved, existing mirrored mode is supported, and switching to mirrored stays explicit and transactional.

#### Stale LatticeVale Windows bridge ports

Older/repaired installs could leave the current Windows-native relay running while a new install selected bridge ports. The running LatticeVale listener made its own canonical port appear foreign, producing warnings such as:

- `Dashboard Windows bridge port 19119 is unavailable. Using 19120 instead.`
- `Matrix Windows bridge port 18008 is unavailable. Using 18009 instead.`

The installer now:

1. proves current relay ownership from the exact scheduled-task script AND config paths;
2. stops that verified task before bridge-port allocation;
3. removes only orphaned PowerShell relay processes whose command lines contain both exact installer-owned paths;
4. waits for verified old ports to release;
5. tries canonical `19119` and `18008` first again;
6. uses a prior/alternate port only if the canonical port is still genuinely unavailable.

No process is killed merely because it owns a TCP port. Same-name tasks that cannot be proven LatticeVale-owned are preserved, and unknown listeners still force a safe alternate port.

---

## Archived source: `FUNCTIONAL-WSL-PREFLIGHT-PATCH-NOTES.md`

### LatticeVale v14.3.33 detailed functional-WSL-preflight notes

> **v14.3.41 networking supersession note:** The v14.3.33 functional-preflight behavior remains, but its statement that mirrored networking remains an installer fallback is historical. Current v14.3.41 normal installer flows never write or switch global `networkingMode`; only an already-working host/user mirrored configuration may be consumed.


> **v14.3.38 retention note:** This historical patch remains part of the current compatibility baseline. v14.3.38 adds the Kanban/skill policy migration described in `PATCH-NOTES.md` without removing these guarantees.

> Canonical release entry: `CHANGELOG.md` → `14.3.33` (2026-08-19). This file retains detailed implementation/audit context.


This patch fixes a false-negative WSL prerequisite check introduced by the downstream audit patch.

- `Microsoft-Windows-Subsystem-Linux=Disabled` is no longer fatal by itself. Modern Store/MSI WSL2 may be usable while the legacy/inbox WSL1 component is disabled.
- `VirtualMachinePlatform` feature state is retained as diagnostic context, but functional WSL2/distro probes decide whether installation can continue.
- The installer now detects modern WSL, enumerates registered distros with bounded probes, verifies WSL2, and actually launches the selected Ubuntu distro before treating WSL as usable.
- The host repair helper now tests the existing distro before DISM or feature mutation. If the distro already launches, it exits without changing Windows.
- On modern Store/MSI WSL, the helper will not automatically enable the legacy/inbox WSL1 optional component merely because it reports Disabled.
- Existing preservation guarantees remain: no unregister/import/move/VHDX mutation.

This patch is intentionally compatible with the preceding network-safety patch: NAT remains preferred when it works, mirrored networking remains an explicit fallback, and no global WSL restart occurs merely because native Ollama plus Tailscale were selected.

---

## Archived source: `NETWORK-SAFETY-PATCH-NOTES.md`

### LatticeVale v14.3.32 detailed WSL networking-safety notes

> **v14.3.41 supersession note:** v14.3.41 preserves capability-first relay discovery but removes the explicit mirrored fallback described below. Normal installer flows no longer write `networkingMode`; already-working mirrored mode is external/user-owned. The remainder of this file is retained as historical v14.3.32 implementation context.

> **v14.3.38 retention note:** This historical patch remains part of the current compatibility baseline. v14.3.38 adds the Kanban/skill policy migration described in `PATCH-NOTES.md` without removing these guarantees.

> Canonical release entry: `CHANGELOG.md` → `14.3.32` (2026-08-19). This file retains detailed implementation/audit context.


This patch changes the v14.3.30 shared native-Windows-Ollama + Windows-Tailscale policy from mode-first to capability-first.

- A verified NAT/private-relay path is preserved. Selecting both features no longer proactively changes `%USERPROFILE%\.wslconfig`.
- Mirrored networking remains supported when it is already active.
- If the current topology cannot verify the native-Ollama bridge, mirrored mode can still be offered as an explicit fallback, but the prompt defaults to **No**.
- Only accepting that fallback can write `networkingMode=mirrored` and invoke global `wsl --shutdown`. The existing backup/verification/rollback transaction remains in place.
- The Windows Tailscale relay continues to use `127.0.0.1` in mirrored mode and dynamically refreshed WSL IPv4 in NAT mode.
- Runtime policy auditing now accepts either verified NAT or mirrored as the canonical shared topology.

This patch does not unregister, import, move, mount, compact, or edit the distro VHDX.

---

## Archived source: `AUDIT-PATCH-NOTES.md`

### LatticeVale v14.3.31 detailed audit / WSL-host notes (patch 1 lineage)

#### v14.3.43 clean-host audit finding

A real v14.3.42 dry run proved the scheduled-task audit path could fail on non-Exec action objects. v14.3.43 makes property collection action-type-safe while preserving conservative ownership matching.

> **v14.3.41 supersession note:** The explicit repair helper now checks the exact `E_UNEXPECTED` + mirrored condition before DISM and can perform the backed-up NAT recovery first. Normal installer flows no longer create mirrored mode.

> **v14.3.38 retention note:** This historical patch remains part of the current compatibility baseline. v14.3.38 adds the Kanban/skill policy migration described in `PATCH-NOTES.md` without removing these guarantees.

> Canonical release entry: `CHANGELOG.md` → `14.3.31` (2026-08-19). This file retains detailed implementation/audit context.


This audit lineage began as a modified downstream build of the supplied LatticeVale v14.3.30 stability-backport package. It is now incorporated as downstream release `14.3.31`; the supplied v14.3.30 tree remains the compatibility baseline and version-aware regression fixtures preserve its intended behavior branches where appropriate. The modifications in this lineage are limited to WSL host preflight, diagnostics, an explicit repair helper, tests, and documentation.

#### Why this patch exists

The supplied host audit showed a split state:

- Store/MSI WSL 2.7.12.0 was installed and the WSL, Hyper-V Host Compute, Host Network, and Hyper-V Host services were running.
- `VirtualMachinePlatform`, `HypervisorPlatform`, and Hyper-V were enabled.
- `Microsoft-Windows-Subsystem-Linux` was disabled.
- `Ubuntu-24.04` remained registered as WSL2 and its `G:\WSL\Ubuntu-24.04\ext4.vhdx` existed on a healthy NTFS volume.
- Direct distro probes (`cat /etc/os-release`, `uname`, and `true`) all failed with `Wsl/Service/E_UNEXPECTED` / `Catastrophic failure`.
- DISM reported the Windows component store as repairable and the audit detected a pending file rename/reboot indicator.
- `%USERPROFILE%\.wslconfig` selected `networkingMode=mirrored`.

The original audit patch treated the Windows Subsystem for Linux optional-component state as a hard prerequisite. That was too strict for modern Store/MSI WSL2 and is superseded by `PATCH-NOTES.md`: feature state is now diagnostic, while bounded WSL CLI, WSL2-version, and actual distro-launch probes are authoritative. Virtual Machine Platform remains relevant to WSL2, and Microsoft documents DISM `/RestoreHealth` for a repairable Windows image. The microsoft/WSL issue tracker shows that `E_UNEXPECTED` is not single-cause, including reports on current Windows 11 builds, while mirrored-networking regressions are tracked separately. Therefore the repair path does not assume one setting is the sole root cause.

#### Changes

1. `LatticeVale-Core/Install-LatticeVale.ps1`
   - Records `Microsoft-Windows-Subsystem-Linux` as diagnostic context; the later functional-preflight patch no longer treats Disabled as fatal when modern WSL2 actually works.
   - Retains the existing `VirtualMachinePlatform` check, but moves it into the same host-prerequisite gate.
   - Stops with a precise message pointing to the explicit repair helper when either required Windows feature is disabled.
   - Recognizes `Wsl/Service/E_UNEXPECTED` / `Catastrophic failure` as a host-WSL launch failure and reports `WSL_HOST_E_UNEXPECTED` rather than treating it as an ordinary distro-content failure.
   - Does not enable Windows features, run DISM, unregister/import/move a distro, or touch a VHDX.

2. `tools/Repair-LatticeVale-WslHost.ps1`
   - Must be run explicitly as Administrator.
   - Runs Microsoft DISM `RestoreHealth` by default because the supplied audit reported a repairable component store. Use `-SkipComponentStoreRepair` on subsequent validation runs.
   - Enables `Microsoft-Windows-Subsystem-Linux` and `VirtualMachinePlatform` only when needed, using `-NoRestart`.
   - Stops and requests a Windows restart when a feature changed or Windows already reports a pending reboot.
   - Tests the existing `Ubuntu-24.04` with the read-only/no-op Linux command `true`.
   - If `E_UNEXPECTED` persists, tries one `wsl --shutdown` recovery cycle.
   - If the error still persists and `.wslconfig` uses mirrored networking, it offers a separate `-ApplyNatFallback` path. That path backs up `.wslconfig`, changes only `[wsl2] networkingMode` to `nat`, preserves the other settings, shuts WSL down, and retests.
   - Never unregisters, imports, converts, deletes, mounts, compacts, or moves a distro/VHDX.

3. Regression coverage
   - Extends the WSL preflight decision fixture with the missing WSL optional-feature state.
   - Adds `v14.3.30-audit-wsl-host-preflight-fixtures.py` to verify the new preflight, explicit-helper boundary, E_UNEXPECTED classification, NAT backup path, and VHDX-preservation invariants.
   - Updates PowerShell source-count fixtures for the new readable helper.

4. Reconciles four stale validation assertions already failing in the supplied custom-backport ZIP
   - The untouched supplied tree failed its own `static-audit.py` because several tests still expected pre-backport command/text shapes.
   - The runtime source was already consistent with the top-of-changelog custom-backport description: adaptive resource refresh in `manage.sh start`, non-fatal/retryable secondary Matrix activation in v14.3.30, automatic Kanban policy wording, and the quoted Matrix finisher invocation.
   - This patch updates those assertions to the shipped/documented v14.3.30 backport behavior. It does not change those four runtime behaviors.


#### Validation performed on the patched source tree

- `LatticeVale-Core/tests/static-audit.py`: PASS (the untouched supplied ZIP failed this audit before the stale assertions were reconciled).
- WSL preflight, distro diagnostic, stderr isolation, WSL network discovery, mirrored fallback, v14.3.30 shared-network policy, cold-start backport, and new audit-host fixtures: PASS.
- Runtime-variable safety and PowerShell ASCII/source-encoding fixtures: PASS.
- Release-candidate portability and public-customization fixtures: PASS.
- All shipped Bash runtime scripts: `bash -n` PASS.
- Every Python source file: AST parse PASS.
- `compose.yaml`: YAML parse PASS with 12 expected services.
- The final release manifest is regenerated after all edits and the ZIP is verified for exact manifest coverage before delivery.

Note: this Linux-based review environment cannot execute Windows PowerShell/WSL against the user's actual Windows host. The patch is therefore source/regression validated, while the final host-level proof is the helper's `wsl.exe -d Ubuntu-24.04 -u root -- true` probe on the audited PC after any required restart.

#### Recommended order on the audited machine

From an elevated PowerShell window in the extracted patched folder:

```powershell
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File .\tools\Repair-LatticeVale-WslHost.ps1 -DistroName Ubuntu-24.04
```

If it reports a restart requirement, restart Windows. Then run the same command again with `-SkipComponentStoreRepair`.

If it reports that `E_UNEXPECTED` persists under mirrored networking, use the reversible compatibility fallback it prints, or run:

```powershell
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File .\tools\Repair-LatticeVale-WslHost.ps1 -DistroName Ubuntu-24.04 -SkipComponentStoreRepair -ApplyNatFallback
```

Only after the helper reports a passing WSL launch probe should `installer/Install-LatticeVale.ps1` be rerun.

#### Microsoft / primary-source references reviewed

- Microsoft Learn, WSL manual installation: `https://learn.microsoft.com/windows/wsl/install-manual`
- Microsoft Learn, WSL troubleshooting: `https://learn.microsoft.com/windows/wsl/troubleshooting`
- Microsoft Learn, WSL install: `https://learn.microsoft.com/windows/wsl/install`
- Microsoft Learn, repair a Windows image / DISM guidance: `https://learn.microsoft.com/windows-hardware/manufacture/desktop/repair-a-windows-image`
- microsoft/WSL releases (2.7.12): `https://github.com/microsoft/WSL/releases`
- microsoft/WSL issue tracker examples covering `E_UNEXPECTED`, current Windows 11 build regressions, and mirrored-networking compatibility reports. These are troubleshooting evidence only; v14.4.81 does not treat any one report as proof of a universal root cause.

These issue reports demonstrate that `E_UNEXPECTED` is generic and can survive basic feature toggles; they are not treated as proof that the audited machine has the same underlying defect.

---


### 14.6.5 preservation patch

The Windows Obsidian check now verifies an executable through registered Windows application locations, uninstall records, common installations, and optional Winget inventory. Confirmed installations are preserved; inconclusive evidence remains UNKNOWN rather than being treated as absent. Resource-policy source-option identity now selects durable resource-relevant inputs rather than transient repair/backup/Windows integration controls; unchanged legacy full-options hashes with valid document integrity are accepted for compatibility. Pre-migration shared-gateway live readiness now receives up to twelve checks separated by two seconds, preserving already converging processes. Windows storage display normalizes a drive's trailing colon. Added deterministic preservation fixtures; the live Windows/WSL end-to-end path still requires verification on its target host.


## 14.7.2 same-version runtime verification corrective overlay

- Honcho plugin 1.3.0 uses canonical underscore profile keys and schema-2 host-local configuration. Legacy dotted keys remain readable; ambiguous or custom settings are not rewritten. Existing peers and workspace identities are preserved. Maintenance reassesses each managed profile, distinguishes explicit exclusions from unresolved activation, and records deferred catalog/runtime checks independently. Configuration and fresh-provider readiness are not proof of memory I/O.
- The resource-only refresh exits before installer state initialization. Configuration state is atomically published with execution identity and a per-stack directory lock; state history and prior interrupted-run evidence are retained. This does not serialize every external Windows/bootstrap operation.
- Stopped-runtime preflight is deferred, APT selection matches managed backend prerequisites more closely, valid shortcuts are preserved, and Serve mapping observations no longer claim connectivity. Audit output distinguishes unavailable storage measurements, profile configuration, activation, recorded maintenance and backup candidates. Normal repair may remove only old controller temporary files older than authoritative state while holding the existing controller lock and with no pending transaction. The resource controller is unchanged.
- Baseline `df4815147c4b74f7d8436842045f83677a314621`. No live Windows/WSL qualification is claimed. No speculative deletion of Tailscale routes or removal of distinct readiness checks is included.


## v14.7.5 Matrix E2EE preflight

The profile stage checks mautrix with the Hermes vodozemac compatibility shim when vodozemac is installed, and accepts legacy olm otherwise. A failed check stops profile setup without deleting crypto stores or changing profiles. Verify the running Hermes image and its Matrix dependencies before retrying repair. Live encrypted messaging still requires target-system verification.
# v14.7.5 Matrix preflight follow-up

Register the Hermes vodozemac shim with `install()` before importing
`mautrix.crypto`. The previous preflight imported the shim without registering
it as `olm`. Legacy python-olm remains supported. Import failures now appear
in the installer output. Existing Matrix crypto stores are untouched.
