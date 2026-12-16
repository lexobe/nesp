#!/usr/bin/env python3
"""Extract NESPCore's order-lifecycle code into a model the solc SMTChecker can handle.

The listed functions, errors, modifier and state variables are copied verbatim from
CONTRACTS/core/NESPCore.sol. The three-argument depositEscrow is named topUp in both profiles. In addition:

  1. external/public -> internal and `payable` dropped in the headers of extracted
     functions, so the specification contract calls them internally with the transaction's
     own msg.sender and msg.value, and only the prove* functions are analysis entry points;
  2. the local alias `Order storage order = _orders[id];` is inlined as `_orders[id].`
     (the alias is never reassigned, so this is equivalent; the SMTChecker reports spurious
     counterexamples through local storage pointers);
  3. the ERC-20 pull in _depositEscrow (SafeERC20 + balance-delta check) becomes
     _modelTransferFrom, a successful transferFrom that records who is debited and how much;
  4. `revert ErrX();` becomes `revert("ErrX");` (the SMTChecker does not implement custom
     errors and would otherwise treat those reverts as no-ops);
  5. the view call `IFeeValidator(v).validate(feeRecipient, feeBps)` becomes
     `_modelFeeValidate(...)`, an arbitrary but fixed verdict per input (the fee path is
     not changed by issue #4; an external call to unknown code makes the encoding explode);
  6. _credit gets one trailing call, _modelRecordCredit, which only writes ghost variables
     (recipient, amount, and whether the recipient is a party of the order).

setForfeitPolicy (issue #11, the client's pre-acceptance forfeit-policy setter) is extracted verbatim; it calls
nothing external and needs no transformation beyond (1), (2) and (4).

Left out on purpose: withdraw, withdrawDonation, governance and pause
setters (paused stays a free storage bit), and the OpenZeppelin code they use.

A second profile, "escrow", writes NESPCoreEscrowModel.sol for EscrowLedgerSpec.sol. It adds
withdrawDonation and these transformations: (7) deposits, credits and forfeits add
to ghost totals (a forfeit to the donated or the locked total, by the branch timeoutForfeit takes), and _credit records each credit as a ghost total instead of writing _balances (no modelled
function reads _balances, and dropping its overflow revert only adds executions, so a proof still
covers the real code); (8) three-argument depositEscrow is called topUp; (9) the fee in _settle is an arbitrary amount in [0, amountToSeller]; (10) the order
mapping becomes one slot, _order. The extractor fails unless every access is _orders[orderId], and
EscrowLedgerSpec.sol only ever passes order id 1, so the slot is exactly order 1; (11) the payout in
withdrawDonation (ETH call, or ERC-20 safeTransfer with its balance-delta check) becomes _modelTransferOut,
a transfer that succeeds and records its amount. A failed transfer reverts the whole call, so this drops
only reverting executions. The callee could re-enter only functions without nonReentrant, and none of
those writes the pools, the order or the ledger (see .cursor/skills/verify-reentrancy).

Usage:
  extract_model.py           write both models under TESTS/formal/generated/
  extract_model.py --check   exit 1 if a committed model differs from a fresh extraction
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC = ROOT / "CONTRACTS" / "core" / "NESPCore.sol"
OUT = ROOT / "TESTS" / "formal" / "generated" / "NESPCoreModel.sol"

FUNCTIONS = [
    "createOrder",
    "_createOrder",
    "createAndDeposit",
    "depositEscrow",
    "_depositEscrow",
    "acceptOrder",
    "cancelOrder",
    "_cancel",
    "markReady",
    "settle",
    "topUp",
    "decreaseAmount",
    "_checkAmountWindow",
    "_deadline",
    "contractorCanSettle",
    "raiseDispute",
    "timeoutSettle",
    "timeoutForfeit",
    "extendDue",
    "extendReview",
    "setForfeitPolicy",
    "setContractor",
    "_settle",
    "_credit",
]

STATE_PREFIXES = [
    "mapping(uint256 => bool) internal _granted;",
    "uint256 private _locked",
    "uint48 public constant DEFAULT_DUE_SEC",
    "uint48 public constant DEFAULT_REV_SEC",
    "uint48 public constant DEFAULT_DIS_SEC",
    "address public constant ETH_ADDRESS",
    "bool public paused;",
    "address public feeValidator;",
    "uint256 public nextOrderId;",
    "mapping(uint256 => Order) internal _orders;",
    "mapping(address => mapping(address => uint256)) internal _balances;",
    "mapping(address => uint256) public donationBalance;",
    "mapping(address => uint256) public lockedForfeitBalance;",
]

ERC20_BRANCH = """        } else {
            require(msg.value == 0, "No ETH for ERC20");
            uint256 beforeBal = IERC20(order.tokenAddr).balanceOf(address(this));
            IERC20(order.tokenAddr).safeTransferFrom(from, address(this), amount);
            uint256 afterBal = IERC20(order.tokenAddr).balanceOf(address(this));
            require(afterBal - beforeBal == amount, "Transfer amount mismatch");
        }"""

FEE_CALL = "IFeeValidator(v).validate(feeRecipient, feeBps)"
FEE_MODEL = "_modelFeeValidate(v, feeRecipient, feeBps)"
CREDIT_LINE = "        _balances[tokenAddr][to] += amount;\n"
CREDIT_GHOST = CREDIT_LINE + "        _modelRecordCredit(orderId, to, amount); // MODEL: ghost recorder\n"
CUSTOM_REVERT = re.compile(r"revert (Err\w+)\(\);")

ERC20_MODEL = """        } else {
            require(msg.value == 0, "No ETH for ERC20");
            _modelTransferFrom(order.tokenAddr, from, amount); // MODEL: ERC-20 pull, records the debit
        }"""

HEADER = """// SPDX-License-Identifier: CC0-1.0
// GENERATED by TESTS/formal/extract_model.py from CONTRACTS/core/NESPCore.sol. DO NOT EDIT.
// Verbatim copies of NESPCore's order-lifecycle code. Transformations (see extract_model.py):
// (1) extracted functions are internal and non-payable; (2) the local alias
// `Order storage order = _orders[id]` is inlined; (3) the ERC-20 pull in _depositEscrow records
// the debit; (4) custom-error reverts become string reverts; (5) the fee validator view call is an
// arbitrary fixed verdict; (6) _credit records each credit in ghost variables.
// The three-argument depositEscrow is named topUp in the model only.
pragma solidity ^0.8.24;

