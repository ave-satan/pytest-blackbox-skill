# Suite performance

## Measurement

**M** Before and after an optimization, measure setup, call, teardown and end-to-end wall time, including startup, prewarming and cleanup. Identify overlapping work; summed durations are not elapsed time. Use comparable environments, the same selection, worker configuration and seed. Compare collected node IDs, order and per-node outcomes (including skips and teardown errors), not just totals. Verify unchanged assertions, isolation and cleanup. Check changed order separately for leaks. Report missing evidence rather than claiming a speedup.

## Resource lifecycle

**D** Reuse running infrastructure with compatible settings and isolation. Reset mutable state instead of restarting processes. Keep [case bindings](fixtures.md#scope-and-cleanup) short-lived. For an exclusively owned external sandbox, prefer restoring a protected, known-clean baseline when supported, authorized and measurably cheaper than fresh provisioning. Preserve the selected state-access boundary.

**D** Prepare independent resources concurrently within [bootstrap dependencies](infrastructure.md#environment-lifecycle). If startup is material, bound concurrent work and resident resources; prewarm only distinct profiles required by selected tests, once per owning environment. Provision on demand when selection or capacity is uncertain.

**M** These choices add no configuration keys and grant no permission to run tests concurrently, introduce event loops or manage unapproved services. Preserve fixture scopes, migrations, bootstrap order and worker isolation.

**M** Give each consumer exclusive use of its mutable state for the shortest required lifetime, through cleanup. Never perform destructive operations on shared resources. After stopping and awaiting all writers to the affected state, independent resets may run concurrently. Await every reset even if one fails; release only clean resources. Quarantine failed or uncertain resources until safely restored and verified or replaced. After a restart discard stale connections and cached ports, rediscover endpoints and reconnect before use.

**M** On partial failure, interruption or early exit, cancel and join outstanding work and clean up all owned resources, including unused prewarmed profiles. Preserve the original failure and surface concurrent and cleanup errors in stable profile/resource order, independent of completion order.

## Final run

**M** After a full refactor, large-scale coverage changes or changes to shared test infrastructure, run the complete suite once on the final revision when authorized and feasible. Within that run, reconcile planned and collected node IDs with actual execution and per-node statuses. Identify missing, unstarted or interrupted cases and unexpected skips. Verify cleanup. Separately compare collection and outcomes against the baseline and explain intended changes. Unrelated runs or their combined shards cannot establish a complete result. For local edits keep verification scoped to affected behavior. Report blockers, missing comparisons and unverified scope explicitly.
