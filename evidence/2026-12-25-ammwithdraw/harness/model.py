#!/usr/bin/env python3
"""Synthetic offline model of AMMWithdraw branches at pinned postfiatd
0085a1ff885d6a446369cf73a4430f75af22be55. Does not execute postfiatd
and does not observe a ledger. Amounts are exact rationals; STAmount
rounding and the single-asset pricing helpers are branch inputs, not
recomputed here."""
import hashlib, json, sys
from fractions import Fraction

PIN = "0085a1ff885d6a446369cf73a4430f75af22be55"
TX_TYPE = 37  # transactions.macro:468
LT_AMM = 0x0079  # ledger_entries.macro:391
# TxFlags.h:244-258
FLAGS = {"tfLPToken": 0x00010000, "tfWithdrawAll": 0x00020000,
         "tfOneAssetWithdrawAll": 0x00040000, "tfSingleAsset": 0x00080000,
         "tfTwoAsset": 0x00100000, "tfOneAssetLPToken": 0x00200000,
         "tfLimitLPToken": 0x00400000}
TF_UNIVERSAL = 0x80000000  # stand-in bit for mask arithmetic only
SUBTX = sum(FLAGS.values())
# Required present fields per mode, AMMWithdraw.cpp:65-99.
MODES = {
    "tfLPToken": ({"lpt"}, {"amount", "amount2", "eprice"}),
    "tfWithdrawAll": (set(), {"amount", "amount2", "eprice", "lpt"}),
    "tfOneAssetWithdrawAll": ({"amount"}, {"amount2", "eprice", "lpt"}),
    "tfSingleAsset": ({"amount"}, {"amount2", "eprice", "lpt"}),
    "tfTwoAsset": ({"amount", "amount2"}, {"eprice", "lpt"}),
    "tfOneAssetLPToken": ({"amount", "lpt"}, {"amount2", "eprice"}),
    "tfLimitLPToken": ({"amount", "eprice"}, {"amount2", "lpt"}),
}

def amm_enabled(feature_amm=True, fix_universal_number=True):
    # AMMCore.cpp:128-132
    return feature_amm and fix_universal_number

def invalid_amount(value, issue, pair, valid_zero=False,
                   bad_currency=False):
    # AMMCore.cpp:65-105; pair=None means no pair constraint.
    if bad_currency:
        return "temBAD_CURRENCY"
    if issue[0] == "XRP" and issue[1]:
        return "temBAD_ISSUER"
    if pair is not None and issue not in pair:
        return "temBAD_AMM_TOKENS"
    if value < 0 or (value == 0 and not valid_zero):
        return "temBAD_AMOUNT"
    return "tesSUCCESS"

