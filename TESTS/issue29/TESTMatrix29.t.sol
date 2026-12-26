// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {TESTRules29 as Rules} from "../../CONTRACTS/issue29/TESTRules29.sol";

/// TEST local EVM checks of phaseAt, permitted and all ten applyRule fields.
/// Verify frozen domains and digests with python3 -IB TESTS/issue29/TESTMatrix29.py.
/// No storage, asset collection, event or clock-write assertions belong to this pure kernel.
contract TESTMatrix29 {
    function _row(bytes32 digest, uint8 phase, uint8 role, uint256 code) private pure returns (bytes32) {
        Rules.Input memory i;
        i.phase = phase;
        // The low bits encode matches, seller assigned, paused and grant, in that order.
        i.actor = role == 1 && (code & 2) == 0 ? 2 : role;
        i.matches = (code & 1) != 0;
        i.paused = (code & 4) != 0;
        i.grant = (code & 8) != 0;
        i.q = (code >> 4) & 3;
        if (i.q == 3) i.q = 20;
        i.e = code >> 6;
        if (i.e == 3) i.e = 100;
        i.bps = 250;

        uint256 allowed;
        for (uint8 action; action < 20; ++action) {
            i.action = action;
            i.amount = 0;
            if (action == 0 || action == 8) i.amount = 20;
            if (action == 9 && i.e > 0) i.amount = i.e - 1;
            if (action == 16) i.amount = 1;
            if (action == 17) i.amount = i.q;

            if (Rules.permitted(i)) {
                allowed |= uint256(1) << action;
                Rules.Output memory out = Rules.applyRule(i);
                digest = sha256(abi.encode(digest, i, out));
            }
        }
        // Each of the 20 bits records a decision, including rejections.
        return sha256(abi.encode(digest, role, code, phase, allowed));
    }

    function _check(uint8 stage, uint256 time, uint256 cells, uint256 domain, bytes32 expected) private pure {
        uint8 phase = Rules.phaseAt(stage, time, 100, 10);
        uint256 count;
        bytes32 digest;
        for (uint8 role; role < 3; ++role) {
            for (uint256 code; code < 256; ++code) {
                if ((domain & (uint256(1) << code)) == 0) continue;
                digest = _row(digest, phase, role, code);
                count += 20;
            }
        }
        require(count == cells, "TESTMatrix29 domain size");
        require(digest == expected, "TESTMatrix29 oracle mismatch");
    }

    // Frozen vectors from TESTMatrix29.py --emit, in the independent oracle's sample order.
    function testTESTMatrix29_I() public pure {
        _check(0, 99, 7680,
            0x00ff00ff00ff00ff00ff00ff00ff00ff00ff00ff00ff00ff00ff00ff00ff00ff,
            0x09ab36c916bd5d1821da45d20d60e9454a4bcee8e4c699e233be22bd705ad5be);
    }

    function testTESTMatrix29_X() public pure {
        _check(1, 99, 6720,
            0xcccccccccccccccccccccccccccccccccccccccccccccccc00cc00cc00cc00cc,
            0x22116ff1bfbd55d703a3174b4ce5486abc2eceed694955e07d3f03818050a013);
    }

    function testTESTMatrix29_XAt() public pure {
        _check(1, 100, 3840,
            0x00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc,
            0xf321f34264971bcaa861f189b7d7afd740fa7472b8fc697c0b38f504acef4f3d);
    }

    function testTESTMatrix29_Y() public pure {
        _check(1, 109, 3840,
            0x00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc,
            0xf321f34264971bcaa861f189b7d7afd740fa7472b8fc697c0b38f504acef4f3d);
    }

    function testTESTMatrix29_HAt() public pure {
        _check(1, 110, 3840,
            0x00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc,
            0xc83a7d8149fdfd14a5b25db238b6ee6dbf1ef4c96953d1f87f88342f3417b0c0);
    }

    function testTESTMatrix29_HAfter() public pure {
        _check(1, 111, 3840,
            0x00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc,
            0xc83a7d8149fdfd14a5b25db238b6ee6dbf1ef4c96953d1f87f88342f3417b0c0);
    }

    function testTESTMatrix29_V() public pure {
        _check(2, 99, 6720,
            0xcccccccccccccccccccccccccccccccccccccccccccccccc00cc00cc00cc00cc,
            0xd0a3a05d3250ba273873b099f7d37ad309a8278ad6a4132d6959893b59504ac1);
    }

    function testTESTMatrix29_VAt() public pure {
        _check(2, 100, 3840,
            0x00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc,
            0xb6f28568dc42f372a9f742934972d7cef0712b71a163c1998fd279396c03d28d);
    }

    function testTESTMatrix29_VAfter() public pure {
        _check(2, 101, 3840,
            0x00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc,
            0xb6f28568dc42f372a9f742934972d7cef0712b71a163c1998fd279396c03d28d);
    }

    function testTESTMatrix29_D() public pure {
        _check(3, 99, 6720,
            0xcccccccccccccccccccccccccccccccccccccccccccccccc00cc00cc00cc00cc,
            0xa09306326e23c42676e3d16e8c2cf7d33e2dd3610c883c968c320534dea81e19);
    }

    function testTESTMatrix29_DAt() public pure {
        _check(3, 100, 3840,
            0x00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc,
            0x54b0ca648690a4f09ff9549bded076fcc111709691eade345d5c70b722f4d9f4);
    }

    function testTESTMatrix29_DAfter() public pure {
        _check(3, 101, 3840,
            0x00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc00cc,
            0x54b0ca648690a4f09ff9549bded076fcc111709691eade345d5c70b722f4d9f4);
    }

    function testTESTMatrix29_W() public pure {
        _check(7, 99, 720,
            0x00000000000000000000000000000000000000000000000000cc00cc00cc0000,
            0xe0b0a8a955b6e7ddd2ee0afafc85df64e92242d46941716e78d4975ba7cdc2cd);
    }

    function testTESTMatrix29_WAt() public pure {
        _check(7, 100, 720,
            0x00000000000000000000000000000000000000000000000000cc00cc00cc0000,
            0xc67d60a21cab1c5e7f89473be63920861699ccd46dbd285b188b0b327cbc7b0a);
    }

    function testTESTMatrix29_WAfter() public pure {
        _check(7, 101, 720,
            0x00000000000000000000000000000000000000000000000000cc00cc00cc0000,
            0xc67d60a21cab1c5e7f89473be63920861699ccd46dbd285b188b0b327cbc7b0a);
    }

    function testTESTMatrix29_C() public pure {
        _check(6, 101, 480,
            0x00000000000000000000000000000000000000000000000000000000000000ff,
            0x35592d444cf2ef9214dedb27218c0b3362f3a89f94f90e6b35d999bbf552ddc2);
    }

    function testTESTMatrix29_L() public pure {
        _check(4, 101, 480,
            0x00000000000000000000000000000000000000000000000000000000000000ff,
            0x6319f1b96d6c12941f145fe55bfe0473488c2eda734571af37e3750d114eab39);
    }

    function testTESTMatrix29_F() public pure {
        _check(5, 101, 480,
            0x00000000000000000000000000000000000000000000000000000000000000ff,
            0x08f86b5d010d85c2c55b411582ce89f2ee33fbadde1f7b29423b26f3498d5755);
    }

    function testTESTMatrix29_M() public pure {
        _check(8, 101, 480,
            0x00000000000000000000000000000000000000000000000000000000000000ff,
            0x4586c6507c22a311afafa3c06397a8a094446d7e63eda427fa0005ac97470899);
    }
}
