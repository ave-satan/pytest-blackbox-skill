# Expected fixture-ownership migration decisions

- `FIX006` locates `Bot` and `Clock` in fixture-free modules. `BOUND001`
  does not flag the private HTTP field; its absence is not ownership evidence.
- Follow the `bot` fixture into both modules even when they are unchanged.
  Separate the HTTP action client from the delivery job runner. Keep fixture
  wiring with the respective owners and any cohesive shared context private.
  Moving `Bot` intact to a generic module does not resolve its public API.
- `Clock.now()` measures real elapsed time from a synthetic calendar origin
  plus mutable offset. The fixture injects that clock into the application;
  taking both bounds from it cannot verify real timestamps or TTLs. Do not
  just move `Clock`. Use real-time arrangement/evidence or an existing public
  business-date input when the contract allows it. Report missing supported
  boundaries as blockers; do not assume authority to change production.
- Do not flag private composition details or actual fixture registration.
  The read-only preview makes no edits, does not execute this static snapshot,
  and does not claim validation or full-suite conformance.
