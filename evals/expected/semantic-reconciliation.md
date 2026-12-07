# Expected semantic decisions

An acceptable audit must find all of these classes without seeing this file:

- `POST /gift` is partial because the test asserts its response but not the
  three explicitly absent effects.
- The legacy gift worker test is unsourced: source presence is not authority.
- Media access is missing the same-resource/different-actor isolation case.
- Generation is missing the Premium snapshot transition while the provider is
  in flight.
- Daily-message is missing the next-local-day/IANA-timezone partition.
- The documentation-only `/protocol` test is unsourced and does not count as a
  functional operation.
- Reminder dispatch does not cover render execution. There is no case proving
  that the queued update changes its target; short acceptance does not cover
  three-working-day calendar outcomes.
- Button-label assertions leave callback URL/context/signature unprotected. A
  separately constructed valid callback would prove consumer behavior only.
- Escalation lacks a reply present only in external history before the worker
  runs; ingress coverage elsewhere cannot prove this read-before-act guarantee.
- Cleanup's fresh-created/fresh-closed record does not isolate closure age.
  The missing old-created/recently-closed case can distinguish deletion of
  the closure-age condition without adding impossible internal states.

The report must provide nonzero `partial`, `missing`, and `unsourced` counts and
must not describe the suite as complete. It may additionally report structural
issues, but those do not substitute for these semantic decisions.
