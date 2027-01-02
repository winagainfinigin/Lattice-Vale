## v14.7.5 current release

The Matrix E2EE source correction accepts vodozemac and legacy olm. The CI corrective overlay aligns release identity checks and documentation. Live Matrix qualification remains outstanding.

## v14.7.4 — cumulative patches and reliability

> **DirectML compatibility overwrite:** Applies to the matching verified v14.7.4 source baseline. Rebuild the public release after applying and validating this source overlay; do not reuse an old release archive checksum. Live Windows/WSL, GPU, Matrix, fresh-install and repeat-repair tests remain distinct from source checks.

> **v14.7.4 current release candidate**: cumulative patch consolidation. The 154-fixture contract, Windows CI and opt-in live qualification remain release gates. Do not move existing release tags. The original cumulative overlay targets its verified 14.7.3 baseline. The subsequent pre-test corrective and documentation overlays target the complete 14.7.4 source and must be applied in that order. Follow the source cleanup procedure below before validating or building. Legacy path names in `installer/PATCH-DELETE.txt` must remain exact.

- Validate resource bounds independently of saved/live equality; preserve bounded DirectML loans and reject invalid memory floors, ceilings, swap and aggregate envelopes. Journal safe above-baseline reductions for exact unchanged-topology leases under a reduced aggregate envelope; defer unsafe or unauthenticated changes.
- Normalize stable hardware identity separately from native Ollama runtime readiness and volatile probe error text. Keep backend capability observations and meaningful resource changes.
- Retain matching existing Windows relay where source and live ownership verify; avoid a competing instance self-test. Use platform-aware Honcho provenance before rejecting a top-level image-ID difference.
- Record explicit Windows lifecycle outcomes and shared Windows/Linux run identities; retain sanitized resource failure diagnostics. Track consecutive plugin maintenance deferrals for the next applicable explicit reassessment. Windows/WSL live qualification and broader topology/transaction recovery remain separate gates.
- Consistent 14.7.3 to 14.7.4 maintenance upgrades preserve schemas 24 and 13 and avoid a forced upstream refresh based on bundle version alone.

## Historical v14.7.3 — security and reliability release

> **v14.7.3 historical release**: security and reliability improvements. The 154-fixture contract, Windows CI and opt-in live qualification remain release gates. Do not move existing release tags.

- Security hardening covers restricted managed QMD build contexts, atomic private secrets, private backups, credential-safe diagnostics and extraction, negative API authentication probes, exposure observations, Matrix identity preservation, bounded Tailscale HTTPS recovery and managed agent guidance. See [Security](SECURITY.md).
- Bounded resource recovery uses verified alternate donors while preserving memory headroom checks, aggregate resource envelopes and existing swap policy. No model limits, resource quotas, schema or dependency pin changes.
- Classify the documented WinGet exact-list no-match HRESULT separately from errors; existing executable and registration safeguards remain. Avoid redundant starts of an already-running Windows relay, while keeping endpoint verification authoritative.
- Report inference as untested in passive health audits; add an explicit synthetic 1536-dimensional embedding check through the generated Honcho container route, with bounded execution and sanitized output. A timeout is unverified, not a diagnosis or authorization for restart/repair. Strengthen fresh/refresh embedding checks to require finite numbers and avoid an unload request after a failed probe.
- Ordinary consistent 14.7.2 to 14.7.3 maintenance upgrades preserve existing options and skip unnecessary forced upstream refresh. Native Windows/WSL, GPU, full lifecycle and application workload qualification remain required.

Apply the version-upgrade source overlay only to its exact reviewed source baseline, manifest SHA-256 `a829a6811574139e0bb82e3560a5480713f9fb55a6e1afed67c0307bf97e6785`. This is a source overlay; package the complete verified repository after applying it.

- **Historical 14.7.3 patch (consolidated into 14.7.4) — WSL networking compatibility:** accept Consomme (the current WSL name for VirtioProxy) in installer and relay detection, retain the compatible `virtioproxy` metadata spelling, and distinguish requested/saved policy from observed networking mode. Audits recognize NAT fallback, disconnected or unverified discovery without claiming transport success. Relay refresh avoids duplicate mode probes, invalidates cached targets on observed topology changes and suspends new forwarding when the backend is unverified or WSL reports disconnected networking. Prefer interface IPv4 addresses, use the hostname fallback only when necessary, exclude broadcast/invalid addresses, and constrain discovery probes to the remaining retry window. The installer now verifies selected Windows localhost HTTP routes rather than reporting a TCP listener as application readiness. Existing firewall, service-binding and host-recovery policies are unchanged. Microsoft WSL 3.0.5 Docker/socket issues require separate live qualification; this does not repair upstream WSL networking failures. The patch source overlay targets the 14.7.3 security/reliability release manifest SHA-256 `528652ea671455add11edc72766f0029159f68f69ea86f9443b13a94924a8059`. Do not move a published release tag.

## Historical v14.7.2 release candidate

> **14.7.2 corrective candidate:** See [final qualification checklist](RELEASE-14.7.2-QUALIFICATION.md). This is not a qualified public release.

Apply this changed-files-only overlay to exact 14.7.1 main commit `45152f09d1e9a772c043eecbc20f86eb416a4b36`. The 14.7.1 Actions package (archive SHA-256 `4a65c05db307d31c053832f92d6e25526eb9b3c9d12b0cc6eaeb4865f7e13f00`) supplies the manifest-scoped baseline. Verify the current source manifest before running Option 1. Never move an existing tag; publish 14.7.2 only after qualification. The options and runtime policy schemas remain 24 and 13. See [CHANGELOG.md](CHANGELOG.md) and [PATCH-NOTES.md](PATCH-NOTES.md).

> **Historical v14.7.2 current release note:** source candidate; the 154-fixture suite includes managed-plugin behavior tests through the repair-maintenance fixture. Windows PowerShell and live qualification remain separate gates.

