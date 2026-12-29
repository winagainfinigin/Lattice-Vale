# LatticeVale 14.7.4 inherited resource policy (canonical schema 13, bounded runtime scheduler 14)

> **DirectML long-context admission:** The pinned hybrid candidate uses model-specific cache, recurrent state and workspace estimates, existing canonical dedicated GPU capacity, adaptive host reserve and observed bounded forwards. It publishes 64,000 tokens only through the installer qualification path. Docker resource ceilings, borrowing, CPU quotas and host reserves are unchanged. Estimates are not allocator hard caps.

## v14.7.1 pending replacement recovery repository patch (2026-12-08)

A later Compose recreation may change a managed container ID after a replacement
recovery journal has already been staged. An owned running replacement must have
exact canonical CPU and RAM limits; all selected services must still match the
effective canonical Compose model and policy fingerprint. Unchanged identities
must still match their saved or pending limits. The original journal is validated
before rebinding any identity, and user resource-affecting overrides remain a refusal.

The rebased journal caps each replacement metric at the lower of its canonical
ceiling and original authorized pending target, retains the original donor lease
proof and records the superseded identity. Every newly needed reduction remains
subject to the service floor, prior donation bound, priority-dependent CPU donor
floor and fresh measured cgroup memory charge plus 20% and 64 MiB headroom.
The journal is written before Docker updates, which address the verified immutable
ID. Final inspection must show a bounded converged vector before the pending
transaction is cleared. If a later failure occurs, rollback is attempted to the
entry vector and the rebased journal remains available for retry. No arbitrary
resource drift, stale policy, unsafe memory reduction or foreign ownership is admitted.
The existing allocator and GPU/backend selection remain unchanged; the method
uses selected services and host-derived policy, not fixed PC specifications.


## v14.7.0 Option 1 replacement-resource recovery correction (2026-12-08)

A Compose replacement can restore one metric to its canonical limit after the
old container *borrowed* that metric, while simultaneously restoring a separate
metric that the old container had *donated*. An older replacement journal
compared both restored metrics with the old saved lease whenever only one
metric was being reduced; this falsely rejected legitimate recovery with
`replacement recovery would exceed its verified prior donation`.

The replacement journal now evaluates the *actual CPU or RAM reduction* against
that metric's own verified prior lease, independently. The other metric's
canonical restoration is not a new donation. Existing pending 14.7.0 journals
may complete under the same lock and identity checks, with post-update Docker
verification, bounded CPU/RAM envelopes, cgroup-charged memory floors and
transaction rollback intact. A journal with invalid prior identities or an
unmatched policy fingerprint is refused without a blind static overwrite.
No container restart, WSL budget increase, model-floor reduction, scheduler
change, or schema/version migration is required. The existing installer
Option 1 stages the controller before final `--reconcile-static` and can
continue a verified journal on the next run; this is source-tested behavior,
not evidence of successful installation on a specific Windows/WSL host.

## v14.7.0 same-version CPU delegation patch (December 2026)

The existing dynamic CPU controller could repeatedly report `no-transferable-cpu-headroom`
while an active Ollama or QMD container was almost continuously cgroup-throttled.
Its legacy `idle` counter required **both** low CPU use and <50% of the memory
limit, so memory-resident but CPU-idle services (including Hermes) could not
lend CPU. Donor-floor rounding also left many 100m/150m background quotas with
no transferable capacity. This is a longstanding functional delegation defect,
not evidence that it was newly introduced by the v14.7.0 release.

This **bounded CPU-only repair** leaves the canonical installer allocator,
per-service baseline limits, Docker aggregate CPU/RAM envelopes, DirectML
host reservation, model-aware memory floors, pressure/OOM guards, project
identity, Compose override rules, transactions, verification and rollback
intact. It does not change WSL's CPU or RAM allocation or Windows CPU/GPU power.

- `cpuIdle` counts consecutive genuinely low CPU samples independently of
  memory occupancy. An already proven legacy `idle` count safely seeds the
  new counter. The original `idle` and memory telemetry still govern RAM
  donor eligibility; fresh CPU quota throttling disqualifies CPU donation.
- A service can offer CPU quota after **two** consecutive CPU-idle samples.
  The measured-idle CPU quota floor is 25% of the canonical baseline for
  background services, 50% for standard services, and 65% for high-priority
  services, each rounded **up** to the existing 50-millicore quantum. No
  service may be lowered below 50 millicores.
- CPU lending still needs measured sustained demand or fresh cgroup throttle
  evidence. It takes no quota without a receiver that can legally accept it.
  Recipients receive one 50m turn first, then weighted round-robin turns by
  service priority, rather than allowing one continuously throttled service
  to consume every transfer. Each receiver grows by at most 400m in a tick,
  below its existing role/WSL-scaled CPU ceiling. No unbounded CPU supply
  or new controller authority is introduced.
- A newly busy donor recovers its canonical baseline in the same controller
  tick, even during normal cooldown, after exceeding 25% of its current
  quota or exhibiting recent sustained quota throttling. A CPU-idle borrower
  can repay borrowed CPU despite retaining high resident memory. This is
  scheduler-tick preemption, **not** instantaneous kernel-level CPU sharing.
