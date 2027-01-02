# LatticeVale 14.7.4 Troubleshooting

## Hermes reports context too long immediately after reset

Supporting infrastructure: Honcho dependency startup now uses a bounded CPU-aware Compose timeout. A port-binding conflict is diagnosed without automatically stopping an unrelated instance or broadening local repair into image refresh. Container OOM evidence is reported separately from Compose exit codes.


For `insufficient live WSL headroom for isolated staging` or `candidate adapter did not exactly match saved adapter`, install the latest qualification repair and run Option 1 with `QUALIFY`. The repaired installer waits for the managed gateway's verified idle state and measures actual memory after shutdown; no manual memory/adapter edits are needed. WSL's native adapter names may contain terminal NUL padding. A remaining admission or runtime failure is a real unresolved qualification result, not permission to override authentication, context or GPU identity. Review the qualification log and the Windows terminal outcome.

For `NameError: name 'ParallelStyle' is not defined` during candidate model loading, do not raise the WSL CPU or memory ceilings to solve the import error. Apply the dependency-repair overlay, run Option 1 and approve `QUALIFY`. The installer creates its versioned Transformers 5.10.2 candidate environment without overwriting the prior environment. If `model-import` fails, inspect `dependencies.log`; a later inference-stage failure is separate. The pre-bootstrap bundled audit also stages the missing `directml_context_qualification.py` module; do not copy ad hoc files into the active stack.

