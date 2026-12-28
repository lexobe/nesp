// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

/// TEST Decision kernel for new orders only. See SPEC/zh/issue33.md.
library TESTRules33 {
    struct Input {
        uint8 phase;
        uint8 actor; // buyer 0, designated seller 1, other 2
        uint8 action;
        uint8 maker; // buyer 0, seller 1, absent 2
        uint256 e;
        uint256 q; // quote in I, held elsewhere
        uint256 amount;
        uint256 x;
        uint256 y;
        bool paused;
        bool matches;
        uint16 bps;
    }

    struct Output {
        uint8 stage;
        uint256 e;
        uint256 q;
        uint256 refund;
        uint256 payout;
        uint256 fee;
        uint256 releaseQ;
        uint256 compensation;
        uint256 forfeitE;
        uint256 forfeitQ;
    }

    function phaseAt(uint8 stage, uint256 now_, uint256 deadline, uint256 g) internal pure returns (uint8) {
        if (now_ < deadline) return stage;
        if (stage == 1) return now_ - deadline < g ? 9 : 10;
        if (stage == 2) return 11;
        if (stage == 3) return 12;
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
        if (p == 9) return buyer && i.matches && (a == 12 || a == 24);
        if (p == 0) {
            if (a == 0) return !i.paused && i.amount > 0 && i.e <= type(uint256).max - i.amount;
            if (a == 1 || a == 2) return buyer;
            if (a == 3) return seller && i.matches && (!i.paused || i.q == 0);
            return a == 11 && (buyer || seller) && i.matches;
        }
        if (p > 3 || (!buyer && !seller)) return false;
        if (a == 4) return buyer && p == 1;
        if (a == 5) return seller && p <= 2;
        if (a == 6) return seller && p == 1;
        if (a == 7) return buyer && p == 2;
        if (!i.matches) return false;
        if (a == 8) return buyer && !i.paused && i.amount > 0 && i.e <= type(uint256).max - i.amount;
        if (a == 9) return seller && i.amount > 0 && i.amount <= i.e;
        if (a == 12) return buyer;
        if (a == 16) return buyer && i.amount > 0 && i.amount <= i.q;
        if (a == 20) return seller && !i.paused && i.amount > 0 && i.q <= type(uint256).max - i.amount;
        if (a == 21) return i.x <= i.e && i.y <= i.q;
        if (a == 22) return i.maker < 2 && i.maker != i.actor && i.x <= i.e && i.y <= i.q;
        return a == 23 && i.maker == i.actor;
    }

    /// Precondition: permitted and validated fee terms. Terminal results start with zero balances.
    function applyRule(Input memory i) internal pure returns (Output memory o) {
        uint8 a = i.action;
        if (a == 12 || a == 14 || a == 22) {
            o.stage = 4;
            uint256 gross = a == 22 ? i.x : i.e;
            o.compensation = a == 22 ? i.y : 0;
            o.fee = gross / 10_000 * i.bps + gross % 10_000 * i.bps / 10_000;
            o.refund = i.e - gross;
            o.payout = gross - o.fee;
            o.releaseQ = i.q - o.compensation;
        } else if (a == 11) {
            o.stage = 6;
            o.refund = i.e;
        } else if (a == 15) {
            o.stage = 5;
            o.forfeitE = i.e;
            o.forfeitQ = i.q;
        } else if (a == 18 || a == 24) {
            o.stage = 8;
            o.refund = i.e;
            o.forfeitQ = i.q;
        } else {
            o.stage = i.phase;
            o.e = i.e;
            if (i.phase != 0) o.q = i.q;
            if (a == 0 || a == 8) {
                o.e += i.amount;
            } else if (a == 3) {
                o.stage = 1;
                o.q = i.q;
            } else if (a == 6) {
                o.stage = 2;
            } else if (a == 7) {
                o.stage = 3;
            } else if (a == 9) {
                o.e -= i.amount;
                o.refund = i.amount;
            } else if (a == 16) {
                o.q -= i.amount;
                o.releaseQ = i.amount;
            } else if (a == 20) {
                o.q += i.amount;
            }
        }
    }
}