import {Order, OrderState, BalanceKind, SettleActor, ForfeitPolicy} from "../../../CONTRACTS/core/Types.sol";
import {INESPEvents} from "../../../CONTRACTS/interfaces/INESPEvents.sol";

contract NESPCoreModel is INESPEvents {
"""

MODEL_LEDGER = """    // MODEL: ghost state. Written by the MODEL recorders below (the specification resets it before
    // a call) and never read by the extracted code, so it cannot change the code's behaviour.
    uint256 internal modelDebitCount;
    address internal modelLastDebitFrom;
    uint256 internal modelLastDebitAmount;
    uint256 internal modelCreditCount;
    address internal modelLastCreditTo;
    uint256 internal modelLastCreditAmount;
    uint256 internal modelCreditsOutsideParties;

    // MODEL: verdict of the configured fee validator (a view call); arbitrary but fixed per input.
    mapping(address => mapping(address => mapping(uint16 => bool))) internal modelFeeVerdict;

    constructor() {
        nextOrderId = 1;
    }

    // MODEL: an ERC-20 transferFrom(from, core, amount) that succeeds; records who is debited.
    function _modelTransferFrom(address, address from, uint256 amount) internal {
        modelDebitCount += 1;
        modelLastDebitFrom = from;
        modelLastDebitAmount = amount;
    }

    // MODEL: records each credit; counts recipients that are not a party of the order.
    function _modelRecordCredit(uint256 orderId, address to, uint256 amount) internal {
        modelCreditCount += 1;
        modelLastCreditTo = to;
        modelLastCreditAmount = amount;
        if (to != _orders[orderId].client && to != _orders[orderId].contractor && to != _orders[orderId].feeRecipient) {
            modelCreditsOutsideParties += 1;
        }
    }

    function _modelFeeValidate(address v, address feeRecipient, uint16 feeBps) internal view returns (bool) {
        return modelFeeVerdict[v][feeRecipient][feeBps];
    }
"""


ESCROW_OUT = ROOT / "TESTS" / "formal" / "generated" / "NESPCoreEscrowModel.sol"

ESCROW_HEADER = """// SPDX-License-Identifier: CC0-1.0
// GENERATED by TESTS/formal/extract_model.py from CONTRACTS/core/NESPCore.sol. DO NOT EDIT.
// Model for TESTS/formal/EscrowLedgerSpec.sol: the order-lifecycle code of NESPCoreModel.sol plus
// withdrawDonation. Transformations (1)-(5) as in NESPCoreModel.sol, plus (7) deposits,
// credits and forfeits (donated or locked) add to ghost totals, and _credit records the credit as a ghost
// total instead of writing _balances, which no modelled function reads; (8) the three-argument overload is named topUp; (9) the fee in _settle is any amount in
// [0, amountToSeller]; (10) the order mapping is one slot, _order: every access used the call’s orderId, and the
// spec uses order 1; (11) the payout in withdrawDonation is a transfer that succeeds and records its amount.
pragma solidity ^0.8.24;

import {Order, OrderState, BalanceKind, SettleActor, ForfeitPolicy} from "../../../CONTRACTS/core/Types.sol";
import {INESPEvents} from "../../../CONTRACTS/interfaces/INESPEvents.sol";

contract NESPCoreEscrowModel is INESPEvents {
"""

ESCROW_LEDGER = """    // MODEL: ghost totals for one order's escrow, written only by the MODEL recorders below.
    uint256 internal modelDeposited;
    uint256 internal modelCredited;
    uint256 internal modelDonated;
    uint256 internal modelLocked;
    uint256 internal modelPaidOut;

    // MODEL: arbitrary fee amount chosen afresh by the harness.
    uint256 internal modelFeeChoice;

    // MODEL: verdict of the configured fee validator (a view call); arbitrary but fixed per input.
    mapping(address => mapping(address => mapping(uint16 => bool))) internal modelFeeVerdict;

    constructor() {
        nextOrderId = 1;
    }

    // MODEL: an ERC-20 transferFrom(from, core, amount) that succeeds.
    function _modelTransferFrom(address, address, uint256) internal {}

    function _modelRecordDeposit(uint256, uint256 amount) internal {
        modelDeposited += amount;
    }

    function _modelRecordCredit(uint256, address, uint256 amount) internal {
        modelCredited += amount;
    }

    function _modelRecordDonated(uint256, uint256 amount) internal {
        modelDonated += amount;
    }

    function _modelRecordLocked(uint256, uint256 amount) internal {
        modelLocked += amount;
    }

    // MODEL: the ETH send or ERC-20 push in withdrawDonation, succeeding; records the amount paid out.
    function _modelTransferOut(address, address, uint256 amount) internal {
        modelPaidOut += amount;
    }

    function _modelFeeValidate(address v, address feeRecipient, uint16 feeBps) internal view returns (bool) {
        return modelFeeVerdict[v][feeRecipient][feeBps];
    }

    // MODEL: a nonzero recipient implies feeBps <= 10_000 at creation. With a zero recipient
    // the real fee is zero regardless of feeBps and this helper is not called.
    function _modelFee(uint256 amountToSeller) internal view returns (uint256) {
        return modelFeeChoice <= amountToSeller ? modelFeeChoice : amountToSeller;
    }

"""

CREDIT_ESCROW = "        _modelRecordCredit(orderId, to, amount); // MODEL: ledger credit, recorded as a ghost total\n"
DEPOSIT_LINE = "        order.escrow += amount;\n"
DONATE_LINE = "                donationBalance[order.tokenAddr] += amount;\n"
LOCK_LINE = "                lockedForfeitBalance[order.tokenAddr] += amount;\n"
TRANSFER_OUT = """        if (tokenAddr == ETH_ADDRESS) {
            (bool ok, ) = to.call{value: amount}("");
            require(ok, "ETH transfer failed");
        } else {
            uint256 balBefore = IERC20(tokenAddr).balanceOf(address(this));
            IERC20(tokenAddr).safeTransfer(to, amount);
            uint256 balAfter = IERC20(tokenAddr).balanceOf(address(this));
            require(balBefore - balAfter == amount, "Fee-on-transfer not supported");
        }
"""
FEE_LINE = """            fee = (amountToSeller / 10_000) * order.feeBps
                + (amountToSeller % 10_000) * order.feeBps / 10_000;
"""


def fail(msg):
    sys.stderr.write("extract_model: " + msg + "\n")
    sys.exit(2)


def block_end(text, start):
    """Index just past the '}' matching the first '{' at or after start (skips strings and // comments)."""
    i, depth, opened = start, 0, False
    while i < len(text):
        c = text[i]
        if c == "/" and text.startswith("//", i):
            i = text.index("\n", i)
            continue
        if c == '"':
            i = text.index('"', i + 1) + 1
            continue
        if c == "{":
            depth, opened = depth + 1, True
        elif c == "}":
            depth -= 1
            if opened and depth == 0:
                return i + 1
        i += 1
    fail("unbalanced braces")


ALIAS = re.compile(r"^[ \t]*Order storage order = (_orders\[\w+\]);\n", re.M)


def inline_alias(name, text):
    m = ALIAS.search(text)
    if not m:
        return text
    rest = text[:m.start()] + text[m.end():]
    if re.search(r"\border\s*=[^=]", rest) or ALIAS.search(rest):
        fail("storage alias in %s is reassigned; cannot inline" % name)
    return re.sub(r"\border\.", m.group(1) + ".", rest)


def extract_function(src, name):
    # Use unique model names for the two ABI overloads; fail closed on drift.
    if name in ("depositEscrow", "topUp"):
        signatures = re.findall(r"^    function (?:depositEscrow|topUp)\([^)]*\)", src, re.M)
        if sorted(signatures) != [
            "    function depositEscrow(uint256 orderId, uint256 amount)",
            "    function depositEscrow(uint256 orderId, uint256 expectedE, uint256 amount)",
        ]:
            fail("depositEscrow overloads changed or model alias topUp is no longer unique")
        src = rewrite(src, name, "function depositEscrow(uint256 orderId, uint256 expectedE, uint256 amount)",
                      "function topUp(uint256 orderId, uint256 expectedE, uint256 amount)")
    m = re.search(r"^    function " + re.escape(name) + r"\(", src, re.M)
    if not m:
        fail("function not found: " + name)
    end = block_end(src, m.start())
    text = src[m.start():end]
    body = text.index("{")
    header = re.sub(r"\b(external|public)\b", "internal", text[:body])
    header = re.sub(r"\s+payable\b", "", header)
    return "    " + header.lstrip() + text[body:]


def rewrite(f, name, old, new):
    if f.count(old) != 1:
        fail("%s changed near %r; update extract_model.py and re-review the model" % (name, old.strip()[:60]))
    return f.replace(old, new)


def lifecycle_rewrites(name, f):
    if name == "_depositEscrow":
        f = rewrite(f, name, ERC20_BRANCH, ERC20_MODEL)
    if name == "_createOrder":
        f = rewrite(f, name, FEE_CALL, FEE_MODEL)
    if name == "_credit":
        f = rewrite(f, name, CREDIT_LINE, CREDIT_GHOST)
    return f


def escrow_rewrites(name, f):
    if name == "_credit":
        return rewrite(f, name, CREDIT_LINE, CREDIT_ESCROW)
    f = lifecycle_rewrites(name, f)
    if name == "_depositEscrow":
        f = rewrite(f, name, DEPOSIT_LINE, DEPOSIT_LINE + "        _modelRecordDeposit(orderId, amount); // MODEL: ghost recorder\n")
    if name == "timeoutForfeit":
        f = rewrite(f, name, DONATE_LINE, DONATE_LINE + "                _modelRecordDonated(orderId, amount); // MODEL: ghost recorder\n")
        f = rewrite(f, name, LOCK_LINE, LOCK_LINE + "                _modelRecordLocked(orderId, amount); // MODEL: ghost recorder\n")
    if name == "withdrawDonation":
        f = rewrite(f, name, TRANSFER_OUT, "        _modelTransferOut(tokenAddr, to, amount); // MODEL: payout that succeeds\n")
    if name == "_settle":
        f = rewrite(f, name, FEE_LINE, "            fee = _modelFee(amountToSeller); // MODEL: any fee in [0, amountToSeller]\n")
    return f


ORDERS_DECL = re.compile(r"^    mapping\(uint256 => Order\) internal _orders;.*$", re.M)


def single_order(model):
    """Escrow profile: replace the order mapping by one slot. Sound only because every covered function
    indexes _orders with its own orderId and the specification fixes that id to 1."""
    index = set(re.findall(r"_orders\[([^\]]*)\]", model))
    if index != {"orderId"}:
        fail("escrow model indexes _orders with %s; the single-order slot needs _orders[orderId] only" % sorted(index))
    if len(ORDERS_DECL.findall(model)) != 1:
        fail("escrow model: _orders declaration not found")
    model = ORDERS_DECL.sub("    Order internal _order; // MODEL: the one order slot; all accesses indexed by orderId", model)
    return model.replace("_orders[orderId]", "_order")


PROFILES = {
    "lifecycle": {"out": OUT, "functions": FUNCTIONS, "state": STATE_PREFIXES, "header": HEADER,
                  "ledger": MODEL_LEDGER, "rewrites": lifecycle_rewrites, "post": lambda m: m},
    "escrow": {"out": ESCROW_OUT, "functions": FUNCTIONS + ["withdrawDonation"],
               "state": STATE_PREFIXES + ["address public governance;"],
               "header": ESCROW_HEADER, "ledger": ESCROW_LEDGER, "rewrites": escrow_rewrites, "post": single_order},
}


def build(profile):
    p = PROFILES[profile]
    src = SRC.read_text(encoding="utf-8")
    errors = re.findall(r"^    error \w+\(\);$", src, re.M)
    if not errors:
        fail("no errors found")
    m = re.search(r"^    modifier nonReentrant\(\)", src, re.M)
    if not m:
        fail("nonReentrant modifier not found")
    modifier = CUSTOM_REVERT.sub(r'revert("\1");', src[m.start():block_end(src, m.start())])

    state = []
    for prefix in p["state"]:
        line = next((l for l in src.splitlines() if l.strip().startswith(prefix)), None)
        if line is None:
            fail("state variable not found: " + prefix)
        state.append(line.rstrip())

    functions = []
    for name in p["functions"]:
        f = p["rewrites"](name, extract_function(src, name))
        if "IFeeValidator" in f or "IERC20" in f or "_verifySignature" in f or "keccak256" in f:
            fail("external call or hashing left in " + name)
        functions.append(CUSTOM_REVERT.sub(r'revert("\1");', inline_alias(name, f)))

    parts = [p["header"]]
    parts.append("\n".join(errors) + "\n\n")
    parts.append("\n".join(state) + "\n\n")
    parts.append(modifier + "\n\n")
    parts.append(p["ledger"] + "\n")
    parts.append("\n\n".join(functions) + "\n}\n")
    return p["post"]("".join(parts))


def main(argv):
    status = 0
    for profile, p in PROFILES.items():
        model, out = build(profile), p["out"]
        if "--check" in argv:
            current = out.read_text(encoding="utf-8") if out.exists() else ""
            if current != model:
                sys.stderr.write("extract_model: %s is stale; run TESTS/formal/extract_model.py\n" % out.relative_to(ROOT))
                status = 1
            else:
                print("extract_model: %s is up to date" % out.relative_to(ROOT))
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(model, encoding="utf-8")
        print("extract_model: wrote %s" % out.relative_to(ROOT))
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
