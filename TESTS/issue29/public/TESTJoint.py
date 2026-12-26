"""TEST #29 only. Same decision function before deployment and after public audit."""
import hashlib
import re
from TESTTransport import require

CORE="TESTNESP29"
PREFIX="CONTRACTS/issue29/TESTNESP29.sol:"
ZERO=PREFIX+"95,0,0"
FUTURE=PREFIX+"289,35,0"
ORIGINAL={
    CORE:"d2554663b13c75b3469b9dbb23e67f4592405e1f1ac8f439a2f094c235faa9d2",
    "TESTRules29":"8cf31a67789f2ac78ebcbaa276ced1049ec44d4907fcadca4af46f045c8d231a",
    "TESTFixedFeeValidator":"7e2d0e6eb7b93769e84e8b152d7a9fa7184011b8ef0264d985d90a84279bc61c",
}
TOTALS={CORE:(210,267,76,43),"TESTRules29":(87,187,56,3),"TESTFixedFeeValidator":(5,7,1,2)}
KEYS="b90a252a98c2410a932aeb21ae5466e65f4092b2555ab9f4fed172a91c6f29b0"


def verify_joint(report):
    require(report["source"]==ORIGINAL,"coverage source changed")
    maps=report["branches"]
    require(set(maps)==set(report["rows"])=={"receipts","zero","future","union","zeroOnly"},"coverage layers")
    inventory=set(maps["receipts"])
    require(len(inventory)==133 and hashlib.sha256("\n".join(sorted(inventory)).encode()).hexdigest()==KEYS,
            "coverage inventory")
    covered={}
    for name,values in maps.items():
        require(set(values)==inventory and all(type(v) is bool for v in values.values()),"coverage keys")
        covered[name]={k for k,v in values.items() if v}
        require(set(report["rows"][name])==set(TOTALS),"contract set")
        for contract,totals in TOTALS.items():
            row=report["rows"][name][contract]
            counts=[tuple(map(int,m)) for m in re.findall(r"\((\d+)/(\d+)\)",row)]
            require(f"CONTRACTS/issue29/{contract}.sol " in row and tuple(b for a,b in counts)==totals
                    and all(0<=a<=b for a,b in counts),"coverage denominator")
            actual=tuple(a for a,b in counts)
            require(actual[2]==sum(k.startswith(f"CONTRACTS/issue29/{contract}.sol:") for k in covered[name]),
                    "Forge and LCOV branch disagreement")
            if name in ("union","receipts","zero"):
                expected=list(totals)
                if contract==CORE:
                    missing=len(inventory-covered[name])
                    expected[1]-=missing
                    expected[2]-=missing
                require(actual==tuple(expected),"unrelated coverage gap")
    base=covered["receipts"]
    gaps=inventory-base
    require(gaps==set(report["missingFromReceipts"]) and gaps<={ZERO,FUTURE},"unapproved coverage gap")
    require(covered["zero"]==base|covered["zeroOnly"] and covered["zero"]-base==gaps&{ZERO},
            "zero caller contribution")
    require(covered["future"]-base==gaps&{FUTURE},"clock contribution")
    require(ZERO in covered["zeroOnly"] and FUTURE in covered["future"],"missing boundary exercise")
    require(covered["union"]==inventory==base|covered["zeroOnly"]|covered["future"],"incomplete union")
    require(report["receiptOnlyPass"] is (not gaps),"receipt-only disclosure")
    return {"passed":True,"receiptBranches":len(base),"totalBranches":len(inventory),
            "additionalZeroSender":sorted(covered["zeroOnly"]-base),
            "additionalSyntheticTime":sorted(covered["future"]-base),
            "busyAlternative":"Not exercised by the zero-sender case. No callback execution claimed.",
            "statements":"Forge counts by frozen source. LCOV provides no separate statement IDs."}