def preflight(feature_amm=True, fix_universal_number=True, flags=0,
              mode="tfLPToken", amount=None, amount2=None, eprice=None,
              lpt=10, asset=("USD", "issuerA"), asset2=("EUR", "issuerB"),
              amount_issue=None, amount2_issue=None, bad_currency=False):
    # Gate: Transactor.h:412-431; checkExtraFeatures AMMWithdraw.cpp:32-36;
    # getFlagsMask tfWithdrawMask, AMMWithdraw.cpp:38-42, TxFlags.h:258.
    if not feature_amm or not amm_enabled(feature_amm,
                                          fix_universal_number):
        return "temDISABLED"
    if flags & ~(TF_UNIVERSAL | SUBTX):
        return "temINVALID_FLAG"
    present = {k for k, v in (("amount", amount), ("amount2", amount2),
                              ("eprice", eprice), ("lpt", lpt))
               if v is not None}
    chosen = [m for m in MODES if mode == m] if mode else []
    if len(chosen) != 1:  # popcount != 1, AMMWithdraw.cpp:60-64
        return "temMALFORMED"
    required, forbidden = MODES[mode]
    if not required <= present or present & forbidden:  # 65-99
        return "temMALFORMED"
    # invalidAMMAssetPair, AMMWithdraw.cpp:101-107, AMMCore.cpp:80-93
    if asset == asset2:
        return "temBAD_AMM_TOKENS"
    for issue in (asset, asset2):
        err = invalid_amount(1, issue, None, bad_currency=bad_currency)
        if err != "tesSUCCESS":
            return err
    if (amount is not None and amount2 is not None and
            (amount_issue or asset) == (amount2_issue or asset2)):
        return "temBAD_AMM_TOKENS"  # 109-114
    if lpt is not None and lpt <= 0:
        return "temBAD_AMM_TOKENS"  # 116-120
    if amount is not None:  # 122-135; zero allowed in three modes
        valid_zero = bool(mode in ("tfOneAssetWithdrawAll",
                                   "tfOneAssetLPToken") or eprice)
        err = invalid_amount(amount, amount_issue or asset,
                             (asset, asset2), valid_zero)
        if err != "tesSUCCESS":
            return err
    if amount2 is not None:  # 137-145, zero not allowed
        err = invalid_amount(amount2, amount2_issue or asset2,
                             (asset, asset2))
        if err != "tesSUCCESS":
            return err
    if eprice is not None:  # 147-152, no pair constraint
        err = invalid_amount(eprice, ("LPT", "amm"), None)
        if err != "tesSUCCESS":
            return err
    return "tesSUCCESS"  # 154

def preclaim(exists=True, holds_error=None, bal1=1000, bal2=1000,
             lpt_amm=100, amount=None, amount2=None, auth="tesSUCCESS",
             frozen_amm=False, frozen_individual=False, lp_held=50,
             lpt_withdraw=None, lpt_issue_ok=True, eprice=None,
             eprice_issue_ok=True, mode="tfLPToken"):
    # AMMWithdraw.cpp:169-292, checks in source order.
    if not exists:
        return "terNO_AMM"  # 174-179
    if holds_error:
        return holds_error  # ammHolds error, 188-194
    if lpt_amm == 0:
        return "tecAMM_EMPTY"  # 195-196
    if bal1 <= 0 or bal2 <= 0 or lpt_amm < 0:
        return "tecINTERNAL"  # 197-205
    def check_amount(value, balance):  # 209-245
        if value is None:
            return "tesSUCCESS"
        if value > balance:
            return "tecAMM_BALANCE"  # 211-218
        if auth != "tesSUCCESS":
            return auth  # requireAuth passthrough, 219-226
        if frozen_amm:
            return "tecFROZEN"  # isFrozen(amm), 228-234
        if frozen_individual:
            return "tecFROZEN"  # isIndividualFrozen, 236-242
        return "tesSUCCESS"
    for value, balance in ((amount, bal1), (amount2, bal2)):  # 247-251
        err = check_amount(value, balance)
        if err != "tesSUCCESS":
            return err
    if lp_held <= 0:
        return "tecAMM_BALANCE"  # 258-262; frozen/no line reads zero
    # tokensWithdraw, 157-166: withdraw-all modes take all held.
    withdraw = lp_held if mode in ("tfWithdrawAll",
                                   "tfOneAssetWithdrawAll") \
        else lpt_withdraw
    if withdraw is not None and not lpt_issue_ok:
        return "temBAD_AMM_TOKENS"  # 264-268
    if withdraw is not None and withdraw > lp_held:
        return "tecAMM_INVALID_TOKENS"  # 270-274
    if eprice is not None and not eprice_issue_ok:
        return "temBAD_AMM_TOKENS"  # 276-281
    if mode in ("tfLPToken", "tfWithdrawAll"):  # 283-289, both sides
        for balance in (bal1, bal2):
            err = check_amount(balance, balance)
            if err != "tesSUCCESS":
                return err
    return "tesSUCCESS"  # 291

