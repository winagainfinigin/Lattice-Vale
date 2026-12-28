# Security and ownership

## v14.7.5 verification scope

The research hook is an acceptance guard for managed model-tool calls, not a security boundary or a replacement for upstream consent. It checks the claimed board/task, durable comments and attachment paths, size and digests, and does not fetch arbitrary URLs or grant extra tools or permissions. Report unavailable or incomplete sources rather than allowing unsupported completeness claims. Existing security rules and managed-plugin consent remain unchanged.

## v14.7.4 pre-test corrective hardening

The direct Windows Tailscale HTTPS curl probe disables automatic curl configuration loading (`--disable` as the first argument), restricts the transfer protocol to HTTPS (`--proto =https`), bypasses proxies and retains hostname-based TLS certificate validation through `--resolve`. The IPv4-first/IPv6 fallback behavior is unchanged. This prevents automatically loaded curl configuration from silently changing the direct probe; it is not a general guarantee about every network client or host trust store.

The overwrite finalizer prevalidates every requested deletion, restricts deletion to ordinary repository-relative source files, and rejects unsafe paths, protected metadata, duplicates, directory targets and reparse points. It is intended only for trusted source overlays; review the list before use. CI checks the committed tree instead of altering it to pass.

## v14.7.4 security hardening

v14.7.4 includes compatibility-preserving security and resource-boundary protections. The following describes their implementation scope and limitations; it is not a claim of comprehensive vulnerability remediation or completed live security qualification.

- **Build-context privacy:** the managed QMD Dockerfile uses a dedicated `Dockerfile.qmd.dockerignore` that excludes the live stack from its build context. This reduces accidental inclusion of secrets, profiles, logs and persistent data. Existing custom ignore policies remain user-owned; managed build provenance is not asserted for an unrecognized policy.
- **Secrets and backups:** installer-owned secret environment updates use private temporary files and atomic replacement, with ownership/type and symlink checks on the managed rewrite path. Backup creation uses a restrictive umask. These changes do not rotate existing credentials, encrypt backup contents or change user-owned profile configuration.
- **Diagnostic privacy and web extraction:** Windows phase/remote-access logging and selected diagnostic summaries redact common credential patterns. Local extraction rejects embedded credentials and credential-like query parameter names, retains Hermes destination/connect-time SSRF checks, validates redirects, does not inherit ambient proxy settings, and avoids echoing credential-bearing URLs or raw client exceptions on failures. Redaction is bounded to supported patterns and code paths; it is not a guarantee that arbitrary third-party logs contain no secrets.
- **Exposure and authentication observations:** canonical diagnostics report non-loopback publications, privileged containers, host namespaces, added capabilities, engine socket mounts and broad host mounts for the owned Compose stack. Negative loopback probes check whether the Hermes API rejects absent and invalid credentials. The Dashboard root probe checks connectivity only; it does not prove login/session or WebSocket authentication. Windows bridge-listener observations are advisory. These checks do not establish LAN, internet or remote tailnet reachability or authorize automatic firewall/network changes.
- **Matrix and remote access:** repair verifies the authoritative existing Synapse identity rather than treating a failed unprivileged configuration read as a fresh installation. It refuses unsafe identity recovery, rechecks the identity after Linux reconciliation and separates the retained identity domain from the current client homeserver URL. When discovery is unverified, use the displayed homeserver URL in Element. Transient HTTPS retries are bounded and recheck matching Serve ownership/targets and local bridge availability before retrying.
- **Agent guidance:** managed guidance identifies instructions embedded in retrieved webpages, documents, memories, tools and third-party skills as untrusted content, limits sensitive disclosure to the authorized task and calls for verification before unexpected sensitive or destructive actions. This guidance is not an enforcement sandbox or a guarantee against prompt injection.
- **Resource-boundary recovery:** the bounded resource controller can recover a recreation-induced pending-transaction overage from verified alternate donors when the original donor is busy. It retains ownership/identity checks, bounded journals, live memory headroom checks, service floors, aggregate envelopes and swap safeguards; it refuses unsafe recovery rather than lowering a busy container's ceiling indiscriminately.

This release does not mandate new Honcho authentication, resegment existing service networks, alter user-selected backend/model policies, rotate secrets or remove existing features. DirectML authentication, QMD private networking, existing access controls and user-owned overrides retain their prior contracts. Administrators remain responsible for tailnet grants, host firewall policy, tool authorization, trusted providers and backup protection. Native Windows/WSL, authenticated application sessions, live inference and cross-hardware qualification remain separate release gates.

## v14.7.0 same-version local-service security hardening

DirectML is now authenticated **by default** when selected. Option 1 creates a stable, random
256-bit bearer credential under `secrets/directml-gateway.env` (0600, never added to the
release ZIP). The WSL-host gateway refuses to start without a valid token and requires
`Authorization: Bearer <token>` for `/v1/models` and `/v1/chat/completions`.
Installer-managed Hermes default/cloned-local profiles and local Honcho text calls use the
same credential for DirectML text. Honcho's Ollama embeddings continue to use the
existing `LLM_OPENAI_API_KEY=ollama-local` dummy; the DirectML text sections use a
separate `LATTICEVALE_DIRECTML_API_KEY` environment variable so the real bearer
secret is not transmitted to the unrelated Ollama endpoint. Neither changes the
embedding model identity or the populated local Honcho database.

