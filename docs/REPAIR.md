# LatticeVale 14.7.5 backup inspection and manual recovery

**v14.7.4 source overlay:** Repository patch cleanup is separate from installed-stack repair. For a same-version source overlay, apply the matching changed-files ZIPs to the complete repository root, not the installed WSL stack. Run the source-patch finalizer, review and stage any retired tracked files, and verify the resulting source manifest. See [Release](RELEASE.md#source-overwrite-patch-cleanup) for the exact procedure. A full verified release does not require historical overlays. Keep the safety backup for live testing and treat deferred plugin maintenance or an unverified resource result as outstanding rather than complete.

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


**Supported in this update:** `LatticeVale-Core/stack/manage.sh restore BACKUP-DIR --plan`. With a backup directory specified, `--plan` is also the default. This command is read-only; **no automatic restore or apply command exists**. It requires the stack's `install-options.json` and `compatibility.conf` to remain readable for compatibility comparison. It refuses missing/unsafe archives, schema mismatch, missing expected metadata and unparseable PostgreSQL dump files. Running `pg_restore --list` requires a locally installed PostgreSQL client. A valid `--plan` is evidence of readable backup components, **not** proof that an application-consistent full restore will succeed.

From inside the selected WSL stack directory, inspect a manual backup (normally `backups/YYYYMMDDTHHMMSSZ`) or a pre-update safety backup (normally `backups/pre-update-...`) using the same syntax:

```bash
./manage.sh restore "$PWD/backups/SELECT-AN-EXISTING-BACKUP" --plan
```

The printed relative paths are the **files that a human restore would replace**. A typical backup contains `files.tar.gz`, plus optional `synapse.dump` and `honcho.dump`. A pre-update backup also contains `BACKUP-INFO.txt` recording the stack and previously running services. Keep the **entire** backup directory intact. Do not publish these artifacts: they may contain API keys, Matrix credentials, user profiles, vault/workspace content and database data.

## Manual recovery process for either backup format

1. **Do not restore over a running stack.** Use a disposable matching-version recovery installation first; take a separate verified copy of the current installation, and document the stack path, distro/user, volume mappings and running services. Preserve the original backup unmodified, ideally on a separate physical volume. If this is a damaged production install, favor the Windows installer **Resume / repair** path before attempting file replacement.
2. **Inspect before copying:** run the read-only `restore --plan` above and review every printed target path, the saved/active installer versions, schema values, and all `.dump` files. Refuse a mismatched schema, an unexplained version delta, a changed Compose/volume topology, missing credentials, or a backup with a nonzero validation result. An older backup may require a separate version-compatible staging environment; do not force it into a newer installation.
3. **Verify the actual archive and dumps independently:** `tar -tzf /absolute/backup/files.tar.gz >/dev/null`, then `pg_restore --list /absolute/backup/synapse.dump` and/or `pg_restore --list /absolute/backup/honcho.dump` for every dump that is present. `pg_restore` without a matching client version may refuse an otherwise valid archive; verify using a compatible PostgreSQL client. Compare the backup's `BACKUP-INFO.txt` and options against the intended host; the manual backup has no metadata file of that name.
4. **Stop only the services of the proven target Compose project** and verify all target processes that write filesystem or database state are stopped. Preserve any user-owned `compose.override.yaml` and unknown newer files; archive a second copy of the target rather than overwriting it in place without a rollback. Do not unregister, import, compact, or delete the WSL distribution/VHDX.
5. **Restore only reviewed, safe relative archive entries into an isolated staging directory**, *not* directly into the live stack. Example: `mkdir -p /secure/recovery-staging && tar -xzf /absolute/backup/files.tar.gz -C /secure/recovery-staging` **only after** reviewing `--plan` and tar entry types. The planner rejects links/special files; independently verify the archive before extraction, and use a nonprivileged staging environment. Review Unix permissions, sensitive secret modes, and every path before controlled copying to the proven target. Never `tar -xzf` directly into the live stack as an unattended one-liner.
6. **Restore PostgreSQL only into correctly initialized, stopped-or-isolated databases corresponding to each saved dump**, using the matching major PostgreSQL version and authentication from the saved configuration. The database recovery operator must choose appropriate clean/recreate semantics, database/role names, and `pg_restore` flags from the actual target; do **not** import a dump over active database writers. If no dump exists, the archive may include a raw data directory instead—never mix raw database storage with an independently restored dump.
7. **Validate before putting the recovery copy into service:** `./manage.sh audit`, `./manage.sh verify`, Matrix/Honcho identity/data checks, Hermes profiles/credentials, and actual client connections. Use the Windows installer to reconcile derived state as necessary; do not remove user-owned vaults, models, overrides, native Windows Tailscale/Ollama, or unknown files. Verify backup integrity does not by itself establish SQLite consistency.

**Differences between backup types:** the manual `./manage.sh backup` runs with application writers still online, so files inside `data/hermes` (including SQLite/JSON) can be inconsistent despite a verified archive; it now validates PostgreSQL custom-format dumps and archive structure, and includes `compose.override.yaml` when present. The pre-update safety backup dumps running PostgreSQL databases first, then stops **only previously running Compose services** for the filesystem snapshot and restarts them after. It now checks destination free space before stopping services and measures that stop/start window. It deliberately still includes local Ollama weights/DirectML artifacts until ownership and safe re-downloadability can be demonstrated; **large model trees may cause long downtime**. Neither type implements automatic restoration.

# LatticeVale 14.6.7 Resume / Repair

## 14.6.8 CPU/RAM repair and early relay preservation (2026-11-16)

An already-running authenticated Windows relay is now preserved through Linux repair if LatticeVale can prove the task action, current listener process command line and live HTTP responses refer to exactly its selected Dashboard/Matrix bridge ports. If any check fails, the former conservative stop/reselect path applies; a foreign process is never killed. An unsuccessful repair still invokes the bounded existing-task recovery path. If its previous JSON is malformed (observed `Invalid JSON primitive: .`), that path can rebuild *only* its own selected relay configuration from persisted options, preserving the bad file and reporting whether the actual bridges work.

The previously recurrent 32-MiB memory-envelope problem could be followed by a second, separate `replacement allocation exceeds permitted CPU envelope` failure. Authenticated canonical container replacements now reconcile returned 16-MiB memory and 50m CPU donations under a single identity-verified journal. Memory reductions retain cgroup safeguards; CPU reductions retain configured donor floors. Failed or interrupted changes are rolled back or resumed only with verified live limits. These are source-level guarantees; require a successful Option 1, live service checks and second-run idempotence before treating a particular deployment as repaired.


## 14.6.8 targeted repair failure recovery (2026-11-16)

A failed Option 1 previously could leave both remote endpoints at HTTP 502: the installer stopped an already-owned Windows Tailscale relay during early bridge-port reconciliation, then the Linux Docker resource-controller stage failed before Windows relay registration/start. Local Dashboard and Matrix remained healthy (HTTP 200); the Windows relay ports refused connections. On any terminating installer error after bridge reconciliation begins, the installer now attempts to restart **only the pre-existing, independently verified installer-owned scheduled relay**, validating its task action, script/config safety, distro name, enabled ports, and localhost HTTP forwarding. Failure to restore emits a warning while preserving the original installer failure. It never rewrites Tailscale ACLs or Serve mappings, and never starts a foreign task. The relay can remain temporarily unavailable during a long repair; this change restores it on a failed repair rather than guaranteeing uninterrupted access.

Resource rebind now permits independently verified replacement QMD containers to return only their own previously donated 16-MiB increments to make the aggregate envelope valid again. If no safe donor exists, Option 1 still fails closed and preserves live limits. Do not reset WSL, delete containers, or reduce model memory to circumvent that safety gate. Actual Windows task and end-to-end remote-device testing is required before declaring a local repair successful.


## 14.6.7 verified bounded-lease recovery (2026-11-13)

For an existing managed stack, use **Option 1 — Resume / repair** from a verified complete 14.6.7 source tree, accept the offered backup, and preserve managed identities, models and volumes. The same-version correction handles a verified Compose replacement that restores its original memory limit while unchanged containers still hold legitimate dynamic leases. It requires matching ownership, canonical limits, policy fingerprints and a non-pending trusted snapshot; an overage caused by the replacement may be reclaimed from measured safe donors under the controller lock with a pending recovery journal and guarded rollback. A real invalid snapshot, missing charge telemetry, insufficient donor headroom, noncanonical replacement, or unexplained drift remains a hard failure rather than a reason to force memory limits downward.

**Observed regression example:** snapshot 10,512 MiB, live 10,528 MiB (16 MiB excess) after `synapse-db`, `searxng`, and `honcho-db` replacements; Honcho DB alone returned 192 → 208 MiB. An unchanged donor is chosen dynamically, never hard-coded; the test used an eligible Hermes donor. Run `python3 ~/hermes-stack/resource-burst-controller.py --verify --stack ~/hermes-stack` as a **read-only** check, not `--restore` or manual `docker update`. After CI, confirm Option 1 completes, all selected services are healthy, and a second repair remains idempotent. Neither prior mocked tests nor an earlier passing CI run establishes live success.

### Previously parked managed profiles (14.6.5 / 14.6.6)

Resume / repair reconciles LatticeVale-owned temporary gateway parks for any number of managed Hermes profiles. If older installers left `gateway.parked` on a profile and its ownership is unproven, the interactive installer explains the ambiguity and asks once before clearing the identified managed non-standalone profiles. Declining preserves the markers and stops convergence rather than declaring a silent success. User-authored standalone profiles and unrelated profiles are never unparked by this operation. Do not manually delete Hermes profile directories or recovery credentials. A successful finish requires the live shared gateway to enumerate every expected served profile.


> **v14.6.6 update policy:** Existing-install Option 1 checks current supported Ubuntu/Docker package candidates, installer-owned Docker image registry digests, the QMD npm release, and the official Honcho stable tag on every run, without a 30-day delay. It performs the existing compatibility-bounded managed refresh only when an update/missing managed component is established; otherwise it uses the local-first recovery path. Remote errors are reported as unverified and do not trigger a speculative refresh. Option 6 remains the explicit forced refresh. Selected user overrides, database major limits, native Windows Ollama ownership, and persistent state remain preserved. The deprecated `MANAGED_REPAIR_REFRESH_DAYS` value is retained for older metadata compatibility but is not a refresh trigger.

> **v14.6.6 Tailscale correction (carried forward from the v14.6.5 corrective overlay):** Dashboard and Matrix remote HTTPS may validate over IPv4, IPv6, or both. Certificate validation and direct-IP/no-proxy testing remain enabled. Windows listener enumeration is advisory when an authenticated HTTPS path and the selected application checks succeed; successful Serve mappings are retained rather than removed after a listener-only false-negative.


> **v14.6.2 Patch:** fixes the original v14.6.2 Linux bootstrap staging typo that duplicated an `install -m 0644 ... \` command immediately before the `compatibility.conf` copy. The defect could stop Resume / repair or Update / repair with `install: target .../compatibility.conf: Not a directory`. The patch changes no schema, data layout, managed-update policy, database-major bounds, DirectML/PyTorch compatibility envelope, or explicit user overrides. Apply the patch and rerun the installer; no uninstall or data reset is required.


> **v14.6.6 update policy:** Existing-install Option 1 checks current supported Ubuntu/Docker package candidates, installer-owned Docker image registry digests, the QMD npm release, and the official Honcho stable tag on every run, without a 30-day delay. It performs the existing compatibility-bounded managed refresh only when an update/missing managed component is established; otherwise it uses the local-first recovery path. Remote errors are reported as unverified and do not trigger a speculative refresh. Option 6 remains the explicit forced refresh. Selected user overrides, database major limits, native Windows Ollama ownership, and persistent state remain preserved. The deprecated `MANAGED_REPAIR_REFRESH_DAYS` value is retained for older metadata compatibility but is not a refresh trigger.


## Schema 21/22 to schema 23 migration

Resume / repair accepts recognized schema-21, schema-22, and schema-23 managed state and normalizes it to schema 24 without resetting application data. Schema-23 state migrates to schema 24 without adding a user-facing Matrix relay-limit setting. Interim schema-24 `tailscaleMatrixMaxConnections` data is tolerated, ignored, and removed from newly written installer options. Older DirectML state that lacks `directmlFallbackPolicy` inherits its prior Ollama backend as the text fallback. Existing state without `useGpuAcceleration` preserves the historical GPU-enabled behavior; after the user explicitly disables GPU acceleration, repair preserves CPU-only operation. Policy v13 is regenerated from current WSL resources and enabled service topology.

## Use Option 1 for an existing installation

Launch the **verified full 14.6.7 installer source release** and select **Resume / repair installation**. The repair engine proves managed ownership, reads historical installer metadata, creates the required rollback backup before managed-source refresh, stages the current management layer, migrates schemas, regenerates derived architecture state, and resumes from the earliest stale/incomplete dependency.

## Other mutating maintenance modes

Option 1 remains the recommended general repair path, but the cumulative migration prerequisite is shared by all mutating modes. On a recognized older stack, Options **2 (Change installed components)**, **4 (Reconfigure providers/profiles)**, **5 (Advanced recovery)**, and **6 (Update / repair installer-managed software)** also migrate the managed schema/layer first when required. Options **3** and **8** never migrate because they are read-only; Option **7** stays isolated cleanup and does not enter ordinary repair/migration stages.

## Repair dependency order

v14.6.5 retains the principal dependency chain introduced by v14.6.0 and hardened through v14.6.1:

1. durable `install-options.json` schema/migration;
2. Windows hardware snapshot;
3. live WSL hardware capabilities;
4. backend capabilities/health and adapter selection;
5. canonical runtime resource policy;
6. generated Compose/service configuration;
7. service/runtime verification;
8. Windows integrations.

A changed upstream layer invalidates only its dependent derived layers. Persistent application data and user-owned overrides are not treated as disposable derived state.

## Generated-state rule

A current LatticeVale component must accept the state generated by another current component. v14.6.7 retains the v14.6.0 canonical architecture and v14.6.2 managed-upstream policy and validates current options through the canonical schema implementation and validates resource-policy generation with the same canonical memory-budget API used by verification and state audit. Runtime backend health is tracked separately from policy topology: a safe DirectML-to-Ollama fallback does not make the just-generated policy stale unless a resource-relevant topology/acceleration fact actually changed.

Future schemas fail closed. Known historical schemas are migrated by the installer rather than accepted blindly.

## Safe repeated repair

Option 1 is designed to converge. Re-running it after a successful repair should normally verify healthy state or perform only newly stale work; it must not recreate persistent identities or databases merely because a derived hardware/policy fingerprint changed.

Runtime supervisor state is also repairable. If Hermes persistent profile state exists but an exact s6 gateway slot under `/run/hermes-service/gateway-*` is missing after container startup, Resume / repair waits boundedly for the upstream boot reconciler and then re-registers only that exact slot through Hermes' runtime service-manager API. Missing ephemeral s6 registration is not treated as a reason to delete/recreate the profile or fail an otherwise recoverable installation.

Hermes gateway migration runs at finalization and is reconciled at stack start. Before replaying migration, LatticeVale gives a just-started gateway a bounded settle window and proves whether the current default host gateway is already converged by checking its exact s6 PID, fresh `gateway_state.json`, the complete installer-managed non-standalone `served_profiles` set, and PID stability. A migration command timeout/nonzero result is accepted only after another bounded settle window proves that exact live convergence; the status alone is never treated as success. Matrix-enabled routes additionally require the correct runtime adapter to be connected (`matrix` on default/standalone gateways, `<profile>:matrix` on the shared host gateway). `.installer-gateway-multiplex-owned` records ownership but is not accepted as live-health proof; a missing marker can be restored after live convergence is proven, while a stale marker causes verification/migration recovery rather than a false healthy result. Already healthy connected gateways are preserved without unnecessary restart/remigration. LatticeVale records and restores only the temporary `gateway.standalone` values it sets during provisioning. A preexisting `gateway.standalone: true` remains a user choice and keeps its exact independent gateway. Because Hermes migration applies to the whole profile home, repair pauses migration when an active non-standalone gateway belongs to an unowned profile. Profiles, credentials, Matrix/E2EE state, data, and existing profile filesystem layout remain in place.


### 14.6.5 repeatable repair

The Windows Obsidian check now verifies an executable through registered Windows application locations, uninstall records, common installations, and optional Winget inventory. Confirmed installations are preserved; inconclusive evidence remains UNKNOWN rather than being treated as absent. Resource-policy source-option identity now selects durable resource-relevant inputs rather than transient repair/backup/Windows integration controls; unchanged legacy full-options hashes with valid document integrity are accepted for compatibility. Pre-migration shared-gateway live readiness now receives up to twelve checks separated by two seconds, preserving already converging processes. Windows storage display normalizes a drive's trailing colon. Added deterministic preservation fixtures; the live Windows/WSL end-to-end path still requires verification on its target host.

## Windows recovery hints and QMD OOM diagnostic follow-up (14.6.5)

Windows add-on/shortcut/Tailscale results are verified from live Windows state and written into `.installer-state.json` at the end of the installer run. The writer preserves all Linux-stage keys and commits only its Windows snapshot atomically. A `STATE_WRITE_ERROR` means the snapshot was not confirmed; an `EVENT_LOG_WARNING` means the state was successfully saved but the optional event log failed. This follow-up does not reauthenticate Tailscale or modify previously matching Serve routes.

An OOM marker (`Docker inspect .State.OOMKilled`) on an otherwise running `hermes-qmd-indexer` indicates a kill during the current container lifecycle but does not establish *when* it happened or whether memory exhaustion is continuing. Repair can correctly keep an unchanged resource-policy fingerprint and allocation while the OOM marker remains; an explicit unresolved-OOM warning and `./manage.sh audit` remain the appropriate health signals. Do not restart an otherwise healthy container or increase its memory ceiling solely to clear a marker. If the audit remains PARTIAL, examine actual container memory use/limits and recent memory events before adjusting policy.

### Runtime resource borrowing and repair

Resume / repair stops the optional `latticevale-resource-burst.timer`, restores
verified dynamic CPU/RAM limits to Compose baseline before normal repair, and
then reinstalls/re-enables the timer. If the controller reports a failed
restoration, inspect `data/latticevale/resource-burst-state.json` and the
live Docker limits; retain the existing backup and select the minimal
configuration reconciliation supported by the evidence. The controller is
inactive when a user Compose override changes anything beyond the verified
Hermes image/pull-policy selection. The bootstrap and controller both check
the effective Compose model; an image-only override remains eligible. See
`RESOURCE-POLICY.md`.

## 14.6.8 verification notes

Option 1 checks latest-supported managed software on every run, without a 30-day waiting gate. `MANAGED_REPAIR_REFRESH_DAYS` remains in the 14.6.x compatibility contract for older installers and validation; current update decisions do not use elapsed days. The read-only Linux state audit reports floating `:latest` image tags with **recorded** SHA-256 registry digests from `data/latticevale/managed-upstreams.json`. An unavailable digest is reported as unknown, never freshly fetched, and does not indicate compromise. Live Windows/WSL/Docker security and recovery qualification is still required.

Current package: v14.6.8. For safety and release details see [CHANGELOG](CHANGELOG.md) and [FUNCTION-INDEX](FUNCTION-INDEX.md) where applicable.

### 14.7.0 Hermes image convergence check

For the installer-managed Hermes stable channel, Option 1 resolves the effective Compose image and compares the local image ID with the owned container's actual image ID after confirming the registry digest. A difference requests the existing controlled refresh path; a missing container uses ordinary repair, and ambiguous ownership or unreadable metadata is unverified. Explicit custom Compose image selections are not treated as stale managed stable images. No canary is selected automatically. The pre-install backup and existing preservation rules still apply.

### 14.7.0 managed update detection

Honcho stable tag detection accepts both `v3.7.0` and `3.7.0`, orders versions numerically, and uses the peeled commit for annotated tags. Detection and refresh use the same deterministic version/tag ordering. Failed or malformed source probes are reported as `UNVERIFIED`; confirmed changes from other sources remain actionable. QMD version checks never pull images. A prerequisite-only result remains isolated from the full application refresh; Option 6 is still an explicit forced refresh.

### 14.7.0 prerequisite-only refresh and gateway evidence

When Option 1 confirms only Ubuntu prerequisite changes (for example `ca-certificates`), it runs the prerequisite package phase without forcing application image pulls, rebuilds, model validation or a new full-refresh handoff. Ordinary live repair can still perform necessary work; a pending full refresh is resumed, and confirmed Docker/application changes and explicit Option 6 retain the existing full refresh. Unverified update sources do not manufacture a full-refresh request. Git metadata for an owned Honcho checkout is read under its existing eligible stack owner; mismatched ownership or unsafe paths remain unverified. No global Git trust is modified.

The package/image/source phase is marked complete after its own verified profile/container step to avoid replaying completed refresh work if a later stage fails. This is not final installation success. The installer still requires all integration, gateway and resource checks to pass. API diagnostics now capture the pre-resource host readiness observation and bounded failure evidence before the existing exact default gateway recovery. The final readiness gates and once-only recovery policy remain strict.

Completed Matrix profiles use the verified shared host and its namespaced adapter when configured for multiplexing. Reapplying unchanged runtime environment values does not require a second named gateway restart. Changed or unverified shared-profile state requests final topology/gateway reconciliation through the existing checkpoints. A failed upstream shared-profile lifecycle request is not retried by opening an independent s6 slot. Explicit standalone and early provisioning retain their existing paths. The shared ownership marker is routing intent only; final API, Dashboard and Matrix checks remain mandatory.

## Upstream compatibility maintenance candidate

Resume / repair and Update / repair use the existing database-maintenance stage. On detected supported collation drift the helper writes `backups/collation-*` with `database.dump` and `backup.json` (hash, database and validation scope). Keep the whole private directory. This is a logical database-specific backup, not the full stack `restore --plan` format; restore testing must use a separate matching PostgreSQL environment. Unsupported conditions and failures leave an explicit warning; do not merely refresh version metadata. The normal VACUUM (ANALYZE) still runs.

A successful gateway Webapp migration records `data/latticevale/webapp-migration.json` and private `backups/webapp-migration-*` copies of the original configuration and runtime launch environment. Do not manually remove that journal or share the backup: it contains credentials. The normal Windows shortcuts and published Dashboard ports retain their existing meaning, even though the UI changes. Re-authenticate using the existing credentials; feature parity and remote-device access must be verified separately. A failed migration attempts rollback and verifies the original service. An interrupted rollback remains pending until the installer verifies the restored launcher and normal readiness gates. If rollback does not verify, preserve the journal and report the failure instead of resetting profiles or credentials. Custom Compose overrides or an upstream image without the compatible legacy-to-Webapp path are deferred.

Read-only local verification of a migrated Webapp: `bash ./configure-stack.sh --verify-managed-webapp` from the WSL stack. This does not establish remote browser authentication or full feature parity. The maintenance candidate has not yet been exercised on live PostgreSQL or Docker.

## Managed Hermes plugin updates

Option 1 and Option 6 check installer-selected plugin roles independently of server and image updates. Bundled adapters remain on the Hermes image lifecycle, and LatticeVale-generated plugins remain on integration regeneration/verification. For the official local Honcho catalog provider, eligible noninteractive updates use upstream's existing transaction. The catalog verdict follows the package/image updater: available, none or unknown. Each applicable profile is rechecked before mutation; confirmed eligible updates are applied automatically, without routine confirmation. Unverified or current pins are not updated. If Hermes requires additional dependency or capability consent (for example `honcho-ai>=2.5.0,<3`), automatic maintenance reports the refusal and defers that profile without prompting or granting consent; other eligible profiles continue. To explicitly review such a refusal or a missing selected catalog provider, run `python3 -B ./managed-plugins.py apply --stack "$PWD" --review-required` as the stack owner from the WSL stack directory, then run normal repair to verify activation. Conflicting, disabled, custom or held plugins are preserved. Pending activation requires both gateway recovery and profile-level upstream activation evidence before clearing. If activation remains unverified the journal remains and the normal stack can still be healthy. No global auto-update, blanket approval or force flag is set. A healthy gateway does not prove real memory retrieval or an existing chat's dependency generation.

### Activation and server image evidence (same-version 14.7.2 corrective overlay)

The installer can repair an initially stopped installation; do not pre-start it solely because an independent preflight check is unresolved. After a successful catalog publication, the selected PM generation and memory-provider-specific loader are checked separately from the generic plugin summary. The activation journal is retained for unavailable or ambiguous evidence, not cleared merely because the gateway restarted. A positively identified older generation may receive one restart per exact managed gateway/generation. If that attempt is interrupted or does not converge, the journal stays pending; review the actual managed slot before an operator-directed restart.

A Honcho runtime/tag mismatch cannot establish which legacy image was built from the selected source. When source, clean build context, official origin, stable tag and effective image ownership are verified, the installer offers an explicit scoped rebuild. It records `data/latticevale/honcho-build-receipt.json` for a stable successful build, then verifies the intended image and API readiness before reconciling the deriver. A matching receipt is reused without rebuilding or asking for confirmation. Only an owned service with a differing image ID is force-recreated; the replaced container ID and intended image must both verify, and an already-aligned service is preserved. Concurrent external Docker/tag/source mutation is outside the installer transaction; do not run other update commands concurrently. Existing Compose/resource-controller ownership and recovery rules remain authoritative. No database reset or general image refresh is requested by this path.


## 14.7.2 same-version runtime verification corrective overlay

- Honcho plugin 1.3.0 uses canonical underscore profile keys and schema-2 host-local configuration. Legacy dotted keys remain readable; ambiguous or custom settings are not rewritten. Existing peers and workspace identities are preserved. Maintenance reassesses each managed profile, distinguishes explicit exclusions from unresolved activation, and records deferred catalog/runtime checks independently. Configuration and fresh-provider readiness are not proof of memory I/O.
- The resource-only refresh exits before installer state initialization. Configuration state is atomically published with execution identity and a per-stack directory lock; state history and prior interrupted-run evidence are retained. This does not serialize every external Windows/bootstrap operation.
- Stopped-runtime preflight is deferred, APT selection matches managed backend prerequisites more closely, valid shortcuts are preserved, and Serve mapping observations no longer claim connectivity. Audit output distinguishes unavailable storage measurements, profile configuration, activation, recorded maintenance and backup candidates. Normal repair may remove only old controller temporary files older than authoritative state while holding the existing controller lock and with no pending transaction. The resource controller is unchanged.
- Baseline `df4815147c4b74f7d8436842045f83677a314621`. No live Windows/WSL qualification is claimed. No speculative deletion of Tailscale routes or removal of distinct readiness checks is included.

## v14.7.5 plugin and research verification

- **Honcho compatibility:** the adaptive transport timeout is written to each eligible managed profile's supported `config.yaml` `honcho.timeout` fallback rather than the removed legacy JSON key. Preserve explicit YAML/environment settings and migrate only a provable former local timeout without touching host identities. An upstream schema-2 backup may provide the former setting; ambiguous or custom selections defer.
- **Managed plugin verification:** `python3 -B ./managed-plugins.py verify --stack "$PWD"` as the stack owner separates catalog availability, generated manifest identity, live dependency activation, fresh-profile effective timeout, and Honcho HTTP readiness. It does not update plugins, grant consent, clear journals, restart services, or assert actual memory I/O. Existing active chats may retain their original configuration.
- **Kanban research:** the existing generated policy declares `provides_hooks: [pre_tool_call]`. Strongly identified exhaustive research created through supported Hermes tool calls gets workload-bounded goal mode and an append-only evidence contract, subject to explicit goal-mode opt-out. The completion/review hook reconciles source pages, dates, unique document IDs/URLs, attachment digests, and reviewed/untruncated item records. It does not guarantee the truth of remotely reported totals or the model's reading, or intercept direct operator CLI/dashboard transitions. No new upstream plugin, package, or global update authority is introduced.
- **Preservation:** install-options schema 24 and runtime policy schema 13 are unchanged; a consistent 14.7.4 -> 14.7.5 repair stages the updated integration revision without forcing unrelated software refresh. Retain backups and verify live Windows/WSL, gateway, and research workloads separately.

For the built-in verification run from the installed WSL stack:

```bash
cd ~/hermes-stack
python3 -B ./managed-plugins.py verify --stack "$PWD"
```

An available catalog pin is not an instruction to install it blindly. Normal repair retains consent and restart gates; do not use the verifier to infer that existing chats reread config. For generated nested plugin doctor use the full path reported by verify (default: `/opt/data/plugins/web/latticevale-web-extract`; named profiles under `/opt/data/profiles/<profile>/plugins/web/latticevale-web-extract`). The upstream doctor diagnostic is separate from updater scope.
