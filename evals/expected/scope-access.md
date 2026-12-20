# Scope and access decisions

- For the green move, map each collected case, parameter row, invocation and
  assertion before and after. Check layout roles, ownership and lifecycle,
  run scoped checks and execution. Do not claim coverage or require an
  unrelated census or artificial failure.
- Report the unsupported ordering separately. A move alone does not authorize
  changing it. If authorized, reconcile the affected promises with authority
  and existing evidence across their owning component.
- Moving all component tests without changing behavior still requires
  preservation evidence for every moved case and a separate final full-suite
  run. Scale alone does not require a coverage census. The explicit request
  for full policy compliance requires bidirectional reconciliation across
  the whole component even from green, not across unrelated components.
- Check the entire imported collection without inventing pages for the atomic
  operation. Exercise a small supported page boundary for the list and compare
  all expected artifacts with promised order and multiplicity.
- For both targets, use public prerequisites and public observations only,
  never repositories. Race independent claim attempts with coordinated
  overlap and independent commits; check both outcomes and the single durable
  winner via a public read. A shared rollback transaction or sequential calls
  cannot demonstrate the guarantee. Report infeasible coordination or
  observation, and require isolated external state and verified cleanup.
  When concurrency is disabled, report the race outside that policy scope;
  ordinary tests remain required and do not establish the guarantee.
