// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import { TESTRules33 as Rules } from "../../../CONTRACTS/issue33/TESTRules33.sol";

/// Pure kernel only. Bind every input row, permission bit and allowed output to TESTMatrix33.py.
contract TESTMatrix33 {
    function _check(
        uint8 stage,
        uint256 instant,
        uint8 phase,
        uint8 makers,
        uint256 start,
        uint256 stop,
        bytes32 expected
    )
        private
        pure
    {
        require(Rules.phaseAt(stage, instant, 100, 10) == phase, "TEST phase mismatch");
        bytes32 h;
        for (uint8 role; role < 3; ++role) {
            for (uint8 kind; kind < makers; ++kind) {
                for (uint256 code = start; code < stop; ++code) {
                    h = _row(h, phase, role, makers == 1 ? 2 : kind, code);
                }
            }
        }
        require(h == expected, "TEST permission or output mismatch");
    }

    function _row(bytes32 h, uint8 phase, uint8 role, uint8 maker, uint256 code) private pure returns (bytes32) {
        Rules.Input memory i;
        i.phase = phase;
        i.actor = role;
        i.maker = maker;
        i.matches = (code & 1) != 0;
        i.paused = (code & 2) != 0;
        if (code < 64) {
            i.q = (code >> 2) & 3;
            if (i.q == 3) i.q = 20;
            i.e = code >> 4;
            if (i.e == 3) i.e = 100;
            i.x = i.e * 3 / 5;
            i.y = i.q / 4;
            i.amount = 1;
            i.bps = 250;
        } else {
            (i.e, i.q, i.amount, i.x, i.y, i.bps) = _edge((code - 64) / 4);
        }
        h = sha256(abi.encode(h, i));
        uint256 mask;
        for (uint8 action; action < 25; ++action) {
            i.action = action;
            if (Rules.permitted(i)) {
                mask |= uint256(1) << action;
                h = sha256(abi.encode(h, action, Rules.applyRule(i)));
            }
        }
        return sha256(abi.encode(h, mask));
    }

    // Generated from the two permission models. Regenerate with TESTMatrix33.py --write.
    function _edge(uint256 n) private pure returns (uint256, uint256, uint256, uint256, uint256, uint16) {
        uint256 m = type(uint256).max;
        if (n == 0) return (100, 20, 0, 0, 0, 10);
        if (n == 1) return (100, 20, 100, 100, 20, 0);
        if (n == 2) return (100, 20, 20, 101, 0, 10);
        if (n == 3) return (100, 20, 101, 0, 21, 10_000);
        if (n == 4) return (100_000, 20_000, 21, 60_000, 5000, 10);
        if (n == 5) return (m, m, 1, m, m, 10_000);
        if (n == 6) return (m - 1, m, 1, m - 1, 0, 9999);
        if (n == 7) return (m, m - 1, 1, 0, m - 1, 250);
        if (n == 8) return (0, 0, m, 0, 0, 10);
        if (n == 9) return (m, m, m, 1, 1, 10);
        revert("TEST bad case");
    }

    function testTESTMatrix33_I() public pure {
        _check(0, 99, 0, 1, 0, 64, 0x0010e8b39787ee593556801e5db4880ce46c7a0bfdb8c165c5c16c8dd228f126);
    }

    function testTESTMatrix33_X() public pure {
        _check(1, 99, 1, 3, 0, 64, 0xe6dac3b1f5c0bdb0f29d84ab67de5ba35a935d6eb0527ebfd3709db590563b17);
    }

    function testTESTMatrix33_XAt() public pure {
        _check(1, 100, 9, 3, 0, 64, 0x729be092721f0d9c7741bf05957e46a4ae38e684d35501fb163c36a5bbbf82a7);
    }

    function testTESTMatrix33_XAfter() public pure {
        _check(1, 101, 9, 3, 0, 64, 0x729be092721f0d9c7741bf05957e46a4ae38e684d35501fb163c36a5bbbf82a7);
    }

    function testTESTMatrix33_Y() public pure {
        _check(1, 109, 9, 3, 0, 64, 0x729be092721f0d9c7741bf05957e46a4ae38e684d35501fb163c36a5bbbf82a7);
    }

    function testTESTMatrix33_HAt() public pure {
        _check(1, 110, 10, 3, 0, 64, 0xee6ff22c715654c0dbf2a7f6c64b5d45250c4a50da91ce6ef857490fbb8157cd);
    }

    function testTESTMatrix33_HAfter() public pure {
        _check(1, 111, 10, 3, 0, 64, 0xee6ff22c715654c0dbf2a7f6c64b5d45250c4a50da91ce6ef857490fbb8157cd);
    }

    function testTESTMatrix33_V() public pure {
        _check(2, 99, 2, 3, 0, 64, 0x99bff2a7c4581145e9c92ddeebb9c24567df35dec193970fefc52063af26ef14);
    }

    function testTESTMatrix33_VAt() public pure {
        _check(2, 100, 11, 3, 0, 64, 0x0ae4828607901d6fec0c9970eca3e4b194a3e84f763c5f08ee47dfd6f7ab61d3);
    }

    function testTESTMatrix33_VAfter() public pure {
        _check(2, 101, 11, 3, 0, 64, 0x0ae4828607901d6fec0c9970eca3e4b194a3e84f763c5f08ee47dfd6f7ab61d3);
    }

    function testTESTMatrix33_D() public pure {
        _check(3, 99, 3, 3, 0, 64, 0x8b024a4e0a00244f6a389b936c6f7ab3c9d0eaaba766de323ab871f4c868427a);
    }

    function testTESTMatrix33_DAt() public pure {
        _check(3, 100, 12, 3, 0, 64, 0x3688c1d9f6d237114ac4952ca43cd4bed09ec01022e8da3e08fc998e672e1afc);
    }

    function testTESTMatrix33_DAfter() public pure {
        _check(3, 101, 12, 3, 0, 64, 0x3688c1d9f6d237114ac4952ca43cd4bed09ec01022e8da3e08fc998e672e1afc);
    }

    function testTESTMatrix33_C() public pure {
        _check(6, 101, 6, 1, 0, 4, 0x7fe4513ce50912ecb872767bae31b28988110c2c6c9673a4704d29cf8349eac0);
    }

    function testTESTMatrix33_L() public pure {
        _check(4, 101, 4, 1, 0, 4, 0x563fc359d8e87af0522b4409e667d9150d42daeef9ad405455ed4eadf5fc554a);
    }

    function testTESTMatrix33_F() public pure {
        _check(5, 101, 5, 1, 0, 4, 0x5c901350e3cba7eea52f99a294a22ef067e130cea84685ae1213d08248231bc9);
    }

    function testTESTMatrix33_M() public pure {
        _check(8, 101, 8, 1, 0, 4, 0x7775f59415816d466afbaf77571cf8d1c4276cd45064107c29b126e405adf220);
    }

    function testTESTMatrix33_edgeX() public pure {
        _check(1, 99, 1, 3, 64, 104, 0x6c3d5dc2976ede1e0c9a519ea6d85ce4f5ba17a4f7565b416dff156d957e74cc);
    }

    function testTESTMatrix33_edgeI() public pure {
        _check(0, 99, 0, 1, 64, 104, 0x5bba53b7658372044cb1b0c64b68ea9b4f9356fce4ee4d84ec164a7c121c6403);
    }

    function testTESTMatrix33_goneW() public pure {
        _check(7, 99, 7, 3, 0, 64, 0xbe677f629edce9a47092f8167db1154289a0d930034ae371dff0f14700f86fd3);
    }

    function testTESTMatrix33_goneWAt() public pure {
        _check(7, 100, 7, 3, 0, 64, 0xbe677f629edce9a47092f8167db1154289a0d930034ae371dff0f14700f86fd3);
    }
}
