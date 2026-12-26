"""TEST authorization and budget predicates. No network, no signing."""
import unittest
from TESTFunds import *

GOV = "0x" + "31"*20


class Node:
    def __init__(self):
        self.data={GOV:(INITIAL,119), DEST:(PREVIOUS,15)}
        self.chain=84532
        self.fee=100000
        self.pending={}
        self.code="0x"
    def __call__(self,m,p):
        if m=="eth_chainId":return hex(self.chain)
        if m=="eth_getBlockByNumber":return {"baseFeePerGas":hex(5000000)}
        if m=="eth_getCode":return self.code
        if m=="eth_call":return hex(self.fee if p[0]["data"].startswith("0xf1c7a58b") else 0)
        addr,tag=p
        if tag=="pending" and (addr,m) in self.pending:return hex(self.pending[addr,m])
        return hex(self.data[addr][{"eth_getBalance":0,"eth_getTransactionCount":1}[m]])


class TESTGuards(unittest.TestCase):
    def setUp(self):
        self.nodes=[Node(),Node()]
        self.b=self.nodes[-1]
    def refuse(self,**args):
        with self.assertRaises(ValueError):
            check_once(self.nodes,GOV,None,**args)
    def test_plan(self):
        plan=check_once(self.nodes,GOV,None)
        self.assertGreater(INITIAL-plan["gov_min_wei"]-plan["transfer_fee_cap"]-AMOUNT,0)
        self.assertGreaterEqual(plan["gov_min_wei"],EXIT+sum(plan["role_funding_wei"].values()))
    def test_wrong_chain(self):
        self.b.chain=8453
        self.refuse()
    def test_no_repeat(self):
        with self.assertRaises(ValueError):check_once(self.nodes,GOV,{"intent":True})
        self.b.data[DEST]=(PREVIOUS+AMOUNT,15)
        self.refuse()
    def test_recipient(self):
        self.refuse(destination=MARKET)
        self.refuse(amount=AMOUNT+1)
        self.b.code="0xef0100"
        self.refuse()
    def test_pending(self):
        for addr in [GOV,DEST]:
            for method in ["eth_getBalance","eth_getTransactionCount"]:
                self.b.pending={(addr,method):1}
                self.refuse()
    def test_changed_nonce(self):
        self.b.data[GOV]=(INITIAL,120)
        self.refuse()
    def test_l1(self):
        for self.b.fee in (0,10**15):self.refuse()
    def test_missing_endpoint(self):
        with self.assertRaises(ValueError):check_once(self.nodes[:1],GOV,None)


if __name__=="__main__":unittest.main()
