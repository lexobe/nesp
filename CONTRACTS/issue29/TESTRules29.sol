// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

/// TEST local candidate. Stored phases 0..8: I X V D L F C W M.
/// Derived phases 9..13: buyer choice, missed, review due, dispute due, release due.
/// Action numbers follow SPEC/zh/issue29.md. Caller maps roles and checks external inputs.
library TESTRules29 {
    struct Input {
        uint8 phase;
        uint8 actor; // buyer 0, current nonzero contractor 1, other 2
        uint8 action;
        uint256 e;
        uint256 q; // quote in I, remaining held amount elsewhere
        uint256 amount; // received delta, new price, or bond release
        bool grant;
        bool paused;
        bool matches;
        uint16 bps; // effective fee rate: zero for no recipient
    }

    struct Output {
        uint8 stage;
        bool grant;
        uint256 e;
        uint256 q;
        uint256 refund;
        uint256 payout;
        uint256 fee;
        uint256 releaseQ;
        uint256 forfeitE;
        uint256 forfeitQ;
    }

    function phaseAt(uint8 stage, uint256 now_, uint256 deadline, uint256 g) internal pure returns (uint8) {
        if (now_ < deadline) return stage;
        if (stage == 1) {
            if (now_ - deadline < g) return 9;
            return 10;
        }
        if (stage == 2) return 11;
        if (stage == 3) return 12;
        if (stage == 7) return 13;
        return stage;
    }

    function permitted(Input memory i) internal pure returns (bool) {
        uint8 p = i.phase;
        uint8 a = i.action;
        bool buyer = i.actor == 0;
        bool seller = i.actor == 1;
        if (p == 10) return a == 18;
        if (p == 11) return a == 14;
        if (p == 12) return a == 15;
        if (p == 13) return a == 19;
        if (p == 9) return buyer && i.matches && (a == 11 || a == 12);
        if (p == 0) {
            if (a == 0) return !i.paused && i.amount > 0 && i.e <= type(uint256).max - i.amount;
            if (a == 1 || a == 2) return buyer;
            if (a == 3) return seller && i.matches && (!i.paused || i.q == 0);
            if (a == 11) return (buyer || seller) && i.matches;
            return false;
        }
        bool live = p >= 1 && p <= 3;
        if (live || p == 7) {
            if (a == 16) return buyer && i.matches && i.amount > 0 && i.amount < i.q;
            if (a == 17) return buyer && i.matches && i.amount > 0 && i.amount == i.q;
        }
        if (!live) return false;
        if (a == 4) return buyer && p == 1;
        if (a == 5) return seller && (p == 1 || p == 2);
        if (a == 6) return seller && p == 1;
        if (a == 7) return buyer && p == 2;
        if (!i.matches) return false;
        if (a == 8) return buyer && !i.paused && i.amount > 0 && i.e <= type(uint256).max - i.amount;
        if (a == 9) return seller && i.amount > 0 && i.amount < i.e;
        if (a == 10) return seller && i.amount == 0 && i.e > 0;
        if (a == 11) return seller;
        if (a == 12) return buyer;
        if (a == 13) return seller && i.grant;
        return false;
    }

    /// Preconditions: permitted(i), bps <= 10_000. I has no active grant.
    function applyRule(Input memory i) internal pure returns (Output memory o) {
        uint8 a = i.action;
        if (a == 12 || a == 13 || a == 14) {
            o.stage = 4;
            o.fee = (i.e / 10000) * i.bps + (i.e % 10000) * i.bps / 10000;
            o.payout = i.e - o.fee;
            o.releaseQ = i.q;
        } else if (a == 15) {
            o.stage = 5;
            o.forfeitE = i.e;
            o.forfeitQ = i.q;
        } else if (a == 18 || (a == 11 && i.phase == 9)) {
            o.stage = 8;
            o.refund = i.e;
            o.forfeitQ = i.q;
        } else if (a == 19 || (a == 17 && i.phase == 7)) {
            o.stage = 6;
            o.releaseQ = i.q;
        } else if (a == 10 || a == 11) {
            o.refund = i.e;
            if (i.phase != 0 && i.q > 0) {
                o.stage = 7;
                o.q = i.q;
            } else {
                o.stage = 6;
            }
        } else {
            o.stage = i.phase;
            o.e = i.e;
            if (i.phase != 0) o.q = i.q;
            if (i.phase >= 1 && i.phase <= 3) o.grant = i.grant;
            if (a == 0 || a == 8) {
                o.e = i.e + i.amount;
                o.grant = a == 8;
            } else if (a == 3) {
                o.stage = 1;
                o.q = i.q;
            } else if (a == 6) {
                o.stage = 2;
            } else if (a == 7) {
                o.stage = 3;
            } else if (a == 9) {
                o.e = i.amount;
                o.refund = i.e - i.amount;
                o.grant = false;
            } else if (a == 16 || a == 17) {
                o.q = i.q - i.amount;
                o.releaseQ = i.amount;
            }
        }
    }
}