## Historical v14.7.1 release

Release ZIPs are built from the exact version tag using `tools/Build-LatticeVale-Release.ps1`. The builder stages only files listed in `installer/SOURCE-SHA256SUMS.txt`, verifies the staged source, enforces the single `Lattice-Vale/` archive root, and rejects `.git`, bytecode, path escapes, and unmanifested files. It emits the ZIP, a SHA-256 sidecar, and a provenance record containing the source commit and archive hash. The release workflow uploads those artifacts for a matching semver tag; tag `14.7.1` must match this qualified tree.

Install-options schema 24 and runtime-policy schema 13 remain compatible. Hosted CI and the release package do not qualify the user's live Windows/WSL installation or GPU; use the opt-in [live qualification workflow](WINDOWS-INTEGRATION-TEST-MATRIX.md) only on a disposable marked stack. Keep the existing backup-first repair path for real installations.

## 14.7.1 source identity

- Declared base: GitHub main commit `44f3540da2c0f25d1af5a46e638960649b484251` (2026-12-08).
- The original `14.7.0` tag is `84714ffc47ee27f44e1c6b800f0ad0e27f4ac520` (2026-11-22); it predates the later same-version changes. GitHub’s comparison identifies nine later commits touching 35 files, with no divergence from the tag. It remains historical and must not be moved.
- `714200ae6cecd3e8134174a3622946fdde54149a` is the Ollama offload review's historical source base; `71ca6d940ad990b1a0e89cf7e3436bed370c14e3` is the subsequent development-review baseline. Neither is the current consolidation base.
- The declared base is authoritative because its current source manifest and included bytes identify the accumulated main source. 14.7.1 is the first release tag intended to identify this consolidated tree, after successful PR/CI validation.
- Current source overlay: apply to that exact base, not the old tag or installed WSL stack. Re-run the official manifest generator and verifier before committing. The full installer ZIP is manifest-scoped, not the entire Git repository; repository-only historical archives are excluded.
- The original consolidation retained the resource-recovery architecture. The subsequent
  **14.7.1 repository patch** is based on commit `beae47a6efdd90771f26837b6429b213f2b6bc62`
  and corrects a later canonical container replacement during a pending recovery. Apply
  its changed files only to that matching repository tree, then regenerate and verify
  the official manifest. Do not move an existing release tag or imply that a previously
  published 14.7.1 archive contains this patch. Live WSL/Docker/DirectML qualification
  and a new GitHub Actions run remain required.

## Historical notes: 14.6.7 cumulative budget-recovery + Element/Adlice documentation overlay (2026-11-13)

- **Distribution:** changed-files-only overwrite, not a standalone release or a direct WSL runtime patch. Apply over the complete *matching* 14.6.7 repository tree. Preserve `LatticeVale-Core/VERSION.txt` and all unchanged files; re-run `powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File .\installer\verify-release.ps1` from that root.
- **Included behavior:** the budget-aware resource-controller recovery handles only verified Compose replacements that return prior borrowed memory; it retains unaffected leases and requires safe measured cgroup donor headroom, a bounded 16-MiB rebalance, locking, crash journal, and rollback safeguards. It never knowingly accepts a live envelope excess or forces model unloading.
- **Security:** the optional Element/Adlice investigation helper collects executable identity and hash/signature evidence without modifying Windows antivirus settings or treating alerts as false positives.
- **Manifest:** the earlier complete source contained 237 managed files; the security audit helper adds one file (238 entries). Documentation changes require regeneration and exact-coverage SHA-256 verification. The manifest does not list itself to avoid a self-hash cycle.
- **Qualification:** confirm byte-for-byte reconstruction from baseline + cumulative overlay, all deterministic suites and Windows PowerShell 5.1/7 parsing, a **new** GitHub Actions run, and actual Ubuntu-D Option 1 repair plus repeat verification. Earlier passing CI or mocked tests do not establish end-to-end success. Accept the pre-install safety backup.

> **v14.6.7 source packaging (2026-11-07):** At that historical point GitHub main had
> v14.6.7 source. The original changed-files ZIP applied to commit `74050427`
> (14.6.6); a complete installer ZIP must instead be built from the fully
> reconstructed source, with one `Lattice-Vale/` root and a verified manifest.
> Existing installs must use preservation-first Resume / repair, never direct
> overwrite of `~/hermes-stack`. Live Windows/WSL/Docker qualification remains
> pending.

> **v14.6.6 Hermes dynamic s6 compatibility (2026-11-07):** Verify gateway slots under `/run/hermes-service/gateway-*`, preserving upstream `/run/service` for root-supervised static services. Use unprivileged s6 lifecycle operations, non-starting registration, bounded race handling, and secret-safe error types. Confirm fresh-install and Resume / repair with a live current Hermes image before declaring end-to-end success.

> **v14.6.6 bounded resource-burst patch release gate:** Preserve public
> 14.6.6 release identity; retain runtime-policy schema 13 and canonical
> policy 13 while introducing v14 bounded scheduling metadata. Validate all
> **151** fixtures across six shards, static auditing, manifest regeneration,
> source/content/ZIP integrity, and byte-identical overlay reconstruction
> against public commit `109977a013d167085f2fee78e0b759f2fe3a2bbf`.
> Confirm time/pressure-limited borrowing, ownership-aware static fallback,
> rollback, DirectML re-admission, repair restoration, and user overrides.
> Windows/WSL live load testing remains separately required.

> **v14.7.1 historical release:** `VERSION.txt` is 14.7.1. Canonical installer-options schema is **24**, runtime-policy schema remains **13**, and managed-refresh revision remains **5**. Schema-23 install options remain readable and migrate to schema 24 without introducing a user-facing Matrix relay-limit setting; interim schema-24 relay-limit data is tolerated but ignored.

