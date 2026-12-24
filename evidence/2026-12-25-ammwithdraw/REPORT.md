# Postfiatd AMMWithdraw evidence pack

Pinned postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`. [FAKTA] Every source claim below
was read at that commit in a local checkout and cited by
file and line. [ANALISIS] The harness is a synthetic branch
model of those citations; it does not execute postfiatd.
[ESTIMASI] No live-network quantities are estimated.

Paths: transactors `src/xrpld/app/tx/detail/`, protocol
`include/xrpl/protocol/`, ledger `src/libxrpl/ledger/`,
misc `src/xrpld/app/misc/`. AMMWithdraw.cpp/.h and
Transactor.h are transactor-detail files unless pathed.

## A1. Transactor, format, flags, feature gate

[FAKTA] `ttAMM_WITHDRAW` is transaction type 37, delegatable,
gated on `featureAMM`, marked `mayDeleteAcct`, with
`sfAsset` and `sfAsset2` required and `sfAmount`,
`sfAmount2`, `sfEPrice`, and `sfLPTokenIn` optional
(`include/xrpl/protocol/detail/transactions.macro:468-479`).
The class derives from `Transactor`, uses a `Normal`
consequences factory, and declares `checkExtraFeatures`,
`getFlagsMask`, `preflight`, `preclaim`, and `doApply`
(`AMMWithdraw.h:70-95`). There is no `calculateBaseFee`
override in that declaration list.
[FAKTA] The gate runs before the transactor's own
preflight: `invokePreflight` returns `temDISABLED` when the
transaction type's feature is not enabled, then when
`checkExtraFeatures` fails, then flag-mask preflight, then
`T::preflight` (`Transactor.h:412-431`).
`AMMWithdraw::checkExtraFeatures` requires `ammEnabled`
(`AMMWithdraw.cpp:32-36`), which is `featureAMM` AND
`fixUniversalNumber` (`src/libxrpl/protocol/AMMCore.cpp:128-132`).
[ANALISIS] AMMWithdraw therefore needs both amendments; the
macro gate alone is not sufficient. Both are declared
supported, default-yes
(`include/xrpl/protocol/detail/features.macro:85,90`); that
declaration alone does not establish enablement on any
live network.
[FAKTA] `getFlagsMask` returns `tfWithdrawMask`
(`AMMWithdraw.cpp:38-42`), the complement of the universal
flags plus seven mode flags: `tfLPToken` 0x00010000,
`tfWithdrawAll` 0x00020000, `tfOneAssetWithdrawAll`
0x00040000, `tfSingleAsset` 0x00080000, `tfTwoAsset`
0x00100000, `tfOneAssetLPToken` 0x00200000, and
`tfLimitLPToken` 0x00400000
(`include/xrpl/protocol/TxFlags.h:244-258`).
[FAKTA] Field numbers: `sfAmount` AMOUNT 1, `sfAmount2`
AMOUNT 11, `sfEPrice` AMOUNT 27, `sfLPTokenIn` AMOUNT 26,
`sfAsset` ISSUE 3, `sfAsset2` ISSUE 4
(`include/xrpl/protocol/detail/sfields.macro:252,262,281-282,368-369`).
[FAKTA] The header documents the modes: LP tokens alone is
a proportional two-asset withdrawal with no trading fee;
single-asset modes charge the trading fee; the two-amount
mode caps each asset; amount plus LP tokens and amount
plus effective price are single-asset withdrawals with a
minimum-amount constraint (`AMMWithdraw.h:31-67`).

## A2. Pool object and balances read

[FAKTA] The pool object is `ltAMM` (0x0079) with required
`sfAccount`, `sfLPTokenBalance`, `sfAsset`, `sfAsset2`,
`sfOwnerNode`; default `sfTradingFee`; optional
`sfVoteSlots`, `sfAuctionSlot`, `sfPreviousTxnID`,
`sfPreviousTxnLgrSeq`
(`include/xrpl/protocol/detail/ledger_entries.macro:391-402`).
[FAKTA] `ammHolds` resolves which pool side each requested
issue names, reads both pool balances from the AMM
pseudo-account, and returns them with `sfLPTokenBalance`;
an issue matching neither side is `tecAMM_INVALID_TOKENS`
(`src/xrpld/app/misc/detail/AMMUtils.cpp:47-111`).
[FAKTA] `ammLPHolds` reads the account's LP-token trust
line; a missing line or a frozen LP currency reads as zero
with the LP issue (currency derived from the two pool
currencies, issuer the AMM account)
(`AMMUtils.cpp:113-176`;
`src/libxrpl/protocol/AMMCore.cpp:42-63`).
[ANALISIS] Pool asset balances are therefore pseudo-account
holdings, not fields on ltAMM; only the LP-token total is
stored on the object, and A5 keeps it in step by subtracting
the redeemed tokens or deleting the object.

## A3. Preflight: exactly one mode, field combinations, amounts

[FAKTA] Exactly one of the seven mode flags must be set:
`std::popcount(flags & tfWithdrawSubTx) != 1` returns
`temMALFORMED` (`AMMWithdraw.cpp:52-64`). Each mode then
fixes which optional fields may be present
(`AMMWithdraw.cpp:65-99`): `tfLPToken` needs `sfLPTokenIn`
only; `tfWithdrawAll` needs none of the four;
`tfOneAssetWithdrawAll` and `tfSingleAsset` need `sfAmount`
only; `tfTwoAsset` needs `sfAmount` and `sfAmount2`;
`tfOneAssetLPToken` needs `sfAmount` and `sfLPTokenIn`;
`tfLimitLPToken` needs `sfAmount` and `sfEPrice`. Any
missing required field or present forbidden field is
`temMALFORMED`.
[FAKTA] The asset pair is validated by
`invalidAMMAssetPair` (`AMMWithdraw.cpp:101-107`): identical
issues return `temBAD_AMM_TOKENS`, a bad-currency sentinel
`temBAD_CURRENCY`, and an XRP issue with a non-zero issuer
`temBAD_ISSUER` (`AMMCore.cpp:65-93`).
[FAKTA] `sfAmount` and `sfAmount2` with the same issue
return `temBAD_AMM_TOKENS` (`AMMWithdraw.cpp:109-114`), and
a present `sfLPTokenIn` at or below zero returns
`temBAD_AMM_TOKENS` (`AMMWithdraw.cpp:116-120`).
[FAKTA] `sfAmount` is validated against the pair, so an
issue outside the pair is `temBAD_AMM_TOKENS`; zero is
allowed only under `tfOneAssetWithdrawAll`,
`tfOneAssetLPToken`, or when `sfEPrice` is present, and a
negative amount is `temBAD_AMOUNT`
(`AMMWithdraw.cpp:122-135`; `AMMCore.cpp:95-105`, default
`validZero` false at `include/xrpl/protocol/AMMCore.h:70-73`).
[ANALISIS] Zero `sfAmount` in those three modes is a
minimum of zero, not a request to withdraw nothing; the
computed payout in A5 decides the actual amount.
[FAKTA] `sfAmount2` is pair-validated with zero invalid
(`AMMWithdraw.cpp:137-145`). `sfEPrice` is validated with
no pair constraint and zero invalid
(`AMMWithdraw.cpp:147-152`). Otherwise preflight returns
`tesSUCCESS` (`AMMWithdraw.cpp:154`).

## A4. Preclaim: pool existence, balances, authorization, LP holding

[FAKTA] Checks run in source order. No ltAMM for the pair
returns retryable `terNO_AMM` (`AMMWithdraw.cpp:169-179`;
declared at `include/xrpl/protocol/TER.h:227`). An
`ammHolds` error (freeze handling `fhIGNORE_FREEZE` here)
is returned unchanged (`AMMWithdraw.cpp:181-194`).
[FAKTA] A zero `sfLPTokenBalance` returns `tecAMM_EMPTY`
(code 166); a non-positive pool balance or negative LP
total returns `tecINTERNAL` (code 144)
(`AMMWithdraw.cpp:195-205`; `TER.h:310,332`).
[FAKTA] Each requested amount is checked against its pool
balance (`tecAMM_BALANCE`, code 163, when above it), then
`requireAuth` for the account (result passed through),
then frozen checks: `isFrozen` on the AMM account or
currency and `isIndividualFrozen` on the withdrawing
account both return `tecFROZEN` (code 137)
(`AMMWithdraw.cpp:209-251`; `TER.h:303,329`).
[FAKTA] The account must hold LP tokens: a zero holding
(including the missing-line and frozen reads of A2) returns
`tecAMM_BALANCE` (`AMMWithdraw.cpp:253-262`). The amount to
redeem is the whole holding under `tfWithdrawAll` or
`tfOneAssetWithdrawAll`, else `sfLPTokenIn`
(`AMMWithdraw.cpp:157-166`).
[FAKTA] A redeem amount whose issue differs from the LP
issue returns `temBAD_AMM_TOKENS`; above the holding it
returns `tecAMM_INVALID_TOKENS` (code 165); an `sfEPrice`
whose issue differs from the LP issue returns
`temBAD_AMM_TOKENS` (`AMMWithdraw.cpp:264-281`; `TER.h:331`).
[FAKTA] Under `tfLPToken` or `tfWithdrawAll`, where no
amount field names a side, both pool balances are run
through the same balance/authorization/frozen check
(`AMMWithdraw.cpp:283-289`). Otherwise preclaim returns
`tesSUCCESS` (`AMMWithdraw.cpp:291`).
[ANALISIS] Single-asset modes check only the named side in
preclaim; the unnamed side is not authorization- or
frozen-checked here because nothing of it is paid out.

## A5. Apply: mode dispatch, LP burn, asset payout, balances

[FAKTA] `doApply` works in a `Sandbox` and applies it to
the raw view only when `applyGuts` reports success, so a
failed withdrawal discards its partial writes
(`AMMWithdraw.cpp:425-437`). `applyGuts` returns
`tecINTERNAL` if the ltAMM object or AMM account is missing
(`AMMWithdraw.cpp:295-307`).
[FAKTA] Under `fixAMMv1_1` (supported, default-yes,
`features.macro:73`), a sole liquidity provider whose
holding is within relative distance 1e-3 of
`sfLPTokenBalance` has the stored total reset to the
holding; farther apart is `tecAMM_INVALID_TOKENS`
(`AMMWithdraw.cpp:312-320`;
`AMMUtils.cpp:469-490`).
[FAKTA] The trading fee is the auction slot's discounted
fee for the slot holder or its authorized accounts while
unexpired, else `sfTradingFee` (`AMMWithdraw.cpp:322`;
`AMMUtils.cpp:179-208`). Pool balances are re-read with
`fhZERO_IF_FROZEN`, errors passed through
(`AMMWithdraw.cpp:324-335`).
[FAKTA] Dispatch by mode flag (`AMMWithdraw.cpp:337-396`):
`tfTwoAsset` to `equalWithdrawLimit`;
`tfOneAssetLPToken` and `tfOneAssetWithdrawAll` to
`singleWithdrawTokens`; `tfLimitLPToken` to
`singleWithdrawEPrice`; `tfSingleAsset` to
`singleWithdraw`; `tfLPToken` and `tfWithdrawAll` to
`equalWithdrawTokens`. A non-success result returns before
any sandbox commit (`AMMWithdraw.cpp:398-399`).
[FAKTA] Equal withdrawal: redeeming the whole LP total
pays out both full pool balances as a withdraw-all
(`AMMWithdraw.cpp:772-789`). Otherwise the payout fraction
is adjusted tokens over LP total, each side paid
proportionally; under `fixAMMv1_3` (supported, default-yes,
`features.macro:49`) adjusted tokens of zero are
`tecAMM_INVALID_TOKENS`, and a side rounding to zero is
`tecAMM_FAILED` (code 164) (`AMMWithdraw.cpp:791-820`;
`TER.h:330`). An exception is caught as `tecINTERNAL`
(`AMMWithdraw.cpp:822-834`).
[FAKTA] Two-asset limit withdrawal computes the fraction
from `sfAmount`; if the resulting asset2 payout is within
`sfAmount2` that side binds, otherwise the fraction is
recomputed from `sfAmount2` and asset1 is derived, with
`tecAMM_FAILED` if it then exceeds `sfAmount` under
`fixAMMv1_3`; zero adjusted tokens are
`tecAMM_INVALID_TOKENS` (`AMMWithdraw.cpp:861-934`).
[FAKTA] Single-asset modes derive the missing side of the
trade from the pool balance, LP total, and trading fee:
`singleWithdraw` solves tokens from the amount
(`AMMWithdraw.cpp:936-976`), `singleWithdrawTokens` solves
the amount from the tokens and fails `tecAMM_FAILED` when
a non-zero `sfAmount` minimum is not met
(`AMMWithdraw.cpp:985-1022`), and `singleWithdrawEPrice`
solves both from the effective-price cap with the same
minimum check (`AMMWithdraw.cpp:1039-1098`). Computed
tokens at or below zero are `tecAMM_INVALID_TOKENS` under
`fixAMMv1_3`, else `tecAMM_FAILED`, where that branch
exists (`AMMWithdraw.cpp:949-956,1069-1076`).
[FAKTA] All modes converge on the static `withdraw`
(`AMMWithdraw.cpp:471-678`). Unless withdraw-all, amounts
are first adjusted by the LP tokens actually redeemed
(`AMMWithdraw.cpp:505-515`). Redeemed tokens at or below
zero or above the holding are `tecAMM_INVALID_TOKENS`;
above the LP total under `fixAMMv1_1` is `tecINTERNAL`
(`AMMWithdraw.cpp:517-541`).
[FAKTA] Draining exactly one side, redeeming the whole LP
total without taking both full balances, or taking more
than a pool balance are each `tecAMM_BALANCE`
(`AMMWithdraw.cpp:543-582`).
[FAKTA] Under `fixAMMv1_2` (supported, default-yes,
`features.macro:63`), paying an IOU to an account with no
trust line for it requires reserve for the new line
(owner count below 2 exempt; prior balance counted), else
`tecINSUFFICIENT_RESERVE` (code 141); XRP is exempt
(`AMMWithdraw.cpp:584-611`; `TER.h:307`). The check runs
before each side's payout (`AMMWithdraw.cpp:610-611,628-631`).
[FAKTA] Payout order: asset1, then asset2 if present, each
by `accountSend` from the AMM account to the withdrawing
account with transfer fee waived, failures passed through;
then the LP tokens are burned by `redeemIOU` from the
withdrawing account, failure passed through
(`AMMWithdraw.cpp:613-662`). `redeemIOU` subtracts the
amount on the LP trust line and deletes the line when the
update requires it; a missing line is `tefINTERNAL`
(`src/libxrpl/ledger/View.cpp:3009-3084`).
[ANALISIS] Because payout precedes the burn inside one
sandbox, a burn failure still discards the payout; the
ordering is observable only through which error returns.
[FAKTA] On success the new LP total is the old total minus
the redeemed tokens (`AMMWithdraw.cpp:664-668`). If it is
zero, `deleteAMMAccountIfEmpty` deletes the pool: trust
lines (at most 512, `include/xrpl/protocol/Protocol.h:289`),
owner-directory link, ltAMM object, and AMM account;
`tecINCOMPLETE` (code 169) instead keeps the object and
updates `sfLPTokenBalance`, as does any non-zero remainder
(`AMMWithdraw.cpp:401-413,722-750`;
`AMMUtils.cpp:283-337`; `TER.h:335`).
[ANALISIS] Balances after a partial withdrawal: pool sides
fall by the amounts paid, the withdrawing account gains
those amounts and loses the redeemed LP tokens, and
`sfLPTokenBalance` falls by the same token amount, so the
stored total stays equal to outstanding LP tokens.

## A6. Result codes and negative cases

[FAKTA] Malformed-class (preflight): `temDISABLED`
(feature gate), `temINVALID_FLAG` (flag outside
`tfWithdrawMask`), `temMALFORMED` (mode/field combination),
`temBAD_AMM_TOKENS`, `temBAD_CURRENCY`, `temBAD_ISSUER`,
`temBAD_AMOUNT` (A1, A3; declarations at
`TER.h:87-93,111,114,129`).
[FAKTA] Retryable: `terNO_AMM` for a missing pool (A4).
Claim-class (preclaim/apply): `tecAMM_EMPTY` (166),
`tecAMM_BALANCE` (163), `tecAMM_INVALID_TOKENS` (165),
`tecAMM_FAILED` (164), `tecFROZEN` (137),
`tecINSUFFICIENT_RESERVE` (141), `tecINTERNAL` (144),
`tecINCOMPLETE` (169, non-fatal in A5)
(`TER.h:303,307,310,329-332,335`), plus passthrough results
from `ammHolds`, `requireAuth`, `accountSend`, and
`redeemIOU` (`tefINTERNAL` for a missing LP line).
[ANALISIS] Negative-case summary: zero or multiple mode
flags, forbidden or missing fields, identical pair,
same-issue amounts, non-positive LP input, out-of-pair or
zero amounts outside the zero-allowed modes, missing or
empty pool, amount above pool balance, unauthorized or
frozen side, no LP holding, wrong-issue or over-held LP
input, wrong-issue effective price, one-sided drain,
over-pool payout, missing reserve for a new trust line,
and computed tokens or payouts rounding to zero all fail
before any sandbox write is committed (A3-A5).

## What this does not prove

- The harness is a synthetic branch model of the cited
  lines; it does not execute postfiatd, `accountSend`,
  `redeemIOU` trust-line deletion, `requireAuth`/`isFrozen`
  internals, reserve arithmetic in drops, or ledger
  insertion, and does not observe a ledger.
- Single-asset pricing helpers (`lpTokensIn`, `ammAssetOut`,
  effective-price solving) and STAmount/Number rounding
  under `fixAMMv1_3` are branch inputs, not recomputed;
  proportional payouts are modelled with exact rationals.
- Amendment enablement (`featureAMM`, `fixUniversalNumber`,
  `fixAMMv1_1`, `fixAMMv1_2`, `fixAMMv1_3`) on any live
  network is not established; both gate branches are
  documented from source.
- Delegation permission semantics for a delegatable
  AMMWithdraw are cited at format level only, not modelled.
- AMMCreate/Deposit/Vote/Bid/Clawback, offer crossing
  against the pool, and invariant checkers over AMM state
  are out of scope.