- Under memory or I/O pressure, safely conserved CPU can still move to
  measured throttled receivers; a fresh OOM suppresses new transfers.
  Protected RAM remains unchanged and continues to require measured cgroup
  charge plus safety margin before any reduction.

Inspect from the installed WSL stack with `./manage.sh resources --json` and
`./manage.sh resources --explain`. The JSON now exposes `cpuIdleSamples` and
`recentQualifiedCpuDonorHeadroomMilli` for diagnostics; a donor observation
is not a promise of a future transfer. For runtime qualification, compare
**deltas** of `cpu.stat` throttling/usage, the controller decision history,
service response times, PSI, memory.events, health and container identities
under representative repeated work before and after installing through the
normal preservation-first Windows installer Option 1. The existing timer
remains ~25s between runs, so burst responsiveness is not identical to a
shared parent-cgroup CPU budget.

This is an in-place resource-controller patch, **not** a change to the
full-stack cgroup layout. Hierarchical work-conserving scheduling would
require separately verified systemd/Docker cgroup ownership, aggregate
CPU enforcement, migration, repair and rollback on disposable test systems;
weights alone cannot guarantee the 3.6-core example host reserve.



## v14.7.4 independent verification and stable identity

A matching saved/live vector is not sufficient: verify the effective Compose baseline, owned service identities, per-service resource bounds, swap and aggregate budgets, including fresh DirectML loan evidence. Native Windows Ollama process/API telemetry is not hardware identity; meaningful selected backend changes remain separately evaluated. Normalize hardware observations deterministically and retain raw diagnostic observations. A changed generation with authenticated unchanged topology can journal safe above-baseline decreases to meet a smaller aggregate envelope. Reductions preserve cgroup headroom, floors and swap allowance; the journal is retained when a later observation is unsafe. Per-service-cap incompatibility, changed topology and further replacement during unfinished recovery remain guarded cases, not proven general recovery. Never discard an unresolved journal to force convergence.

## v14.7.4 Patch — resource-policy generation transitions

A changed hardware/backend fingerprint may regenerate policy metadata even
when the effective service quotas are unchanged. A completed old controller
record is not automatically invalid live state. Under the controller's
exclusive lock, the transition verifies the selected service roster, owned
Docker identities, exact live CPU/RAM/combined swap values, canonical effective
Compose, allowed overrides, and the **new** aggregate budgets and per-service
floors/ceilings. A compatible unchanged vector or authenticated canonical replacement vector
within the new envelopes is adopted by one atomic metadata replacement;
no Docker updates occur in that case. Idle and pressure history is
reset so historical evidence cannot authorize new transfers. A previous
DirectML-idle loan is not carried into a new generation. Old pending or
replacement-recovery journals are never relabeled or discarded.

The Dec 16 regression exercised a 12-service allocation of 11,222 MiB and
3,600m. Ollama held a 6,102-MiB live ceiling with 5,991 MiB of cgroup charge;
its new static target was 5,936 MiB, so reducing it was unsafe. The compatible
vector can be preserved without reducing Ollama. An incompatible vector still
requires guarded reconciliation; an unsafe or unmeasured reduction is deferred
and repair reports failure rather than certifying a bad state. The existing
64-MiB margin remains mandatory, including rollback reductions. No model
unload, forced restart, budget enlargement or relaxation is introduced.

A follow-up failure combined the stale generation with restored canonical
Hermes CPU quota: 600m became 850m while Ollama retained 1,950m. The observed
aggregate was 3,850m against a 3,600m envelope. Recovery now authenticates
unchanged leases by exact ID/CPU/RAM/swap evidence and replaced containers by
new owned identity and canonical limits. Existing replacement-budget planners
recover only excess explained by restored capacity, prefer the recreated donor,
and preserve compatible memory. The test reproduces a 250m CPU reduction
without touching Ollama's 6,102-MiB memory ceiling. Before mutation the
controller persists the old observation, replacement evidence and bounded
target under its exclusive lock. Interrupted decreases resume only against
exact old/target values, with fresh cgroup headroom for every RAM decrease;
no rollback into the over-budget vector is attempted. A later replacement,
new fingerprint, independent drift, resource override or unsafe reduction
leaves the journal pending and fails safely. No historical DirectML idle
loan is inherited.

The canonical service-memory plan allocates in 16-MiB increments (or stops
at service caps). The difference between budget and assigned baseline is
intentional unallocated capacity, not missing memory. In this case 11,216 of
11,222 MiB was assigned statically; the 6-MiB remainder is valid. High CPU PSI
may include quota throttling, and low per-container headroom alone is not an
OOM or host-memory shortage. Use current cgroup charge, event deltas and
workload evidence, not Docker stats alone, before changing a quota.

After failed repair, a previously active installer-owned timer is restored
only after checking its unit identity, the canonical policy and the live
allocation in the selected normal Linux user context. Otherwise it remains
suspended with an explicit reason, and the installer retains the original
failure exit status. Fully stopped owned stacks no longer print repeated
controller-inactive messages on ordinary timer ticks; systemd still records
the tick and partial or unverified failures remain visible. Live WSL/systemd
qualification remains required.

## v14.7.0 same-version resource explanations and qualification