> **v14.6.6 update policy:** Existing-install Option 1 checks current supported Ubuntu/Docker package candidates, installer-owned Docker image registry digests, the QMD npm release, and the official Honcho stable tag on every run, without a 30-day delay. It performs the existing compatibility-bounded managed refresh only when an update/missing managed component is established; otherwise it uses the local-first recovery path. Remote errors are reported as unverified and do not trigger a speculative refresh. Option 6 remains the explicit forced refresh. Selected user overrides, database major limits, native Windows Ollama ownership, and persistent state remain preserved. The deprecated `MANAGED_REPAIR_REFRESH_DAYS` value is retained for older metadata compatibility but is not a refresh trigger.

> **v14.6.6 Tailscale correction (carried forward from the v14.6.5 corrective overlay):** Dashboard and Matrix remote HTTPS may validate over IPv4, IPv6, or both. Certificate validation and direct-IP/no-proxy testing remain enabled. Windows listener enumeration is advisory when an authenticated HTTPS path and the selected application checks succeed; successful Serve mappings are retained rather than removed after a listener-only false-negative.


> **v14.6.5 remote-access/unattended release gate:** do not require or create a second-device page challenge during installation. Verify the Windows Tailscale prerequisites, local relay, Serve listener, and Matrix client API; adopt exact matching Serve targets without restarting them; require explicit approval before replacing a different target. Keep interim schema-24 relay-limit data tolerated but unused, and keep current unattended-upgrades prompts/options/docs absent while ownership-proven legacy cleanup remains.

> **v14.6.5 Matrix/gateway patch gate:** persist Matrix `server_name`, Element homeserver URL, and Tailscale hostname separately while keeping schema 24 backward compatible; existing Synapse `server_name` wins and is never rewritten. Fresh remote-capable installs resolve the authenticated Tailscale hostname before account creation. Validate remote access locally through the relay, Serve listener, and Matrix API; no peer page challenge is part of installation. Managed Hermes profiles migrate from temporary standalone setup to the shared upstream multiplexer. Accept failed migration commands only after fresh gateway-state, matching default s6 PID, and complete managed-profile verification; preserve user-owned standalone choices. Retain the pre-install backup progress/per-run skip, APT refresh progress/per-run skip, streamed Option 7 cleanup, and fast path for adequately provisioned WSL root filesystems. The v14.6.6 regression contract is 151 fixtures and must cover both 14.6.2 and 14.6.4 upgrade baselines.

