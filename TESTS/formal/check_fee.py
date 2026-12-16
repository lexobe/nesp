#!/usr/bin/env python3
"""Check the fee computation over mathematical integers and bound Solidity intermediates."""
import subprocess
import sys

sys.dont_write_bytecode = True
from extract_model import FEE_LINE, SRC, block_end

source = SRC.read_text()
create = source.index("    function _createOrder(")
creation = source[create:block_end(source, create)]
guard = """        if (feeBps > 10_000) revert ErrUnauthorized();
        if (feeRecipient != address(0) && feeBps > 0) {"""
if (creation.count(guard) != 1 or creation.count("order.feeRecipient = feeRecipient;") != 1
        or creation.count("order.feeBps = feeBps;") != 1):
    sys.exit("creation fee guard or stored terms changed, review the arithmetic premise")

start = source.index("    function _settle(")
settle = source[start:block_end(source, start)]
fee = """        uint256 fee = 0;
        if (order.feeRecipient != address(0) && order.feeBps > 0 && amountToSeller > 0) {
            // Split before multiplying so the floor is exact even for a uint256-sized deposit.
""" + FEE_LINE + """        }
        uint256 payout = amountToSeller - fee;"""
if settle.count(fee) != 1:
    sys.exit("fee computation changed, review the arithmetic proof")

# Include the full ABI domain. Successful creation always requires the independent cap.
# Prove rejection of every out-of-range value, even with no fee recipient, separately.
cap = """(set-logic QF_LIA)
(declare-const b Int)
(declare-const recipient Bool)
(declare-const accepted Bool)
(define-fun admitted () Bool (and (<= b 10000) (or (= b 0) (not recipient) accepted)))
(assert (and (<= 0 b 65535) (> b 10000) admitted))
(check-sat)
"""
answer = subprocess.run(["z3","-in"],input=cap,text=True,capture_output=True,check=True)
if answer.stderr or answer.stdout.strip() != 'unsat':
    sys.exit("unconditional creation cap not proved")
print("over-limit successful creation: unsat")
query = f"""
(set-logic QF_NIA)
(set-option :timeout 30000)
(declare-const e Int)
(declare-const b Int)
(declare-const recipient Bool)
(define-fun max256 () Int {2**256-1})
(assert (and (<= 0 e max256) (<= 0 b 65535) (<= b 10000)))
(define-fun high () Int (* (div e 10000) b))
(define-fun low () Int (* (mod e 10000) b))
(define-fun fee () Int (ite (and recipient (> b 0) (> e 0)) (+ high (div low 10000)) 0))
(assert (or (and recipient (or (> high max256) (> low max256))) (< fee 0) (> fee e)
            (distinct fee (ite recipient (div (* e b) 10000) 0))))
(check-sat)
"""
p = subprocess.run(["z3", "-in"], input=query, text=True, capture_output=True, check=True)
print("fee overflow, range or rounding violation:", p.stdout.strip())
if p.stdout.strip() != "unsat" or p.stderr:
    sys.exit(p.stderr or "fee lemma not proved")