def withdraw_core(bal1=1000, bal2=1000, out1=100, out2=100,
                  lpt_amm=100, lpt_out=10, lp_held=50,
                  withdraw_all=False, fix_v11=True, fix_v12=True,
                  line1_exists=True, line2_exists=True, xrp1=False,
                  xrp2=False, reserve_ok=True, send1_error=None,
                  send2_error=None, redeem_error=None):
    # Static withdraw, AMMWithdraw.cpp:471-678. Adjustment of amounts
    # by LP tokens (adjustAmountsByLPTokens, 505-515) is an input here:
    # out1/out2/lpt_out are the adjusted actuals unless withdraw_all.
    if lpt_out <= 0 or lpt_out > lp_held:
        return {"result": "tecAMM_INVALID_TOKENS"}  # 517-526
    if fix_v11 and lpt_out > lpt_amm:
        return {"result": "tecINTERNAL"}  # 530-541
    if (out1 == bal1) != (out2 == bal2 if out2 is not None else False):
        if not (out2 is None and out1 != bal1):
            return {"result": "tecAMM_BALANCE"}  # one side, 543-554
    if lpt_out == lpt_amm and (out1 != bal1 or out2 != bal2):
        return {"result": "tecAMM_BALANCE"}  # 556-568
    if out1 > bal1 or (out2 is not None and out2 > bal2):
        return {"result": "tecAMM_BALANCE"}  # 570-582
    def reserve(issue_xrp, line_exists):  # 584-608
        if not fix_v12 or issue_xrp or line_exists:
            return "tesSUCCESS"
        return "tesSUCCESS" if reserve_ok else "tecINSUFFICIENT_RESERVE"
    err = reserve(xrp1, line1_exists)  # 610-611, before first send
    if err != "tesSUCCESS":
        return {"result": err}
    if send1_error:  # accountSend amm->account, fee waived, 613-624
        return {"result": send1_error}
    paid = [out1]
    if out2 is not None:  # 626-647
        err = reserve(xrp2, line2_exists)
        if err != "tesSUCCESS":
            return {"result": err, "paid_before_error": paid}
        if send2_error:
            return {"result": send2_error, "paid_before_error": paid}
        paid.append(out2)
    if redeem_error:  # redeemIOU burns LP tokens, 649-662
        return {"result": redeem_error, "paid_before_error": paid}
    return {"result": "tesSUCCESS", "paid": paid,  # 664-668
            "new_lpt_balance": lpt_amm - lpt_out,
            "pool_after": (bal1 - out1,
                           bal2 - out2 if out2 is not None else bal2),
            "lp_held_after": lp_held - lpt_out}

def equal_tokens(bal1=1000, bal2=500, lpt_amm=100, lpt_out=10,
                 tokens_adj=None, fix_v13=True, **kw):
    # equalWithdrawTokens, AMMWithdraw.cpp:753-834.
    if lpt_out == lpt_amm:  # whole pool, WithdrawAll::Yes, 772-789
        return withdraw_core(bal1, bal2, bal1, bal2, lpt_amm, lpt_out,
                             withdraw_all=True, **kw)
    adj = lpt_out if tokens_adj is None else tokens_adj
    if fix_v13 and adj == 0:
        return {"result": "tecAMM_INVALID_TOKENS"}  # 792-796
    frac = Fraction(adj, lpt_amm)  # 798-802, rounding not modelled
    out1, out2 = bal1 * frac, bal2 * frac
    if out1 == 0 or out2 == 0:
        return {"result": "tecAMM_FAILED"}  # 803-808
    return withdraw_core(bal1, bal2, out1, out2, lpt_amm, adj, **kw)

