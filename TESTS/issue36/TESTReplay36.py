"""Generate local TEST v36 replays from two byte-pinned TEST v33 suites."""
from hashlib import sha256
from pathlib import Path
import re
import sys


ORIGINALS = {
    "TESTFlow33": ("ba6109b558cc86181eaa22142eca29b9345d932f54df01150a3329591b81676e", 45),
    "TESTGovernance33": ("f226cf0fcbfb71edd11edb10bbfeb8fb741e1a0169860ca090859a0be24c0999", 6),
}
ROOT = Path(__file__).resolve().parents[2]
TESTS = re.compile(r"^    function (test\w*)\(", re.MULTILINE)


def replace(text, old, new, count=1):
    if text.count(old) != count:
        raise ValueError(f"unexpected number of substitution sites for {old!r}")
    return text.replace(old, new)


def select_burn(text, indent, count):
    return replace(
        text,
        f"{indent}vm.prank(B);\n{indent}core.setForfeitPolicy(id, 2);",
        f"{indent}bytes32 seenPolicy = core.termsHash(id);\n"
        f"{indent}vm.prank(B);\n{indent}core.setBurn(id, seenPolicy);\n"
        f"{indent}assertEq(core.getOrder(id).forfeitPolicy, 2);",
        count,
    )


def deny_old_and_stale(text, policy, stale):
    # Preserve the negative call to the old selector and separately test the
    # exact v36 rejection reason for a mismatched snapshot at the same site.
    return replace(
        text,
        f"        _deny(B);\n        core.setForfeitPolicy(id, {policy});",
        f'''        vm.prank(B);
        (bool old{policy}, bytes memory reply{policy}) =
            address(core).call(abi.encodeWithSignature("setForfeitPolicy(uint256,uint8)", id, uint8({policy})));
        assertFalse(old{policy});
        assertEq(reply{policy}.length, 0);
        assertEq(core.termsHash(id), h);
        _deny(B);
        core.setBurn(id, {stale});''',
    )


def flow(text):
    text = select_burn(text, " " * 8, 2)
    text = deny_old_and_stale(text, 2, "current")
    # After acceptance a fresh buyer request now succeeds exactly once.
    text = replace(text, "        core.setBurn(id, current);", """        core.setBurn(id, current);
        vm.prank(B);
        core.setBurn(id, h);
        assertEq(core.getOrder(id).forfeitPolicy, 2);
        bytes32 afterBurn = core.termsHash(id);
        _deny(B);
        core.setBurn(id, afterBurn);
        assertEq(core.termsHash(id), afterBurn);""")
    for asset, leg, amount in (("price", "false", 1025), ("bond", "true", 17)):
        text = replace(
            text,
            f"        assertEq(core.lockedForfeitBalance({asset}), {amount});",
            f"""        assertEq(core.sentBurn(id, {asset}, {leg}), {amount});
        assertEq(core.pendingBurn(id, {asset}, {leg}), 0);
        assertEq(MockERC20({asset}).balanceOf(core.BURN_SINK()), {amount});
        assertEq(MockERC20({asset}).balanceOf(address(core)), 0);""",
        )
    return text


def governance(text):
    text = select_burn(text, " " * 12, 1)
    for policy in (0, 3):
        text = deny_old_and_stale(text, policy, f"bytes32(uint256({policy}))")
    text = text.replace("lockFunds", "burnFunds")
    text = replace(
        text,
        "        assertEq(core.lockedForfeitBalance(ETH), 13);",
        """        assertEq(core.sentBurn(2, ETH, true), 13);
        assertEq(core.pendingBurn(2, ETH, true), 0);
        assertEq(core.BURN_SINK().balance, 13);""",
        2,
    )
    for old, count in ((29, 2), (18, 1)):
        text = replace(
            text,
            f"        assertEq(address(core).balance, {old});",
            f"""        assertEq(address(core).balance, {old - 13});
        assertEq(address(core).balance + core.BURN_SINK().balance, {old});""",
            count,
        )
    return text


def build(name, pin, expected):
    raw = (ROOT / "TESTS" / "issue33" / (name + ".t.sol")).read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"unexpected TEST v33 source: {name}")
    original = raw.decode("utf-8")
    text = replace(original, "TESTNESP33 as Core", "TESTNESP36 as Core")
    text = replace(text, "issue33/TESTNESP33.sol", "issue36/TESTNESP36.sol")
    text = text.replace("../../CONTRACTS/", "CONTRACTS/")
    text = re.sub(r"\bTEST([A-Za-z]+)33\b", r"TESTReplay\g<1>36", text)
    text = flow(text) if name == "TESTFlow33" else governance(text)
    before = TESTS.findall(original)
    if len(before) != expected or TESTS.findall(text) != before:
        raise ValueError(f"test inventory changed: {name}")
    if "core.setForfeitPolicy" in text or "lockedForfeitBalance" in text or "TESTNESP33" in text:
        raise ValueError("unexpected v33 call")
    return text.encode("utf-8")


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: TESTReplay36.py NEW_DIRECTORY")
    outputs = {
        f"TESTReplay{name[4:-2]}36.t.sol": build(name, pin, count)
        for name, (pin, count) in ORIGINALS.items()
    }
    target = Path(sys.argv[1])
    target.mkdir(mode=0o700, exist_ok=False)
    for filename, content in outputs.items():
        with (target / filename).open("xb") as stream:
            stream.write(content)
        print("TEST v36 replay", filename, len(TESTS.findall(content.decode("utf-8"))), sha256(content).hexdigest())


if __name__ == "__main__":
    main()
