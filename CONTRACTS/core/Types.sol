// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

enum OrderState {
    Initialized,
    Executing,
    Reviewing,
    Disputing,
    Settled,
    Forfeited,
    Cancelled
}

enum BalanceKind {
    Payout,
    Refund,
    Fee
}

/// WP §2.6: where a timeoutForfeit sends the escrow. Creation stores Donate and setForfeitPolicy
/// rejects Default, so an issued order holds Donate or Lock; only an unknown order reads Default (0).
enum ForfeitPolicy {
    Default,
    Donate,
    Lock
}

enum SettleActor {
    Client,
    Timeout,
    Contractor
}

struct Order {
    address client;
    address contractor;
    address tokenAddr;
    OrderState state;
    uint48 dueSec;
    uint48 revSec;
    uint256 escrow;
    uint48 startTime;
    uint48 readyAt;
    uint48 disputeStart;
    uint48 disSec;
    address feeRecipient;
    uint16 feeBps;
    ForfeitPolicy forfeitPolicy; // appended last: getOrder keeps its first 13 fields; fits the feeRecipient slot
}