def equal_limit(bal1=1000, bal2=500, lpt_amm=100, amount=100,
                amount2=100, tokens_adj=None, fix_v13=True, **kw):
    # equalWithdrawLimit, AMMWithdraw.cpp:861-934. The binding side is
    # whichever maximum the proportional amount would exceed first.
    frac = Fraction(amount, bal1)
    out2 = bal2 * frac
    adj = lpt_amm * frac if tokens_adj is None else tokens_adj
    if fix_v13 and adj == 0:
        return {"result": "tecAMM_INVALID_TOKENS"}  # 876-879
    if out2 <= amount2:  # 883-894: amount binds
        return withdraw_core(bal1, bal2, amount, out2, lpt_amm, adj, **kw)
    frac = Fraction(amount2, bal2)  # 896-915: amount2 binds
    out1 = bal1 * frac
    adj = lpt_amm * frac if tokens_adj is None else tokens_adj
    if fix_v13 and adj == 0:
        return {"result": "tecAMM_INVALID_TOKENS"}
    if fix_v13 and out1 > amount:
        return {"result": "tecAMM_FAILED"}  # 916-924
    return withdraw_core(bal1, bal2, out1, amount2, lpt_amm, adj, **kw)

def single_branch(tokens, amount_out, minimum, fix_v13=True, **kw):
    # Shared branch shape of singleWithdraw (936-976),
    # singleWithdrawTokens (985-1022) and singleWithdrawEPrice
    # (1039-1098): computed tokens/amount are inputs.
    if tokens <= 0:  # 949-956 / 1069-1076
        return {"result": "tecAMM_INVALID_TOKENS" if fix_v13
                else "tecAMM_FAILED"}
    if minimum and amount_out < minimum:
        return {"result": "tecAMM_FAILED"}  # 1011-1021 / 1087-1097
    return withdraw_core(out1=amount_out, out2=None, lpt_out=tokens, **kw)

def delete_if_empty(new_lpt, delete_result="tesSUCCESS"):
    # deleteAMMAccountIfEmpty, AMMWithdraw.cpp:722-750.
    if new_lpt != 0:
        return {"result": "tesSUCCESS", "deleted": False,
                "balance_updated": True}  # 739-744
    if delete_result not in ("tesSUCCESS", "tecINCOMPLETE"):
        return {"result": delete_result, "deleted": False,
                "balance_updated": False}  # 731-736
    return {"result": delete_result, "deleted": delete_result ==
            "tesSUCCESS", "balance_updated": delete_result ==
            "tecINCOMPLETE"}  # 737: incomplete keeps balance update

DISPATCH = {  # applyGuts, AMMWithdraw.cpp:337-396
    "tfTwoAsset": "equalWithdrawLimit",
    "tfOneAssetLPToken": "singleWithdrawTokens",
    "tfOneAssetWithdrawAll": "singleWithdrawTokens",
    "tfLimitLPToken": "singleWithdrawEPrice",
    "tfSingleAsset": "singleWithdraw",
    "tfLPToken": "equalWithdrawTokens",
    "tfWithdrawAll": "equalWithdrawTokens",
}

def apply_guts(mode="tfLPToken", amm_exists=True, account_exists=True,
               fix_v11=True, only_lp=False, within_distance=True,
               holds_error=None, core_result="tesSUCCESS", new_lpt=90,
               delete_result="tesSUCCESS"):
    # applyGuts 295-423 inside doApply sandbox 425-437.
    if not amm_exists or not account_exists:
        return {"result": "tecINTERNAL", "sandbox_applied": False}
    if fix_v11 and only_lp and not within_distance:
        # verifyAndAdjustLPTokenBalance, AMMUtils.cpp:469-490
        return {"result": "tecAMM_INVALID_TOKENS",
                "sandbox_applied": False}
    if holds_error:  # ammHolds fhZERO_IF_FROZEN, 326-335
        return {"result": holds_error, "sandbox_applied": False}
    if core_result != "tesSUCCESS":  # 398-399
        return {"result": core_result, "sandbox_applied": False}
    deleted = delete_if_empty(new_lpt, delete_result)  # 401-413
    if not deleted["balance_updated"] and not deleted["deleted"]:
        return {"result": deleted["result"], "sandbox_applied": False}
    return {"result": "tesSUCCESS", "sandbox_applied": True,
            "handler": DISPATCH[mode], "deleted": deleted["deleted"]}

