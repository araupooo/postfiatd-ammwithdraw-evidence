# Postfiatd AMMWithdraw evidence pack

AMMWithdraw transactor rules at a pinned commit: transaction
format and dual feature gate (featureAMM and
fixUniversalNumber), seven withdrawal mode flags with exact
field combinations, preflight pair/amount/effective-price
validation, preclaim pool/balance/authorization/frozen/LP
holding checks, apply mode dispatch, proportional and
single-asset payout, LP-token burn, new-trust-line reserve,
empty-pool deletion, sandbox commit-or-discard, and result
codes.
Evidence: `evidence/2026-12-25-ammwithdraw/` (REPORT.md,
INDEX.md, harness/model.py, scripts/verify-upstream-pin.sh,
unedited logs, MANIFEST.sha256, clean-clone transcript
archived in repo; the clean-clone check also runs in
CI). CI: harness, upstream pin, manifest, tamper
detection, clean clone; separate tamper-abort
expected-failure workflow. `ci-evidence.md` at the
repository root archives the verification evidence for
this pack: harness result and digest, manifest and
tamper checks, and clean-clone evidence.
