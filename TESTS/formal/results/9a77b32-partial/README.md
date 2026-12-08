# Partial ledger run at 9a77b32 (issue #8, interrupted by issue #9)

Applies only to the model and spec at `9a77b32` (the escrow ledger with the donation pool and the lock, before the
on-behalf entries were removed). It is kept as history and does not count toward the final results in `../e42a957/`.

- Date: 2026-12-08. solc 0.8.31, z3 4.13.3 through `TESTS/formal/z3shim`, 120 s per query, host shared with other work.
- `SpecLedgerCreateOrder.log`: 6 proved, 2 unknown (the P5 pool asserts), 0 counterexamples.
- `SpecLedgerTimeoutForfeit.log`: 7 proved, 2 unknown, 0 counterexamples.
- `SpecLedgerWithdrawDonation.log`: 11 proved, 0 unknown, 0 counterexamples.
- `SpecLedgerCreateOrderFor.log`: empty. The run was stopped when issue #9 retired the entry.
- `bmc/`: a BMC attempt on `SpecLedgerTimeoutForfeit` that ended in `std::bad_alloc` after 20 min at 3.4 GB resident
  (see the BMC notes in `../../README.md`), and an empty log for `SpecLedgerCreateOrder`, whose BMC attempt was not run.
- `runner.out`: the runner output of the first contract. Paths in it point to a scratch directory that no longer exists.