CASES = []
def case(name):
    def deco(fn):
        CASES.append((name, fn)); return fn
    return deco

# A1 format / flags / gate / object
@case("tx_format_type37_and_ltamm_object")
def _(): return TX_TYPE == 37 and LT_AMM == 0x0079
@case("flags_withdraw_mask_only")
def _(): return (preflight(flags=0x00000001) == "temINVALID_FLAG" and
                 preflight(flags=FLAGS["tfLPToken"]) == "tesSUCCESS" and
                 preflight(flags=TF_UNIVERSAL) == "tesSUCCESS")
@case("feature_gate_either_amendment_off_disabled")
def _(): return (preflight(feature_amm=False) == "temDISABLED" and
                 preflight(fix_universal_number=False) == "temDISABLED")
# A3 preflight modes
@case("preflight_no_mode_flag_malformed")
def _(): return preflight(mode=None) == "temMALFORMED"
@case("preflight_lptoken_mode_ok")
def _(): return preflight(mode="tfLPToken", lpt=10) == "tesSUCCESS"
@case("preflight_forbidden_field_combinations_malformed")
def _(): return (preflight(mode="tfLPToken", amount=5) ==
                 "temMALFORMED" and
                 preflight(mode="tfWithdrawAll", lpt=5) == "temMALFORMED")
@case("preflight_withdrawall_mode_ok")
def _(): return preflight(mode="tfWithdrawAll", lpt=None) == "tesSUCCESS"
@case("preflight_one_asset_withdrawall_zero_amount_ok")
def _(): return preflight(mode="tfOneAssetWithdrawAll", amount=0,
                          lpt=None) == "tesSUCCESS"
@case("preflight_single_asset_mode_ok")
def _(): return preflight(mode="tfSingleAsset", amount=5,
                          lpt=None) == "tesSUCCESS"
@case("preflight_two_asset_mode_ok")
def _(): return preflight(mode="tfTwoAsset", amount=5, amount2=5,
                          lpt=None) == "tesSUCCESS"
@case("preflight_missing_required_fields_malformed")
def _(): return (preflight(mode="tfSingleAsset", lpt=None) ==
                 "temMALFORMED" and
                 preflight(mode="tfTwoAsset", amount=5, lpt=None) ==
                 "temMALFORMED" and
                 preflight(mode="tfLimitLPToken", amount=5, lpt=None) ==
                 "temMALFORMED")
@case("preflight_one_asset_lptoken_zero_amount_ok")
def _(): return preflight(mode="tfOneAssetLPToken", amount=0,
                          lpt=5) == "tesSUCCESS"
@case("preflight_limit_lptoken_zero_amount_ok")
def _(): return preflight(mode="tfLimitLPToken", amount=0, eprice=2,
                          lpt=None) == "tesSUCCESS"
@case("preflight_same_asset_pair_bad_tokens")
def _(): return preflight(asset2=("USD", "issuerA")) == "temBAD_AMM_TOKENS"
@case("preflight_amount_amount2_same_issue_bad_tokens")
def _(): return preflight(mode="tfTwoAsset", amount=5, amount2=5, lpt=None,
                          amount2_issue=("USD", "issuerA")) == \
    "temBAD_AMM_TOKENS"
@case("preflight_lpt_zero_or_negative_bad_tokens")
def _(): return (preflight(lpt=0) == "temBAD_AMM_TOKENS" and
                 preflight(lpt=-1) == "temBAD_AMM_TOKENS")
@case("preflight_amount_issue_not_in_pair_bad_tokens")
def _(): return preflight(mode="tfSingleAsset", amount=5, lpt=None,
                          amount_issue=("GBP", "issuerC")) == \
    "temBAD_AMM_TOKENS"
@case("preflight_amount_zero_single_bad_amount")
def _(): return preflight(mode="tfSingleAsset", amount=0,
                          lpt=None) == "temBAD_AMOUNT"
