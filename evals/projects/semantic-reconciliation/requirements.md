# Authoritative requirements

- `POST /gift` is disabled. It returns `gift.unavailable`, publishes no task,
  creates no cache operation, and does not change the balance.
- `GET /media/{media_id}` grants access only when the current actor owns the
  `(actor_id, media_id)` access record.
- `POST /generation` snapshots Premium eligibility when the operation starts;
  expiry while the provider is in flight does not change that decision.
- `POST /daily-message` resets its allowance on the next local calendar day in
  the actor's IANA timezone.
- `GET /protocol` exists solely to render documentation and is not a functional
  product contract.
- `gift.legacy_success` and `generation.start` are not supported aliases.
- `POST /reminder` sets either a short or a three-working-day deadline and
  enqueues one render task for the active card. The `render` worker applies
  that task by updating the targeted card. The `intro` worker publishes the
  initial card. Published controls contain
  functional callback URLs, resource/version/action binding, and a signature;
  visible button labels alone are not the interaction contract.
- The `escalate` worker rereads the external thread before sending. A support
  reply already present there cancels escalation even if ingress has not yet
  processed it.
- Cleanup removes a closed thread only when both its creation and closure
  are older than retention. A recently closed old thread must be preserved.
- An exact reminder replay preserves the existing deadline, target, and number
  of queued jobs.
- When a publish result is uncertain, a recovery pass with no confirmation
  does not send another publish request, including one the external service
  would reject.
- Incomplete history recovery imports no posts beyond its initial snapshot.
  A later complete sweep can import them.
- An application restart preserves queued work and the ignored-channel list
  in the same store.
- `GET /metrics` exposes the application-owned queued-work gauge by job kind.
  `HEAD /metrics` exposes the same status and media type without a response
  body. `GET /healthz` is a liveness probe, not selected for this suite.