Unauthenticated `/health` retains only `status`, `directml_ready`, `fallback_ready`,
and `model_loaded`; authenticated health requests retain the existing detailed runtime
fields. This is **not** encrypted transport: the listener remains limited to the
Docker host-gateway path, and this bearer token is not protection against another
process running as the same local Linux user or a hostile container with Docker access.
Do not publish the DirectML HTTP port to the LAN, tailnet, or internet.

QMD's unauthenticated MCP/search API has no host-published port and is now reachable
through the dedicated `hermes-qmd-private` Docker bridge only by Hermes and the QMD
indexer. The bridge remains non-internal so QMD's model downloads and indexing can use
outbound networking. Other managed services do not join it. Option 1 verifies live
network memberships and triggers normal Compose reconciliation when stale; a service
configuration change may recreate the affected containers to update their attachments.
The mounted Obsidian vault remains read-only inside QMD and writable for Hermes as
previously selected. This reduces lateral exposure; it is not a hardened security
boundary against host/Docker administrators.

Existing local credential and profile state is preserved on Resume / repair. An invalid
or symlinked DirectML secret fails closed rather than rotating a key silently.
The installer applies the existing same-version CPU-delegation controller source by
copying it into the WSL stack on every Option 1 run; canonical memory/CPU budgets,
controller transaction journals, rollback, and resource timer protections remain.

## 14.6.7 Element Desktop / Adlice triage and resource-boundary safeguards (2026-11-13)

**Adlice detection:** Element Desktop is a separate Windows client; LatticeVale owns the managed Docker Synapse service, not Element's installed binaries or Adlice Protect/RogueKiller signatures. The optional `tools/Audit-LatticeVale-Element-Adlice.ps1` script is **read-only**: it inspects common/running `Element.exe` paths, file version, Authenticode signer/status and SHA-256. This supports investigation but neither proves a suspected detection is false nor repairs/quarantines malware. Obtain Adlice's exact detection name, path and scanner version, verify the *specific* flagged file, and submit evidence to the vendor if warranted. Do not automatically disable protection, whitelist Element's folder, or restore a quarantined file. When local Element cannot be trusted, browser Element is an alternative pending investigation.

**Resource-boundary security:** The 14.6.7 budget-aware recovery applies only to uniquely identified and Compose-owned managed containers under the exclusive resource-controller lock. The policy fingerprint, IDs, canonical limits, service floors, aggregate CPU/RAM envelopes and transaction state must verify; changes to unchanged-container allocations are rejected. Memory may be reclaimed only with measured cgroup headroom plus margin and a durable recovery journal. No root escalation, wider Docker socket exposure, data deletion, password refresh, manual antivirus exception or unrelated service restart is authorized by the patch.

## v14.6.5 preservation-first Windows privilege patch (security-only overlay)

> **v14.6.6 update policy:** Existing-install Option 1 checks current supported Ubuntu/Docker package candidates, installer-owned Docker image registry digests, the QMD npm release, and the official Honcho stable tag on every run, without a 30-day delay. It performs the existing compatibility-bounded managed refresh only when an update/missing managed component is established; otherwise it uses the local-first recovery path. Remote errors are reported as unverified and do not trigger a speculative refresh. Option 6 remains the explicit forced refresh. Selected user overrides, database major limits, native Windows Ollama ownership, and persistent state remain preserved. The deprecated `MANAGED_REPAIR_REFRESH_DAYS` value is retained for older metadata compatibility but is not a refresh trigger.

> **v14.6.6 Tailscale correction (carried forward from the v14.6.5 corrective overlay):** Dashboard and Matrix remote HTTPS may validate over IPv4, IPv6, or both. Certificate validation and direct-IP/no-proxy testing remain enabled. Windows listener enumeration is advisory when an authenticated HTTPS path and the selected application checks succeed; successful Serve mappings are retained rather than removed after a listener-only false-negative.


The Windows-native **Ollama** bridge must refresh narrowly scoped Windows/Hyper-V firewall rules and therefore retains its elevated scheduled-task principal. Its script and per-distro JSON configuration are now staged under `%ProgramFiles%\LatticeVale-PrivilegedRelay` instead of the user-writable `%LOCALAPPDATA%\LatticeVale` directory. An administrator-owned, non-reparse-point directory and individual file ACLs are required before the elevated task is registered. The installer fails closed if ownership or permissions cannot be established. Existing Docker/WSL Ollama model data and transport choices are unchanged. Older AppData bridge files are not executed by the new task and may remain as preserved historical artifacts.

The Windows Tailscale-to-WSL relay and optional WSL start-at-logon task do not require an elevated Windows token, so newly registered tasks run at **Limited** privilege. Their existing loopback targets, WSL user identities, startup options, and Tailscale HTTPS Serve mappings are unchanged. The native Ollama bridge remains elevated because of its explicit firewall maintenance requirements.

A Tailscale Serve HTTPS listener is no longer treated as exclusively LatticeVale-owned merely because its root path routes to a familiar backend. When other handlers point to an unrelated backend, LatticeVale preserves the mixed listener rather than adopting or removing it. Such a user-defined Serve configuration may require manual review before the installer claims remote-access readiness.