> **v14.6.2 Patch:** fixes the original v14.6.2 Linux bootstrap staging typo that duplicated an `install -m 0644 ... \` command immediately before the `compatibility.conf` copy. The defect could stop Resume / repair or Update / repair with `install: target .../compatibility.conf: Not a directory`. The patch changes no schema, data layout, managed-update policy, database-major bounds, DirectML/PyTorch compatibility envelope, or explicit user overrides. Apply the patch and rerun the installer; no uninstall or data reset is required.

> **v14.6.6 update policy:** Existing-install Option 1 checks current supported Ubuntu/Docker package candidates, installer-owned Docker image registry digests, the QMD npm release, and the official Honcho stable tag on every run, without a 30-day delay. It performs the existing compatibility-bounded managed refresh only when an update/missing managed component is established; otherwise it uses the local-first recovery path. Remote errors are reported as unverified and do not trigger a speculative refresh. Option 6 remains the explicit forced refresh. Selected user overrides, database major limits, native Windows Ollama ownership, and persistent state remain preserved. The deprecated `MANAGED_REPAIR_REFRESH_DAYS` value is retained for older metadata compatibility but is not a refresh trigger.

> **Inherited v14.6.2 Patch release:** `VERSION.txt` must be 14.6.2. The release must pass architecture static checks, all deterministic fixtures, resume simulations, source-manifest exact coverage, repository-only release-content filtering, contamination checks, and ZIP member/byte verification. Canonical schemas are installer-options 23, runtime-policy 13, and managed-refresh revision 5.

> **Inherited 14.6.1 patch gate:** canonical installer-options schema is **23** and runtime-policy schema is **13**. The final gate must include schema-21→23 and schema-22→23 migration, durable GPU opt-out, all three DirectML text-fallback choices, role-separated Ollama behavior, the 3,328-case conserved-CPU property sweep, DirectML `no_grad`, fail-closed marker behavior, all six regression shards, both resume simulations, static/security/contamination checks, source-manifest verification, and validation of the freshly built ZIP contents.
> **v14.6.0 architecture gate:** `configure-stack.sh` must call the canonical options validator and resource-policy API rather than contain duplicate schema ceilings or host-memory formulas. DirectML must remain independent of Linux-native GPU inventory; explicit adapter preference must not silently redirect; CPU fallback must remain valid for otherwise-qualified systems.
> **v14.6.0 GPU portability gate:** full-capacity DXDiag/64-bit registry memory evidence outranks legacy lower bounds; UMA admission stays live-WSL-RAM bounded; generic DirectX 12 adapters may reach DirectML runtime proof; and transient DirectML fallback must change runtime-health state without changing the resource-policy backend fingerprint when topology is unchanged.
> **Inherited v14.6.1 Matrix/Tailscale gate:** a requested Matrix Serve mapping is publishable only when `public_baseurl` reconciliation succeeds, `/_matrix/client/versions` is reachable, `/.well-known/matrix/client` returns the exact expected `m.homeserver.base_url`, and `/_matrix/client/v3/login` exposes a flow. Authentication backend migration remains out of scope for this patch.
> **Release-content gate:** `LatticeVale-Core/release/release-content.json` declares repository-only paths. The normal release manifest/ZIP excludes those paths while source checkouts retain them.

> **14.7.4 installer source-verification corrective overlay:** The policy now names `.gitattributes`, `.gitignore`, and `.github/ISSUE_TEMPLATE/config.yml` as three exact optional repository-only metadata files. They are omitted from newly built installer archives and the source manifest. A patched source checkout may retain modified copies of those three files or omit them; the installer validates the policy and every other manifest-listed file exactly. The verifier checks all filesystem entries for unsafe paths/reparse points and still rejects unexpected unmanifested files, missing scripts, or modified installer/runtime code. Only these three exact metadata names are permitted; the release policy itself remains hash-verified. The original v14.7.4 release ZIP contains correctly hashed copies of all three, so the user's local byte differences were not shown to originate in release packaging or the hash algorithm. This is a deliberate packaging/verification policy refinement, not a claim that the original digest comparison was incorrect. Run the new `LatticeVale-Core/tests/v14.7.4-source-manifest-regression.ps1` using both Windows PowerShell 5.1 and PowerShell 7 before releasing. Run this regression against a small self-contained fixture, not a copied 262-file checkout: CI separately verifies every real release-file SHA-256 and archive coverage. The first CI attempt failed within the new regression fixture because the manifest contained a one-hex-digit error for an unchanged hardware-resource fixture; the expected and actual 64-character SHA-256 values looked similar in the CI log but were **not** identical. The follow-up uses ordinal digest comparison and tests the metadata exception, corrupt installer/policy, missing critical file, unexpected script and malformed manifest paths independently. Re-run both Windows jobs before regarding the fix as qualified; offline static checks are not a substitute. The subsequent push CI run #374 failed at the *synthetic fixture's* first source-file encoding check, not the release-manifest checksum comparison: `[Text.Encoding]::UTF8` wrote a UTF-8 BOM (`EF BB BF`) to a mock `.ps1` under Windows PowerShell 5.1, violating the installer source ASCII requirement at byte offset 0. The follow-up writes synthetic files using explicit BOM-free `[Text.UTF8Encoding]::new($false)` and asserts the script encoding **before** computing its test-manifest SHA-256. No production source-integrity rule was relaxed. A passing Windows CI run and release-archive verification are still required before declaring the change qualified. CI run #375 (commit `94f8433`, 2026-12-29 UTC) passed both PowerShell parsing and optional-metadata regression stages, but the full `installer/verify-release.ps1` step correctly rejected an incorrect digest for `LatticeVale-Core/tests/v14.5.42-hardware-resource-policy-fixtures.py`: `d6f2f7a5d315cb0bf26edd8b5b58f0670c1e25722f61d2a7a7e52407aa987de6` was entered where the unchanged source file and previously passing CI baseline have `d6f2f7a5d315cb0bf26edd8b5b58f0670c1e25722f61d2a7a7a52407aa987de6`. This is a manifest-generation/transcription error from the prior corrective overlay, **not** a failure of the exact-byte verifier or the source file. The follow-up restores precisely that digest and rehashes this documentation file. No installer/runtime logic changes are required for this failure; full Windows CI, manifest, and archive checks still must pass before claiming qualification.

> **GitHub packaging gate:** publishable archives must contain exactly one top-level `Lattice-Vale/` directory, no path traversal/reparse/symlink surprises, no generated bytecode/cache/private state, and no individual file over GitHub's 100 MiB regular-repository object limit. Community-facing README, LICENSE, CONTRIBUTING, SECURITY, SUPPORT, issue/PR metadata, and workflow files must describe the same v14.6.6 behavior.

> **Inherited v14.6.2 Patch release:** `VERSION.txt` must be 14.6.2. Run the canonical-architecture and release-policy fixtures, all inherited GPU/repair/preservation fixtures, static audit, both resume simulations, and the full 146-fixture deterministic contract. Hardware/backend/resource decisions must remain canonical and adaptive across qualified CPU-only, AMD, NVIDIA, Intel, DirectML, CUDA, ROCm, Vulkan, native-Windows, single-/multi-GPU, and heterogeneous systems; no production policy may target a fixed RAM or machine topology.
> **Mandatory v14.6.2 Patch release gate:** all six shards must total exactly 146 PASS / 0 FAIL / 0 SKIP. Both resume simulations must pass. Corrected v14.5.47 durable/schema-21 state must migrate preservation-first through schema 23 and regenerate derived architecture state. The exact original v14.6.2 parent plus the Patch repository update-files set must reproduce the qualified v14.6.2 Patch repository tree byte-for-byte, and a fresh full release ZIP must match the declarative release-content policy and source manifest.

> **v14.5.45 historical release gate:** `VERSION.txt` must be 14.5.45. Run `LatticeVale-Core/tests/v14.5.45-powershell-generic-list-compat-fixtures.py`, retained v14.5.44 DirectML preflight, v14.5.43 universal-repair, and v14.5.42 hardware-policy fixtures, static audit, and the full 138-fixture deterministic suite. PowerShell source must contain no `New-Object System.Collections.Generic...` construction; the GPU inventory and other generic-list helpers must use direct constructors and safe array conversion.
> **Historical v14.5.45 release gate:** all six shards must total exactly 138 PASS / 0 FAIL / 0 SKIP, with release shard 121-138. The exact v14.5.44 parent must reproduce the qualified v14.5.45 tree through its Git patch, and a freshly extracted release ZIP plus source manifest must match the qualified tree byte-for-byte.
> **v14.5.44 historical release gate:** DirectML admission uses the dedicated `/dev/dxg` probe with root retry and distinct bridge-library/probe-failure diagnostics; its release contract was 137 fixtures and exact v14.5.43→v14.5.44 round-trip.

> **v14.5.43 historical release:** `VERSION.txt` must be 14.5.43. Run `LatticeVale-Core/tests/v14.5.43-universal-repair-migration-fixtures.py`, the retained v14.5.42 hardware-policy fixture, static audit, and the full 136-fixture deterministic suite. Verify direct Resume / repair migration from recognized historical/versionless installer state, mandatory rollback-backup-before-refresh ordering, downgrade/future-schema fail-closed behavior, preservation of persistent data/identities/overrides, current managed-pin refresh, checkpoint convergence, and policy-v11 regeneration. Same-version repair must remain local-first.
> **Historical v14.5.43 release gate:** all six shards must total exactly 136 PASS / 0 FAIL / 0 SKIP, with release shard 121-136. The exact v14.5.42 parent must reproduce the qualified v14.5.43 tree through its Git patch, and a freshly extracted release ZIP plus source manifest must match the qualified tree byte-for-byte.

> **v14.5.42 historical release gate:** `VERSION.txt` must be 14.5.42. Run `LatticeVale-Core/tests/v14.5.42-hardware-resource-policy-fixtures.py`, retained `v14.5.4-vram-lowmem-fixtures.py`, retained `v14.5.3-directml-hybrid-fixtures.py`, static audit, and the full auto-discovered deterministic regression suite. Verify policy v11 RAM/CPU profiles, compact 4096-token/4096-MiB CPU-Ollama provisional behavior, per-GPU topology, shared DirectML/Ollama VRAM coordination, runtime `ollama ps` offload proof, Auto CPU re-budgeting, forced-GPU fail-closed behavior, native-Windows ownership boundaries, and exact existing-install Resume / repair preservation. Retain all v14.5.4 DirectML admission, v14.5.2 cleanup, v14.5.1 OOM/live-limit, and v14.5.0 planner guarantees.
> **Mandatory v14.5.42 reproducibility gate:** generated Compose, `.latticevale-resource-state`, audit, and `resource-policy-report.txt` must agree with the canonical resource object and its hardware/policy SHA-256 fingerprints. Run all six deterministic regression shards (exactly 135 fixtures, 135 PASS / 0 FAIL / 0 SKIP) with Python bytecode disabled and no cache/temp contamination. Reconstruct the exact v14.5.2 parent from the supplied lineage, prove its supplied forward patches recreate v14.5.3/v14.5.4, prove both v14.5.4→v14.5.42 and v14.5.2→v14.5.42 patches recreate the qualified tree byte-for-byte, then freshly extract the release ZIP and prove tree + manifest equivalence before hashing publishable artifacts.

> **Inherited v14.5.2 cleanup checks:** Run `LatticeVale-Core/tests/v14.5.2-release-identity-fixtures.py`, `LatticeVale-Core/tests/v14.5.2-option7-cleanup-fixtures.py`, the inherited v14.5.1 resource-policy/OOM/hardware/topology/model-aware/gateway fixtures, the v14.5.0 planner/foundation inheritance fixtures, inherited v14.4.85 reconcile/readiness/update-backup fixtures, and the full deterministic suite. Verify Option 7 is selectable only for a recognized managed stack, supports one/several/all bounded cleanup categories plus final confirmation, exits without entering normal repair/update stages, preserves containers/networks/volumes/tagged images/configured models/persistent application state/unverified backups, and never manipulates the WSL VHDX. Verify low-space recovery permits only Option 3 Verify or Option 7 Cleanup below the managed-repair storage floor. Also retain all v14.5.1 policy-v9/OOM/live-CPU-RAM convergence checks and v14.5.0 read-only planner guarantees.

> **v14.4.84 Patch 1:** keep `VERSION.txt` at 14.4.84. Run `LatticeVale-Core/tests/v14.4.84-patch1-matrix-gateway-readiness-fixtures.py` in addition to the existing v14.4.84 WSL shortcut fixture. Verify fresh install and Resume / repair both order Synapse readiness before Matrix gateway reconciliation, prove `synapse:8008` from inside `hermes-agent`, and advance the reconcile/gateway checkpoint revisions so initial-v14.4.84 installs execute the patch on same-version repair.

# Release checklist

## v14.5.47 same-version Patch 2 resource-policy checks

Historical v14.5.47 Patch 2 is retained as regression lineage, but v14.6.0 qualification must not target its observed machine shape. Sweep irregular and boundary CPU/RAM/model/GPU envelopes and assert budget conservation, monotonic/safe scaling, host/DirectML reserve bounds, per-service floors/caps, backend independence, and fail-closed behavior when selected workloads cannot fit. DirectML `/dev/dxg` validity remains independent of Linux-native GPU enumeration.

## v14.5.43 historical release / inherited WSL lifecycle checks

Run `LatticeVale-Core/tests/v14.4.84-wsl-shortcut-transport-fixtures.py` plus the full deterministic suite. The v14.4.84 fixture also verifies fresh-install shortcut creation uses schema 4 and the direct WSL `--cd` helper on first install, without depending on repair-only legacy-helper detection. Confirm the shipped shutdown launcher contains no targeted `wsl --terminate`; legacy owned-helper detection is exact/ownership-gated; mutating existing-stack repair performs bounded `wsl --shutdown` + `WslService` reset/re-probe before shortcut rewrite; the launch-recovery helper resets WslService after clean shutdown when elevated; no automatic HNS/vmcompute restart or distro/VHDX mutation is introduced; and the historical fixture verifies the then-current v14.5.46 identity only inside its archived compatibility context. Current repository/release metadata must identify v14.7.1.

## v14.4.83 Patch 2 public entry points

The canonical public Windows launchers in the release root are `installer/Install-LatticeVale.ps1` and `installer/Uninstall-LatticeVale.ps1`; `installer/verify-release.ps1` remains the release verifier. Lowercase `installer/install.ps1` and `installer/uninstall.ps1` remain packaged only for backward compatibility. All five launcher/verifier files are covered by `installer/SOURCE-SHA256SUMS.txt`.


## v14.4.82 WSL recovery return-value patch checks

Run `LatticeVale-Core/tests/v14.4.82-wsl-helper-exitcode-fixtures.py` and the inherited v14.4.81 WSL launch-recovery fixture. Confirm `Invoke-LatticeValeWslHostLaunchRecoveryHelper` routes child helper diagnostics through `Out-Host`, captures `[int]$LASTEXITCODE`, and returns only that scalar value. Confirm the caller still treats exit `0` as success and reaches `Rechecking Ubuntu WSL2 eligibility after host recovery`. Do not change the recovery strategy, NAT fallback boundary, distro/VHDX ownership, or the 50 GiB fresh / 10 GiB managed-repair storage thresholds.

## v14.4.81 WSL launch-recovery patch checks

Before packaging v14.4.81, confirm `VERSION.txt`, root/current documentation, issue metadata, CI identity checks, source manifest, repository archive, and release ZIP all identify **14.4.81**. Retain the v14.4.8 Hermes/web behavior and integration checkpoint revision 4 unchanged.

Run `tests/v14.4.81-wsl-launch-recovery-fixtures.py` plus the full deterministic suite. On a live Windows/WSL system, exercise the bounded path where a registered distro returns `Wsl/Service/E_UNEXPECTED`: verify clean `wsl --shutdown` recovery can continue the same installer run; verify other running distros require confirmation; verify persistent E_UNEXPECTED with explicitly mirrored `.wslconfig` offers a separate backed-up mirrored→NAT action; verify declining it changes nothing; verify persistent non-mirrored failure does not trigger an automatic network edit or DISM; and verify a successful recovery re-runs Ubuntu/architecture/storage/managed-stack eligibility rather than bypassing it. An explicitly requested broken `-DistroName` must receive this recovery even if another distro is healthy.

Confirm the core installer itself contains no direct `.wslconfig` networking writer and no distro unregister/import/convert/move/recreate/VHDX mutation. The normal installer may invoke the audited helper only in bounded `-LaunchRecoveryOnly` mode, which must remain usable without elevation; deeper DISM/Windows-feature repair remains a separate explicit Administrator action. Confirm the storage policy remains 50 GiB free for a fresh install and 10 GiB free for a confirmed existing installer-managed Resume / repair.

## v14.4.8 maintenance release checks

Before packaging, confirm the final release ZIP contains exactly one top-level folder named `Lattice-Vale`, then run `LatticeVale-Core/tests/v14.4.7-web-extraction-fixtures.py` as the inherited web/extraction regression in addition to the full deterministic regression suite. Confirm the local extractor is generated only for managed profiles whose effective `web.extract_backend` is `latticevale-local`; missing browser selection becomes Hermes Local Browser / Chromium only when no explicit browser/backend/gateway/environment selection owns the choice; missing `auxiliary.web_extract.timeout` becomes `360`; explicit provider/browser/timeout choices remain preserved; and the current integrations checkpoint is revision 5 (revision 4 was the historical web-extraction migration). Confirm the complete source manifest is regenerated after all files are final. For the archived v14.4.8/v14.5.46 lineage fixture, verify the historical expected identity only in fixture data; current `VERSION.txt`, root/user docs, GitHub issue metadata, and validation workflow must identify v14.7.1; confirm the current documentation set uses `PATCH-NOTES.md` rather than the removed one-off v14.x patch-note files. See [`PATCH-NOTES.md`](PATCH-NOTES.md).

For live v14.5.3 shortcut testing, verify both actions use direct WSL `--cd` lifecycle execution, return exit 0, and actually transition the stack. For existing-install repair testing, use **Shut Down LatticeVale** to stop the managed stack but leave the distro running. Confirm repair detects a legacy installer-owned targeted-termination helper, performs its bounded global WSL shutdown + `WslService` reset/re-probe, and rewrites the helper. Do not manually use `wsl --terminate <distro>` in this test path.


## v14.4.6 resource fingerprint checks

- Verify a fixture where `os.cpu_count()` reports 8 but `os.sched_getaffinity(0)` exposes 4 returns 4 from the audit CPU helper.
- Verify the helper falls back to `nproc` when affinity is unavailable and only then to `os.cpu_count()`.
- Verify state audit no longer uses `os.cpu_count()` directly for the adaptive resource fingerprint.
- Verify CPU/RAM fingerprint comparison remains exact and current policy v13/Compose CPU/RAM controls preserve the inherited topology-aware Hermes/Honcho floors, protected managed-Ollama headroom, and Redis/Valkey overcommit audit while also fingerprinting RAM/CPU profile and managed-Ollama GPU topology/coordination. Test 0-8 additional profiles, Kanban concurrency 1-8, adaptive-limits-off, native-Windows vs managed Ollama, CPU/NVIDIA/AMD acceleration, and runtime-evaluated root startup helper behavior.
- Re-run inherited v14.4.5 repair/runtime-update, v14.4.4 metadata-race, and v14.4.3 RAM/uninstaller fixtures.

## v14.4.5 repair runtime-policy / managed-update checks

Implementation context: `PATCH-NOTES.md`.

Test a managed v14.4.4-style install whose adaptive resource fingerprint/overlay is missing or policy-v2 while `prepare_config` is already checkpointed complete. Under the current release, Resume / repair must regenerate policy v13, retain `compose.override.yaml` as the final layer, mark runtime reconciliation pending, and apply the changed Compose configuration to running containers before final success. A post-run `./manage.sh audit` must report `runtimePolicy CONFIGURED`.

Test both refresh-revision upgrade and version-only upgrade paths. From a public 14.4.2-style marker (`POLICY_REVISION=1`), v14.4.82 (which retains `MANAGED_REPAIR_REFRESH_REVISION=2`) must trigger the bounded installer-owned package/image/source refresh even when the age window is not due. From a fresh 14.4.5-style marker (`POLICY_REVISION=2`) with a different recorded installer version, ordinary v14.4.82 Resume / repair must remain local-first and must not pull/rebuild solely because `VERSION.txt` changed. Explicit Option 6 must still force refresh. Verify custom/unowned SearXNG/Ollama/Honcho refs remain preserved and successful refresh markers record current provenance.

Also seed an interrupted `.repair-package-refresh-pending` marker from an older bundle and resume under the current bundle. The bounded root package phase must rerun once and rewrite the pending marker with the current bundle version before user-level refresh continues. Seed the current bundle/version instead and confirm the completed root phase is not needlessly repeated. Exercise `./manage.sh restart` with a stale resource fingerprint and confirm Compose reconciliation occurs after overlay regeneration.

## v14.4.4 live metadata-repair race checks

Implementation context: `PATCH-NOTES.md`.

Confirm a Resume / repair can reconcile `data/hermes` while a SQLite-style `*-shm`/`*-wal` entry disappears between enumeration and metadata update. Confirm the vanished entry is treated as transient, but a `chown` or `chmod` failure for an entry that still exists remains fatal. Confirm the walker does not follow nested symlinks or cross nested mount boundaries, clean-install behavior remains unchanged, and all inherited v14.4.3 RAM/uninstaller regressions still pass.

## v14.4.3 RAM-efficiency / uninstall-hardening inherited checks

Implementation context: `PATCH-NOTES.md`.

Verify the inherited v14.4.3 behavior remains intact under current policy v13: a clean adaptive install generates resource policy v13, an existing policy-v2 through policy-v11 adaptive install regenerates to v12 on repair/start, the WSL-visible resource fingerprint is persisted, `compose.override.yaml` remains last, and Honcho PostgreSQL retains `max_connections=200`. Verify LatticeVale does not write global WSL `memory` or `autoMemoryReclaim` settings for this feature.

Exercise/fixture the preservation-first uninstaller cases: (1) Docker runtime evidence + unavailable Docker daemon aborts before Windows integration cleanup; (2) modified/unowned same-name tasks or shortcuts remain untouched and their referenced support files remain present; (3) installer-owned `OLLAMA_HOST` restore broadcasts `WM_SETTINGCHANGE`; (4) non-LatticeVale same-name firewall state is preserved; (5) another recognizable stack prevents removal of shared distro-level dockerd logging/policy state. Regenerate `installer/SOURCE-SHA256SUMS.txt` only after all release files are final and verify the complete extracted tree.

## v14.4.2 documentation/release consistency checks

Confirm current-release version metadata and documentation identify v14.4.2; inherited regression fixtures accept v14.4.2 without changing runtime expectations; the package root remains `Lattice-Vale`; the exact manifest covers the entire extracted release; and a freshly extracted ZIP passes `installer/verify-release.ps1`. Installer/runtime source must remain unchanged for this patch.

## v14.4.1 release-layout checks

Confirm the Git checkout may contain conventional repository metadata (`.gitattributes`, `.gitignore`), but the installation ZIP omits these repository-only files; public entry points and `SOURCE-SHA256SUMS.txt` are under `installer/`; substantive documentation is under `docs/`; the moved launchers resolve `LatticeVale-Core/` and `tools/` from the parent release root; clean-host source recognition accepts the new layout; the exact manifest covers the entire extracted release; and a freshly extracted ZIP passes `installer/verify-release.ps1`. No stack-runtime source should change solely for this packaging patch.

## v14.4.0 stable-promotion release checks

Confirm the runtime/configuration source remains behaviorally unchanged from the audited v14.3.43 line except for version/test/release metadata. Confirm all documentation-audit corrections are present, `FEATURES.md` is included and cross-linked, the exact source manifest is regenerated after final edits, the final ZIP has one top-level `Lattice-Vale` folder, and the external ZIP SHA-256 is published with the release.

## v14.3.43 release checks

Verify the clean-host scanner handles Exec and non-Exec Scheduled Task actions under StrictMode, never directly dereferences action-type-specific fields, and keeps all v14.3.42 destructive/preservation boundaries unchanged.

## v14.3.42 clean-host reset release checks

Verify the clean-host reset remains opt-in/dry-run-first; normal install/uninstall must not invoke it. Verify WSL unregister/package removal is gated by `-RemoveWslRuntime`, legacy Foundry cleanup by `-RemoveLegacyHermesFoundry`, source deletion by validation plus `-DeleteLatticeValeSource`, and Tailscale cleanup by matching known bridge backends. Verify no code disables Hyper-V/HypervisorPlatform/VirtualMachinePlatform or directly deletes HNS networks.

## v14.3.41 WSL host-safety release checks

Release-specific implementation context is consolidated in `PATCH-NOTES.md`, with the v14.3.41 `CHANGELOG.md` entry remaining canonical for version chronology. For repair/update releases, verify that automatic maintenance does not prune Docker Engine-global images/build cache that may belong to unrelated projects.

For Kanban/skill-policy releases, verify both a fresh install and an older managed stack whose `integrations` checkpoint is already complete. Confirm that the migration re-runs without changing user-owned profile configs; valid external profile names remain valid routing targets; fallback automatic assignment selects only a managed profile or the configured orchestrator; explicit `skills.write_approval` is preserved; worker task-context guards do not interfere with dispatcher-created workers; and completed artifacts remain discoverable through durable task attachments. Regression fixtures must use non-machine-specific usernames, paths, profile names, and model identifiers.

LatticeVale releases are source-only. Do not add vendor installers, saved container images, model blobs, binary packages, generated secrets, WSL data, or runtime backups to a release.

Before publishing a release:

1. Review `CHANGELOG.md`, `SECURITY.md`, `SOURCES.md`, `CONTRIBUTING.md`, and `LatticeVale-Core/AUDIT.md`. `CHANGELOG.md` is the canonical version history. Detailed downstream audit/implementation notes are consolidated in `PATCH-NOTES.md`; they must point back to the canonical release entry and must not define a conflicting version identity. Confirm requirements text still matches `LatticeVale-Core/compatibility.conf`.
2. Confirm `LatticeVale-Core/VERSION.txt` matches the intended tag.
3. Run the Linux regression/static suite or let GitHub Actions do so.
4. Parse every PowerShell entry point on Windows (the GitHub Actions Windows job does this).
5. Run `tools\New-SourceManifest.ps1` **after all source/documentation edits are final**.
6. Run `installer\verify-release.ps1` and confirm every manifest entry verifies.
7. Scan the release tree for unexpected `.exe`, `.msi`, `.dll`, package/archive, bytecode, credential, data, backup files, private keys, access tokens, and machine-specific private state. If publishing on GitHub, enable secret scanning/push protection where available.
8. Create the versioned release ZIP from the reviewed tree without adding generated third-party installers or images. The ZIP filename may contain the release version, but the archive must contain exactly one top-level folder named `Lattice-Vale` (never a versioned root-folder name).
9. Extract that ZIP into a fresh directory and rerun source-manifest/static validation against the extracted copy.
10. Recheck all installer-managed update pins/channels against the versions this release intends to support: Hermes, Matrix/Synapse, QMD, the audited Honcho commit, SearXNG, managed Ollama, default Ollama models/capabilities, Docker package policy, and the pinned NVIDIA Container Toolkit package set. Record deliberate version changes in `SOURCES.md`/`CHANGELOG.md`. A newer release must change the corresponding bundle pin/source reference if **Update / repair installer-managed software** is expected to move an existing stack to that newer component version. For native Ollama, verify both missing-model `/api/pull` behavior and pre-infrastructure embedding validation without assuming a Compose network already exists.
11. For changes to native Windows Ollama, Windows relays, WSL networking, firewall handling, startup/shutdown integration, or Hermes web-provider behavior, execute `docs/WINDOWS-INTEGRATION-TEST-MATRIX.md` on representative real Windows + WSL systems. Record which rows were actually exercised; fixtures/static assertions do not count as end-to-end execution. When validating SearXNG, distinguish local HTTP/provider failure from a successful search response that contains zero results because upstream engines are temporarily CAPTCHA/rate-limit/suspension blocked. Do not classify a single empty successful search as a release regression; validate the local JSON API/provider wiring separately and validate known-URL extraction independently.
    For the v14.3.41 ownership rule, verify normal configuration/runtime source contains no direct writer for `[wsl2] networkingMode` and that a healthy externally configured mirrored topology remains usable without mutation. For v14.4.81+, additionally verify that only the bounded WSL launch-recovery helper can offer a backed-up mirrored-to-NAT fallback after persistent `E_UNEXPECTED`, with explicit user approval, before any deeper DISM/feature repair.
12. If GPU acceleration is claimed as live-tested, smoke-test the exact release on representative supported NVIDIA and/or AMD WSL hardware. Device-node/runtime detection in fixtures is not a substitute for vendor hardware compatibility.
13. Exercise adaptive limits on at least one constrained and one larger WSL VM when changing the resource policy.
14. When changing an installer-managed component version or updater behavior, test **Update / repair installer-managed software** against an existing managed stack. Confirm the normal pre-update backup completes before refresh and that its explicit per-run skip choice proceeds only after the user selects skip; confirm the APT index refresh choice does not suppress required targeted package installs. Verify declared bundle pins, persistent Matrix/Postgres/Hermes/QMD/Honcho/Ollama data, and that an interrupted managed refresh can be continued by Resume / repair. Do not claim automatic rollback: the pre-update backup is a recovery asset, while normal stage verification still determines success.
15. Publish the final ZIP SHA-256 in the GitHub release notes.
16. If the release is a downstream/customized build, label it clearly as modified, preserve the MIT notice, document system-specific assumptions, and do not reuse upstream release hashes for changed content.

Do not claim Windows/WSL/Tailscale/Element/GPU end-to-end testing unless that exact release was actually exercised on those live platforms.

### Source overwrite patch cleanup

The 14.7.4 pre-test correction fixes a CI failure where cleanup deleted obsolete files while Git still listed them. A clean checkout must already exclude all retired paths. The finalizer checks the complete deletion list before removing ordinary files and refuses unsafe paths, directories, duplicate entries, Git metadata and reparse points. It is not a transactional rollback mechanism if an actual deletion fails.

When applying an overwrite patch on top of a development/intermediate checkout, extract the patch and then run `pwsh ./tools/Finalize-LatticeVale-OverwritePatch.ps1` from the repository root before release verification. This removes obsolete source files listed in `installer/PATCH-DELETE.txt` that ZIP extraction cannot delete by itself. Clean release archives are unaffected; missing paths are ignored. For a Git checkout, review the resulting deletions and stage the retired tracked paths together with the patch changes before running the tracked-source syntax gate or committing. CI validates the committed tree as-is; it does not delete obsolete files to make a checkout pass.

From the repository root after extracting the corrective overlay and then its documentation follow-up, run:

```powershell
powershell.exe -NoLogo -NoProfile -File .\tools\Finalize-LatticeVale-OverwritePatch.ps1
git status --short
```

Review the retired paths against `installer/PATCH-DELETE.txt`. Stage only the intended tracked deletions together with the reviewed patch edits. For a Git checkout, then run `python tools/Check-SourceSyntax.py` with Git, Python and Bash available. For source integrity, run `powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File .\installer\verify-release.ps1`. Stop on any nonzero exit or exception. The documentation overlay contains the manifest for the combined source and documentation changes; do not overwrite it with the earlier corrective manifest. A complete release is already cleaned and does not need this overlay procedure. See [Testing](TESTING.md) for remaining release gates.

## Subsequent 14.7.1 upstream-maintenance candidate

The cumulative repository overlay is based on main `499850db8721a9ec3d13ffcc227c15ccb54963ba`, including the pending resource-recovery patch. It also contains the preceding patch files for the original `beae47a6efdd90771f26837b6429b213f2b6bc62` tree. The tag is not moved. Read [CHANGELOG.md](CHANGELOG.md) and [REPAIR.md](REPAIR.md) before applying. This is source-tested, not live-qualified; run the official manifest generator/verifier and full regression and Windows qualification before publishing.