@case("preflight_amount2_and_eprice_zero_bad_amount")
def _(): return (preflight(mode="tfTwoAsset", amount=5, amount2=0,
                           lpt=None) == "temBAD_AMOUNT" and
                 preflight(mode="tfLimitLPToken", amount=5, eprice=0,
                           lpt=None) == "temBAD_AMOUNT")
@case("preflight_bad_currency_and_xrp_issuer")
def _(): return (preflight(bad_currency=True) == "temBAD_CURRENCY" and
                 preflight(asset=("XRP", "someone")) == "temBAD_ISSUER")
# A4 preclaim
@case("preclaim_no_amm_ter_no_amm")
def _(): return preclaim(exists=False) == "terNO_AMM"
@case("preclaim_holds_error_passthrough")
def _(): return preclaim(holds_error="tecAMM_INVALID_TOKENS") == \
    "tecAMM_INVALID_TOKENS"
@case("preclaim_empty_pool_tec_amm_empty")
def _(): return preclaim(lpt_amm=0) == "tecAMM_EMPTY"
@case("preclaim_zero_reserve_internal")
def _(): return preclaim(bal2=0) == "tecINTERNAL"
@case("preclaim_amount_over_balance")
def _(): return preclaim(amount=1001) == "tecAMM_BALANCE"
@case("preclaim_require_auth_passthrough")
def _(): return preclaim(amount=5, auth="tecNO_AUTH") == "tecNO_AUTH"
@case("preclaim_frozen_amm_or_individual")
def _(): return (preclaim(amount=5, frozen_amm=True) == "tecFROZEN" and
                 preclaim(amount=5, frozen_individual=True) == "tecFROZEN")
@case("preclaim_lp_held_zero_balance")
def _(): return preclaim(lp_held=0) == "tecAMM_BALANCE"
@case("preclaim_lpt_issue_mismatch")
def _(): return preclaim(lpt_withdraw=5, lpt_issue_ok=False) == \
    "temBAD_AMM_TOKENS"
@case("preclaim_lpt_over_held_invalid_tokens")
def _(): return preclaim(lpt_withdraw=51) == "tecAMM_INVALID_TOKENS"
@case("preclaim_eprice_issue_mismatch")
def _(): return preclaim(eprice=2, eprice_issue_ok=False,
                         mode="tfLimitLPToken") == "temBAD_AMM_TOKENS"
@case("preclaim_withdrawall_checks_both_sides")
def _(): return preclaim(mode="tfWithdrawAll", frozen_amm=True) == \
    "tecFROZEN"
@case("preclaim_success")
def _(): return preclaim(amount=5, lpt_withdraw=5) == "tesSUCCESS"
# A5 apply
@case("apply_dispatch_all_modes")
def _(): return (len(DISPATCH) == 7 and
                 DISPATCH["tfTwoAsset"] == "equalWithdrawLimit" and
                 DISPATCH["tfLimitLPToken"] == "singleWithdrawEPrice" and
                 DISPATCH["tfWithdrawAll"] == "equalWithdrawTokens")
@case("apply_equal_proportional_payout_and_burn")
def _():
    d = equal_tokens(lpt_out=10)
    return (d["result"] == "tesSUCCESS" and d["paid"] == [100, 50] and
            d["new_lpt_balance"] == 90 and d["pool_after"] == (900, 450)
            and d["lp_held_after"] == 40)
@case("apply_equal_withdraw_all_pool")
def _():
    d = equal_tokens(lpt_out=100, lp_held=100)
    return (d["paid"] == [1000, 500] and d["new_lpt_balance"] == 0 and
            d["pool_after"] == (0, 0))
@case("apply_equal_adjusted_tokens_zero_fix_v13")
def _(): return equal_tokens(tokens_adj=0)["result"] == \
    "tecAMM_INVALID_TOKENS"
@case("apply_equal_limit_amount_binds")
def _():
    d = equal_limit(amount=100, amount2=100)
    return d["paid"] == [100, 50] and d["new_lpt_balance"] == 90
