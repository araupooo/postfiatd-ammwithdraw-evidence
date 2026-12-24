# Claim index — AMMWithdraw

Pinned postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`.
Paths: transactors `src/xrpld/app/tx/detail/`, protocol
`include/xrpl/protocol/`, misc `src/xrpld/app/misc/`,
ledger `src/libxrpl/ledger/`. AMMWithdraw.cpp/.h and
Transactor.h are transactor-detail files unless pathed.

| Claim | Citation; harness case | Expected | Status |
|---|---|---|---|
| ttAMM_WITHDRAW=37 delegatable, Asset/Asset2 required, ltAMM (A1,A2) | transactions.macro:468-479; ledger_entries.macro:391-402; tx_format_type37_and_ltamm_object | format | verified |
| Withdraw flag mask only (A1) | AMMWithdraw.cpp:38-42; TxFlags.h:244-258; flags_withdraw_mask_only | temINVALID_FLAG | verified |
| Either gate amendment off (A1) | AMMWithdraw.cpp:32-36; AMMCore.cpp:128-132; feature_gate_either_amendment_off_disabled | temDISABLED | verified |
| No mode flag (A3) | AMMWithdraw.cpp:60-64; preflight_no_mode_flag_malformed | temMALFORMED | verified |
| tfLPToken with LPTokenIn only (A3) | AMMWithdraw.cpp:65-68; preflight_lptoken_mode_ok | tesSUCCESS | verified |
| Forbidden fields per mode (A3) | AMMWithdraw.cpp:65-99; preflight_forbidden_field_combinations_malformed | temMALFORMED | verified |
| tfWithdrawAll with no optional fields (A3) | AMMWithdraw.cpp:70-73; preflight_withdrawall_mode_ok | tesSUCCESS | verified |
| tfOneAssetWithdrawAll zero Amount (A3) | AMMWithdraw.cpp:75-78,122-135; preflight_one_asset_withdrawall_zero_amount_ok | tesSUCCESS | verified |
| tfSingleAsset with Amount only (A3) | AMMWithdraw.cpp:80-83; preflight_single_asset_mode_ok | tesSUCCESS | verified |
| tfTwoAsset with Amount and Amount2 (A3) | AMMWithdraw.cpp:85-88; preflight_two_asset_mode_ok | tesSUCCESS | verified |
| Missing required fields per mode (A3) | AMMWithdraw.cpp:65-99; preflight_missing_required_fields_malformed | temMALFORMED | verified |
| tfOneAssetLPToken zero Amount (A3) | AMMWithdraw.cpp:90-93,122-135; preflight_one_asset_lptoken_zero_amount_ok | tesSUCCESS | verified |
| tfLimitLPToken zero Amount with EPrice (A3) | AMMWithdraw.cpp:95-98,122-135; preflight_limit_lptoken_zero_amount_ok | tesSUCCESS | verified |
| Identical asset pair (A3) | AMMWithdraw.cpp:101-107; AMMCore.cpp:80-93; preflight_same_asset_pair_bad_tokens | temBAD_AMM_TOKENS | verified |
| Amount and Amount2 same issue (A3) | AMMWithdraw.cpp:109-114; preflight_amount_amount2_same_issue_bad_tokens | temBAD_AMM_TOKENS | verified |
| LPTokenIn zero or negative (A3) | AMMWithdraw.cpp:116-120; preflight_lpt_zero_or_negative_bad_tokens | temBAD_AMM_TOKENS | verified |
| Amount issue outside pair (A3) | AMMWithdraw.cpp:122-135; AMMCore.cpp:65-77; preflight_amount_issue_not_in_pair_bad_tokens | temBAD_AMM_TOKENS | verified |
| Zero Amount in single-asset mode (A3) | AMMWithdraw.cpp:122-135; AMMCore.cpp:95-105; preflight_amount_zero_single_bad_amount | temBAD_AMOUNT | verified |
| Zero Amount2 or EPrice (A3) | AMMWithdraw.cpp:137-152; preflight_amount2_and_eprice_zero_bad_amount | temBAD_AMOUNT | verified |
| Bad currency sentinel, XRP non-zero issuer (A3) | AMMCore.cpp:65-77; preflight_bad_currency_and_xrp_issuer | temBAD_CURRENCY/temBAD_ISSUER | verified |
| No ltAMM for pair (A4) | AMMWithdraw.cpp:174-179; preclaim_no_amm_ter_no_amm | terNO_AMM | verified |
| ammHolds error passthrough (A4) | AMMWithdraw.cpp:181-194; AMMUtils.cpp:47-111; preclaim_holds_error_passthrough | passthrough | verified |
| Zero LPTokenBalance (A4) | AMMWithdraw.cpp:195-196; preclaim_empty_pool_tec_amm_empty | tecAMM_EMPTY | verified |
| Non-positive pool balance (A4) | AMMWithdraw.cpp:197-205; preclaim_zero_reserve_internal | tecINTERNAL | verified |
| Amount above pool balance (A4) | AMMWithdraw.cpp:211-218; preclaim_amount_over_balance | tecAMM_BALANCE | verified |
| requireAuth passthrough (A4) | AMMWithdraw.cpp:219-226; preclaim_require_auth_passthrough | passthrough | verified |
| Frozen AMM side or account (A4) | AMMWithdraw.cpp:228-242; preclaim_frozen_amm_or_individual | tecFROZEN | verified |
| Zero LP holding (A4) | AMMWithdraw.cpp:253-262; AMMUtils.cpp:113-176; preclaim_lp_held_zero_balance | tecAMM_BALANCE | verified |
| LPTokenIn issue mismatch (A4) | AMMWithdraw.cpp:264-268; preclaim_lpt_issue_mismatch | temBAD_AMM_TOKENS | verified |
| LPTokenIn above holding (A4) | AMMWithdraw.cpp:270-274; preclaim_lpt_over_held_invalid_tokens | tecAMM_INVALID_TOKENS | verified |
| EPrice issue mismatch (A4) | AMMWithdraw.cpp:276-281; preclaim_eprice_issue_mismatch | temBAD_AMM_TOKENS | verified |
| LPToken/WithdrawAll checks both sides (A4) | AMMWithdraw.cpp:283-289; preclaim_withdrawall_checks_both_sides | tecFROZEN | verified |
| Preclaim success (A4) | AMMWithdraw.cpp:291; preclaim_success | tesSUCCESS | verified |
| Mode dispatch table (A5) | AMMWithdraw.cpp:337-396; apply_dispatch_all_modes | handlers | verified |
| Equal proportional payout and LP burn (A5) | AMMWithdraw.cpp:791-820,613-668; apply_equal_proportional_payout_and_burn | tesSUCCESS | verified |
| Equal withdraw of whole pool (A5) | AMMWithdraw.cpp:772-789; apply_equal_withdraw_all_pool | tesSUCCESS | verified |
| Adjusted tokens zero under fixAMMv1_3 (A5) | AMMWithdraw.cpp:792-796; apply_equal_adjusted_tokens_zero_fix_v13 | tecAMM_INVALID_TOKENS | verified |
| Two-asset limit, Amount binds (A5) | AMMWithdraw.cpp:861-894; apply_equal_limit_amount_binds | tesSUCCESS | verified |
| Two-asset limit, Amount2 binds (A5) | AMMWithdraw.cpp:896-934; apply_equal_limit_amount2_binds | tesSUCCESS | verified |
| Single-asset minimum not met (A5) | AMMWithdraw.cpp:1011-1021,1087-1097; apply_single_minimum_not_met_failed | tecAMM_FAILED | verified |
| Single-asset computed tokens zero (A5) | AMMWithdraw.cpp:949-956,1069-1076; apply_single_tokens_zero_fix_v13 | tecAMM_INVALID_TOKENS/tecAMM_FAILED | verified |
| Redeemed tokens zero or above holding (A5) | AMMWithdraw.cpp:517-526; apply_withdraw_invalid_lpt_amounts | tecAMM_INVALID_TOKENS | verified |
| Draining exactly one side (A5) | AMMWithdraw.cpp:543-554; apply_withdraw_one_side_pool_balance | tecAMM_BALANCE | verified |
| Payout above pool balance (A5) | AMMWithdraw.cpp:570-582; apply_withdraw_over_pool_balance | tecAMM_BALANCE | verified |
| Reserve for new trust line, fixAMMv1_2 (A5) | AMMWithdraw.cpp:584-611; apply_reserve_for_new_trustline_fix_v12 | tecINSUFFICIENT_RESERVE | verified |
| Payout and LP-burn failure passthrough (A5) | AMMWithdraw.cpp:613-662; View.cpp:3009-3084; apply_send_and_redeem_failure_passthrough | passthrough | verified |
| Delete empty pool, incomplete, remainder (A5) | AMMWithdraw.cpp:722-750; AMMUtils.cpp:283-337; apply_delete_empty_and_incomplete | deleted/updated | verified |
| Sandbox applied only on success (A5) | AMMWithdraw.cpp:398-399,425-437; apply_sandbox_applied_only_on_success | sandbox | verified |
| Sole-LP balance adjustment distance (A5) | AMMWithdraw.cpp:312-320; AMMUtils.cpp:469-490; apply_verify_adjust_only_lp_distance | tecAMM_INVALID_TOKENS | verified |