The observed Hermes 1.1.2 minimum is 64,000 tokens. The legacy DirectML gateway supports 32,768 or less; a 900,000-token dashboard setting does not change the runtime. A valid bearer token and short successful inference are separate from context compatibility. Run Option 1, retain DirectML as primary, and approve `QUALIFY` to test the pinned replacement and proceed with normal repair if it passes. Inspect private logs under `~/hermes-stack/data/directml/qualification-qwen35-v510/` for failure details. Use chat completions and the installer credential, not an unauthenticated endpoint or the embedding model. See [GPU backends](GPU-BACKENDS.md#directml-64k-candidate-qualification).

## v14.7.4 final gateway check diagnostics

The gateway-readiness overlay reports `kanban_gateway_check=<name>` when the final verifier fails. Fixed labels distinguish Hermes container/CLI/API, dashboard, Matrix host/container API, default and profile adapters, multiplex ownership/roster and Kanban CLI. The label is stored in the installer stage detail and displayed in the console; it contains no profile name or captured command output. The existing verification gates are unchanged. A label identifies a failed observation, not necessarily its root cause. Share the label and relevant redacted installer output. DirectML may bind to the Docker host-gateway address rather than 127.0.0.1; use `./directml-gateway.sh status`. A disabled DirectML systemd unit can be intentional when autostart is not selected; validate active runtime and chosen policy separately.


## Source validation reports retired or missing files

A retired-source failure means a path listed in `installer/PATCH-DELETE.txt` remains in the tree or Git index. Apply the matching source overlay, run the finalizer from the repository root and review/stage the intended retired tracked paths before repeating syntax validation. A missing tracked Python/Bash file outside that list is a different error: restore the correct file from the authoritative source rather than hiding the error. Neither failure requires resetting WSL or removing stack data. See [Release](RELEASE.md#source-overwrite-patch-cleanup).

If the direct Tailscale HTTPS check fails, inspect the selected address, DNS, certificate trust and service-specific evidence; the corrective probe intentionally ignores automatic curl configuration. Do not bypass certificate validation to obtain a PASS.

## 14.7.2 corrective overlay: stopped-stack readiness and scoped search-image maintenance

- Option 1 recognizes a confirmed Valkey/SearXNG image-only update independently from the legacy full managed refresh. It rechecks the official selected image and owned Compose container, pulls only the named service when the registry digest differs, and explicitly recreates only a stale owned container. A retained stale container is an error; a current one is left alone. An interrupted pull is rediscovered from the running container image identity. A mixed or other update class still uses the existing compatibility-bounded refresh; this overlay does not generalize every upstream update class. Explicit Option 6 and unfinished full refreshes retain their existing contract.
- Resume starts the required existing Hermes image before runtime/profile operations even when configuration checkpoints can be adopted, and uses a bounded CLI readiness check. Selected service health gates must return success. No manual pre-start is intended; actual stopped-stack Windows/WSL/Docker qualification remains required.
- A saved resource snapshot is not the same as a verified live allocation. A stopped/unavailable Hermes defers the pre-repair probe; the existing final resource controller owns verification/recovery. The audit distinguishes stopped services and unverified dynamic-vs-static differences, and retries complete snapshot verification when a controller tick may have raced the observation. The allocation algorithm is unchanged. The actual reason the previous snapshot and live limits differed is not yet established.
- The shared-gateway plugin probe checks the exact default s6 PID and the root runtime roster with the same heartbeat/process-birth requirements used by the gateway topology verifier. It preserves explicitly standalone profiles, upstream consent, and independent per-profile activation journals. Honcho build-receipt status is reused through the nonroot authoritative helper. A pending activation journal is surfaced at final completion rather than asserting fully verified plugin operation.
- The canonical runtime-policy JSON is not rewritten solely for a new generation timestamp. Bootstrap reuses a successful APT index refresh within the same run when its source inventory is unchanged. Other resource-policy/architecture generators and the existing availability-phase APT refresh remain unchanged.
- Windows writes a timestamped installer phase log beneath `%LOCALAPPDATA%/LatticeVale/logs/`; Linux records named reconciliation operations and failure function/line/status in `logs/installer-events.jsonl`. Run `python3 -B state-audit.py --stack . --strict --timings` from the stack directory for bounded probe timing/status on stderr. These are intentionally structured diagnostic logs, **not a complete console transcript**; collecting arbitrary upstream interactive output would risk recording credentials. A full redacted transcript and independent sub-operation restart checkpoints are not implemented in this overlay.


## 14.6.8 second recurrence: CPU envelope or invalid Windows relay JSON

If Option 1 already starts 12/12 managed containers but reports `replacement allocation exceeds permitted CPU envelope`, inspect the read-only resource snapshot for a new container ID at canonical CPU after an earlier verified quota donation. A reported 3650m/3600m CPU overage may arise independently of the 32 MiB memory overage; never infer the memory patch itself has failed. The corrected controller reclaims only CPU capacity established by verified ownership, policy, original lease, service floor and Docker identity. No WSL reset or arbitrary CPU-cap override is appropriate.

If Linux repair fails and the rollback prints `Invalid JSON primitive: .`, it could not parse its own prior Windows relay config. The corrective fallback preserves malformed JSON as `.invalid-*.bak`, regenerates only a previously exact-owned relay from persisted selected ports, and validates real loopback forwarding. If the task/config does not match installer ownership, LatticeVale fails closed; inspect its relay log rather than disabling Tailscale security. On a healthy relay, Option 1 should leave it running throughout Linux repair to avoid an unnecessary 502 outage.


## 14.6.8: Option 1 fails with memory envelope error and remote Matrix/Dashboard show 502

Distinguish the Linux resource failure from the remote transport failure. On the observed machine, all 12 Docker containers were running, Windows direct Dashboard/Matrix returned HTTP 200, bridge ports 19119/18008 refused connections, and the Tailscale HTTPS endpoints returned 502. The failed installer had stopped its previously owned relay before Linux resource reconciliation. This patch attempts to restore a verified pre-existing relay on installer failure; it does **not** change any user's Tailscale ACLs, Windows native Ollama, WSL distro, or Matrix identity.

For `replacement allocation exceeds canonical memory envelope by 32 MiB`, inspect the read-only controller snapshot and live container IDs. Previously recreated QMD and QMD Indexer restored 16 MiB each, leaving the live allocation 32 MiB above budget. The corrected controller first considers safe returned donations from authenticated replacements, with all existing cgroup margins/floors and crash journal protections. If current usage no longer has safe headroom, repair still stops and reports why; do not force a memory reduction or interpret a 502 as proof that Synapse itself failed.


> **v14.6.2 Patch:** fixes the original v14.6.2 Linux bootstrap staging typo that duplicated an `install -m 0644 ... \` command immediately before the `compatibility.conf` copy. The defect could stop Resume / repair or Update / repair with `install: target .../compatibility.conf: Not a directory`. The patch changes no schema, data layout, managed-update policy, database-major bounds, DirectML/PyTorch compatibility envelope, or explicit user overrides. Apply the patch and rerun the installer; no uninstall or data reset is required.


> **v14.6.6 current-release update policy:** installer-managed application software now uses latest-supported stable upstream resolution when a managed refresh is due; Option 6 forces that refresh after the per-run pre-install backup choice. Mutating existing-stack modes (Options 1, 2, 4, 5, and 6) offer the backup skip choice with live progress. A per-run Ubuntu APT refresh choice appears when refresh is planned or its need cannot be determined; targeted package installs still run when skipped. Explicit overrides remain preserved, stateful database/cache majors stay compatibility-bounded, and PyTorch/DirectML remains a qualified ABI envelope. Exact resolved artifacts are recorded in `data/latticevale/managed-upstreams.json`.


## Tailscale remote access reports PARTIAL or FAIL

For v14.6.5, installation does not use an independent remote-peer challenge. `PASS` means the Windows Tailscale prerequisites, local relay, Serve listener, and selected Matrix/Dashboard route passed local checks. It does not prove a particular phone or laptop can connect; permitted tailnet devices use the displayed service URL after installation. A remote device that cannot connect should be diagnosed from its tailnet membership/ACL, DNS, and browser or Matrix client path independently of the installer run.

For `DNS` failure or an Android client that says **DNS unavailable**, verify the Tailscale Admin Console DNS configuration, MagicDNS/HTTPS availability, and the phone's **Use Tailscale DNS settings** state. LatticeVale can validate and normalize the Windows client, but it cannot silently rewrite tailnet-wide DNS policy. For `TRANSPORT`, `TLS`, or `SERVE`, keep the generated remote-access log and rerun Resume / repair after correcting the reported layer.

The focused Windows log is written under `%LOCALAPPDATA%\LatticeVale\logs\remote-access-*.log` (with a temporary-directory fallback if needed).


## Matrix works in a browser over Tailscale but a client cannot sign in

For a Tailscale-exposed Matrix install, test the public `/_matrix/client/versions` endpoint and `/.well-known/matrix/client`. The v14.6.1 hardening retained in v14.6.2 requires the well-known response to advertise the exact Tailscale HTTPS base URL and requires the login endpoint to expose a flow before the installer keeps its Matrix Serve mapping. Resume / repair with the full v14.6.2 release to reconcile an older false-positive mapping.

If those checks pass but a client still rejects the homeserver, capture the client-visible error plus the public `/_matrix/client/v3/login` response. The inherited v14.6.1 behavior deliberately does not change the authentication backend, `server_name`, or existing Matrix IDs; troubleshoot authentication separately from the Tailscale transport/discovery path.


## DirectML fail-closed and high-CPU checks

If DirectML was configured with no Ollama text fallback, a DirectML worker/model failure is expected to leave local text inference unavailable rather than silently switch to Ollama. Resume / repair removes any legacy forced-fallback marker under this policy. For unexpected CPU saturation, inspect `resource-policy-report.txt`: policy v13 records system headroom, DirectML reserve, Docker envelope, aggregate Docker allocation, and per-service quotas. The aggregate Docker allocation must be at or below the Docker envelope.

## Repair fails after generating configuration

Use the reported stage and reason code. Do not immediately recreate the distro. Run the read-only diagnostics and rerun Option 1 after correcting the prerequisite. Current generated options/policy must validate through the canonical architecture layer before downstream service work continues.

## Windows sees a GPU but WSL reports no Linux GPU adapters

That is not enough evidence to declare all GPU acceleration broken. Check each route separately:

- DirectML: `/dev/dxg`, projected D3D12/DXCore libraries, DirectML runtime/tensor probe;
- CUDA: WSL NVIDIA runtime/device visibility;
- ROCm: `/dev/kfd` and DRM topology;
- Vulkan: DRM render device plus runtime execution proof.

CPU fallback remains valid when no GPU backend is usable.

## DirectML tensor probe passes but the model self-test has no HTTP response

A passing tensor probe proves the WSL DirectX bridge, `torch_directml` import, selected adapter, and a simple device operation. It does **not** prove that every Transformers model/operator used during generation is supported. Current v14.6.6 retains the v14.6.0 protection for the pinned Qwen2/Qwen2.5 path from known DirectML causal-mask `masked_fill`/in-place-mask failures and fixes the fail-closed helper used when Ollama text fallback is disabled.

On Resume / repair, LatticeVale rebuilds/revalidates its isolated DirectML environment and retries the model self-test. If the HTTP request still terminates, the self-test now prints the bounded curl error and the last 120 lines of `logs/directml-gateway.log` before applying the configured fallback policy. With fallback `none`, this remains a hard fail-closed result; with a configured Ollama text fallback, LatticeVale may activate the bounded fallback marker and continue. Do not interpret a successful standalone system-Python tensor test as proof that the managed model-generation path is healthy.

## DirectML gateway uses Ollama fallback because memory capacity is unavailable

If the gateway reports `DML_VRAM_CAPACITY_UNAVAILABLE`, do not install arbitrary WSL GPU packages or disable the safety check. Current 14.6.5 first tries the DirectML runtime's own capacity API, then the canonical PNP-correlated Windows memory inventory. Discrete dedicated memory and UMA/shared memory are handled differently. If neither produces a trustworthy bounded admission ceiling, DirectML intentionally falls back rather than loading an unbounded model.

Run Option 8 or `./directml-gateway.sh diagnose` and inspect the selected adapter, declared memory source/confidence, `/dev/dxg`, D3D12/DXCore bridge libraries, and tensor result. Windows/WSL projection or vendor-driver failure is a host prerequisite problem; successful projection with missing/mis-correlated canonical memory is a LatticeVale diagnostic/admission problem.

A DirectML runtime fallback is transient health state. It should not by itself make `runtime-policy.json` stale when the policy topology and host reserve remain conservative; Resume / repair may retry DirectML after a material hardware/driver/WSL fingerprint change.

## DirectML chose the wrong GPU

Run `./directml-gateway.sh diagnose` and `./manage.sh diagnose-backends`. Explicit adapter identity is applied before DirectML import and verified again in runtime. If the explicitly saved adapter no longer exists, LatticeVale preserves the saved intent but does not silently redirect it to an unrelated device.

## Resource policy says stale

Run `./manage.sh diagnose-policy`. Hardware/backend fingerprint changes intentionally invalidate dependent derived policy. Option 1 regenerates it using the canonical budget API.

## Patch ZIP versus full release

The repository patch ZIP contains only changed/new repository files relative to the declared parent release. It is not a live-stack overlay. Existing installations should always be updated/repaired through the full release installer.

## 14.6.7 repaired-container memory-budget mismatch (2026-11-13)

A Compose replacement can legitimately restore a canonical memory limit while other healthy containers still hold verified dynamic leases. In the recorded 12-container case `synapse-db`, `searxng`, and `honcho-db` changed IDs; Honcho DB alone returned from 192 to 208 MiB. Live limits totaled **10,528 MiB** against a **10,512-MiB** canonical budget. The prior `replacement allocation exceeds canonical memory envelope` error is an allocation accounting/snapshot recovery issue, **not evidence of WSL account loss**. The current budget-recovery code attempts the smallest safe 16-MiB adjustment from an unchanged service with sufficient cgroup charge headroom, preserving Ollama's loaded memory; it fails safely if no donor qualifies.

Do **not** attempt direct `docker update --memory`, delete the controller snapshot, forcibly kill loaded Ollama models, or reset containers to bypass the error. Use the read-only `resource-burst-controller.py --verify --stack ~/hermes-stack` first, inspect `journalctl -u latticevale-resource-burst.service --no-pager -n 50`, then rerun the verified installer with Option 1 and backup after source/CI qualification. The new recovery is source-tested, not yet proven on the user's actual WSL machine. See [Resource Policy](RESOURCE-POLICY.md) and [Diagnostics](DIAGNOSTICS.md).

### Resource bursts are not occurring

Check `systemctl status latticevale-resource-burst.timer` and
`journalctl -u latticevale-resource-burst.service -n 50 --no-pager` inside WSL.
The scheduler deliberately leaves quotas at their safe Compose values when
systemd/Docker/PSI evidence is unavailable, a selected container is missing,
`compose.override.yaml` exists, a newly observed OOM/pressure event appears,
or traffic has not met the sustained demand/idleness thresholds. A stale
Docker OOM marker alone does not establish a new OOM event. Run the read-only
`python3 ~/hermes-stack/resource-burst-controller.py --verify --stack ~/hermes-stack`
check for the exact policy/ownership snapshot before using Resume / repair.

## Adlice Protect flags Element Desktop

Element Desktop is a separate Windows Matrix client; LatticeVale's managed
Matrix service is Synapse in Docker. LatticeVale does not own Element's
Windows executable or Adlice's malware signatures. A scanner alert by itself
cannot establish whether it is a false positive or an actual malicious file.

Run the optional **read-only** inspection from PowerShell at the LatticeVale
repository root:

```powershell
powershell.exe -NoLogo -NoProfile -File .\tools\Audit-LatticeVale-Element-Adlice.ps1
```

The script enumerates common Element executable locations and running instances,
prints file SHA-256 and Windows Authenticode signature results, and tells you
how to export Adlice's exact detection details. It never modifies antivirus
settings, adds exclusions, repairs Element, or downloads programs.

In Adlice Protect/RogueKiller, examine **History > Reporting** or the relevant
scan result report. Note the precise detected file path, detection class,
SHA-256, and signature version. Compare that path with the signed Element binary.
Update Adlice's scanner signatures and Element through official distribution,
and report a suspected false positive to Adlice with the detection evidence.
Do **not** automatically exclude the Element install folder, disable scanner
protection, or restore quarantined files without independently verifying them.
Until the detection is resolved, the browser-based Matrix client at
`https://app.element.io/` avoids depending on a disputed local Windows binary.

### Managed plugin dependency or capability approval

The message `The update declares new Python dependencies (...)` means Hermes refused an unattended catalog update before publishing the new plugin. It does not identify an outdated Honcho server. Automatic maintenance now defers this refusal without prompting; current and unknown pins are not changed, while other confirmed eligible updates proceed. If you explicitly want to review a deferred upstream approval, run `python3 -B ./managed-plugins.py apply --stack "$PWD" --review-required` as the stack owner from the WSL stack directory, then run normal repair to verify activation. Accept or decline the actual dependency and capability list; no approval is assumed. `DEFERRED` means the update/activation is not verified, not that the dependency was installed. A `pending` journal is not proof of a changed plugin; after an uncertain transaction it is kept until the gateway and plugin-level activation are verified. A local Honcho image/tag mismatch without a build receipt is independently unverified and is not automatically reconciled.

## 14.7.2 activation and Honcho image mismatch

If catalog publication succeeded but activation remains unverified, preserve the pending activation journal. The installed memory provider's dependencies and loader are distinct from the generic activation registry and the running gateway's generation. A missing lease or unsupported probe is not proof of stale code. Do not repeatedly restart the stack or delete the journal to suppress the message. If the installer identifies a legacy local-tag/running-image mismatch, a narrowly scoped new managed Honcho build requires approval; declining retains the current services. A recorded build receipt can authorize the existing scoped repair on the next run without a rebuild prompt. Only verified stale API/deriver containers are force-recreated. A retained old container ID or wrong image is explicitly reported with the failing stage; do not delete the receipt or databases to retry. If Kanban's bounded list probe times out, its database is not thereby proven broken. Do not reinitialize or delete the boards.


## 14.7.2 same-version runtime verification corrective overlay

- Honcho plugin 1.3.0 uses canonical underscore profile keys and schema-2 host-local configuration. Legacy dotted keys remain readable; ambiguous or custom settings are not rewritten. Existing peers and workspace identities are preserved. Maintenance reassesses each managed profile, distinguishes explicit exclusions from unresolved activation, and records deferred catalog/runtime checks independently. Configuration and fresh-provider readiness are not proof of memory I/O.
- The resource-only refresh exits before installer state initialization. Configuration state is atomically published with execution identity and a per-stack directory lock; state history and prior interrupted-run evidence are retained. This does not serialize every external Windows/bootstrap operation.
- Stopped-runtime preflight is deferred, APT selection matches managed backend prerequisites more closely, valid shortcuts are preserved, and Serve mapping observations no longer claim connectivity. Audit output distinguishes unavailable storage measurements, profile configuration, activation, recorded maintenance and backup candidates. Normal repair may remove only old controller temporary files older than authoritative state while holding the existing controller lock and with no pending transaction. The resource controller is unchanged.
- Baseline `df4815147c4b74f7d8436842045f83677a314621`. No live Windows/WSL qualification is claimed. No speculative deletion of Tailscale routes or removal of distinct readiness checks is included.

After final gateway action, gateway-state/Matrix-adapter failures trigger at most four complete verification attempts with short waits. Each attempt must pass all checks; unresolved errors still fail the stage with a diagnostic label. This is not evidence that all such failures are transient.


## v14.7.5 Matrix E2EE preflight

The profile stage checks mautrix with the Hermes vodozemac compatibility shim when vodozemac is installed, and accepts legacy olm otherwise. A failed check stops profile setup without deleting crypto stores or changing profiles. Verify the running Hermes image and its Matrix dependencies before retrying repair. Live encrypted messaging still requires target-system verification.