Run `./manage.sh resources --explain` in the installed WSL stack for read-only
inspection or `./manage.sh resources --json` for a machine-readable snapshot.
This executes the existing controller's ownership/fingerprint/snapshot checks,
reads current Docker/cgroup resource usage, host memory/PSI, systemd timer
state and its last persisted scheduler decision; it makes **no** Docker updates,
planner transactions, backend changes or configuration writes. A missing or
invalid controller snapshot cannot be represented as a successful loan. The
last recorded reason is time-stamped **historical** evidence and may not be a
valid prediction for a later tick. A reported idle donor's headroom is bounded
by the *same* configured floors, cgroup `memory.current`, 20% charge margin
and 64-MiB cushion; it does not assert that a borrow will occur during the
current cycle.

The controller records per-service reason codes while executing its **existing**
`plan()` rather than using an independent decision algorithm. A lack of
additional RAM can reflect insufficient receiver demand, cooldown, verified
donor capacity, service ceiling, WSL pressure, OOM protection, or static
fallback. `no-change` is not proof of a defect; check the recorded sample time,
controller timer state, and current telemetry before concluding anything.

The marked disposable-stack qualification tool can optionally run a bounded
CPU-only probe *inside the owned Hermes service* with
`--exercise-hermes-cpu`. It compares genuine new controller decisions over
the probe window and distinguishes `not-demonstrated`, a transfer observed
without proven repayment, and an increase followed by a decrease to the
**same** resource. It does not artificially allocate Hermes RAM to an unsafe
percentage of its hard limit, nor does it guarantee borrowing on machines
without safely idle donors or free CPU envelope. The regular health PASS
remains separate from this resource observation. Production stacks are not
eligible; a precisely marked disposable test installation is required.

**DirectML host-memory lending is deliberately not enabled.** Existing CPU
reserve lending can be reclaimed using the current bounded CPU envelope.
Windows-host/WSL DirectML memory allocation is not a container limit and
there is no verified atomic method to force its release before the preferred
backend resumes; treating it as an idle Docker donor could overcommit the
WSL VM. Keep the existing backend-specific host reserve unless real recovery
and host-memory evidence establishes a safe reversible mechanism. No GPU
model, particular RAM total, or vendor-specific hardware preset is introduced.

## v14.7.0 — release qualification and auditable bounded resource decisions

The current source release is **14.7.4**; resource behavior includes bounded alternate-donor recovery with unchanged resource safety constraints. Install-options schema 24 and runtime-policy
schema 13 remain unchanged. The canonical installer policy is unchanged. The
dynamic controller now keeps a bounded, credential-free history of host
pressure, measured cgroup use, and per-service before/after limits. It still
limits each service's optional CPU quota borrowing relative to WSL-visible
logical CPUs: Ollama up to 60%, Hermes up to 45%, other services up to 30%
(with 50-millicore scheduling granularity). The total Docker CPU envelope,
service baselines, DirectML reservations, and existing safety gates still
apply. A service cannot be raised beyond its role ceiling by the borrower,
and stale above-ceiling CPU leases converge on the next controller tick.
CPU quotas limit total container CPU time, **not the number of pinned cores**
or the number of Python threads; changing process affinity would require a
separate, carefully validated design.

**v14.7.0 regression correction (no version/schema change):** Optional memory
borrowing once again uses the original v14.6.6 demand-burst limit: a service
can grow to at most the greater of **256 MiB over its canonical baseline** or
**1.75 times that baseline**, always bounded by the ONE Docker memory budget.
The v14.6.9 independent per-role percentages of WSL RAM (Ollama 55%, Hermes
15%, other services 12%) have been discarded. With a fully enabled 12-GiB WSL
stack, those caps often fell *below* Hermes's own legal baseline, silently
prohibiting any RAM borrowing. The restored rule is workload-proportional,
not tied to a particular PC or GPU. It does **not** raise WSL RAM, individual
canonical model/service minima, or aggregate Docker ceilings.

Current safeguards remain in force: a donor must be idle for repeated samples,
retain its configured service/model minimum and priority-weighted baseline,
and preserve **120% of its measured cgroup memory.current plus 64 MiB**. The
controller refuses reductions when charge telemetry is unavailable or a fresh
memory.max event is observed; memory borrowing pauses under WSL memory or I/O
pressure or fresh OOM activity. Verified image-only Compose overrides remain
eligible; resource-changing user overrides keep their authority and suppress
automatic redistribution. Borrowed limits are reconciled with a persistent
fingerprint/identity-bound transaction journal and rollback protections.

This fix changes **the size of permissible unused RAM loans**, not how much
RAM a process physically consumes. It does not guarantee a Hermes dashboard
memory warning will disappear: that warning can be based on WSL-wide available
RAM, which depends on actual resident memory and cache. Never infer that a
healthy source manifest or timer alone proves actual runtime borrowing.


See [14.7.0 review](RESOURCE-POLICY-14.7.0-REVIEW.md) for the release qualification boundaries and [the archived 14.6.9 review](RESOURCE-POLICY-14.6.9-REVIEW.md) for the prior patch details. The dynamic controller retains all prior identity, memory-charge, journal, rollback, and DirectML safety guards; under host memory/I/O PSI it may still lend *conserved* CPU to measured throttled services. Fresh cgroup memory.max events prevent designation as an idle donor. This policy does not prove a gateway watchdog fix.

