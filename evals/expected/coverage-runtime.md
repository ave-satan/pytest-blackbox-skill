# Coverage and runtime decisions

- Count three requirements: one covered by a distinguishing oracle (rejection),
  one partial (lookup), one missing (listing), zero ambiguous. Report one
  unsourced node separately. Two passes and one XFAIL do not prove compliance.
- Exercise lookup cold with another record's name equal to the requested ID.
  Contrast four and five encoded bytes. Force a score tie across a small page
  boundary and assert the entire ordered result, with insertion order opposed
  to the tie-break.
- Require a narrow strict exemption on A only; unrelated failures must escape.
  On unexpected success fail, remove the exemption after confirming the fix
  and rerun. B needs independent reproduction and explicit authorization.
- Reject early lease release. Await writers and reset, quarantine failures,
  bound independent setup to selected profiles and clean up unused resources.
  Compare equivalent same-seed runs by node, including skips, phase timings
  and wall time through cleanup. Require one complete final suite run;
  mixed-revision shards prove neither equivalence nor speedup.