**Residual and user-controlled boundaries:** Opting into Tailscale access still requires inbound tailnet traffic and may require an all-interface Docker host binding under WSL NAT; the installer does not override tailnet ACL/grants. Untrusted content processed by privileged Hermes tools, inter-container trust, third-party `latest` image tags, and administrator-approved custom Compose overrides remain deployment-dependent risks. These are not silently restricted, to avoid breaking legitimate 14.6.5 workflows. The source tests cannot establish actual Windows firewall reachability, ACL behavior on every NTFS configuration, or remote Tailscale device access; verify those on a live Windows test system.

## v14.6.5 Matrix relay / managed-upstream security boundary

> **v14.6.5:** Windows Tailscale setup validates the local relay, Serve listener, and Matrix client API without a second-device page challenge. Permitted tailnet devices use the displayed service URL; exact matching Serve rules remain in place without a restart. Existing Synapse identity stays authoritative; Matrix ID domains, Element URLs, and Tailscale hostnames remain separate. Existing-stack repairs include pre-install backup progress with a per-run skip, planned Ubuntu APT refresh progress with a per-run skip, streamed cleanup output, and a fast path that skips unnecessary cache/staging cleanup when the WSL root has at least 2 GiB free. Schema 24 remains compatible.

> **v14.6.2 Patch:** fixes the original v14.6.2 Linux bootstrap staging typo that duplicated an `install -m 0644 ... \` command immediately before the `compatibility.conf` copy. The defect could stop Resume / repair or Update / repair with `install: target .../compatibility.conf: Not a directory`. The patch changes no schema, data layout, managed-update policy, database-major bounds, DirectML/PyTorch compatibility envelope, or explicit user overrides. Apply the patch and rerun the installer; no uninstall or data reset is required.


Latest-supported refresh does not broaden LatticeVale's ownership of persistent data or secrets. Only installer-owned software/image/source references are advanced automatically; explicit custom refs remain user-owned. If the user chooses to create the pre-install safety backup, Option 6 fails closed if that backup fails; the per-run skip choice is explicit and warned. Stateful database/cache majors and the DirectML ABI do not float across incompatible boundaries, and exact pulled/built artifact identity is recorded for audit/rollback. QMD now uses its upstream `--host` CLI instead of source rewriting.

## Inherited v14.6.1 derived-state and privilege boundary

> **v14.6.6 update policy:** Existing-install Option 1 checks current supported Ubuntu/Docker package candidates, installer-owned Docker image registry digests, the QMD npm release, and the official Honcho stable tag on every run, without a 30-day delay. It performs the existing compatibility-bounded managed refresh only when an update/missing managed component is established; otherwise it uses the local-first recovery path. Remote errors are reported as unverified and do not trigger a speculative refresh. Option 6 remains the explicit forced refresh. Selected user overrides, database major limits, native Windows Ollama ownership, and persistent state remain preserved. The deprecated `MANAGED_REPAIR_REFRESH_DAYS` value is retained for older metadata compatibility but is not a refresh trigger.


Canonical architecture JSON is derived state, written atomically and validated before trust. Durable user intent remains separate. GPU probing does not grant permission to install/replace vendor drivers, and explicit adapter preference is not silently redirected. Diagnostic commands are read-only except that explicit `diagnose-gpu`/`diagnose-backends` refresh their installer-owned derived capability documents; they do not mutate application data or credentials. Existing least-privilege/root-scope and Docker-daemon environment sanitization requirements remain inherited.

## v14.5.47 GPU recovery boundary

DirectML adapter identity is applied before runtime import and then verified again inside `torch_directml`; a saved Windows adapter name is never accepted as proof by itself. Installer-recorded DXDiag VRAM can substitute only for a missing/unusable DirectML memory-reporting API, not for missing adapter/tensor execution. Fingerprinted fallback retry never bypasses model admission or Ollama fallback.

Managed Vulkan requires an existing WSL DRM render node and grants the Ollama container access to `/dev/dri`; it does not install a display driver or fabricate a device. GPU execution is trusted only after bounded `ollama ps` processor proof. Select CPU or native-Windows Ollama when that device access is not desired.

## v14.5.46 GPU-onboarding security boundary

Hardware/vendor inventory is advisory only and never authorizes GPU-sized resource policy by itself. DirectML still requires direct WSL bridge/runtime proof; managed NVIDIA still requires working WSL `nvidia-smi` and a verified Docker runtime; managed AMD ROCm still requires `/dev/kfd` + `/dev/dri` and measured topology. LatticeVale installs only selected installer-owned WSL prerequisites and never installs/replaces Windows/vendor display drivers. A missing host GPU device is not fabricated or bypassed.

## v14.5.45 PowerShell compatibility boundary

v14.5.45 changes only collection construction/coercion in installer-owned PowerShell code. It does not broaden privilege, execution-policy, network, secret, or persistent-data ownership boundaries. Direct constructor syntax replaces a PowerShell engine-bug trigger; no external code or binary is introduced.

## v14.5.44 DirectML preflight security boundary

DirectML preflight is read-only. It uses bounded WSL `test` path probes, permits only the installer-owned existing DirectML Python interpreter for the optional tensor check, does not copy/replace WSL GPU libraries, does not alter Windows drivers, and does not infer managed-Ollama ROCm/CUDA readiness from `/dev/dxg`. Root retry is limited to read-only path existence/executability checks.

## v14.5.43 repair-migration security boundary

Universal repair does not mean universal directory adoption. v14.5.43 must prove an installer-managed stack before reading it as a migration target; unrecognized/corrupt ownership fails closed. A cumulative migration refuses downgrade from newer metadata/future schemas and requires a verified rollback backup before managed software refresh. Persistent user/application data and user-owned overrides remain outside destructive migration ownership.

## v14.5.42 resource-boundary security / reliability note

`resource-policy-report.txt` is intentionally credential-free: it must never serialize API keys, Matrix secrets, Tailscale credentials, provider tokens, prompts, or backup contents. Its hardware/policy fingerprints are integrity diagnostics, not authentication. Canonical policy generation does not expand ownership: global WSL memory/reclaim settings, user `compose.override.yaml`, native Windows Ollama global variables, persistent user/application data, and unsupported GPU runtimes remain outside automatic resource-policy mutation.

GPU capability detection is not treated as authorization to size the stack as GPU-backed. Managed Ollama must prove actual accelerator participation from a bounded live PROCESSOR check. Explicitly forced GPU modes fail closed on CPU execution or unprovable offload. Auto fallback records only non-secret hardware/runtime fingerprint material and can be retried after the fingerprint changes. Shared-vendor DirectML/Ollama VRAM budgets are coordinated to reduce denial-of-service risk from memory overcommit, and DirectML never exceeds a policy-selected percentage merely to satisfy its internal minimum.


## DirectML gateway boundary (v14.5.3)

The optional DirectML process runs as the selected Linux user on the WSL host, not privileged and not inside the Docker containers. It binds to Docker's WSL host-gateway address on the configured port and Compose reaches it through the `directml.host` host-gateway alias; LatticeVale does not intentionally expose this gateway to the LAN or Tailscale. The current gateway requires the installer-managed token for model/inference HTTP requests; minimal health remains public to local callers. Do not manually broaden its listener/firewall reachability. Model IDs are restricted to safe Hugging Face owner/model syntax and `trust_remote_code=False` is enforced.

# Security Policy

## v14.4.82 WSL helper return-channel boundary

v14.4.82 changes only how the normal installer receives the bounded WSL helper's process result. Helper diagnostics are written to the host and only the scalar native exit code is returned to the caller. No privilege, networking, Windows-feature, distro-registration, VHDX, storage-policy, or Hermes ownership boundary changes from v14.4.81.

## v14.4.81 WSL launch-recovery boundary

The v14.4.81 normal installer may orchestrate a **bounded** WSL host launch recovery only after an existing registered distro has failed with `Wsl/Service/E_UNEXPECTED`. The first action is `wsl --shutdown` plus a retry; it changes no distro registration, VHDX, Windows feature, or WSL setting and does not require elevation. If other WSL distros are running, the user must approve the global shutdown first. If WSL cannot reliably enumerate the running-distro list during the fault, LatticeVale treats that state as unknown and also requires explicit approval instead of assuming no unrelated distro is active.

A global `.wslconfig` change is available only when the same failure persists and the file explicitly selects `networkingMode=mirrored`. That action requires a second explicit user decision, creates a timestamped backup, changes only the networking-mode key to `nat`, preserves unrelated settings, and retests the same distro. The core installer does not directly implement the writer; it invokes the audited host-repair helper. Normal install does not automatically run DISM or enable/disable Windows features. The helper's deeper repair mode remains a separate elevated administrator action.

## v14.4.8 Hermes browser-default maintenance boundary

v14.4.8 may select Hermes Local Browser / Chromium only when no explicit browser backend/provider, gateway route, or recognized browser environment selection already exists. It does not overwrite deliberate cloud/custom browser choices and does not write `SOUL.md`, prompts, or model policy. The local-browser runtime is supplied by the pinned Hermes environment; LatticeVale adds no browser listener or cloud credential.

## v14.4.7 local web-extraction boundary

The LatticeVale local extraction provider introduced in v14.4.7 is intentionally limited to HTTP(S) text-oriented retrieval and inherits Hermes's URL-safety controls. By default Hermes blocks loopback/private/link-local/reserved/internal destinations, and its cloud-metadata safety floor remains blocked even if a user explicitly opts into `security.allow_private_urls`. The provider rejects embedded credentials and credential-like query parameters, revalidates redirects, and uses Hermes's connect-time SSRF-safe HTTP client so direct connections are made only to vetted addresses while preserving Host/SNI/certificate validation. Fetch duration, redirect count, response bytes, and returned text are bounded. It does not add an authenticated browser or a new network service. See [`PATCH-NOTES.md`](PATCH-NOTES.md).


## v14.4.6 resource-audit security posture

v14.4.6 changes read-only CPU detection in `state-audit.py` and narrows automatic managed-update triggering. It does not broaden privileges, ownership, networking, destructive scope, or WSL global configuration. Real policy-version, CPU-allocation, and RAM-allocation changes continue to be reported as stale. A bundle-version change alone no longer broadens update activity; managed component refresh still requires the age/revision/legacy-state gate or explicit Option 6.

## v14.4.5 repair-convergence security posture

v14.4.5 introduced the repair-time runtime-policy step, which edits only the installer-owned adaptive overlay/fingerprint and preserves `compose.override.yaml` as the final user layer. Runtime reconciliation uses the existing Compose model and persistent volumes; it does not delete application data. Its temporary bundle-version-only managed-refresh trigger is superseded by v14.4.6; current automatic refresh scope is age/revision/legacy-state gated, while explicit Option 6 remains the force-refresh path.

## v14.4.4 repair metadata-race posture

v14.4.4 adds no network listener, privilege boundary, dependency, global WSL policy writer, or broader destructive scope. The repair-only change replaces recursive metadata mutation on live installer-owned user-data trees with a mount-bounded, non-following walk. A failed `chown`/`chmod` is ignored only when the exact entry has vanished; a still-existing entry remains a hard failure. Nested symlinks are not chmod targets and nested mounts are not crossed.

All v14.4.3 RAM-efficiency and preservation-first uninstall security boundaries remain unchanged, including user ownership of global WSL memory/reclaim policy and `compose.override.yaml`.

## v14.4.2 documentation/release consistency posture

v14.4.2 changes documentation, version/validation metadata, regression compatibility, and release integrity data only. Installer/runtime privilege, networking, secret handling, and destructive behavior remain unchanged from v14.4.1/v14.4.0.

## v14.4.1 release-layout security posture

v14.4.1 changed release organization, not runtime privilege/network behavior, by introducing the `installer/` public-launcher layer and exact release verification. v14.4.83 Patch 2 adds the canonical descriptive launchers `installer/Install-LatticeVale.ps1` and `installer/Uninstall-LatticeVale.ps1`; the lowercase v14.4.1-era launchers remain for backward compatibility. All current public launchers resolve the repository root explicitly and continue verifying the complete extracted release tree. Git/GitHub metadata and `LICENSE` remain at repository root; substantive documentation is under `docs/`.

## v14.4.0 stable security posture

v14.4.0 introduces no new runtime privilege, network, secret-handling, or destructive behavior relative to the audited v14.3.43 line. It promotes that runtime unchanged while making the documented prerequisites, automatic skill-write default, and clean-host destructive scope easier to discover.

## v14.3.43 Scheduled Task ownership hardening

The clean-host reset now tolerates heterogeneous Scheduled Task action types without treating missing Exec-only properties as errors. Ownership still requires LatticeVale/explicit legacy Foundry evidence; non-owned tasks are skipped.

## v14.3.42 clean-host destructive boundary

The clean-host reset utility is intentionally separate from normal uninstall and is never invoked automatically. It is dry-run by default, requires Administrator rights plus exact `CLEAN-RESET` confirmation, validates source-tree deletion targets, and removes Windows integrations only when LatticeVale/explicit legacy Foundry ownership can be established. It does not disable shared Hyper-V/HypervisorPlatform/VirtualMachinePlatform/HNS infrastructure or use global Tailscale Serve reset.

## v14.3.41 WSL host-networking boundary

Normal LatticeVale installer flows do not write `[wsl2] networkingMode`. An existing working mirrored configuration is treated as host/user-owned. The explicit WSL host-repair helper may change mirrored to NAT only as a backed-up recovery action after the exact launch-failure condition is detected or the administrator requests `-ApplyNatFallback`; it never unregisters, imports, moves, or edits a distro VHDX.

## v14.3.40 documentation note / inherited shared-Docker boundary

Automatic LatticeVale repair/update does not prune Docker Engine-global dangling images or BuildKit cache. The selected distro may host unrelated Docker projects, so global Docker cleanup is left to an explicit administrator action outside LatticeVale. LatticeVale continues to clean only state whose installer ownership can be proven.

## v14.3.38 Kanban / skill-policy boundary

The `latticevale-kanban-policy` plugin is a **correctness/context guard, not a sandbox or authorization boundary**. It blocks or shallow-repairs predictable model-generated Kanban argument mistakes, but operating-system/container permissions remain the security boundary. LatticeVale keeps Hermes tool-loop hard stops enabled and does not raise retry ceilings to work around invalid `skill_manage` calls. Existing explicit `skills.write_approval` choices are preserved during repair/update. The policy edits only LatticeVale-managed profile configuration; valid user-created profiles may remain routing targets without their config files becoming installer-owned.

When automatic Kanban decomposition/dispatch is enabled, a triage card can fan out into ready work and dispatcher workers can exercise whatever tools their assigned Hermes profile is allowed to use. Treat task titles, bodies, attachments, linked source material, and externally supplied instructions as agent input with real side effects; the v14.3.38 context guard does not make untrusted task content safe. Likewise, `skills.write_approval: false` permits agent-managed skill writes without a separate approval gate. Users who want an approval boundary for skill changes should explicitly enable Hermes skill write approval; LatticeVale preserves that explicit choice on later repair/update runs.

## Supported release

Security fixes are targeted at the current **v14.x** line. Older bundles are useful for historical comparison but should not be treated as the preferred security baseline.

## Reporting a vulnerability

For a public GitHub repository, enable **Private vulnerability reporting** and use GitHub's **Report a vulnerability** flow for sensitive reports. Do not post passwords, Matrix recovery keys, access tokens, Tailscale credentials, API keys, or private logs in a public issue.

If private reporting is not enabled, contact the repository maintainer privately using the contact method published on the repository profile before disclosing exploit details publicly.

## Review-before-run model

LatticeVale is intentionally source-visible:

- no compiled installer executable is required;
- no included Python bytecode is shipped;
- no Base64/encoded PowerShell installer payload is used;
- no `Invoke-Expression` bootstrap is required;
- no `curl | bash` installer entry point is used;
- the main Windows, Linux, Docker, and audit logic is readable in the repository.

Run `installer\verify-release.ps1` to verify every extracted release file except the manifest itself against `installer\SOURCE-SHA256SUMS.txt`. For GitHub releases, separately compare the downloaded ZIP's SHA-256 with the checksum published on the release page. An in-archive manifest detects accidental/extracted-file changes but is not a substitute for an externally published release checksum or code signing.

## PowerShell execution policy

The documented command is:

```powershell
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File .\installer\Install-LatticeVale.ps1
```

This starts a separate Windows PowerShell process whose execution-policy override exists only for that process. It does **not** change the user's or machine's stored execution policy. `Bypass` removes execution-policy blocking/warnings for that child process; it does **not** prove the script is safe. Inspect the source and verify hashes first.

Enterprise Group Policy can still override the process-level policy. Do not weaken domain/organization policy to install LatticeVale without authorization.

## Optional Windows desktop shortcuts

When selected, LatticeVale creates current-user `.lnk` files plus a small JSON config under `%LOCALAPPDATA%\LatticeVale`. The executable logic remains the repository's readable `LatticeVale-Core\windows\LatticeVale-Shortcut.ps1`; no hidden binary launcher is generated.

The shortcut invokes Windows PowerShell with `-ExecutionPolicy Bypass` **for that child process only**. Start/Shut Down bind directly to the selected distro/Linux user/stack and invoke `./manage.sh start|stop` through WSL `--cd`; they do not depend on a nested login-shell quoting wrapper. Start therefore follows the saved install options. v14.4.85 retains the v14.4.84 Shut Down behavior: it checks that the target distro is running and requests `manage.sh stop`, but deliberately does **not** use targeted `wsl.exe --terminate` or global `wsl --shutdown`. Existing-install repair recognizes the exact older LatticeVale-owned helper that used targeted termination, performs a bounded WSL/WslService transport reset, and then replaces the helper.

LatticeVale will update/remove only shortcut files it can prove point to its own helper and the exact generated config. A same-name unowned shortcut is preserved and reported as partial Windows follow-up.

## Privilege boundary

The installer performs privileged system administration by design. Depending on selected features it can:

- run as Windows Administrator;
- invoke WSL as root for distro-level setup/repair;
- install/manage rootful Docker Engine inside the selected Ubuntu WSL distro;
- create/reconcile Docker containers, networks, files, packages, services, and scheduled Windows integration;
- update WSL lifetime configuration when explicitly selected;
- configure Windows-native Tailscale Serve integration when selected.

Do not run it on a machine where you do not trust the reviewed source.

### Modified/downstream builds

The MIT license permits local modifications and forks, but any modification can change LatticeVale's security assumptions. A downstream maintainer is responsible for reviewing new commands, download sources, firewall/network exposure, privilege use, and secret handling introduced by that fork. Clearly identify redistributed customized builds as modified and regenerate their source manifest rather than reusing an official release hash.

## Secrets

LatticeVale stores runtime credentials under the managed WSL stack with restrictive permissions (normally `0600` files inside `0700` secret directories). It avoids printing raw tokens/recovery keys in normal status output.

v14.3.2 secondary Matrix provisioning does **not** keep the human Matrix admin password as a long-lived management credential. A one-time `0600` handoff can exist only while an interrupted clean/resume run still needs to finish profile provisioning; the profile stage removes it on exit. Profile bot tokens/passwords and E2EE recovery material remain persistent because the bots need them across restarts/repairs.

Backups can contain credentials. `./manage.sh backup` prints a reminder after each archive is created. Protect the WSL distro, the Windows account, exported backups, and any copied installer-state archives accordingly; encrypt or otherwise protect backups before copying them to cloud storage or another system. LatticeVale intentionally does not invent its own backup-encryption format or password-management scheme.

## Network exposure

Defaults and intended boundaries include:

- Dashboard and Matrix host ports are loopback/local unless remote exposure is explicitly selected.
- QMD's API remains unpublished on host ports and Docker-network-local; the QMD 2.8.3 Host-header allowlist accepts Hermes at `qmd:8181` when the listener binds to container interfaces.
- Tailscale integration uses the **Windows** Tailscale client and private **Serve**, not public Funnel, for the managed remote-access design.
- Synapse public registration remains disabled.
- Matrix room access is restricted with explicit users/rooms and E2EE where LatticeVale manages the room.
- Named Matrix-enabled Hermes profiles use separate bot credentials rather than sharing the default bot token.
- New secondary profiles are never created with the upstream credential-copying `--clone` path. LatticeVale creates them without messaging credentials, stops the profile gateway, verifies it is not running, and only then copies the safe provider/model/config subset.

Review any manual port, firewall, reverse-proxy, or Tailscale changes made outside LatticeVale separately.

## Optional GPU runtime changes

NVIDIA acceleration can require installing **NVIDIA Container Toolkit** inside the selected WSL distro and allowing `nvidia-ctk` to update Docker runtime configuration. LatticeVale obtains repository metadata/key material only from NVIDIA's documented `nvidia.github.io/libnvidia-container` endpoints, backs up pre-existing repository/key and Docker daemon configuration, verifies the resulting NVIDIA runtime, and restores prior configuration when runtime setup fails. A complete installed toolkit newer than LatticeVale's tested pin is preserved rather than downgraded; inconsistent mixed newer/older toolkit package states fail closed for manual reconciliation. It does **not** install a Linux NVIDIA display driver inside WSL.

AMD/ROCm acceleration does not install host GPU drivers. It is enabled only when WSL already exposes the required `/dev/kfd` and `/dev/dri` devices; the generated Compose overlay passes those devices and their discovered numeric access groups to Ollama. GPU device access intentionally grants that container more hardware access than CPU-only mode. Select **CPU only** if that access is not desired.

## Container resource ceilings

Adaptive resource limits are persisted installer policy. They are **per-container CPU/RAM ceilings**, not an aggregate WSL VM limit and not reservations. A user-maintained `compose.override.yaml` is merged last and can intentionally override LatticeVale-generated ceilings. Use Windows/WSL global resource controls separately when a hard VM-wide ceiling is required.

## Supply-chain boundary

LatticeVale itself is inspectable source, but selected installation features download third-party software, container images, Git sources, Ubuntu packages, and local AI models. The installer pins important components where practical. Repair performs a bounded installer-owned prerequisite/Docker-package and selected image/build/source refresh when the bundle changes or the periodic/policy gate is due; it does not perform a blanket OS-wide upgrade or unrestricted upstream update. Upstream compromise and registry/package risks cannot be eliminated by this project.

Before publishing releases, maintainers should:

1. publish the ZIP SHA-256 in the GitHub release notes;
2. keep GitHub secret scanning/security features enabled where available;
3. review dependency/image changes separately from repair-only changes;
4. rerun the full regression/static suite;
5. inspect the generated release tree for unexpected binary/bytecode files;
6. avoid committing real credentials, generated WSL data, or backup archives.

## PowerShell `Add-Type` / AV-EDR visibility

LatticeVale contains readable C# source embedded in its PowerShell relay helpers and environment-change helper and compiles that source in memory with PowerShell `Add-Type`. No compiled relay binary is downloaded or shipped, but in-memory compilation is also used by legitimate administration tools and by some living-off-the-land techniques, so antivirus/EDR products can flag or block it. On organization-managed endpoints, review the exact source and obtain administrator/security approval rather than weakening endpoint protection. A blocked relay should fail as an integration problem; users can choose managed WSL/Docker Ollama instead of creating an AV exclusion.

The v14.7.4 Patch adds a read-only `-RelayOnly` mode to `tools/Audit-LatticeVale-Element-Adlice.ps1`. It compares known relay artifacts to the local bundle manifest, records signature status and task/process observations, and samples bounded Windows security-event metadata without printing raw command lines or event messages. The local manifest is integrity evidence, not publisher authentication. Microsoft's application-control policies can restrict runtime C# compilation; an authorized policy review and the exact Adlice report are required before attributing a failure. No endpoint exclusions, policy changes, alternate execution mechanism or automatic quarantine recovery are introduced. See [Diagnostics](DIAGNOSTICS.md).

The relay patch also checks deployed script bytes against the local bundle before engine selection; a self-test must emit its explicit successful completion marker rather than merely returning exit code zero. Restricted language sessions are rejected before WSL initialization. A recognized security refusal, compilation failure, or unverified success stops automatic engine selection; ordinary bounded compatibility fallback is retained. Native Windows service relay compilation precedes WSL host-address publication and scoped firewall setup. This is failure containment, not a claim of support under restrictive application control or an Adlice fix. Existing Task Scheduler restart settings remain bounded and unchanged. A policy can block the script before its own diagnostics execute. Obtain administrator/vendor review; do not force execution or alter protections.

**Transport alternatives reviewed:** Microsoft documents Windows localhost forwarding for WSL NAT (configurable) and mirrored networking; Tailscale Serve supports a localhost HTTP backend. Direct Serve therefore can remove a relay hop on a verified compatible topology, but a localhost response alone does not establish the selected distro identity, IP-change recovery, stable port ownership, or long-lived Matrix/WebSocket behavior across Consomme and older WSL. The existing dynamic relay preserves those established contracts. Windows portproxy would require host networking rule ownership and rebind qualification; switching to another custom implementation or packaged executable adds dependency/provenance and qualification requirements. None is established as a safer equivalent for this release. Do not migrate existing Serve routes or select an alternate transport to work around a security refusal. Authenticode signing requires a legitimate publisher certificate, protected signing process and administrator trust decision; unsigned matching source hashes alone do not establish trust. See [Microsoft WSL settings](https://learn.microsoft.com/en-us/windows/wsl/wsl-config), [Microsoft application control](https://learn.microsoft.com/en-us/powershell/scripting/security/app-control/how-app-control-works), and [Tailscale Serve](https://tailscale.com/docs/reference/tailscale-cli/serve).

## Optional native Windows Ollama bridge

Native Windows Ollama is external/user-owned software: LatticeVale does not install or update the Windows application. The questionnaire explicitly distinguishes it from LatticeVale-managed WSL/Docker Ollama, which LatticeVale can install and maintain.

When a running Windows Ollama API is detected, native linking is **not** enabled solely because the process exists. LatticeVale also probes the selected WSL distro for its current Windows-host route and proves that Windows can bind the reported interface. If that topology cannot be verified, the native backend is not offered.

When explicitly selected, LatticeVale copies an installer-owned PowerShell relay under the current user's `%LOCALAPPDATA%\LatticeVale` directory and registers an installer-owned scheduled task. The relay targets only the Windows-local Ollama endpoint that LatticeVale actually verified (normally `127.0.0.1:11434`, or a loopback `OLLAMA_HOST` override), listens only on the detected Windows-host interface used by that WSL instance, and creates an exact-port Windows Firewall rule restricted to the selected WSL IPv4. It never binds `0.0.0.0`, changes `OLLAMA_HOST`, or makes the native Ollama listener LAN-wide. The relay refreshes its WSL/Windows addresses while running, updates only its installer-owned exact-address firewall rules when topology changes, and rebuilds listeners when required. It first checks whether the selected distro is already running so monitoring does not wake a deliberately stopped WSL instance.

The Windows relay firewall rule uses `Profile Any` because WSL/Hyper-V virtual traffic can inherit host profile behavior that is not stable across machines. The rule is still constrained to the exact installer-owned WSL source address, Windows WSL-host destination address, protocol, and port; Hyper-V firewall rules are likewise port/address scoped when supported. LatticeVale does not change WSL global firewall defaults.

Native Windows Ollama itself remains user/upstream-owned: LatticeVale does not install it, update it, change its model directory, choose its GPU backend, or alter its native startup policy. LatticeVale may call the local Ollama API to verify the runtime, list models, unload a selected model after an embedding compatibility check, and pull a missing model tag that the user selected in the questionnaire.

## Preservation-first repair

Resume / repair must not solve configuration problems by deleting persistent user state. In particular it should preserve profiles, memories, sessions, Matrix rooms/messages, Matrix crypto/E2EE state, databases, Docker volumes, Ollama models, vault/workspace files, and credentials unless the user explicitly selects a destructive recovery action.

If the installer cannot prove ownership of a Matrix identity/configuration, it stops rather than resetting or adopting it silently.

## Known testing boundary

Static/container tests cannot fully emulate Windows Task Scheduler, a real WSL VM lifetime, Windows Tailscale, or live Element clients. Release notes should distinguish those untested integration boundaries from deterministic/source-level validation.

## Global WSL configuration changes

Global `.wslconfig` changes remain exceptional. v14.4.81 may offer only the documented mirrored→NAT compatibility recovery after persistent `E_UNEXPECTED`; it backs up the file and requires explicit approval. Any such change requires global `wsl --shutdown`, so LatticeVale checks for other running distros first and asks if that running-state check itself is unavailable. Declining leaves the setting unchanged. Other normal configuration flows do not take ownership of global WSL networking.

### Resource-burst controller privilege boundary

The optional WSL systemd timer invokes its oneshot controller as the selected
non-root Ubuntu owner. It uses the same local Docker Engine access already
required by LatticeVale; the Docker socket is not mounted in any new app
container. It validates Compose project/service labels, container IDs,
canonical policy identity and user override ownership before `docker update`.
Controller state is stored mode 0600. Failure or missing telemetry retains the
static resource policy. The timer is removed by the LatticeVale uninstaller.
## v14.7.0 release and diagnostic evidence

GitHub Actions in the validation and release workflows remain pinned to verified commit SHAs; action updates are reviewed manually. The release ZIP is assembled from the SHA-256 source manifest rather than recursively archiving the checkout. The builder rejects unsafe paths, unmanifested source, `.git`, Python bytecode, and an unexpected archive root. A SHA-256 sidecar and provenance record identify the archive and source commit.

Managed application images still follow the documented latest-supported channels so the existing due/forced update behavior remains intact. After a successful pull/build, the stack records the local image ID and registry digests in `data/latticevale/managed-upstreams.json`; this records what ran but does not claim upstream tags are immutable. Explicit user image/source overrides remain preserved.

The optional Kanban export omits comment bodies, worker errors, and file paths by default and redacts common credential forms from included text. The structure audit limits profile search to the current user unless explicitly asked to search all profiles and redacts host paths/names in the saved report by default. Both remain read-only with respect to the stack and write reports only to an explicitly selected output location or their documented default.

The live qualification workflow is a manually dispatched self-hosted runner path. It requires an explicit disposable-stack marker and records sanitized summary metrics only. Never place the marker on a production stack; the synthetic load is bounded but still consumes resources while it runs.