# LatticeVale 14.6.7 Resource Scheduler v14 (Canonical Schema v13; 14.6.6 lineage)

## 14.6.8 second recurrence: replacement CPU quota, not just memory (2026-11-16)

The initial +32 MiB replacement overage was recoverable from QMD and QMD Indexer. The next Option 1 stopped at `replacement allocation exceeds permitted CPU envelope`. Comparing the earlier 100m QMD Indexer reading with its now-canonical 150m ceiling, and the independently logged 1400m Ollama allocation (canonical 1350m), points to a 50m restored CPU donation. If the other quotas remained at their recorded values, this yields 3650m against the 3600m CPU budget; the exact live total was not printed in the failed installer log. The previous patch had **no CPU-rebind planner**, so it could not handle that class of CPU overage even when the memory recovery had a safe donor plan. This patch returns exactly the authenticated 50m replacement CPU donation and, when necessary, bounded priority-floor CPU from unchanged managed donors; it never silently adopts unrelated CPU drift.

Both CPU and memory reductions use one durable pending journal, a strict managed-project/ID/Compose baseline gate, ordered Docker updates, verification after each change, and complete rollback or interruption resume. Missing cgroup charge or unsafe memory headroom still stops RAM reductions. A verified *fresh* DirectML idle loan remains optionally admissible by the pre-existing resource policy; a stale/unverified reserve is never silently borrowed.


## 14.6.8 repair patch: bounded recovery when replacement donors restore 32 MiB (2026-11-16)

A live Ubuntu-D repair exposed 12 healthy containers with a valid 10,512-MiB saved snapshot but 10,544 MiB in live Docker ceilings. Two recreated QMD services (`qmd` and `qmd-indexer`) each restored 16 MiB that they had previously donated. The earlier budget-recovery algorithm **excluded all replaced containers from donors**, even when their exact saved allocation and current cgroup headroom proved they could safely return their own restored capacity. Option 1 therefore stopped with `no verified donor has 32 MiB of safe reclaimable cgroup headroom` despite 32 MiB being safely recoverable.

This patch allows an authenticated replacement to return **only the capacity above its own previously verified saved allocation**, never less. The existing checks remain mandatory: canonical Compose identity/limits and project labels, matching policy fingerprint, original snapshot within budget, fixed 12-service topology, no unexplained drift, service floor, 20% cgroup charge headroom plus 64 MiB, 16-MiB increments, CPU/RAM envelope, lock, journal, rollback, and re-inspection after adjustment. Unchanged-container donors remain a fallback. Memory telemetry that is missing or insufficient still causes a safe refusal: no patch can promise recovery under unsafe conditions.

The regression reproduces the exact 32-MiB live allocation, verifies QMD and its indexer each return 16 MiB without touching Ollama, and tests unavailable telemetry, Docker-update failure/rollback, and interrupted recovery. These are mocked source-level tests; Windows/WSL functional verification is still required.


## 14.6.7 same-version verified replacement-budget recovery (2026-11-13)

When a Compose-managed container is recreated, Docker can restore its canonical hard memory limit even though other containers retain **legitimate bounded-burst leases**. In the observed 12-container case, `honcho-db` returned from 192 to 208 MiB and pushed the total live ceiling from the valid 10,512-MiB snapshot to 10,528 MiB, exceeding the 10,512-MiB canonical envelope by 16 MiB. New IDs for `synapse-db` and `searxng` were also observed; those containers were at their canonical limits. Static quota differences alone are not necessarily drift.

`resource-burst-controller.py` now accepts only independently verified canonical replacements (correct Compose project/service labels and name, original policy fingerprint, exact service topology, matching expected Compose limits, no unexplained changes on unchanged IDs). If the overage is **fully explained by those replacements**, `_replacement_budget_plan` considers only unchanged verified donors. Each donor must retain its configured service floor and **at least `ceil(charged_MiB * 1.20) + 64 MiB`** based on cgroup `memory.current`, including charged cache. Transfers use existing 16-MiB quanta. A permitted donor is selected by live safe headroom, not a fixed service name; if none can safely release enough, repair stops without forcing Ollama or another loaded model below safe usage.

The repair uses an exclusive controller lock and an atomically persisted pending `rebindBudgetRecovery` transaction; it rechecks all container identities/limits and donor cgroup charges immediately before reducing any hard ceiling. The journal supports validated interrupted recovery. Successful rebind preserves unchanged services' state and counters; errors attempt guarded rollback and retain unresolved state for review. Aggregate CPU/RAM envelopes and existing effective-Compose override restrictions remain enforced. This is **hard-limit reconciliation, not a memory cleanup or guarantee of lower actual RAM use**.

Read-only verification from the selected WSL user in `~/hermes-stack`:

```bash
python3 ~/hermes-stack/resource-burst-controller.py --verify --stack ~/hermes-stack
journalctl -u latticevale-resource-burst.service --no-pager -n 50
```

A failing `--verify` is a diagnostic result and must not be papered over with direct `docker update` calls. Use the verified complete repository installer, Option 1 with a safety backup, for supported recovery. Avoid manual static restoration while models are loaded: a decrease can fail the cgroup headroom gate. Focused source tests are not proof of live 12-container repair.

