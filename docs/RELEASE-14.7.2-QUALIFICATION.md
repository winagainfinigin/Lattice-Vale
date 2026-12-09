# LatticeVale 14.7.2 final qualification checklist

This is a corrective candidate on top of `c7ea8526d304744d47cd91cd76f8847531402679`. Version and schemas are unchanged. The previous candidate passed hosted CI; that result is not inherited by modified bytes. The prior live QC's six source findings matched the preceding candidate's updated manifest, not its stated older baseline. Run `python tools/Verify-LatticeVale-QCSource.py <saved-QC-report>` in the exact candidate tree to compare reported hashes against verified local source files. Capture a fresh runtime QC after installation. Do not substitute saved evidence for live checks.

## Implemented corrections

- Windows completion includes the final Linux recorded deployment verdict and cannot print unconditional success when alignment is mismatched or unverified. Custom/preserved selections remain separate.
- Repair storage reporting retains `du` exit codes and distinguishes partial measurement from a complete total.
- The independent dependency checks identify bounded probe failure, unexpected response, and disagreement with Docker health without exposing raw output or inferring a failed service. These are readiness probes, not end-to-end SQL or queue tests.
- Recorded Honcho per-profile activation/exclusion is reported separately from live memory I/O.
- A manifest-based saved QC comparison prevents hard-coded source revision mismatches from being interpreted as installer staging defects.

## Deliberately outstanding work and gates

1. **Synapse PostgreSQL image alignment.** A local tag versus running image mismatch is not evidence of update direction. No automatic database replacement is added in this candidate. Establish official immutable image provenance and current/candidate PostgreSQL version direction, prove the same supported major (16), verify exact Compose ownership and persistent mount, create and validate a fresh recovery backup, test restoration on an isolated copy, then qualify scoped replacement and recovery with live SQL, Matrix readiness and resource-policy verification. Ordinary existing Compose behavior is unchanged. Do not use Option 6 solely to clear this audit finding.
2. **Dependency functional verification.** On a running owned stack, independently verify PostgreSQL `pg_isready -U synapse -d synapse` and `psql -X -w -v ON_ERROR_STOP=1 -U synapse -d synapse -Atc 'SELECT 1'`; use `redis-cli PING` and `valkey-cli PING` in their own containers. A healthy Docker status is not sufficient. Do not print raw secret-bearing diagnostic output.
3. **Networking/security.** NAT mode intentionally uses a non-loopback WSL bind for selected Dashboard/Matrix relays. A bind is not proof of public reachability. Verify Windows/Hyper-V firewall scopes, permitted peer HTTPS, and denied LAN/non-tailnet access from controlled test clients. Verify mirrored mode binds loopback. Route ownership and relay idempotence must be qualified; existing relay registration logic is unchanged.
4. **Lifecycle.** On a disposable marked stack test full backup and restore, fresh installation, repeat Option 1, Option 6, Options 3/7/8 isolation, normal uninstall with retained user state, Start/Shutdown shortcuts, and relay task PID/config preservation when unchanged. Test interrupted operation recovery.
5. **Functionality.** Test Honcho write/read and deriver queue execution, QMD semantic retrieval and MCP invocation, Matrix encrypted messaging on an actual peer, Kanban dispatch/review, local generation and embeddings, GPU/DirectML where claimed, browser execution and SSRF rejection, and sustained CPU/RAM pressure. Confirm Windows Obsidian detection in the same user context. Do not send real private workspace content to test systems.
6. **Release identity.** Regenerate and verify the source manifest and function index; run the complete deterministic fixture suite, Windows PowerShell 5.1/7 parsing, archive build and inspection and manual live qualification against the final commit. Record all limitations. Build the official ZIP, checksum and provenance from the exact clean qualified tree. Only then publish tag `14.7.2`; never move an existing release tag.

This document is a qualification plan, not a claim that the outstanding tests passed. The corrective candidate intentionally does not rewrite the resource allocator or perform a stateful database image replacement.