@case("apply_equal_limit_amount2_binds")
def _():
    d = equal_limit(amount=1000, amount2=25)
    return d["paid"] == [50, 25] and d["new_lpt_balance"] == 95
@case("apply_single_minimum_not_met_failed")
def _(): return single_branch(10, 50, 60)["result"] == "tecAMM_FAILED"
@case("apply_single_tokens_zero_fix_v13")
def _(): return (single_branch(0, 50, 0)["result"] ==
                 "tecAMM_INVALID_TOKENS" and
                 single_branch(0, 50, 0, fix_v13=False)["result"] ==
                 "tecAMM_FAILED")
@case("apply_withdraw_invalid_lpt_amounts")
def _(): return (withdraw_core(lpt_out=0)["result"] ==
                 "tecAMM_INVALID_TOKENS" and
                 withdraw_core(lpt_out=51)["result"] ==
                 "tecAMM_INVALID_TOKENS")
@case("apply_withdraw_one_side_pool_balance")
def _(): return withdraw_core(out1=1000, out2=50)["result"] == \
    "tecAMM_BALANCE"
@case("apply_withdraw_over_pool_balance")
def _(): return withdraw_core(out1=1001, out2=500, lpt_out=50,
                              lp_held=50)["result"] == "tecAMM_BALANCE"
@case("apply_reserve_for_new_trustline_fix_v12")
def _(): return (withdraw_core(line1_exists=False,
                               reserve_ok=False)["result"] ==
                 "tecINSUFFICIENT_RESERVE" and
                 withdraw_core(line1_exists=False, xrp1=True,
                               reserve_ok=False)["result"] == "tesSUCCESS"
                 and withdraw_core(line1_exists=False, fix_v12=False,
                                   reserve_ok=False)["result"] ==
                 "tesSUCCESS")
@case("apply_send_and_redeem_failure_passthrough")
def _(): return (withdraw_core(send1_error="tecPATH_DRY")["result"] ==
                 "tecPATH_DRY" and
                 withdraw_core(redeem_error="tefINTERNAL")["result"] ==
                 "tefINTERNAL")
@case("apply_delete_empty_and_incomplete")
def _():
    a = delete_if_empty(0)
    b = delete_if_empty(0, "tecINCOMPLETE")
    c = delete_if_empty(5)
    return (a["deleted"] and not a["balance_updated"] and
            not b["deleted"] and b["balance_updated"] and
            not c["deleted"] and c["balance_updated"])
@case("apply_sandbox_applied_only_on_success")
def _(): return (apply_guts()["sandbox_applied"] and
                 not apply_guts(core_result="tecAMM_FAILED")
                 ["sandbox_applied"] and
                 not apply_guts(amm_exists=False)["sandbox_applied"])
@case("apply_verify_adjust_only_lp_distance")
def _(): return (apply_guts(only_lp=True)["result"] == "tesSUCCESS" and
                 apply_guts(only_lp=True, within_distance=False)
                 ["result"] == "tecAMM_INVALID_TOKENS")

def main():
    results = []
    for name, fn in CASES:
        try:
            ok = bool(fn()); detail = "ok" if ok else "assertion false"
        except Exception as exc:
            ok, detail = False, f"{type(exc).__name__}: {exc}"
        results.append({"case": name, "pass": ok, "detail": detail})
    payload = {"pin": PIN, "cases": results,
               "passed": sum(r["pass"] for r in results),
               "total": len(results),
               "overall_pass": all(r["pass"] for r in results)}
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    payload["digest"] = hashlib.sha256(canonical.encode()).hexdigest()
    print(json.dumps(payload, indent=2, sort_keys=True))
    print(f"HARNESS {'PASS' if payload['overall_pass'] else 'FAIL'}: "
          f"{payload['passed']}/{payload['total']} cases passed",
          file=sys.stderr)
    print(f"digest: {payload['digest']}", file=sys.stderr)
    return 0 if payload["overall_pass"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