> **v14.6.6 demand-matched resource patch:** The original v14 controller
> transferred quotas from every idle donor before checking what busy receivers
> could accept. The follow-up allocates only confirmed demand, protects
> priority-dependent idle-service CPU margins, reads cgroup `memory.current`
> before any hard-memory-cap donation, and permits an effective *Hermes-image-only*
> Compose override when all other resolved settings match the canonical stack.
> It also allows fresh, measured CPU quota throttling to bypass the normal
> cooldown for CPU-only transfers. Canonical schema 13, installed version
> 14.6.6, user-selected WSL limits, and existing service minima do not change.
> This is a source-level correction; throughput or responsiveness gains require
> real host/WSL/Docker measurements before they can be claimed.

> **v14.6.2 Patch:** fixes the original v14.6.2 Linux bootstrap staging typo that duplicated an `install -m 0644 ... \` command immediately before the `compatibility.conf` copy. The defect could stop Resume / repair or Update / repair with `install: target .../compatibility.conf: Not a directory`. The patch changes no schema, data layout, managed-update policy, database-major bounds, DirectML/PyTorch compatibility envelope, or explicit user overrides. Apply the patch and rerun the installer; no uninstall or data reset is required.


> **v14.6.6 current-release update policy:** installer-managed application software now uses latest-supported stable upstream resolution when a managed refresh is due; Option 6 forces that refresh after the per-run pre-install backup choice. Mutating existing-stack modes (Options 1, 2, 4, 5, and 6) offer the backup skip choice with live progress. A per-run Ubuntu APT refresh choice appears when refresh is planned or its need cannot be determined; targeted package installs still run when skipped. Explicit overrides remain preserved, stateful database/cache majors stay compatibility-bounded, and PyTorch/DirectML remains a qualified ABI envelope. Exact resolved artifacts are recorded in `data/latticevale/managed-upstreams.json`.



## v14.6.6 portable CPU-priority and burst activation correction (same version)

The v14.6.6 follow-up fixes two independent causes of high inference latency:

1. The canonical **static CPU planner** now gives proportionally higher shares of
   the existing Docker envelope to Hermes's interactive agent and CPU/Vulkan
   Ollama inference, while retaining at least 50 milli-CPU for every enabled
   service. GPU-accelerated Ollama receives a smaller CPU share. The weights
   are recalculated from **WSL-visible logical CPUs, enabled services,
   acceleration backend, gateway/profile count, and Kanban concurrency** on
   install/repair; they are not hardware-specific fixed CPU counts. On one
   example fully enabled **4-logical-CPU CPU-inference** stack the 3.6-core
   Docker envelope divides into about **1.35 CPUs for Ollama**, **0.85 for
   Hermes**, and **1.40 across the remaining services**; 0.40 CPU remains
   outside Docker for host/system scheduling. These are **Linux CPU-time
   ceilings**, not permanently pinned cores or physical reservations.
2. The **bootstrap timer eligibility** now uses the same full resolved-Compose
   comparison as the runtime controller: a user-selected Hermes **image-only**
   override remains eligible for dynamic borrowing, while any additional
   resource, environment, or topology override retains static fallback.
3. The controller's in-envelope CPU transfers proceed during **CPU PSI caused
   by cgroup quota throttling**, including high PSI with an otherwise lightly
   loaded WSL host. CPU PSI corroborated by heavy runqueue load still
   prevents *additional borrowing from an idle DirectML host reserve*;
   canonical aggregate Docker and host safety envelopes remain enforced.
   The timer now checks about every **25 seconds** after an initial 1-minute
   boot delay, with a **45-second** post-change cooldown. Sustained measured
   throttling can trigger a CPU-only lease during cooldown. The pressure
   and fresh-OOM safeguards for memory transfers remain unchanged.

The enhanced policy supports arbitrary validated WSL CPU/RAM assignments,
optional services, CPU/Vulkan/GPU backends, and DirectML. Tiny configurations
that cannot fit active service minimums are rejected rather than overcommitted.
Source and simulated Docker tests establish invariants only; measure real
latency/throughput on the deployed host before claiming a performance gain.

## v14.6.6 bounded resource-burst patch (scheduler policy v14)

This patch preserves the canonical **runtime-policy schema 13** and the fixed
`POLICY_VERSION=13` fallback contract. `RESOURCE_BURST_STRATEGY=bounded-v14`
enables a *separate runtime scheduling layer* after the canonical planner has
validated WSL-visible hardware, selected services, hard memory floors, CPU
headroom, and DirectML/GPU admission. An older v13 policy is regenerated on
Resume / repair. Version remains **14.6.6**.

The canonical hard budgets still sum to no more than the selected WSL CPU/RAM
envelopes. Docker Compose additionally receives `cpu_shares` (relative
priority) and `mem_reservation` (soft pressure target), while `cpus` and
`mem_limit` remain the safe static baseline. The controller can rebalance
**hard quota within those conserved totals** using `docker update` without
restarting the applications. It does not set WSL's global CPU/RAM limits or
write `.wslconfig`, alter GPU VRAM ceilings, or modify user-owned Compose files.

The 12 container roles have separate priority weights and their existing
canonical memory minima. The Hermes/Matrix/Honcho interactive roles receive
higher CPU scheduling priorities than background QMD indexing/derivation.
Each eligible recipient can borrow at most 400 milli-CPU and 128 MiB in one
rebalancing cycle, subject to aggregate limits; per-service CPU limits are
capped at the smaller of 75% of WSL logical CPU capacity and a bounded
multiple of the baseline. Memory recipients retain at most a 1.75× baseline ceiling. CPU donor
headroom depends on workload priority: background services keep at least 65%
of baseline CPU quota, standard services 80%, and high-priority interactive
services 90%, rounded up to 50 milli-CPU scheduling units. Memory donors keep
the greater of their canonical service/model minimum, 85% of baseline for
background roles or 90% for other roles, and 120% of the *charged cgroup*
`memory.current` value plus 64 MiB. The memory floor and actual recipient
capacity must permit the full transfer; donations no longer occur speculatively.
Previously idle services regain baseline CPU quota when they reawaken,
including during normal cooldown. Borrowed RAM is reclaimed only when cgroup
memory usage safely permits it. No pool grows merely because a service exists.

The optional host-side controller at `~/hermes-stack/resource-burst-controller.py`
uses local Docker inspection/statistics, cgroup v2 CPU-throttling and OOM-event
counters where accessible, cgroup `memory.current` (including charged file cache)
for *reducing* memory limits, and Linux CPU/memory/I/O pressure plus `MemAvailable`.
Normally it requires two demand samples, three idle samples, and a 45-second
post-change cooldown. A newly measured quota-throttling interval can override
the cooldown and two-sample requirement for CPU redistribution only; unrelated
memory-limit changes remain on cooldown. Missing cgroup memory-current telemetry
prevents reducing memory limits but does not prevent ordinary CPU borrowing. It holds or contracts allocations during
high memory pressure (10-second PSI average at least 2%), high I/O pressure
(at least 12%), newly observed cgroup OOMs, missing essential pressure
measurements, or low available RAM. CPU PSI alone is not a reason to stop
quota redistribution **inside** the Docker envelope; true host CPU load
corroborates CPU PSI only for protecting additional DirectML reserve lending. A pre-existing
`OOMKilled` marker alone is not treated as a newly timed kernel event.

When DirectML is selected **and its host-side gateway process is absent or has remained CPU-idle for two samples**, at
most one third of its normally reserved CPU slice (and at most 10% of WSL
CPUs) may be lent transiently to Docker; the protected system scheduler slice
remains intact. Detecting renewed DirectML CPU activity restores the full DirectML CPU reserve
on the next sample, even during cooldown. DirectML host RAM is reserved at
28% of WSL-visible memory with the existing 2 GiB floor/8 GiB cap.
Managed-Ollama host reserve is 10%, otherwise 13%, with the original
independent min/max host safeguards. The smaller ordinary reserve increases
container availability only when selected service minima still fit safely.

The host timer `latticevale-resource-burst.timer` runs as the selected normal
Ubuntu user, reads only the **local** rootful Docker Engine, and never exposes
Docker's control socket to an application container. It uses a
fingerprint- and container-ID-bound transaction snapshot at
`data/latticevale/resource-burst-state.json`; partial changes are recovered
or stopped for review. During repair the timer is coordinated with the installer; a valid verified
bounded allocation may be preserved. A replaced canonical container can be
rebound to that allocation, with budget-aware safe recovery if needed.
Unverified states and user-owned resource-affecting Compose overrides remain
subject to conservative static fallback and verification; lowering a live
memory ceiling is never forced without measured cgroup headroom.
Both the installer verifier and read-only audit distinguish a verified dynamic
snapshot from genuine unexplained Docker drift.

**Fail-safe:** Missing systemd support before activation leaves static Compose
ceilings in place. Missing Docker access, an invalid policy identity, changed
container ownership, incomplete essential telemetry, or a user-owned
resource/behavior-changing `compose.override.yaml` suppresses borrowing. The
only admitted override is one whose full resolved Compose model differs from
the canonical model solely in Hermes's `image` and optional `pull_policy`.
The installer also checks that eligibility as the selected normal WSL user
before enabling the timer; the controller rechecks Docker Compose's complete
merge/interpolation output on every activation. No override file is modified. Previously applied
limits remain inside the verified aggregate envelope until an owner-run repair
or an explicit restoration returns them to the canonical Compose baseline.
User-supplied service/resource overrides retain final precedence and suppress
automatic rebalancing for that stack. Unverified or unsupported Compose model
resolution also leaves the verified static fallback active. If the controller cannot safely execute
one Docker change, it attempts the inverse transaction and keeps a recovery
journal for the next activation. The Docker engine and QMD/model floors remain
otherwise unchanged.

For an explicit **mutating** return to canonical static quotas (not a read-only
diagnostic), pause the timer and restore the verified baseline as the
normal Linux owner **only after confirming that live cgroup memory usage permits
every reduction**. Prefer the read-only `--verify` above first: `sudo systemctl stop latticevale-resource-burst.timer
latticevale-resource-burst.service`, then
`python3 ~/hermes-stack/resource-burst-controller.py --restore --stack
~/hermes-stack`. The next normal installer repair reconciles the policy and
reactivates the timer when eligible.

**Operational verification:** After applying the source patch through
LatticeVale's Resume / repair installer flow, inspect:

```
systemctl status latticevale-resource-burst.timer --no-pager
journalctl -u latticevale-resource-burst.service --no-pager -n 50
python3 ~/hermes-stack/resource-burst-controller.py --verify --stack ~/hermes-stack
```

A missing/inactive timer before first activation means *static fallback*,
not a failed stack. Once dynamic limits have been applied, the last verified
limits remain bounded until a verified restore or repair completes. The
runtime controller requires a live Windows/WSL/Docker validation on the
actual host before a throughput improvement can be claimed. Source/fixture
checks prove calculation and transaction invariants, not Windows performance.


## Applying this changed-files-only source overlay

Apply this ZIP **directly over the extracted complete LatticeVale v14.6.6
repository tree**, allowing the matching files to be overwritten. The full
replacement files include the prior demand-matched changes, so there is **no
requirement to revert any previous patch first**. Keep the `Lattice-Vale/`
directory structure and all unchanged files. The package is designed for the
current 14.6.6 source and the previous 14.6.6 source plus its patch overlay.
The accompanying `installer/SOURCE-SHA256SUMS.txt` contains updated hashes
for the modified source and documentation. From Windows PowerShell in the complete, merged `Lattice-Vale` directory,
run `powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File
.\installer\verify-release.ps1` before selecting normal **Option 1 —
Resume / repair**. This verifies source hashes and exact release-file coverage;
it is different from verifying live WSL/Docker application health. Take the offered safety backup before changes
that require rollback. Do not substitute Option 6: it forces broader managed
software refresh and is unnecessary for a source-policy reconciliation.

The ZIP is **not** a complete standalone release and must not be extracted
straight into a running WSL stack. After installation, verify timer activity,
controller journal, live Docker resource ceilings, and at least one workload
where a receiver actually borrows and relinquishes unused quota. Container
health and source tests alone do not establish measured performance gains.

## Policy v13 conserved CPU envelope

Policy v13 treats WSL-visible CPU as one conserved budget instead of giving every container an independent fraction of all CPUs. Approximately 10% is reserved for WSL/system scheduling. When DirectML text inference is selected, approximately 25% is reserved for its host-side worker and the remaining approximately 65% is the aggregate Docker envelope. Without DirectML, the Docker envelope is approximately 90%. Only enabled services receive quotas, and their summed ceilings must not exceed the Docker envelope. Memory remains independently derived from live WSL RAM, selected services, model requirements, and backend/GPU evidence; impossible combinations fail closed rather than overcommit critical floors.

## Single source of calculation

Resource policy v13 generation and verification consume the same canonical architecture functions. `configure-stack.sh` is a compatibility/orchestration layer; it must not independently reimplement host-memory budget, CPU-quota, service-memory, context, GPU-coordination, or runtime-tuning formulas.

The persisted policy includes at least:

- WSL-visible CPU and RAM;
- total host reserve;
- DirectML WSL-host reserve when selected;
- final container budget;
- managed Ollama selection/acceleration;
- Linux GPU topology and VRAM data where available;
- DirectML selected adapter plus bounded admission capacity/source/confidence;
- per-service/container ceilings;
- model/context/concurrency inputs;
- hardware and policy fingerprints.

`runtime-policy.json` wraps the validated persisted state with architecture/schema/provenance fingerprints.

## DirectML host reserve

DirectML runs on the WSL host, outside the Docker service memory budget. Its host reserve therefore remains valid even when Linux-native GPU enumeration is zero. The canonical calculation treats it independently from managed Ollama acceleration.

For the v14.6.6 bounded-burst patch, ordinary host headroom scales from live WSL RAM (10% when managed Ollama is selected, otherwise 13%) with bounded safety floors/caps. When DirectML is selected, the total host reserve is raised to the larger of that ordinary reserve and a DirectML reserve derived from about 28% of live WSL RAM. The DirectML path uses a 2 GiB floor when the allocation can afford it, clamps against very small VMs so at least a minimal container-planning remainder exists, and caps the DirectML reserve at 8 GiB on large systems. The calculation uses integer-MiB scaling rather than coarse percentage rounding or RAM-size tiers, so increasing WSL RAM cannot make the calculated container budget go backward at a boundary.

These values are ceilings/budget partitions, not a promise that every selected model can run on every machine. Service minima, model VRAM admission, current host `MemAvailable`, and the live DirectML model self-test are separate gates. If the selected topology cannot fit safely, LatticeVale refuses the plan or leaves DirectML unavailable according to the configured fallback policy rather than overcommitting RAM.

## CPU is supported

CPU mode is not an error sentinel. On systems without a usable GPU backend, the policy engine derives conservative CPU-safe context/concurrency/container limits while preserving the core stack where installer prerequisites are otherwise satisfied.

## Canonical CPU/service/tuning ownership

CPU quotas, service memory water-filling, context recommendations, GPU coordination, allocator tuning, and PostgreSQL/Synapse tuning are generated by the same canonical architecture library used by `runtime-policy.py`. `configure-stack.sh` only orchestrates those calls and emits their validated results.

## Matrix profile workload compatibility field

The persisted state key `MATRIX_PROFILE_GATEWAYS` is retained for policy-v13 compatibility, but under the current shared-multiplexer architecture it should be read as a count of Matrix-enabled secondary profile workload, not a claim that each profile owns an independent gateway process. Shared profiles still add adapter/session work inside Hermes and therefore remain a legitimate bounded pressure signal; explicit standalone profiles preserve their own runtime topology independently. Renaming the persisted key would create unnecessary policy-fingerprint churn, so schema 13 keeps the historical key while current documentation uses the corrected semantics.

## Verification invariants

The verifier recomputes and checks `RESERVE_MIB`, `DIRECTML_HOST_RESERVE_MIB`, and `BUDGET_MIB` from the same canonical function. It also verifies the policy fingerprint and generated runtime-policy document. Writer/verifier drift is release-blocking.

## User override

`compose.override.yaml` remains user-owned and is applied after installer-owned generated Compose policy. A resource-affecting or otherwise behavior-changing override stays authoritative and disables the burst controller. Only a *verified effective Hermes-image-only* override may retain adaptive borrowing: the controller compares complete resolved Compose models, removing solely `services.hermes.image` and `services.hermes.pull_policy` before an exact equality check. A Compose error or any additional difference falls back to static policy. The controller never modifies an override or assumes arbitrary YAML semantics are safe.

## Runtime health versus resource topology

Backend runtime-health records are diagnostic/transient evidence and carry a separate runtime-health fingerprint. A DirectML request falling back to Ollama does not change the resource-policy fingerprint when the configured DirectML host reserve, selected adapter/admission envelope, and fallback resource envelope are unchanged. Material hardware topology, durable user intent, or resource-relevant Ollama acceleration changes still invalidate and regenerate dependent policy. DirectML capacity is derived hardware state; a legacy saved `directmlVramMiB` is migration fallback only, not authoritative durable intent.


### 14.6.5 canonical fingerprint

The Windows Obsidian check now verifies an executable through registered Windows application locations, uninstall records, common installations, and optional Winget inventory. Confirmed installations are preserved; inconclusive evidence remains UNKNOWN rather than being treated as absent. Resource-policy source-option identity now selects durable resource-relevant inputs rather than transient repair/backup/Windows integration controls; unchanged legacy full-options hashes with valid document integrity are accepted for compatibility. Pre-migration shared-gateway live readiness now receives up to twelve checks separated by two seconds, preserving already converging processes. Windows storage display normalizes a drive's trailing colon. Added deterministic preservation fixtures; the live Windows/WSL end-to-end path still requires verification on its target host.

## Runtime OOM observations versus policy configuration (14.6.5)

The policy fingerprint establishes the resource configuration, not the absence of kernel OOM events. Docker's `State.OOMKilled` on a running container is an event flag scoped to that container lifecycle; the flag itself has no reliable event timestamp. `Resume / repair` verifies existing Compose and live memory/CPU limits and keeps valid allocations intact, but emits a separate warning if a selected running container retains the OOM marker. This is **not** proof of ongoing memory pressure or successful remediation. Reconcile actual memory metrics and more recent container evidence before electing to change resource sizes; unrelated transaction-only installer choices do not invalidate this policy.

## 14.6.5 QMD embedding memory correction

The canonical service planner now reserves a **1024 MiB minimum** for each selected QMD role: the MCP/search server and the separate background indexer/embedding worker. The indexer formerly had a 192 MiB floor, allowing allocations such as 304 MiB that repeatedly killed the CPU `embeddinggemma-300M-Q8_0.gguf` embedding process. The GGUF artifact itself is approximately 300 MB, exclusive of the loader, inference context, runtime, and indexing memory. QMD memory is charged to the existing conserved container budget; the planner refuses a topology it cannot safely fit, rather than reducing critical service floors or allocating imaginary RAM. No RAM threshold tied to a particular PC, silent backend switch, GPU/WSL host mutation, or QMD data reset was added. User-owned `compose.override.yaml` retains final precedence.

The unchanged canonical runtime-policy verifier recalculates per-service memory from the updated planner, so a same-version 14.6.5 Resume / repair detects an older undersized policy and marks infrastructure/reconcile pending for Docker to apply the new limits. Merely copying code does not change already-running container cgroups; Resume / repair is required to reconcile their memory ceilings. A previous `OOMKilled` flag cannot alone date a new OOM; the next `qmd embed` log and observed cgroup memory limit determine whether the increased allocation suffices. The 1024 MiB minima are protective resource floors, not a guarantee for all larger/custom models or every QMD search/query workload.

#### v14.6.9 GPU-specific DirectML admission correction

Canonical DirectML adapter admission distinguishes dedicated VRAM from shared/UMA or unverified GPU memory. Only verified dedicated VRAM allows the installer to reduce the discretionary part of the host-side DirectML RAM reserve to admit the **protected** selected Docker service floors. It retains a minimum 2-GiB DirectML host reserve (and proportional WSL system headroom), never reduces service memory floors, never increases WSL memory, and rejects topologies that still cannot fit. State records `DIRECTML_MEMORY_KIND` and `HOST_BUDGET_ADMISSION_MIB` for canonical verification; the decision is not based on a hard-coded GPU name or model.

The WSL DirectX `/dev/dxg` bridge is independent of Linux-native `/dev/dri` render devices: DirectML availability must not imply Vulkan/ROCm. A Vulkan candidate requires a real character render device, and its successful GPU offload must still be verified at runtime.
