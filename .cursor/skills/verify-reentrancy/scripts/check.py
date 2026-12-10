#!/usr/bin/env python3
"""Check reentrancy on NESPCore external calls.

Foundry drives malicious tokens and ETH receivers. TLC checks that a withdraw
callback cannot complete depositEscrow, and that a donation-pool payout callback
cannot reenter withdrawDonation, using locks extracted from the source.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / ".cursor" / "skills" / "lib"))

from nesp_source import find_decl, guarded, load_core  # noqa: E402
from skill_runner import CheckFailure, run_forge, run_tlc, tlc_verdict, write_cfg  # noqa: E402

SKILL = Path(__file__).resolve().parents[1]
MODEL = SKILL / "model"

MUST_GUARD = (
    "createAndDeposit",
    "depositEscrow",
    "acceptOrder",
    "cancelOrder",
    "markReady",
    "approveReceipt",
    "raiseDispute",
    "timeoutSettle",
    "settleWithSigs",
    "timeoutForfeit",
    "withdraw",
    "withdrawDonation",
    "setForfeitPolicy",
    "setContractor",
)


def main() -> None:
    try:
        src = load_core(ROOT)
        missing = []
        for name in MUST_GUARD:
            header, _ = find_decl(src, "function", name)
            held = guarded(header)
            print(f"guard {name}={'TRUE' if held else 'FALSE'}")
            if not held:
                missing.append(name)
        withdraw_header, withdraw_body = find_decl(src, "function", "withdraw")
        donation_header, donation_body = find_decl(src, "function", "withdrawDonation")
        deposit_header, _ = find_decl(src, "function", "depositEscrow")
        zero_at = withdraw_body.find("_balances[tokenAddr][msg.sender] = 0")
        call_at = withdraw_body.find(".call")
        transfer_at = withdraw_body.find("safeTransfer")
        cei = zero_at >= 0 and call_at > zero_at and transfer_at > zero_at
        donation_debit = donation_body.find("donationBalance[tokenAddr] -= amount")
        donation_cei = (
            donation_debit >= 0
            and donation_body.find(".call") > donation_debit
            and donation_body.find("safeTransfer") > donation_debit
        )
        print(f"withdraw_cei={'TRUE' if cei else 'FALSE'}")
        print(f"donation_cei={'TRUE' if donation_cei else 'FALSE'}")
        flags = {
            "WithdrawHoldsLock": guarded(withdraw_header),
            "DepositRequiresLock": guarded(deposit_header),
            "DonationWithdrawHoldsLock": guarded(donation_header),
        }
        results = SKILL / "results"
        results.mkdir(parents=True, exist_ok=True)
        forge_code, forge_text = run_forge(SKILL)
        (results / "forge.txt").write_text(forge_text)
        sys.stdout.write(forge_text)
        cfg = results / "Reentrancy.cfg"
        write_cfg(cfg, flags, "Spec", ["NoNestedDeposit", "NoNestedDonationWithdraw"])
        tlc_code, tlc_text = run_tlc(SKILL, MODEL, "Reentrancy.tla", cfg, "tlc.txt")
        tlc = tlc_verdict(tlc_code, tlc_text)
        print(f"forge_exit={forge_code}")
        print(f"tlc={tlc}")
        if forge_code == 0 and tlc == "pass" and not missing and cei and donation_cei:
            print("verdict=pass")
            return
        if missing:
            print("missing nonReentrant on " + ", ".join(missing), file=sys.stderr)
        print(
            "verdict=fail property. Forge traces are results/forge.txt. "
            "TLC output is results/tlc.txt. Read it with the pstack /statechart skill.",
            file=sys.stderr,
        )
        sys.exit(1)
    except CheckFailure as exc:
        print(exc.message, file=sys.stderr)
        sys.exit(exc.code)


if __name__ == "__main__":
    main()
