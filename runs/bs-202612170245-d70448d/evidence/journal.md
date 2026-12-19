# nespv run bs-202612170245-d70448d
attached to base-sepolia (chain 84532) via https://sepolia.base.org, core 0x17efa5cc7c4f41ee78248cf1160acc0c4b485b6c, build d70448d
[recover] 0 unrecorded transaction(s) since block 72768915: []
[001 rejector] outsider deployed TESTS/helpers/Fixtures.sol:EthRejectingCaller at 0xa854032f868f6240cbb808401a8d011074c8fd67
[002 skim] gov deployed TESTS/helpers/Fixtures.sol:SkimToken at 0x2b0bb637c292a982dda26da20009f4900f04c9a2
[003 probe] gov deployed TESTS/helpers/Fixtures.sol:ReentryProbeToken at 0xa60eb442d05d006d9f59450e82aabba125e08db3
[004 rejectv] gov deployed TESTS/helpers/Fixtures.sol:RejectAllValidator at 0x9c498664efd4e2c561a13094fa633fa8162b6108
[005 wallet] outsider deployed CONTRACTS/mocks/MockERC1271Wallet.sol:MockERC1271Wallet at 0xa226d5625d4dc2303faed32603c9b54cbb6e2bb1
[006 core2] gov deployed CONTRACTS/core/NESPCore.sol:NESPCore at 0x9e4e614cdbc752c3a44edda72f9ca303b3ae5dc2
[007 ctor-zero-governance] gov create REVERT ErrZeroAddress tx=0x926e86bfb0d9d95262ce4d7ffd400da2d84e94ab29fab0e9ee967b2694750138 block=72769635
  expected revert ErrZeroAddress: PASS
  mined and reverted in block 72769635: PASS
  not out of gas (573780 of 8000000): PASS
  evidence: 007-ctor-zero-governance.json
[008 client-approves-token] client approve ok tx=0x1e90fc34c1640123788b78ee8f5e36367867e43c720e15965459d80dad2f00d6 block=72769665 gas=46679
  Approval owner=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) spender=0x17efa5cc7c4f41ee78248cf1160acc0c4b485b6c(core) value=115792089237316195423570985008687907853269984665640564039457584007913129639935
  evidence: 008-client-approves-token.json
[009 skim-mint] gov mint ok tx=0x6b1e9a62d4be97c024db59a8c410b82fbc77f3ca503e02a48c29273ee71862e6 block=72769694 gas=70950
  Transfer from=0x0000000000000000000000000000000000000000(ETH/zero) to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) value=10000000000000000000
  evidence: 009-skim-mint.json
[010 skim-approve] client approve ok tx=0x5a691dcb35eee2d5bd19bc5cbc9501228f9e303c5ae0eff4fe5ebbe68841867f block=72769724 gas=46702
  Approval owner=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) spender=0x17efa5cc7c4f41ee78248cf1160acc0c4b485b6c(core) value=115792089237316195423570985008687907853269984665640564039457584007913129639935
  evidence: 010-skim-approve.json
[011 skim-plain] gov configure ok tx=0x85a50d419d9d4e5246e15597441e926aac78029c5716be58c34d1265d680ae32 block=72769754 gas=44482
  evidence: 011-skim-plain.json
[012 probe-mint] gov mint ok tx=0x805c83fa4873cb2346a74978643833944202990a07b287c1d4fc29444d2b3420 block=72769784 gas=68483
  Transfer from=0x0000000000000000000000000000000000000000(ETH/zero) to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) value=10000000000000000000
  evidence: 012-probe-mint.json
[013 probe-approve] client approve ok tx=0x2edbc8cdd3b1040af49f6b9812e0a798dae1ab8c875ca5c8458763d7af052b2a block=72769813 gas=46702
  Approval owner=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) spender=0x17efa5cc7c4f41ee78248cf1160acc0c4b485b6c(core) value=115792089237316195423570985008687907853269984665640564039457584007913129639935
  evidence: 013-probe-approve.json
[014 t1-create] client createAndDeposit ok tx=0x67c23173c1a451878b2ca1453bdf32ac2d334ec8f128ed2be25d6f12c1a6f61c block=72769842 gas=197686
  OrderCreated orderId=1 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=120 revSec=120 disSec=120 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=1 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=1 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 014-t1-create.json
[015 t1-accept] contractor acceptOrder ok tx=0x12afb0a7f0279cdc60170d7a8f6c8cc3f012ffb5cf8b2baf80ef0f756fcb3156 block=72769871 gas=40012
  Accepted orderId=1 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 015-t1-accept.json
[016 t1-client-cancel-before-due] client cancelOrder REVERT ErrInvalidState tx=0xa5dbe064ca835f416d707e1a66af7bf5e18c00655742af5390f2292ba5975611 block=72769899
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72769899: PASS
  not out of gas (33610 of 1500000): PASS
  evidence: 016-t1-client-cancel-before-due.json
[017 t1-outsider-cancel-executing] outsider cancelOrder REVERT ErrUnauthorized tx=0x528d08221a4784382a28e8b144b18b8a62cdbe8f633f4f18d76ea19e4053d7e7 block=72769928
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72769928: PASS
  not out of gas (33410 of 1500000): PASS
  evidence: 017-t1-outsider-cancel-executing.json
[018 t2-create] client createAndDeposit ok tx=0xf2ec52c5bc0636e9adcb8789e5733739de06be3311ca86e451c1ff1db4ecda6a block=72769958 gas=197686
  OrderCreated orderId=2 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=120 revSec=120 disSec=120 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=2 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=2 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 018-t2-create.json
[019 t2-accept] contractor acceptOrder ok tx=0xdf7d63cc52fa91418d428144a474e15fae7f1b7994ce745cca9ce9f801aad472 block=72769988 gas=40012
  Accepted orderId=2 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 019-t2-accept.json
[020 t3-create] client createAndDeposit ok tx=0x2eb29e58a1f381b9fe1f78d4eea5f9beda84d74659084304b9639b5f46b8bf99 block=72770017 gas=197686
  OrderCreated orderId=3 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=120 revSec=120 disSec=120 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=3 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=3 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 020-t3-create.json
[021 t3-accept] contractor acceptOrder ok tx=0x255ad356673027f825922cb06cd3a17580588056829d861f59cf6673e9f52cb3 block=72770046 gas=40012
  Accepted orderId=3 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 021-t3-accept.json
[022 t3-ready] contractor markReady ok tx=0x01d3fd5f80e0abefd6d884e761d8435af4fb2e9dbf5aec40898487853d560348 block=72770076 gas=38131
  ReadyMarked orderId=3 readyAt=1797475884
  events ReadyMarked (saw ReadyMarked): PASS
  evidence: 022-t3-ready.json
[023 t3-client-cancel-reviewing] client cancelOrder REVERT ErrUnauthorized tx=0x61fdb6434fe6052ee75dc1a276f28756a6a84826ce56d71c4ed7a248060ef88e block=72770104
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72770104: PASS
  not out of gas (36208 of 1500000): PASS
  evidence: 023-t3-client-cancel-reviewing.json
[024 t3-timeout-settle-early] outsider timeoutSettle REVERT ErrInvalidState tx=0x432895ee9c04e15e433d8517eb582da37f8790d3f493ad13761c144140e3e835 block=72770132
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72770132: PASS
  not out of gas (33223 of 1500000): PASS
  evidence: 024-t3-timeout-settle-early.json
[025 t4-create] client createAndDeposit ok tx=0xc8e5b880cb6e9a14a702219ebe90b571c9c02005dcc4ba3f8baa05b6ac331218 block=72770164 gas=197686
  OrderCreated orderId=4 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=120 revSec=120 disSec=120 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=4 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=4 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 025-t4-create.json
[026 t4-accept] contractor acceptOrder ok tx=0xca8c4e45cbc090e6642ad5381ac43c0aac26ddae387d46437d5564c00fbab1a6 block=72770195 gas=40012
  Accepted orderId=4 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 026-t4-accept.json
[027 t4-ready] contractor markReady ok tx=0xf69d91339f490f90668ff478d81719826dd2977ee4d4bc59e1a1fac9c4556b08 block=72770224 gas=38131
  ReadyMarked orderId=4 readyAt=1797475913
  events ReadyMarked (saw ReadyMarked): PASS
  evidence: 027-t4-ready.json
[028 t4-dispute] client raiseDispute ok tx=0xcfcabcb2c6cf1513cd8083cd84dd42297f28e5c55cb0655b76b454eacb7fd41f block=72770254 gas=40710
  DisputeRaised orderId=4 by=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events DisputeRaised (saw DisputeRaised): PASS
  evidence: 028-t4-dispute.json
[029 t4-forfeit-early] outsider timeoutForfeit REVERT ErrInvalidState tx=0xf00806c158b52e7a9272fd5c0573771e27c41c7d74c7ab6abaff0ef0ea4dcad4 block=72770282
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72770282: PASS
  not out of gas (31082 of 1500000): PASS
  evidence: 029-t4-forfeit-early.json
[030 t5-create] client createOrder ok tx=0x6aedf53bca19cefa6d8dbd80b6d8e0f6a79a46651b0a9b4fbe0a1278e1d95719 block=72770311 gas=171966
  OrderCreated orderId=5 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=120 revSec=120 disSec=120 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=5 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  evidence: 030-t5-create.json
[031 t5-accept-unfunded] contractor acceptOrder ok tx=0x1624e6c66509776ce039ffdd8075a5dc830dda5eb39887cab6ff13288e69e9ea block=72770342 gas=40012
  Accepted orderId=5 escrow=0
  events Accepted (saw Accepted): PASS
  evidence: 031-t5-accept-unfunded.json
[032 t5-ready] contractor markReady ok tx=0xed14f07ce37b9e5f11959d917c0ef2f44162bb8ba5a215489b89e34e436cf554 block=72770374 gas=38131
  ReadyMarked orderId=5 readyAt=1797475943
  events ReadyMarked (saw ReadyMarked): PASS
  evidence: 032-t5-ready.json
[033 t5-dispute] client raiseDispute ok tx=0xc68987738fd3ce1acf67faa8f8f951f835803f0f2f484c10c0ca25f8ddb7cca4 block=72770404 gas=40710
  DisputeRaised orderId=5 by=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events DisputeRaised (saw DisputeRaised): PASS
  evidence: 033-t5-dispute.json
[034 k1-create] client createAndDeposit ok tx=0x850d499722809c6bf0b02394aed616463300ae0c23ca0f17781e76a42dad7630 block=72770435 gas=197686
  OrderCreated orderId=6 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=120 revSec=120 disSec=120 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=6 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=6 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  expect ForfeitPolicySet.policy=1: PASS
  evidence: 034-k1-create.json
[035 k1-created-donate] order 6
  state        Initialized, want Initialized: PASS
  forfeitPolicy Donate, want Donate: PASS
[036 k1-set-lock-funded] client setForfeitPolicy ok tx=0xa2583d176174dc12173b3c1ed886c4c4fc7d70d88802036228c97795ec455406 block=72770479 gas=35098
  ForfeitPolicySet orderId=6 policy=2
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  expect ForfeitPolicySet.policy=2: PASS
  evidence: 036-k1-set-lock-funded.json
[037 k1-policy-before-accept] order 6
  state        Initialized, want Initialized: PASS
  escrow       1000000000000, want 1000000000000: PASS
  forfeitPolicy Lock, want Lock: PASS
[038 k1-accept] contractor acceptOrder ok tx=0xa2356e4f49a45814781a4fc1931a53ca749057b712fedf839f247d01c5baa0cf block=72770529 gas=40012
  Accepted orderId=6 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 038-k1-accept.json
[039 k1-set-after-accept] client setForfeitPolicy REVERT ErrInvalidState tx=0x5805e002124f121847c1cef779ee32f1b2492df37d48ecf59779a02d209372fd block=72770557
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72770557: PASS
  not out of gas (29030 of 1500000): PASS
  evidence: 039-k1-set-after-accept.json
[040 k1-ready] contractor markReady ok tx=0x3d4950e9649304831bb92976751ef4f306ec13a98b8054d863612f58be1fd923 block=72770587 gas=38131
  ReadyMarked orderId=6 readyAt=1797475986
  events ReadyMarked (saw ReadyMarked): PASS
  evidence: 040-k1-ready.json
[041 k1-dispute] client raiseDispute ok tx=0x2d58f671f2ed45c8d9dcc7527a266bc3a72220809ba676688ff211e85c12e941 block=72770617 gas=40710
  DisputeRaised orderId=6 by=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events DisputeRaised (saw DisputeRaised): PASS
  evidence: 041-k1-dispute.json
[042 k1-set-disputing] client setForfeitPolicy REVERT ErrInvalidState tx=0xfdd21d32bee8b07d195b1b77c27163cabbc3e2a0b90713708075f4c9e7bfbbc4 block=72770646
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72770646: PASS
  not out of gas (29030 of 1500000): PASS
  evidence: 042-k1-set-disputing.json
[043 k2-create] client createAndDeposit ok tx=0x7496986b54821b8a53bbebb58bf9e236f40ddc48cfee1baa3cbf1c33f59551d8 block=72770676 gas=235514
  OrderCreated orderId=7 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0xe704eb055d6db3606ecc70de0a155330a3123e33(token) dueSec=120 revSec=120 disSec=120 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  Transfer from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) to=0x17efa5cc7c4f41ee78248cf1160acc0c4b485b6c(core) value=1000000000000000000
  EscrowDeposited orderId=7 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000000000 newEscrow=1000000000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=7 policy=1
  events OrderCreated,Transfer,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,Transfer,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 043-k2-create.json
[044 k2-set-lock] client setForfeitPolicy ok tx=0xe60074213bab13ef3e6d3552e6dd65dcb3559cbab282e730110a72a23523de7b block=72770706 gas=35098
  ForfeitPolicySet orderId=7 policy=2
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  expect ForfeitPolicySet.policy=2: PASS
  evidence: 044-k2-set-lock.json
[045 k2-accept] contractor acceptOrder ok tx=0xc5b306c9b1364dab846dcbefb6fa9cfa549dc9f12fa60613fdef7685c805e487 block=72770736 gas=40012
  Accepted orderId=7 escrow=1000000000000000000
  events Accepted (saw Accepted): PASS
  evidence: 045-k2-accept.json
[046 k2-ready] contractor markReady ok tx=0xe6f5ed3f05202e6fdf185e33c4ffef04aad50fbf4e55f0ba8857cd9683a5b504 block=72770767 gas=38131
  ReadyMarked orderId=7 readyAt=1797476022
  events ReadyMarked (saw ReadyMarked): PASS
  evidence: 046-k2-ready.json
[047 k2-dispute] client raiseDispute ok tx=0x423be5a1988705fb1f3ba80b2fadf30d1e8b058076d0ad2b2963b49a06727c81 block=72770796 gas=40710
  DisputeRaised orderId=7 by=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events DisputeRaised (saw DisputeRaised): PASS
  evidence: 047-k2-dispute.json
[048 k3-create] client createOrder ok tx=0x2014e596741b904cb3af52f1dd4dcbdb7e758f0f6536300047d39baf2b466007 block=72770827 gas=171954
  OrderCreated orderId=8 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=8 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  expect OrderCreated.client=client: PASS
  expect ForfeitPolicySet.policy=1: PASS
  evidence: 048-k3-create.json
[049 k3-set-lock] client setForfeitPolicy ok tx=0x49a9bd872d5fb11c69afa45973a7488fe254e66135daf2e5a209d359b22e16fa block=72770857 gas=35098
  ForfeitPolicySet orderId=8 policy=2
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  expect ForfeitPolicySet.policy=2: PASS
  evidence: 049-k3-set-lock.json
[050 k3-set-donate] client setForfeitPolicy ok tx=0x73a0fd739e97e22a29235cde150a4947346443714374d0ca6312a403b0342ccf block=72770887 gas=35098
  ForfeitPolicySet orderId=8 policy=1
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  expect ForfeitPolicySet.policy=1: PASS
  evidence: 050-k3-set-donate.json
[051 k3-set-lock-again] client setForfeitPolicy ok tx=0xa9dc5538492f7f1820e992995a6fdbe275376c8e05d80effa741eba4906f0a45 block=72770916 gas=35098
  ForfeitPolicySet orderId=8 policy=2
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  expect ForfeitPolicySet.policy=2: PASS
  evidence: 051-k3-set-lock-again.json
[052 k3-set-same-value] client setForfeitPolicy ok tx=0x72cbc91e2b16078371a8ad4d60b330e2e56924e7a562d9c89cfcb6c5cdee174e block=72770946 gas=32298
  ForfeitPolicySet orderId=8 policy=2
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  expect ForfeitPolicySet.policy=2: PASS
  evidence: 052-k3-set-same-value.json
[053 k3-contractor-sets] contractor setForfeitPolicy REVERT ErrUnauthorized tx=0x99264579da235f6597d13367ae148a4d5a63a6f4225bb02c14a0f3b597e0e5cb block=72770976
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72770976: PASS
  not out of gas (31170 of 1500000): PASS
  evidence: 053-k3-contractor-sets.json
[054 k3-outsider-sets] outsider setForfeitPolicy REVERT ErrUnauthorized tx=0x63bdbde4df0f73ab4172f50a834ce69d784d9818eed2f1407611497cc7c1dfae block=72771004
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72771004: PASS
  not out of gas (31170 of 1500000): PASS
  evidence: 054-k3-outsider-sets.json
[055 k3-governance-sets] gov setForfeitPolicy REVERT ErrUnauthorized tx=0xbdda3970d5663bdf6324061ea341cd7fdd3482cd2e608652a8634ea61bc8ed05 block=72771032
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72771032: PASS
  not out of gas (31170 of 1500000): PASS
  evidence: 055-k3-governance-sets.json
[056 k3-set-default] client setForfeitPolicy REVERT ErrInvalidState tx=0x14d2c40ed4beb430aeb67f3b70380bd2982ca774ee8a58343e31134823a2907d block=72771060
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72771060: PASS
  not out of gas (31206 of 1500000): PASS
  evidence: 056-k3-set-default.json
[057 set-policy-unknown-order] client setForfeitPolicy REVERT ErrUnauthorized tx=0xa53390de8946fc1b8cf146d264e2972780c64fbcf7a5b89a89c67301fc8acfa4 block=72771088
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72771088: PASS
  not out of gas (31194 of 1500000): PASS
  evidence: 057-set-policy-unknown-order.json
[058 k3-keeps-choice] order 8
  client       0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client), want client: PASS
  forfeitPolicy Lock, want Lock: PASS
[059 k3-client-cancel] client cancelOrder ok tx=0xa7554170e504ea65286a514e330c18dd90182f551b08d3896a1606a116ccb562 block=72771132 gas=38815
  Cancelled orderId=8 cancelledBy=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) previousState=Initialized refund=0 viaDecrease=False
  events Cancelled (saw Cancelled): PASS
  evidence: 059-k3-client-cancel.json
[060 k3-set-after-cancel] client setForfeitPolicy REVERT ErrInvalidState tx=0xe8679110464961a60e7147a4ec77bb48c6aa2c990f0299171798f1ac4753888b block=72771163
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72771163: PASS
  not out of gas (29030 of 1500000): PASS
  evidence: 060-k3-set-after-cancel.json
[061 k3-frozen-after-cancel] order 8
  state        Cancelled, want Cancelled: PASS
  forfeitPolicy Lock, want Lock: PASS
[062 t4-default-is-donate] order 4
  forfeitPolicy Donate, want Donate: PASS
[063 k5-create] client createAndDeposit ok tx=0xb5965cf83fbe4844d97d25d191031af667db3aabe2567aa9e6797e0a74d60fde block=72771220 gas=197686
  OrderCreated orderId=9 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=120 revSec=120 disSec=120 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=9 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=9 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 063-k5-create.json
[064 k5-set-lock] client setForfeitPolicy ok tx=0x9d84b548970aa23b31b7304a39b7f25ac02472875cf329e2f2e346bff5eef1e7 block=72771249 gas=35098
  ForfeitPolicySet orderId=9 policy=2
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  evidence: 064-k5-set-lock.json
[065 k5-contractor-reads-lock] order 9
  state        Initialized, want Initialized: PASS
  forfeitPolicy Lock, want Lock: PASS
[066 k5-client-sets-donate-first] client setForfeitPolicy ok tx=0xacea03e9a878a08e48ba08cec23370bad4cb1f12e5840f7efa5b9990413920c1 block=72771292 gas=35098
  ForfeitPolicySet orderId=9 policy=1
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  expect ForfeitPolicySet.policy=1: PASS
  evidence: 066-k5-client-sets-donate-first.json
[067 k5-accept-freezes-donate] contractor acceptOrder ok tx=0xcce8eb9a52d5f96a5038a0065df993c48ad341f7186290855c5a323abac07f86 block=72771322 gas=40012
  Accepted orderId=9 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 067-k5-accept-freezes-donate.json
[068 k5-frozen-donate] order 9
  state        Executing, want Executing: PASS
  forfeitPolicy Donate, want Donate: PASS
[069 k5-ready] contractor markReady ok tx=0x204c34353df7b6335c803d42d21622e37fb2d8df83b06a4619f5d8bd96373691 block=72771366 gas=38131
  ReadyMarked orderId=9 readyAt=1797476142
  events ReadyMarked (saw ReadyMarked): PASS
  evidence: 069-k5-ready.json
[070 k5-dispute] client raiseDispute ok tx=0x4284525ec1923a3897c880f6f4d6ae3470af3eb2c980ac773271c0d7ef015c8c block=72771395 gas=40710
  DisputeRaised orderId=9 by=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events DisputeRaised (saw DisputeRaised): PASS
  evidence: 070-k5-dispute.json
[071 s1-create] client createAndDeposit ok tx=0x51ff173bb2bad25abfe404dea4cef9639143b180cddd32515eeb99ec55175c0b block=72771425 gas=237971
  OrderCreated orderId=10 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x2b0bb637c292a982dda26da20009f4900f04c9a2(skim) dueSec=120 revSec=120 disSec=120 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  Transfer from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) to=0x17efa5cc7c4f41ee78248cf1160acc0c4b485b6c(core) value=1000000000000000000
  EscrowDeposited orderId=10 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000000000 newEscrow=1000000000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=10 policy=1
  evidence: 071-s1-create.json
[072 s1-accept] contractor acceptOrder ok tx=0xbfb9972d3064524350f6deae48c340bea7ab5ea4ea6eeda671b44930f194d991 block=72771456 gas=40012
  Accepted orderId=10 escrow=1000000000000000000
  events Accepted (saw Accepted): PASS
  evidence: 072-s1-accept.json
[073 s1-ready] contractor markReady ok tx=0x581e2454507498761d099319b2b23825c2a9b95d4939fadb09156a4d61e77b06 block=72771485 gas=38131
  ReadyMarked orderId=10 readyAt=1797476165
  events ReadyMarked (saw ReadyMarked): PASS
  evidence: 073-s1-ready.json
[074 s1-dispute] client raiseDispute ok tx=0x259ee5c7309ad9007d91050eabc6b6268ea5d1c1e1ee9b231fdce6048f6f0092 block=72771514 gas=40710
  DisputeRaised orderId=10 by=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events DisputeRaised (saw DisputeRaised): PASS
  evidence: 074-s1-dispute.json
[075 create-unassigned] client createOrder ok tx=0x77583fa30008aabc8da7f024dffd455c60a4f6f8c0f79ccc2566c753d4e45c51 block=72771547 gas=151814
  OrderCreated orderId=11 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x0000000000000000000000000000000000000000(ETH/zero) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=11 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  evidence: 075-create-unassigned.json
[076 create-unassigned-order] order 11
  contractor   0x0000000000000000000000000000000000000000(ETH/zero), want 0x0000000000000000000000000000000000000000: PASS
  escrow       0, want 0: PASS
  state        Initialized, want Initialized: PASS
[077 cancel-unassigned-empty] client cancelOrder ok tx=0xea6d8cc934e42c324f059f54a55c58e102057097d97a1f79a100e055d63bed21 block=72771591 gas=38815
  Cancelled orderId=11 cancelledBy=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) previousState=Initialized refund=0 viaDecrease=False
  events Cancelled (saw Cancelled): PASS
  evidence: 077-cancel-unassigned-empty.json
[078 create-self-dealing] client createOrder REVERT ErrSelfDealing tx=0x695e65ab40b21f4823743ef3f77a635bc43887fecebcadbcc346f36c95122082 block=72771619
  expected revert ErrSelfDealing: PASS
  mined and reverted in block 72771619: PASS
  not out of gas (25447 of 1500000): PASS
  evidence: 078-create-self-dealing.json
[079 create-fee-over-100pct] client createOrder REVERT ErrUnauthorized tx=0xbe072b93729e93592374fabc8452652074c1e97cb21f765dd89820ae2c03a20c block=72771648
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72771648: PASS
  not out of gas (25851 of 1500000): PASS
  evidence: 079-create-fee-over-100pct.json
[080 direct-eth-to-core] outsider - ok tx=0x0abc5c5b18b6782b39df5fe21f98e7dd29d5df6e86f7f94ea239056ccb6c0ec0 block=72771678 gas=21055
  evidence: 080-direct-eth-to-core.json
[081 u1-create] client createAndDeposit ok tx=0x07203c31d86d73638c6173391ea85918ad38c4b726434a30ac58cc0af31b6d0a block=72771707 gas=203402
  OrderCreated orderId=12 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0xf437675214dbbfd8ed937a6ed3231a914745e4f7(feeto) feeBps=250
  EscrowDeposited orderId=12 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=12 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 081-u1-create.json
[082 u1-accept] contractor acceptOrder ok tx=0xde9abc0d63934e14a0b7f36ad6957688fd6ba1b4e92e98d33e73aae76fb2f900 block=72771738 gas=40012
  Accepted orderId=12 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 082-u1-accept.json
[083 u1-outsider-approve] outsider settle REVERT ErrUnauthorized tx=0xec9c7f7f8e5b94c9a3953f4963025e50f10ddfb70d1048143aa9488138ac380b block=72771766
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72771766: PASS
  not out of gas (35926 of 1500000): PASS
  evidence: 083-u1-outsider-approve.json
[084 u1-approve-executing] client settle ok tx=0xcd8d4674421563120e4c13a54ef89b1ad9d3b8901ac28b5c29b9ac47d633d668 block=72771796 gas=91968
  BalanceCredited orderId=12 to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=975000000000 kind=Payout
  BalanceCredited orderId=12 to=0xf437675214dbbfd8ed937a6ed3231a914745e4f7(feeto) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=25000000000 kind=Fee
  Settled orderId=12 amountToSeller=1000000000000 escrow=1000000000000 actor=Client
  events BalanceCredited,BalanceCredited,Settled (saw BalanceCredited,BalanceCredited,Settled): PASS
  expect Settled.actor=Client: PASS
  evidence: 084-u1-approve-executing.json
[085 u1-fee-credited] withdrawableOf 0x0000000000000000000000000000000000000000 0xf437675214dBbFD8ed937A6eD3231a914745e4f7 = 25000000000 [2.5e10], want 25000000000: PASS
[086 u1-feeto-withdraw] feeto withdraw ok tx=0x05324cc9f1f83da080db6bd9956ebeaf03d28c919592029c5ccdb8b04404a6e6 block=72771840 gas=33160
  BalanceWithdrawn to=0xf437675214dbbfd8ed937a6ed3231a914745e4f7(feeto) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=25000000000
  events BalanceWithdrawn (saw BalanceWithdrawn): PASS
  evidence: 086-u1-feeto-withdraw.json
[087 u1-feeto-withdraw-again] feeto withdraw REVERT ErrZeroAmount tx=0xc3cbbda9321152c875fba8b1393dbc7cbc3c74bcaaa45986564d07a4bc349dcf block=72771868
  expected revert ErrZeroAmount: PASS
  mined and reverted in block 72771868: PASS
  not out of gas (28959 of 1500000): PASS
  evidence: 087-u1-feeto-withdraw-again.json
[088 u2-create] client createAndDeposit ok tx=0x1cf0af944825a3f057154709e6c5d837a27953c5a11647c77affff37115fe850 block=72771897 gas=218658
  OrderCreated orderId=13 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0xe704eb055d6db3606ecc70de0a155330a3123e33(token) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0xf437675214dbbfd8ed937a6ed3231a914745e4f7(feeto) feeBps=0
  Transfer from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) to=0x17efa5cc7c4f41ee78248cf1160acc0c4b485b6c(core) value=1000000000000000000
  EscrowDeposited orderId=13 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000000000 newEscrow=1000000000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=13 policy=1
  evidence: 088-u2-create.json
[089 u2-eth-into-token-order] client depositEscrow REVERT No ETH for ERC20 tx=0x89cdc1b21513d94d52f9458281c255ea0067af4dca5c9f92840863b8dfec20de block=72771926
  expected revert No ETH for ERC20: PASS
  mined and reverted in block 72771926: PASS
  not out of gas (33649 of 1500000): PASS
  evidence: 089-u2-eth-into-token-order.json
[090 u2-accept] contractor acceptOrder ok tx=0xd7a381138c3b3a41f56a6c98c2a7815c6729ec25b60dba0974b5f0527fd4569e block=72771956 gas=40012
  Accepted orderId=13 escrow=1000000000000000000
  events Accepted (saw Accepted): PASS
  evidence: 090-u2-accept.json
[091 u2-outsider-ready] outsider markReady REVERT ErrUnauthorized tx=0xf2cb4521b9d1d13771c5d564f4fda829426d3119b1938053c982d98084d73d12 block=72771984
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72771984: PASS
  not out of gas (33277 of 1500000): PASS
  evidence: 091-u2-outsider-ready.json
[092 u2-ready] contractor markReady ok tx=0x38e938b2ff639502c16220879ddbd17d3b4b58a04dc72a3eb6493e84462d7db7 block=72772014 gas=38131
  ReadyMarked orderId=13 readyAt=1797476271
  events ReadyMarked (saw ReadyMarked): PASS
  evidence: 092-u2-ready.json
[093 u2-approve-reviewing] client settle ok tx=0x25a0f9a426d735dc910ca22c896d19efd970a881b9cec569da531197d33d22c1 block=72772043 gas=70956
  BalanceCredited orderId=13 to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0xe704eb055d6db3606ecc70de0a155330a3123e33(token) amount=1000000000000000000 kind=Payout
  Settled orderId=13 amountToSeller=1000000000000000000 escrow=1000000000000000000 actor=Client
  events BalanceCredited,Settled (saw BalanceCredited,Settled): PASS
  evidence: 093-u2-approve-reviewing.json
[094 u2-contractor-withdraw-token] contractor withdraw ok tx=0x9abadd9837e323e6a5b25f2a93708abdf297c519bb4b27bc2f310570d6dc5418 block=72772073 gas=44166
  Transfer from=0x17efa5cc7c4f41ee78248cf1160acc0c4b485b6c(core) to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) value=1000000000000000000
  BalanceWithdrawn to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0xe704eb055d6db3606ecc70de0a155330a3123e33(token) amount=1000000000000000000
  evidence: 094-u2-contractor-withdraw-token.json
[095 u3-create] client createAndDeposit ok tx=0xf9db7959c790be2c81a950b80c4dfb4830346c11f5b271895c0d0bf4b26b496d block=72772103 gas=197674
  OrderCreated orderId=14 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=14 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=14 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 095-u3-create.json
[096 u3-eth-mismatch] client depositEscrow REVERT ETH mismatch tx=0x37d849e8f7cc905610fe55d8ee78b3956a02cff2bf3bd70305dcefd0388f4041 block=72772131
  expected revert ETH mismatch: PASS
  mined and reverted in block 72772131: PASS
  not out of gas (33627 of 1500000): PASS
  evidence: 096-u3-eth-mismatch.json
[097 u3-zero-deposit] client depositEscrow REVERT ErrZeroAmount tx=0x7f248e6efeb282dcd901aa9afedfd1fa6c1aeab0333d31d700af956b08178d36 block=72772160
  expected revert ErrZeroAmount: PASS
  mined and reverted in block 72772160: PASS
  not out of gas (33345 of 1500000): PASS
  evidence: 097-u3-zero-deposit.json
[098 deposit-unknown-order] client depositEscrow REVERT ErrOrderNotFound tx=0xcc8a340145c94821faeea4f13ba20d691379355a0b1a16adbb597c2db2eeb141 block=72772188
  expected revert ErrOrderNotFound: PASS
  mined and reverted in block 72772188: PASS
  not out of gas (33395 of 1500000): PASS
  evidence: 098-deposit-unknown-order.json
[099 u3-outsider-accept] outsider acceptOrder REVERT ErrUnauthorized tx=0x3f3bc8573064593ef410259c81a34e5fdc764eba83a974167b5ef9e5124998f3 block=72772217
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72772217: PASS
  not out of gas (31108 of 1500000): PASS
  evidence: 099-u3-outsider-accept.json
[100 u3-accept] contractor acceptOrder ok tx=0x1f208299abe3be6d08620b5bd65c347e0a4bf77d292c05eb0b96c7de960d6583 block=72772247 gas=40012
  Accepted orderId=14 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 100-u3-accept.json
[101 u3-accept-twice] contractor acceptOrder REVERT ErrInvalidState tx=0xf1bd5a7d4590d3348deb2327f9fc569aa0cdd3a483b0a65a7ac79e8049f17413 block=72772275
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72772275: PASS
  not out of gas (28807 of 1500000): PASS
  evidence: 101-u3-accept-twice.json
[102 u3-top-up] client depositEscrow ok tx=0x870574b3f4f3e5b38b457d5049a0fe1335cb8948fa1547e115ccdef24fe7e59d block=72772305 gas=65806
  EscrowDeposited orderId=14 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=2000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  AmountAdjusted orderId=14 actor=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) previousAmount=1000000000000 newAmount=2000000000000
  events EscrowDeposited,AmountAdjusted (saw EscrowDeposited,AmountAdjusted): PASS
  evidence: 102-u3-top-up.json
[103 u3-outsider-extend-due] outsider extendDue REVERT ErrUnauthorized tx=0xe31e9f31e594daacdd51bd8b8b1d60bf02af38dec3e743331520ff18cc8d8091 block=72772333
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72772333: PASS
  not out of gas (24052 of 1500000): PASS
  evidence: 103-u3-outsider-extend-due.json
[104 u3-extend-due-not-later] client extendDue REVERT ErrInvalidState tx=0x75419a2a1bc24007ad23ad2d2eccdf77fffed60e687bd1c7b524fbe4385aa368 block=72772362
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72772362: PASS
  not out of gas (29097 of 1500000): PASS
  evidence: 104-u3-extend-due-not-later.json
[105 u3-extend-due] client extendDue ok tx=0x37f069a515d771076452b1cca60607525f83d9d1a74fae01b3f25ab775e7e3b2 block=72772392 gas=34153
  DueExtended orderId=14 oldDueSec=86400 newDueSec=172800 actor=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events DueExtended (saw DueExtended): PASS
  evidence: 105-u3-extend-due.json
[106 u3-client-extend-review] client extendReview REVERT ErrUnauthorized tx=0x3600c0b88930c61930a3e26e2f8c0e678e0f728a8b73f06afd858ec991e4bbfd block=72772420
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72772420: PASS
  not out of gas (23992 of 1500000): PASS
  evidence: 106-u3-client-extend-review.json
[107 u3-extend-review-not-later] contractor extendReview REVERT ErrInvalidState tx=0x394e96fbd4cb289ac98e69cc334ecbdade6980bf8c82601b3b6c5b4ed5218398 block=72772449
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72772449: PASS
  not out of gas (31046 of 1500000): PASS
  evidence: 107-u3-extend-review-not-later.json
[108 u3-extend-review-executing] contractor extendReview ok tx=0xf6a1ae36d568f0a8dd41c51094b37f33e4d8de95882322792c6d93aecba9341a block=72772479 gas=36076
  ReviewExtended orderId=14 oldRevSec=86400 newRevSec=172800 actor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events ReviewExtended (saw ReviewExtended): PASS
  evidence: 108-u3-extend-review-executing.json
[109 u3-contractor-cancel-executing] contractor cancelOrder ok tx=0xd43eea9fffa709e36d79cfa6626bbb09c3b45e70422f4db45ab6c352eb223640 block=72772509 gas=62211
  BalanceCredited orderId=14 to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=2000000000000 kind=Refund
  Cancelled orderId=14 cancelledBy=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) previousState=Executing refund=2000000000000 viaDecrease=False
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  evidence: 109-u3-contractor-cancel-executing.json
[110 u3-deposit-cancelled] client depositEscrow REVERT ErrFrozen tx=0x598d06c994000795aaf6a9c7d2c4ab5711c29e25474ca1d09d1f8d6ec8fea28a block=72772538
  expected revert ErrFrozen: PASS
  mined and reverted in block 72772538: PASS
  not out of gas (29000 of 1500000): PASS
  evidence: 110-u3-deposit-cancelled.json
[111 u3-cancel-cancelled] client cancelOrder REVERT ErrInvalidState tx=0xafa648bef8162463a9bac5606828e484c0b4de27aafed1f13fae0cc853b376b1 block=72772567
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72772567: PASS
  not out of gas (29184 of 1500000): PASS
  evidence: 111-u3-cancel-cancelled.json
[112 u4-create] client createOrder ok tx=0x07fa2ad831df537335b1e48094fe947b2af992b73d71b70c9deabcb0f678d4f0 block=72772598 gas=171954
  OrderCreated orderId=15 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=15 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  evidence: 112-u4-create.json
[113 u4-ready-initialized] contractor markReady REVERT ErrInvalidState tx=0xacb30ad175eba6c96955cdd78b43b23911ed83b23cde409d9abde24644162a6f block=72772626
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72772626: PASS
  not out of gas (28787 of 1500000): PASS
  evidence: 113-u4-ready-initialized.json
[114 u4-approve-initialized] client settle REVERT ErrInvalidState tx=0xc01592a543534ffa36fc816ac24aba938bd46ac698953d38083c29f7a85cfc7c block=72772661
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72772661: PASS
  not out of gas (31850 of 1500000): PASS
  evidence: 114-u4-approve-initialized.json
[115 u4-dispute-initialized] client raiseDispute REVERT ErrInvalidState tx=0xfafb798dfeb4ef9ea37f0bf89804111265ad20986f79b86161cbc1f8d53bbb3d block=72772689
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72772689: PASS
  not out of gas (28808 of 1500000): PASS
  evidence: 115-u4-dispute-initialized.json
[116 u4-extend-due-initialized] client extendDue REVERT ErrInvalidState tx=0xde1258ed7aefb96128b280c7f5494ef1b36a063c64feea92a089004809c99855 block=72772718
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72772718: PASS
  not out of gas (26230 of 1500000): PASS
  evidence: 116-u4-extend-due-initialized.json
[117 u4-extend-review-initialized] contractor extendReview REVERT ErrInvalidState tx=0x08eb04aee24d6918eff7d30e628f8d13a280795f55aab97bd1980861638ca6bb block=72772746
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72772746: PASS
  not out of gas (26365 of 1500000): PASS
  evidence: 117-u4-extend-review-initialized.json
[118 u4-timeout-settle-initialized] outsider timeoutSettle REVERT ErrInvalidState tx=0xa1ced4c1979335f997cbc070f2f5c015d687a35813832393d76f9c5a51bdd4e6 block=72772775
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72772775: PASS
  not out of gas (28876 of 1500000): PASS
  evidence: 118-u4-timeout-settle-initialized.json
[119 u4-forfeit-initialized] outsider timeoutForfeit REVERT ErrInvalidState tx=0x116de15ceeea7c9bd97d71b87f0383eb5a83d88e036da377c1b56dce95f2cbb6 block=72772805
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72772805: PASS
  not out of gas (28830 of 1500000): PASS
  evidence: 119-u4-forfeit-initialized.json
[120 u4-outsider-cancel-initialized] outsider cancelOrder REVERT ErrUnauthorized tx=0xb38a56293c0cd24b2922c408d100920e3a6abd7f66ce703ad78d5bc92f1a183c block=72772832
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72772832: PASS
  not out of gas (33330 of 1500000): PASS
  evidence: 120-u4-outsider-cancel-initialized.json
[121 u4-contractor-cancel-unfunded] contractor cancelOrder ok tx=0xe058e7d81721f37c36327c6c39f073625cfb3309b13e2909974ec419390a8b74 block=72772863 gas=40952
  Cancelled orderId=15 cancelledBy=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) previousState=Initialized refund=0 viaDecrease=False
  events Cancelled (saw Cancelled): PASS
  evidence: 121-u4-contractor-cancel-unfunded.json
[122 u5-create] client createOrder ok tx=0x02b4459de547cd59c2a1fbac379dbb866ebbe5a53ade257649a1cb3f339b1bde block=72772893 gas=171954
  OrderCreated orderId=16 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=16 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  evidence: 122-u5-create.json
[123 u5-gift] outsider depositEscrow ok tx=0x8cde8a4f1c9d1ed36314d964fbf1035af6523c070b48346d7e34f89f5d8827e0 block=72772922 gas=55578
  EscrowDeposited orderId=16 from=0x96211b8c00003070da8740c280791774ec0caf7b(outsider) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  events EscrowDeposited (saw EscrowDeposited): PASS
  expect EscrowDeposited.from=outsider: PASS
  evidence: 123-u5-gift.json
[124 u5-gifter-cancel] outsider cancelOrder REVERT ErrUnauthorized tx=0x8f0b20332dbc6948e1893bf17b52e41c596bf9f4bf1105b1d667d1777257e708 block=72772950
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72772950: PASS
  not out of gas (33378 of 1500000): PASS
  evidence: 124-u5-gifter-cancel.json
[125 u5-client-cancel-initialized] client cancelOrder ok tx=0x89d97f562581488b0673c069843fc5a696cc4ada9f705269389215a70d0e2571 block=72772982 gas=44930
  BalanceCredited orderId=16 to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Refund
  Cancelled orderId=16 cancelledBy=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) previousState=Initialized refund=1000000000000 viaDecrease=False
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  expect BalanceCredited.to=client: PASS
  expect BalanceCredited.amount=1000000000000: PASS
  evidence: 125-u5-client-cancel-initialized.json
[126 u5-gifter-credited-nothing] withdrawableOf 0x0000000000000000000000000000000000000000 0x96211B8C00003070DA8740c280791774Ec0CAf7B = 0, want 0: PASS
[127 u6-create] client createAndDeposit ok tx=0x483381883e7e56b773c9be03d9690bd11131c8f9d978a075e66e8ecbf18d65aa block=72773026 gas=197674
  OrderCreated orderId=17 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=17 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=17 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 127-u6-create.json
[128 u6-accept] contractor acceptOrder ok tx=0x0e2ee0ecdaeabf9f350337d70b4bc36037976f5f0cb30f0cdcbb1225c25896da block=72773055 gas=40012
  Accepted orderId=17 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 128-u6-accept.json
[129 u6-ready] contractor markReady ok tx=0xb40dd1315141d437db0b7a832145b8719f9cd5a2d7ca125e490ac7de88038395 block=72773085 gas=38131
  ReadyMarked orderId=17 readyAt=1797476485
  events ReadyMarked (saw ReadyMarked): PASS
  evidence: 129-u6-ready.json
[130 u6-extend-review-reviewing] contractor extendReview ok tx=0x6c0517c5ea8d0d2ac6109aca21068a9308c151d00daa6f0b979b48c4afe2ee6f block=72773116 gas=36423
  ReviewExtended orderId=17 oldRevSec=86400 newRevSec=172800 actor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events ReviewExtended (saw ReviewExtended): PASS
  evidence: 130-u6-extend-review-reviewing.json
[131 u6-contractor-cancel-reviewing] contractor cancelOrder ok tx=0x311485162d7823e07bbea3ed397ed01f871be171ce5c86dbfb7f7de1231a85b0 block=72773147 gas=51897
  BalanceCredited orderId=17 to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Refund
  Cancelled orderId=17 cancelledBy=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) previousState=Reviewing refund=1000000000000 viaDecrease=False
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  evidence: 131-u6-contractor-cancel-reviewing.json
[132 d1-create] client createAndDeposit ok tx=0x3c2594ea1730814a08cd695d3cffca0e9febb0b7e06e3fc729fc871d67bdef10 block=72773180 gas=197674
  OrderCreated orderId=18 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=18 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=18 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 132-d1-create.json
[133 d1-accept] contractor acceptOrder ok tx=0x3e7ae8b580b04516f3867b7c32474a5598667a5faa003f4da45250810a1605bc block=72773210 gas=40012
  Accepted orderId=18 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 133-d1-accept.json
[134 d1-too-early] client raiseDispute REVERT ErrInvalidState tx=0x874fea2eb418cf258c09735b3a1ba5c138e55a55a8734de0490e600095948dbf block=72773239
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72773239: PASS
  not out of gas (28808 of 1500000): PASS
  evidence: 134-d1-too-early.json
[135 d1-no-grant] contractor settle REVERT ErrUnauthorized tx=0x4cb8409f4379dc4ba1bc76865c650eb484d3643d051ea3b8c4c4798bf4556d1a block=72773267
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72773267: PASS
  not out of gas (38105 of 1500000): PASS
  evidence: 135-d1-no-grant.json
[136 d1-ready] contractor markReady ok tx=0x642d93608fb17bd4c77315d3a3dcb5baf701d124c6e87eb47e10d260256e623f block=72773297 gas=38131
  ReadyMarked orderId=18 readyAt=1797476528
  events ReadyMarked (saw ReadyMarked): PASS
  evidence: 136-d1-ready.json
[137 d1-wrong-party] contractor raiseDispute REVERT ErrUnauthorized tx=0xd7fc992adf40db92d6875f497db510ad0182c97ef93dd99b44c12e9840ae40e6 block=72773325
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72773325: PASS
  not out of gas (35817 of 1500000): PASS
  evidence: 137-d1-wrong-party.json
[138 d1-dispute] client raiseDispute ok tx=0x6861ee4e4b22133f1a01d0aa1b3d12c903bbbb8504971ff947fc3c00ad9c7075 block=72773354 gas=40710
  DisputeRaised orderId=18 by=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events DisputeRaised (saw DisputeRaised): PASS
  evidence: 138-d1-dispute.json
[139 d1-ordinary-deposit] client depositEscrow REVERT ErrFrozen tx=0xfb85a7c7cd6b54dffd0131ae7f2472118f7417464ea30584d714c6c0169f20f5 block=72773388
  expected revert ErrFrozen: PASS
  mined and reverted in block 72773388: PASS
  not out of gas (29000 of 1500000): PASS
  evidence: 139-d1-ordinary-deposit.json
[140 d1-full] client settle ok tx=0x18b6a64db80c39154ef094a0a4467ae128cbc556401ab793f302a273b0337844 block=72773418 gas=51775
  BalanceCredited orderId=18 to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Payout
  Settled orderId=18 amountToSeller=1000000000000 escrow=1000000000000 actor=Client
  events BalanceCredited,Settled (saw BalanceCredited,Settled): PASS
  expect Settled.actor=Client: PASS
  evidence: 140-d1-full.json
[141 d1-deposit-settled] client depositEscrow REVERT ErrFrozen tx=0xb313b3411c3e5455fca45fd4d872d53aa7b171d1ab3eb66739bbd17eab99913b block=72773447
  expected revert ErrFrozen: PASS
  mined and reverted in block 72773447: PASS
  not out of gas (29000 of 1500000): PASS
  evidence: 141-d1-deposit-settled.json
[142 d1-cancel-settled] client cancelOrder REVERT ErrInvalidState tx=0xa10ccce39362a3b51c99eca127e34fd2cf6ff95a83dfec32a31d64ed3c0e9a86 block=72773475
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72773475: PASS
  not out of gas (29184 of 1500000): PASS
  evidence: 142-d1-cancel-settled.json
[143 d2-create] client createAndDeposit ok tx=0x8bd49b947dff64da9d3ae418ca23d0c83bed54eab02c75e43be2f08bfc0fb479 block=72773506 gas=203402
  OrderCreated orderId=19 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0xf437675214dbbfd8ed937a6ed3231a914745e4f7(feeto) feeBps=100
  EscrowDeposited orderId=19 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=19 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 143-d2-create.json
[144 d2-accept] contractor acceptOrder ok tx=0xf643b6d437618a540f8018cc1e34e1f54a175ef548dfe730bd51e32beb3cab33 block=72773537 gas=40012
  Accepted orderId=19 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 144-d2-accept.json
[145 d2-ready] contractor markReady ok tx=0xd4477f322111b8664bb9d9959277e7cf7e185b79fec6c1cb2d0c2936f4639b08 block=72773566 gas=38131
  ReadyMarked orderId=19 readyAt=1797476582
  events ReadyMarked (saw ReadyMarked): PASS
  evidence: 145-d2-ready.json
[146 d2-dispute] client raiseDispute ok tx=0x64a6dc5ddf8e2c353ac4e93048e710538883191adf6a6c2aa445c8df546ffc46 block=72773596 gas=40710
  DisputeRaised orderId=19 by=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events DisputeRaised (saw DisputeRaised): PASS
  evidence: 146-d2-dispute.json
[147 d2-refund] contractor decreaseAmount ok tx=0x0fb1397f3b99eaeaeefab868f460d0fd913f35f96a4dc868500196bc456cd9be block=72773626 gas=49822
  BalanceCredited orderId=19 to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Refund
  Cancelled orderId=19 cancelledBy=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) previousState=Disputing refund=1000000000000 viaDecrease=True
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  expect Cancelled.refund=1000000000000: PASS
  expect Cancelled.previousState=Disputing: PASS
  evidence: 147-d2-refund.json
[148 w1-wallet-creates] outsider execute ok tx=0x46a03d3440647b4a51fb7054a2b14f8e9c9a57b3fc70cd247c61d7469d695ff8 block=72773656 gas=176747
  OrderCreated orderId=20 client=0xa226d5625d4dc2303faed32603c9b54cbb6e2bb1(wallet) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=20 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  expect OrderCreated.client=wallet: PASS
  evidence: 148-w1-wallet-creates.json
[149 w1-wallet-is-client] order 20
  client       0xa226d5625d4dc2303faed32603c9b54cbb6e2bb1(wallet), want wallet: PASS
[150 w1-gift] outsider depositEscrow ok tx=0x5aac1f2b1cb00bb5a622a443b9a3f3703bd1709cda1143f323c960926d64d7d7 block=72773702 gas=55578
  EscrowDeposited orderId=20 from=0x96211b8c00003070da8740c280791774ec0caf7b(outsider) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  events EscrowDeposited (saw EscrowDeposited): PASS
  evidence: 150-w1-gift.json
[151 w1-accept] contractor acceptOrder ok tx=0x4e300bda6a2ff682a471f1bf82c189d12778021f71241b8217f9000c30e2883d block=72773731 gas=40012
  Accepted orderId=20 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 151-w1-accept.json
[152 w1-ready] contractor markReady ok tx=0x38374ab7a2d8eda59458b053e053767e0667d5b61e63152ad9161adcb17547be block=72773761 gas=38131
  ReadyMarked orderId=20 readyAt=1797476621
  events ReadyMarked (saw ReadyMarked): PASS
  evidence: 152-w1-ready.json
[153 w1-dispute] outsider execute ok tx=0x765fe50cff569e09e1e8f9859c323ba660158ab3d599a4e7cdadd245a9c30c79 block=72773793 gas=45319
  DisputeRaised orderId=20 by=0xa226d5625d4dc2303faed32603c9b54cbb6e2bb1(wallet)
  events DisputeRaised (saw DisputeRaised): PASS
  evidence: 153-w1-dispute.json
[154 w1-cut] contractor decreaseAmount ok tx=0xd1dccc98cc3153b9047f7054e380d11eb277cee238ed5159f56b3eec83563bf3 block=72773823 gas=68118
  AmountAdjusted orderId=20 actor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) previousAmount=1000000000000 newAmount=300000000000
  BalanceCredited orderId=20 to=0xa226d5625d4dc2303faed32603c9b54cbb6e2bb1(wallet) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=700000000000 kind=Refund
  events AmountAdjusted,BalanceCredited (saw AmountAdjusted,BalanceCredited): PASS
  evidence: 154-w1-cut.json
[155 w1-settle] outsider execute ok tx=0x286b4fba935534ffab09c0270030d5d64d83161da155d8e3982ef37a9917ab33 block=72773852 gas=56390
  BalanceCredited orderId=20 to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=300000000000 kind=Payout
  Settled orderId=20 amountToSeller=300000000000 escrow=300000000000 actor=Client
  events BalanceCredited,Settled (saw BalanceCredited,Settled): PASS
  evidence: 155-w1-settle.json
[156 w1-wallet-withdraw] outsider execute ok tx=0xffc363a8360a3669877e8ccfb6e5764ff4d9a1a6cbe6245c8c6d0d36a0e34243 block=72773882 gas=37824
  BalanceWithdrawn to=0xa226d5625d4dc2303faed32603c9b54cbb6e2bb1(wallet) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=700000000000
  events BalanceWithdrawn (saw BalanceWithdrawn): PASS
  expect BalanceWithdrawn.to=wallet: PASS
  evidence: 156-w1-wallet-withdraw.json
[157 w1-wallet-withdraw-again] outsider execute REVERT ErrZeroAmount tx=0x8facbd82a2c8907ec71379db0175e3b566516d4e7f23adaa93ed4deb10985fdf block=72773910
  expected revert ErrZeroAmount: PASS
  mined and reverted in block 72773910: PASS
  not out of gas (33437 of 1500000): PASS
  evidence: 157-w1-wallet-withdraw-again.json
[158 p-create] client createOrder ok tx=0xce4ecaaead64d2b15410785088a271a8a860c8d0c3be8dc1d669244addc0263f block=72773940 gas=172182
  OrderCreated orderId=21 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0xa60eb442d05d006d9f59450e82aabba125e08db3(probe) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=21 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  evidence: 158-p-create.json
[159 p-arm] client arm ok tx=0x12e640cc823d05704208968f37fce7c9358e634804ca79798f30832d602d102b block=72773971 gas=1290137
  evidence: 159-p-arm.json
[160 p-deposit-reenters] client depositEscrow ok tx=0xf361f26e5150eb61f0c1d2f104391b2c667e4dfcaf6749f890ecd4fdea05def8 block=72774002 gas=631863
  Transfer from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) to=0x17efa5cc7c4f41ee78248cf1160acc0c4b485b6c(core) value=1000000000000000000
  EscrowDeposited orderId=21 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000000000 newEscrow=1000000000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  evidence: 160-p-deposit-reenters.json
[161 p-reentries-refused] errorCount  = 15, want 15: PASS
[162 p-reentries-succeeded] succeeded  = 0, want 0: PASS
[163 p-reentry-0] errors 0 = 0x4aca85c5, want 0x4aca85c5: PASS
[164 p-reentry-1] errors 1 = 0x4aca85c5, want 0x4aca85c5: PASS
[165 p-reentry-2] errors 2 = 0x4aca85c5, want 0x4aca85c5: PASS
[166 p-reentry-3] errors 3 = 0x4aca85c5, want 0x4aca85c5: PASS
[167 p-reentry-4] errors 4 = 0x4aca85c5, want 0x4aca85c5: PASS
[168 p-reentry-5] errors 5 = 0x4aca85c5, want 0x4aca85c5: PASS
[169 p-reentry-6] errors 6 = 0x4aca85c5, want 0x4aca85c5: PASS
[170 p-reentry-7] errors 7 = 0x4aca85c5, want 0x4aca85c5: PASS
[171 p-reentry-8] errors 8 = 0x4aca85c5, want 0x4aca85c5: PASS
[172 p-reentry-9] errors 9 = 0x4aca85c5, want 0x4aca85c5: PASS
[173 p-reentry-10] errors 10 = 0x4aca85c5, want 0x4aca85c5: PASS
[174 p-reentry-11] errors 11 = 0x4aca85c5, want 0x4aca85c5: PASS
[175 p-reentry-12] errors 12 = 0x4aca85c5, want 0x4aca85c5: PASS
[176 p-reentry-13] errors 13 = 0x4aca85c5, want 0x4aca85c5: PASS
[177 p-reentry-14] errors 14 = 0x4aca85c5, want 0x4aca85c5: PASS
[178 p-order] order 21
  state        Initialized, want Initialized: PASS
  escrow       1000000000000000000, want 1000000000000000000: PASS
  forfeitPolicy Donate, want Donate: PASS
[179 r-rejector-creates] outsider exec ok tx=0x2be1b6b653b4291a5075737ed80eca24b6f0a948ee1c00dced10cc27887779aa block=72774281 gas=176426
  OrderCreated orderId=22 client=0xa854032f868f6240cbb808401a8d011074c8fd67(rejector) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=22 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  expect OrderCreated.client=rejector: PASS
  evidence: 179-r-rejector-creates.json
[180 r-gift] outsider depositEscrow ok tx=0x6382fe670fee3974b5b2df0ec191af1f3b4a154ecbb8d05d3af38f7f96059f71 block=72774311 gas=55578
  EscrowDeposited orderId=22 from=0x96211b8c00003070da8740c280791774ec0caf7b(outsider) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  events EscrowDeposited (saw EscrowDeposited): PASS
  evidence: 180-r-gift.json
[181 r-contractor-cancel] contractor cancelOrder ok tx=0xaf611e9d2261470f4b0aa2d89e818d2634e40a189e37b89c834141f9ff046d00 block=72774340 gas=64167
  BalanceCredited orderId=22 to=0xa854032f868f6240cbb808401a8d011074c8fd67(rejector) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Refund
  Cancelled orderId=22 cancelledBy=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) previousState=Initialized refund=1000000000000 viaDecrease=False
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  evidence: 181-r-contractor-cancel.json
[182 r-withdraw-eth-fails] outsider exec REVERT ETH transfer failed tx=0x51a88cd60ebe3967f8c2d826f58f9ab647b96a2dddd757dea25f6d05aeb151bf block=72774370
  expected revert ETH transfer failed: PASS
  mined and reverted in block 72774370: PASS
  not out of gas (43224 of 1500000): PASS
  evidence: 182-r-withdraw-eth-fails.json
[183 s2-create] client createAndDeposit ok tx=0x12e1e06dfb68180cfb923d50287536aedcad59502cb8333e746605085dbbf276 block=72774400 gas=220859
  OrderCreated orderId=23 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x2b0bb637c292a982dda26da20009f4900f04c9a2(skim) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  Transfer from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) to=0x17efa5cc7c4f41ee78248cf1160acc0c4b485b6c(core) value=1000000000000000000
  EscrowDeposited orderId=23 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000000000 newEscrow=1000000000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=23 policy=1
  evidence: 183-s2-create.json
[184 s2-contractor-cancel] contractor cancelOrder ok tx=0xe9b2d2eeacb1473c48f3e9542f9e87b4e167db5ea7775af8fc2e8438440419d2 block=72774430 gas=64191
  BalanceCredited orderId=23 to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x2b0bb637c292a982dda26da20009f4900f04c9a2(skim) amount=1000000000000000000 kind=Refund
  Cancelled orderId=23 cancelledBy=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) previousState=Initialized refund=1000000000000000000 viaDecrease=False
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  evidence: 184-s2-contractor-cancel.json
[185 skim-extra-out] gov configure ok tx=0x03415d56aa18bb4c00172037c0d642b38cc7b24286c3df1b7ebdc723b7495b46 block=72774460 gas=27394
  evidence: 185-skim-extra-out.json
[186 s2-withdraw-extra-out] client withdraw REVERT Fee-on-transfer not supported tx=0x66121b0335f84380cd3a8b7d4b50c03e8f5c497206c4598a18136ba584fb2cd3 block=72774489
  expected revert Fee-on-transfer not supported: PASS
  mined and reverted in block 72774489: PASS
  not out of gas (77218 of 1500000): PASS
  evidence: 186-s2-withdraw-extra-out.json
[187 skim-in] gov configure ok tx=0x2afaea19180bcca01aa3db0351fe4cee8f76bcfd5b795aa6249586f1914c785d block=72774519 gas=27394
  evidence: 187-skim-in.json
[188 s3-create] client createOrder ok tx=0x8bcc4afe83da690602e5b6a14d6a328dfd59afb85ebb190080e1f118c75704f8 block=72774548 gas=172182
  OrderCreated orderId=24 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x2b0bb637c292a982dda26da20009f4900f04c9a2(skim) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=24 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  evidence: 188-s3-create.json
[189 s3-deposit-short] client depositEscrow REVERT Transfer amount mismatch tx=0xe539efa83f55c3248fcd74537184f09e3466b99b8dd8c10626ad6140f073d103 block=72774576
  expected revert Transfer amount mismatch: PASS
  mined and reverted in block 72774576: PASS
  not out of gas (81275 of 1500000): PASS
  evidence: 189-s3-deposit-short.json
[190 skim-plain-again] gov configure ok tx=0xe5b64131de98544a51eb61a2ce9e81af9e1d010d0d151b1cf973314d2213ec8a block=72774606 gas=27382
  evidence: 190-skim-plain-again.json
[191 s2-withdraw] client withdraw ok tx=0xdbb86a5d4489177a38cd94fca7b443f7dd7703228d68c86535d61550e2723e3c block=72774636 gas=46623
  Transfer from=0x17efa5cc7c4f41ee78248cf1160acc0c4b485b6c(core) to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) value=1000000000000000000
  BalanceWithdrawn to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x2b0bb637c292a982dda26da20009f4900f04c9a2(skim) amount=1000000000000000000
  evidence: 191-s2-withdraw.json
[192 core2-fee-without-validator] client createOrder REVERT ErrUnauthorized tx=0xfdce68cfcd3cb142412a37c244334e0b6e8cc98bec39c76ca250d19d333c22e1 block=72774664
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72774664: PASS
  not out of gas (28056 of 1500000): PASS
  evidence: 192-core2-fee-without-validator.json
[193 core2-outsider-set-validator] outsider setFeeValidator REVERT ErrUnauthorized tx=0x4e837c27047c7e918e42f24684221e0c493373831fd65f463f37b3e6c3b0da9b block=72774692
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72774692: PASS
  not out of gas (23958 of 1500000): PASS
  evidence: 193-core2-outsider-set-validator.json
[194 core2-set-reject-validator] gov setFeeValidator ok tx=0x700c363d8137b84ef7ca128fc1d7d941d79649b29938d34c6aa696fd0600e047 block=72774723 gas=47436
  FeeValidatorUpdated prev=0x0000000000000000000000000000000000000000(ETH/zero) next=0x9c498664efd4e2c561a13094fa633fa8162b6108(rejectv)
  events FeeValidatorUpdated (saw FeeValidatorUpdated): PASS
  evidence: 194-core2-set-reject-validator.json
[195 core2-fee-rejected] client createOrder REVERT ErrUnauthorized tx=0xdd0444c5fb3df910f827090c18c7858a510344780618c3116d785a77cb9ae1fe block=72774751
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72774751: PASS
  not out of gas (31378 of 1500000): PASS
  evidence: 195-core2-fee-rejected.json
[196 core2-order] client createOrder ok tx=0x90db2b305028be88b0f3984cb0e17c68d454a6bd8b34f4b8dc3d1d8a2daa15c0 block=72774780 gas=171954
  OrderCreated orderId=1 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=1 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  evidence: 196-core2-order.json
[197 core2-outsider-set-governance] outsider setGovernance REVERT ErrUnauthorized tx=0x9118d99edf79804f60c68df6919d27949309bb870cdebb5d28fad4358f102a6d block=72774809
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72774809: PASS
  not out of gas (24024 of 1500000): PASS
  evidence: 197-core2-outsider-set-governance.json
[198 core2-set-governance-zero] gov setGovernance REVERT ErrZeroAddress tx=0xb276110122d3fb1c2f28ca7a918f130c091368c9cb169da65dfd2cfa31329b75 block=72774837
  expected revert ErrZeroAddress: PASS
  mined and reverted in block 72774837: PASS
  not out of gas (23819 of 1500000): PASS
  evidence: 198-core2-set-governance-zero.json
[199 core2-set-governance] gov setGovernance ok tx=0x7373dc39ee994d89309a516e75f3b6d4af6008b9061d58c744bf25ef748ed853 block=72774867 gas=47818
  GovernanceTransferStarted prevGovernance=0xf78137cdb920bf021ffce964bf4d48e729991dca(gov) newGovernance=0x91dd932de72414e6f0a510ef17695e6a2ce63077(newgov)
  events GovernanceTransferStarted (saw GovernanceTransferStarted): PASS
  evidence: 199-core2-set-governance.json
[200 core2-outsider-accept-governance] outsider acceptGovernance REVERT ErrUnauthorized tx=0xc5fedbeb7f630e3bff055ae6e88cb5c5f9cbcfa58d5e59933c1c0c4bf1ee201e block=72774895
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72774895: PASS
  not out of gas (23478 of 1500000): PASS
  evidence: 200-core2-outsider-accept-governance.json
[201 core2-accept-governance] newgov acceptGovernance ok tx=0xb9c49a8bc9e7ccd308692e473bd35c1e00bc19258a646810d675f2ec3d668c89 block=72774924 gas=28267
  GovernanceTransferred prevGovernance=0xf78137cdb920bf021ffce964bf4d48e729991dca(gov) newGovernance=0x91dd932de72414e6f0a510ef17695e6a2ce63077(newgov)
  events GovernanceTransferred (saw GovernanceTransferred): PASS
  evidence: 201-core2-accept-governance.json
[202 core2-old-governance-schedules] gov schedulePause REVERT ErrUnauthorized tx=0x5a24ffc848a88905810f0a3dbab7691ade63ac12ccfcbe65ea826e6030223697 block=72774953
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72774953: PASS
  not out of gas (23799 of 1500000): PASS
  evidence: 202-core2-old-governance-schedules.json
[203 core2-execute-unscheduled] outsider executePause REVERT ErrInvalidState tx=0x205729a6f03d955fddfe936141687ac9fddb41c191419aaec450386f66bd6cd9 block=72774981
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72774981: PASS
  not out of gas (23480 of 1500000): PASS
  evidence: 203-core2-execute-unscheduled.json
[204 core2-schedule-pause] newgov schedulePause ok tx=0x4f2b3768c61d29ee6c7b7c3304786e16ed8ee5f94e051b8e32642a8856662c7e block=72775011 gas=69709
  PauseScheduled pauseState=True eta=1797563271 actor=0x91dd932de72414e6f0a510ef17695e6a2ce63077(newgov)
  events PauseScheduled (saw PauseScheduled): PASS
  evidence: 204-core2-schedule-pause.json
[205 core2-execute-before-eta] outsider executePause REVERT ErrTimelockNotReady tx=0x5df63d179ed52236bd0e9a9d5c054dddbc8c3c215d1ddc41b3314e113ee2eaae block=72775040
  expected revert ErrTimelockNotReady: PASS
  mined and reverted in block 72775040: PASS
  not out of gas (23605 of 1500000): PASS
  evidence: 205-core2-execute-before-eta.json
[206 core2-outsider-cancel-pause] outsider cancelPause REVERT ErrUnauthorized tx=0xdf54db82faa540927dd0f3f28897cf72a5df458996dfa055bd23528e993cecf9 block=72775070
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72775070: PASS
  not out of gas (23435 of 1500000): PASS
  evidence: 206-core2-outsider-cancel-pause.json
[207 core2-cancel-pause] newgov cancelPause ok tx=0x432ba30421858d7a7c3031947d51d54353baae16fe71ef731397ef18948eeaa8 block=72775100 gas=27584
  PauseCancelled actor=0x91dd932de72414e6f0a510ef17695e6a2ce63077(newgov)
  events PauseCancelled (saw PauseCancelled): PASS
  evidence: 207-core2-cancel-pause.json
[208 core2-schedule-pause-again] newgov schedulePause ok tx=0x999e2e5ce7bc4cfd47527c087daed61f7c8744a4856e99e1ba05e3505333910a block=72775129 gas=69709
  PauseScheduled pauseState=True eta=1797563294 actor=0x91dd932de72414e6f0a510ef17695e6a2ce63077(newgov)
  events PauseScheduled (saw PauseScheduled): PASS
  evidence: 208-core2-schedule-pause-again.json
[209 wait] until 1797476304, block time 1797476897 -> 1797476897
[210 t1-client-cancel-after-due] client cancelOrder ok tx=0xf3bb4656799f2f6680dd3e7c2f83af0e697a1c31d6732a010faae81b3b5c9a9f block=72775162 gas=47299
  BalanceCredited orderId=1 to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Refund
  Cancelled orderId=1 cancelledBy=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) previousState=Executing refund=1000000000000 viaDecrease=False
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  evidence: 210-t1-client-cancel-after-due.json
[211 t2-ready-after-due] contractor markReady REVERT ErrExpired tx=0x6ff8cf9f4fb934fd5dd841522e35b997a8a8c9e167bba37c47a3a2b269875eed block=72775190
  expected revert ErrExpired: PASS
  mined and reverted in block 72775190: PASS
  not out of gas (31131 of 1500000): PASS
  evidence: 211-t2-ready-after-due.json
[212 t2-dispute-after-due] client raiseDispute REVERT ErrInvalidState tx=0x5217e4edad3c085e2c7c4b3da7f71e7d568cfad092672c8632fdfc370bdab37f block=72775218
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72775218: PASS
  not out of gas (28808 of 1500000): PASS
  evidence: 212-t2-dispute-after-due.json
[213 t3-cancel-after-review] contractor cancelOrder REVERT ErrExpired tx=0x820732abdc1bd84a24d99d5c7c6f2cb02edab70955a3f12368a1cfb35ba758b2 block=72775246
  expected revert ErrExpired: PASS
  mined and reverted in block 72775246: PASS
  not out of gas (34049 of 1500000): PASS
  evidence: 213-t3-cancel-after-review.json
[214 t3-approve-after-review] client settle REVERT ErrExpired tx=0x6067f181f4394d5cecd62f697c8efddad0cb9ec9217fc2b7da9d720e86879fd3 block=72775274
  expected revert ErrExpired: PASS
  mined and reverted in block 72775274: PASS
  not out of gas (36064 of 1500000): PASS
  evidence: 214-t3-approve-after-review.json
[215 t3-dispute-after-review] client raiseDispute REVERT ErrExpired tx=0xc2e9a78e86c8eb2255f862073663d027c9884111833565f9d53b2e95c6aeeb29 block=72775302
  expected revert ErrExpired: PASS
  mined and reverted in block 72775302: PASS
  not out of gas (33664 of 1500000): PASS
  evidence: 215-t3-dispute-after-review.json
[216 t3-timeout-settle] outsider timeoutSettle ok tx=0xa3518d803ed2846e605a3f421f4211aba337de478d4d60dcb6f7ddc47e86b921 block=72775332 gas=50646
  BalanceCredited orderId=3 to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Payout
  Settled orderId=3 amountToSeller=1000000000000 escrow=1000000000000 actor=Timeout
  events BalanceCredited,Settled (saw BalanceCredited,Settled): PASS
  expect Settled.actor=Timeout: PASS
  evidence: 216-t3-timeout-settle.json
[217 t4-settle-after-window] client settle REVERT ErrExpired tx=0xff9894e70219233ac9c30ee42e95c8ab66ddf6366a16cfd63407912985d780ac block=72775362
  expected revert ErrExpired: PASS
  mined and reverted in block 72775362: PASS
  not out of gas (34147 of 1500000): PASS
  evidence: 217-t4-settle-after-window.json
[218 t4-forfeit] outsider timeoutForfeit ok tx=0x658310aa30ae4ad99e938b4801a0cd3bffb0d900236a64ba50c7d3df9a5d4da7 block=72775391 gas=60347
  Forfeited orderId=4 tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000
  events Forfeited (saw Forfeited): PASS
  evidence: 218-t4-forfeit.json
[219 t4-deposit-forfeited] client depositEscrow REVERT ErrFrozen tx=0xc8a84ee7647c784dcff788ad0b82da4318b90415fbaf4d77407e5d263df31720 block=72775418
  expected revert ErrFrozen: PASS
  mined and reverted in block 72775418: PASS
  not out of gas (29000 of 1500000): PASS
  evidence: 219-t4-deposit-forfeited.json
[220 t5-forfeit-empty] outsider timeoutForfeit ok tx=0x96248439192d169b3bf50fbf186a1015c34076b198db2c939e9d31f3172a5bfa block=72775448 gas=37663
  Forfeited orderId=5 tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=0
  events Forfeited (saw Forfeited): PASS
  evidence: 220-t5-forfeit-empty.json
[221 s1-forfeit] outsider timeoutForfeit ok tx=0xa287e192fcb0129eb2ce50a5e79d7520e1a7db28235fa349010f94c051feb804 block=72775477 gas=60347
  Forfeited orderId=10 tokenAddr=0x2b0bb637c292a982dda26da20009f4900f04c9a2(skim) amount=1000000000000000000
  events Forfeited (saw Forfeited): PASS
  evidence: 221-s1-forfeit.json
[222 k1-forfeit-lock] outsider timeoutForfeit ok tx=0x65f86aac54be56fda7a2f66a460a73e8c2606143754c55fe9068771229564cec block=72775508 gas=60360
  Forfeited orderId=6 tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000
  events Forfeited (saw Forfeited): PASS
  expect Forfeited.amount=1000000000000: PASS
  evidence: 222-k1-forfeit-lock.json
[223 k2-forfeit-lock] outsider timeoutForfeit ok tx=0x3b3fe0fc26867d2693c5ca7674649440c4f6261520ed40c8f343f70a214d7a1c block=72775538 gas=60360
  Forfeited orderId=7 tokenAddr=0xe704eb055d6db3606ecc70de0a155330a3123e33(token) amount=1000000000000000000
  events Forfeited (saw Forfeited): PASS
  evidence: 223-k2-forfeit-lock.json
[224 k5-forfeit-donate] outsider timeoutForfeit ok tx=0x1fc8bf9cc1be8a1b7c5131a26615cc146157b8852e0369788463d622619fd272 block=72775567 gas=43247
  Forfeited orderId=9 tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000
  events Forfeited (saw Forfeited): PASS
  expect Forfeited.amount=1000000000000: PASS
  evidence: 224-k5-forfeit-donate.json
[225 k1-final] order 6
  state        Forfeited, want Forfeited: PASS
  escrow       0, want 0: PASS
  forfeitPolicy Lock, want Lock: PASS
[226 k5-final] order 9
  state        Forfeited, want Forfeited: PASS
  escrow       0, want 0: PASS
  forfeitPolicy Donate, want Donate: PASS
[227 donation-eth] donationBalance 0x0000000000000000000000000000000000000000 = 2000000000000 [2e12], want 2000000000000: PASS
[228 donation-skim] donationBalance 0x2b0bb637c292a982dda26da20009f4900f04c9a2 = 1000000000000000000 [1e18], want 1000000000000000000: PASS
[229 donation-token-empty] donationBalance 0xe704eb055d6db3606ecc70de0a155330a3123e33 = 0, want 0: PASS
[230 locked-eth] lockedForfeitBalance 0x0000000000000000000000000000000000000000 = 1000000000000 [1e12], want 1000000000000: PASS
[231 locked-token] lockedForfeitBalance 0xe704eb055d6db3606ecc70de0a155330a3123e33 = 1000000000000000000 [1e18], want 1000000000000000000: PASS
[232 outsider-withdraw-donation] outsider withdrawDonation REVERT ErrUnauthorized tx=0xabf1d46e7768e6bcf6aeb453579a852b7b7311c5940cd56981de51e47d2e122d block=72775728
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72775728: PASS
  not out of gas (29349 of 1500000): PASS
  evidence: 232-outsider-withdraw-donation.json
[233 withdraw-donation-zero] gov withdrawDonation REVERT ErrZeroAmount tx=0x2acbf6cca576582d3c371f6d3473b247bada25f0c991203f757208b25cb2c408 block=72775757
  expected revert ErrZeroAmount: PASS
  mined and reverted in block 72775757: PASS
  not out of gas (29383 of 1500000): PASS
  evidence: 233-withdraw-donation-zero.json
[234 withdraw-donation-too-much] gov withdrawDonation REVERT ErrInsufficientDonation tx=0x4a02a94b2fb6fc92bc237c3a53989ccae829b8c96fda38b67726ab7dc7773b84 block=72775786
  expected revert ErrInsufficientDonation: PASS
  mined and reverted in block 72775786: PASS
  not out of gas (31667 of 1500000): PASS
  evidence: 234-withdraw-donation-too-much.json
[235 withdraw-donation-to-rejector] gov withdrawDonation REVERT ETH transfer failed tx=0x90daab077437a415fccc2945d1c34b732505aa5d358a85cd9d3b67ee7ce57ca4 block=72775814
  expected revert ETH transfer failed: PASS
  mined and reverted in block 72775814: PASS
  not out of gas (44413 of 1500000): PASS
  evidence: 235-withdraw-donation-to-rejector.json
[236 withdraw-donation-eth] gov withdrawDonation ok tx=0xf58520b8c1688ce4046966a1f181b91395282da48cda31355d6beb615a5ef010 block=72775844 gas=38832
  DonationWithdrawn tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) to=0xf437675214dbbfd8ed937a6ed3231a914745e4f7(feeto) amount=2000000000000 actor=0xf78137cdb920bf021ffce964bf4d48e729991dca(gov)
  events DonationWithdrawn (saw DonationWithdrawn): PASS
  evidence: 236-withdraw-donation-eth.json
[237 donation-eth-drained] donationBalance 0x0000000000000000000000000000000000000000 = 0, want 0: PASS
[238 withdraw-donation-locked-eth] gov withdrawDonation REVERT ErrInsufficientDonation tx=0x45fd797b365d9e372863977536e9be07edb3f0d732277e0acf719d6e98b75c7e block=72775886
  expected revert ErrInsufficientDonation: PASS
  mined and reverted in block 72775886: PASS
  not out of gas (31607 of 1500000): PASS
  evidence: 238-withdraw-donation-locked-eth.json
[239 withdraw-donation-locked-token] gov withdrawDonation REVERT ErrInsufficientDonation tx=0x12779013764d89a509e53ac270c7296e6e3baf28eee2bd6b4fab2b4fb85ede67 block=72775916
  expected revert ErrInsufficientDonation: PASS
  mined and reverted in block 72775916: PASS
  not out of gas (31847 of 1500000): PASS
  evidence: 239-withdraw-donation-locked-token.json
[240 locked-eth-stays] lockedForfeitBalance 0x0000000000000000000000000000000000000000 = 1000000000000 [1e12], want 1000000000000: PASS
[241 skim-extra-out-again] gov configure ok tx=0xcf742e59bebd6cd365b1261ab05e5de1f67249cdfd121caab3776b96798e1e8e block=72775961 gas=27394
  evidence: 241-skim-extra-out-again.json
[242 withdraw-donation-extra-out] gov withdrawDonation REVERT Fee-on-transfer not supported tx=0x696053bc84dbab9aef823241ac1b2f6e45c991489fab51368b9b66810ea61b9f block=72775990
  expected revert Fee-on-transfer not supported: PASS
  mined and reverted in block 72775990: PASS
  not out of gas (97177 of 1500000): PASS
  evidence: 242-withdraw-donation-extra-out.json
[243 skim-plain-last] gov configure ok tx=0x912f08a5c8772cff1e336a80290f28a53d7c0ea008af1ee1399c72dd64a0ca09 block=72776020 gas=27382
  evidence: 243-skim-plain-last.json
[244 withdraw-donation-skim] gov withdrawDonation ok tx=0xd9e366c59d0c65570272bf9b39f5c994d32afc14cc07dcacf50ec7ef7b8b94cb block=72776051 gas=71690
  Transfer from=0x17efa5cc7c4f41ee78248cf1160acc0c4b485b6c(core) to=0xf78137cdb920bf021ffce964bf4d48e729991dca(gov) value=500000000000000000
  DonationWithdrawn tokenAddr=0x2b0bb637c292a982dda26da20009f4900f04c9a2(skim) to=0xf78137cdb920bf021ffce964bf4d48e729991dca(gov) amount=500000000000000000 actor=0xf78137cdb920bf021ffce964bf4d48e729991dca(gov)
  evidence: 244-withdraw-donation-skim.json
[245 client-withdraw-eth] client withdraw ok tx=0x5d516f9ef9d4e49cbe31205d396552e9e12cd6ac4ead2b0dbbe79a741eaa4532 block=72776081 gas=33160
  BalanceWithdrawn to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=6000000000000
  events BalanceWithdrawn (saw BalanceWithdrawn): PASS
  evidence: 245-client-withdraw-eth.json
[246 contractor-withdraw-eth] contractor withdraw ok tx=0x8e22391447d5a6bf095b87fe511368b5437de70d8122142c2f66c9ada6d2d1f0 block=72776111 gas=33160
  BalanceWithdrawn to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=3275000000000
  events BalanceWithdrawn (saw BalanceWithdrawn): PASS
  evidence: 246-contractor-withdraw-eth.json
[247 t3-final] order 3
  state        Settled, want Settled: PASS
  escrow       0, want 0: PASS
[248 op-open] client createOrder ok tx=0xfa63d579c22017ca44f9f1de437df1eb0db68a936855d04f94293fd4c4658d52 block=72776157 gas=151814
  OrderCreated orderId=25 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x0000000000000000000000000000000000000000(ETH/zero) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=25 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  evidence: 248-op-open.json
[249 op-gift] outsider depositEscrow ok tx=0xe334b089d60c259a03854e8d0c7cded40e8f9d9d609b31a329d2cc4a5e525187 block=72776186 gas=55578
  EscrowDeposited orderId=25 from=0x96211b8c00003070da8740c280791774ec0caf7b(outsider) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  events EscrowDeposited (saw EscrowDeposited): PASS
  expect EscrowDeposited.from=outsider: PASS
  evidence: 249-op-gift.json
[250 op-open-funded] order 25
  client       0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client), want 0x5eB349a9aC0AE85FeC62C51A05C79390C8D7b7F7: PASS
  contractor   0x0000000000000000000000000000000000000000(ETH/zero), want 0x0000000000000000000000000000000000000000: PASS
  state        Initialized, want Initialized: PASS
  escrow       1000000000000, want 1000000000000: PASS
[251 op-unassigned-accept-client] client acceptOrder REVERT ErrUnauthorized tx=0xa33fc988eaca01a7477a4cb48de0644da90fdf9068e4250f707f167fc5eefd0d block=72776229
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72776229: PASS
  not out of gas (30971 of 1500000): PASS
  evidence: 251-op-unassigned-accept-client.json
[252 op-unassigned-accept-contractor] contractor acceptOrder REVERT ErrUnauthorized tx=0xc1edb25d0027cfbae2e7f7f133c85bd70740b3bd9ef60646d1dfeb32bf753b9d block=72776259
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72776259: PASS
  not out of gas (30971 of 1500000): PASS
  evidence: 252-op-unassigned-accept-contractor.json
[253 op-unassigned-accept-outsider] outsider acceptOrder REVERT ErrUnauthorized tx=0xa00698a4c81152194d770e1ed8fa774e7b74a592f6473e6384cb7217b96854cb block=72776288
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72776288: PASS
  not out of gas (30971 of 1500000): PASS
  evidence: 253-op-unassigned-accept-outsider.json
[254 op-unauthorized-contractor] contractor setContractor REVERT ErrUnauthorized tx=0xa6e618e15208500f8fe25bc64b41d480c1878a809939522668c381042714e808 block=72776317
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72776317: PASS
  not out of gas (31623 of 1500000): PASS
  evidence: 254-op-unauthorized-contractor.json
[255 op-unauthorized-outsider] outsider setContractor REVERT ErrUnauthorized tx=0xf46887ab8da3770b07933c158dfce5cfb2f735f9ee135d98ccdfdaf35798367c block=72776348
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72776348: PASS
  not out of gas (31623 of 1500000): PASS
  evidence: 255-op-unauthorized-outsider.json
[256 op-unauthorized-gov] gov setContractor REVERT ErrUnauthorized tx=0x3bbe0904d77874f8fc686be52c068c0a4724248520da660d753e63fcb6294b40 block=72776377
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72776377: PASS
  not out of gas (31623 of 1500000): PASS
  evidence: 256-op-unauthorized-gov.json
[257 op-unknown] client setContractor REVERT ErrOrderNotFound tx=0xa25fb306ac9283357d76c6ea330a642c5e495e9bbeb6622a0e086672895b3a11 block=72776406
  expected revert ErrOrderNotFound: PASS
  mined and reverted in block 72776406: PASS
  not out of gas (29342 of 1500000): PASS
  evidence: 257-op-unknown.json
[258 op-self] client setContractor REVERT ErrSelfDealing tx=0x8575117a3fbe86946914a83e9ab20a91abbedbc5c0c36fe7d8e69b32f540bbfa block=72776438
  expected revert ErrSelfDealing: PASS
  mined and reverted in block 72776438: PASS
  not out of gas (31776 of 1500000): PASS
  evidence: 258-op-self.json
[259 op-before-choice] balances (wei)
  who                               eth                      token       withdrawable_eth     withdrawable_token
  gov                  2659099095577557  1000000000000000000000000                      0                      0
  client               1041735939373938   999998000000000000000000                      0                      0
  contractor            351442747729235  1000001000000000000000000                      0                      0
  newgov                 27244531214546                          0                      0                      0
  outsider              345780130764859  1000000000000000000000000                      0                      0
  feeto                  83664670672571                          0                      0                      0
  core                    4000000000001        1000000000000000000                      0                      0
  donationBalance eth=0 token=0
  lockedForfeitBalance eth=1000000000000 token=1000000000000000000
[260 op-choose-a] client setContractor ok tx=0x6cadeb887fe19fb6fd9cf1423df43e935dca926038e8732d6f4f224456c07749 block=72776611 gas=53136
  ContractorSet orderId=25 previousContractor=0x0000000000000000000000000000000000000000(ETH/zero) newContractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events ContractorSet (saw ContractorSet): PASS
  expect ContractorSet.previousContractor=0x0000000000000000000000000000000000000000: PASS
  expect ContractorSet.newContractor=contractor: PASS
  evidence: 260-op-choose-a.json
[261 op-chosen-a] order 25
  contractor   0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor), want 0x44a77F4efb6449f12D6fd899e64F16Ba09a3F252: PASS
  escrow       1000000000000, want 1000000000000: PASS
  state        Initialized, want Initialized: PASS
[262 op-after-choice] balances (wei)
  who                               eth                      token       withdrawable_eth     withdrawable_token
  gov                  2659099095577557  1000000000000000000000000                      0                      0
  client               1041407147559574   999998000000000000000000                      0                      0
  contractor            351442747729235  1000001000000000000000000                      0                      0
  newgov                 27244531214546                          0                      0                      0
  outsider              345780130764859  1000000000000000000000000                      0                      0
  feeto                  83664670672571                          0                      0                      0
  core                    4000000000001        1000000000000000000                      0                      0
  donationBalance eth=0 token=0
  lockedForfeitBalance eth=1000000000000 token=1000000000000000000
[263 op-change-to-b] client setContractor ok tx=0x5467d6f2e3e41643a291683aa6c83ddbde940df1bee02b210c60b5de97832abf block=72776804 gas=36012
  ContractorSet orderId=25 previousContractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) newContractor=0x96211b8c00003070da8740c280791774ec0caf7b(outsider)
  events ContractorSet (saw ContractorSet): PASS
  expect ContractorSet.previousContractor=contractor: PASS
  expect ContractorSet.newContractor=outsider: PASS
  evidence: 263-op-change-to-b.json
[264 op-a-cannot-accept] contractor acceptOrder REVERT ErrUnauthorized tx=0xbbfe03b875e70a811ea587f397726f446564e1864ccbf750a999659ba134e62b block=72776834
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72776834: PASS
  not out of gas (31108 of 1500000): PASS
  evidence: 264-op-a-cannot-accept.json
[265 op-a-cannot-cancel] contractor cancelOrder REVERT ErrUnauthorized tx=0x6550e8bb2a0212cef1fa3df25d121d4c5139dc82a856e3b0317e949221068db5 block=72776862
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72776862: PASS
  not out of gas (33378 of 1500000): PASS
  evidence: 265-op-a-cannot-cancel.json
[266 op-b-accept] outsider acceptOrder ok tx=0xfe963d0757a053ef0ee164b043e39b113eddbc2e1cb5d6e9890c789f68d60b1e block=72776893 gas=40012
  Accepted orderId=25 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 266-op-b-accept.json
[267 op-change-after-accept] client setContractor REVERT ErrInvalidState tx=0x9ed7bca4a34bb59e637efdb4bd44a9f539d378bcae5813e16b903fb364c1fadc block=72776923
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72776923: PASS
  not out of gas (31483 of 1500000): PASS
  evidence: 267-op-change-after-accept.json
[268 op-b-fixed] order 25
  contractor   0x96211b8c00003070da8740c280791774ec0caf7b(outsider), want 0x96211B8C00003070DA8740c280791774Ec0CAf7B: PASS
  escrow       1000000000000, want 1000000000000: PASS
  state        Executing, want Executing: PASS
[269 op-b-cancels] outsider cancelOrder ok tx=0xf6567ff9e564a7b66f3f0aa2d09fef5559f2da942de3dda906de5f45bbe586c7 block=72776967 gas=64199
  BalanceCredited orderId=25 to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Refund
  Cancelled orderId=25 cancelledBy=0x96211b8c00003070da8740c280791774ec0caf7b(outsider) previousState=Executing refund=1000000000000 viaDecrease=False
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  expect BalanceCredited.to=client: PASS
  evidence: 269-op-b-cancels.json
[270 op-refunded-order] order 25
  contractor   0x96211b8c00003070da8740c280791774ec0caf7b(outsider), want 0x96211B8C00003070DA8740c280791774Ec0CAf7B: PASS
  escrow       0, want 0: PASS
  state        Cancelled, want Cancelled: PASS
[271 op-client-refund] client withdraw ok tx=0x74c385c8197a206085413343aef8f0236142c13f6d6dccc4ef26877497995ba6 block=72777010 gas=33160
  BalanceWithdrawn to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000
  events BalanceWithdrawn (saw BalanceWithdrawn): PASS
  expect BalanceWithdrawn.to=client: PASS
  evidence: 271-op-client-refund.json
[272 op-change-after-cancel] client setContractor REVERT ErrInvalidState tx=0xbdfb3afaf858387f5c71a3727457f29ee72bed37841a7c34064d9aead9d6af4f block=72777039
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72777039: PASS
  not out of gas (31483 of 1500000): PASS
  evidence: 272-op-change-after-cancel.json
[273 op-eth-open] client createAndDeposit ok tx=0x686cc9f151cf85337e7b4c77d101df3de0463eb20c2393ec60a7e4e81bf870cb block=72777070 gas=177534
  OrderCreated orderId=26 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x0000000000000000000000000000000000000000(ETH/zero) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=26 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=26 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 273-op-eth-open.json
[274 op-policy-lock] client setForfeitPolicy ok tx=0xc48f7670bd941d92042c75ab20db4bab687920a4c896045123d225014dcd5458 block=72777101 gas=35098
  ForfeitPolicySet orderId=26 policy=2
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  evidence: 274-op-policy-lock.json
[275 op-a-first] client setContractor ok tx=0x6b0ebf3300b2a6b97c1e446d19519aced2a498030933927be227945560ecbc33 block=72777133 gas=53136
  ContractorSet orderId=26 previousContractor=0x0000000000000000000000000000000000000000(ETH/zero) newContractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events ContractorSet (saw ContractorSet): PASS
  evidence: 275-op-a-first.json
[276 op-clear] client setContractor ok tx=0x309f70f20c9dafb5f5bba4425e971374c0c7d8c129a70085a7b6feafaf55224c block=72777164 gas=30996
  ContractorSet orderId=26 previousContractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) newContractor=0x0000000000000000000000000000000000000000(ETH/zero)
  events ContractorSet (saw ContractorSet): PASS
  evidence: 276-op-clear.json
[277 op-same-zero] client setContractor ok tx=0xcc633b3bbd1e643e1f231d887dab17a425299f29a0f4fdc510e065689e198149 block=72777194 gas=32996
  ContractorSet orderId=26 previousContractor=0x0000000000000000000000000000000000000000(ETH/zero) newContractor=0x0000000000000000000000000000000000000000(ETH/zero)
  events ContractorSet (saw ContractorSet): PASS
  evidence: 277-op-same-zero.json
[278 op-cleared-a-cannot-accept] contractor acceptOrder REVERT ErrUnauthorized tx=0xdb56ce3db725f92d4bd71ea93519e3c417e156e690f270732d7d3af97d52bdc0 block=72777223
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72777223: PASS
  not out of gas (30971 of 1500000): PASS
  evidence: 278-op-cleared-a-cannot-accept.json
[279 op-b-between] client setContractor ok tx=0x2215cbd00494f97a65628e331610f0696437cc433d8bba7cd28bddef07bfa574 block=72777253 gas=53112
  ContractorSet orderId=26 previousContractor=0x0000000000000000000000000000000000000000(ETH/zero) newContractor=0x96211b8c00003070da8740c280791774ec0caf7b(outsider)
  events ContractorSet (saw ContractorSet): PASS
  evidence: 279-op-b-between.json
[280 op-a-returns] client setContractor ok tx=0x1015a887bca72465e95bc352a54bd2981a045a487329ae539767237800c57248 block=72777284 gas=36036
  ContractorSet orderId=26 previousContractor=0x96211b8c00003070da8740c280791774ec0caf7b(outsider) newContractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events ContractorSet (saw ContractorSet): PASS
  evidence: 280-op-a-returns.json
[281 op-same-a] client setContractor ok tx=0xad1a28cac60f58c25fe6ee8827cb0e8d1b8024beb7448fd7d007bc77737eab06 block=72777315 gas=33236
  ContractorSet orderId=26 previousContractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) newContractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events ContractorSet (saw ContractorSet): PASS
  evidence: 281-op-same-a.json
[282 op-aba-fields] order 26
  contractor   0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor), want 0x44a77F4efb6449f12D6fd899e64F16Ba09a3F252: PASS
  escrow       1000000000000, want 1000000000000: PASS
  forfeitPolicy Lock, want Lock: PASS
  state        Initialized, want Initialized: PASS
[283 op-no-grant] contractorCanSettle 26 = false, want false: PASS
[284 op-a-accept] contractor acceptOrder ok tx=0xdc4d4aa84a3a408d942f04801b45c6d38ef129121b18fcd97d003358f0d78bb0 block=72777373 gas=40012
  Accepted orderId=26 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 284-op-a-accept.json
[285 op-b-cannot-change-after-a-accept] client setContractor REVERT ErrInvalidState tx=0xc4cd468e6827c5e5e08896ad4df989604be748a4ba6f4d62f9ea81559b50c8f4 block=72777403
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72777403: PASS
  not out of gas (31459 of 1500000): PASS
  evidence: 285-op-b-cannot-change-after-a-accept.json
[286 op-a-ready] contractor markReady ok tx=0x8e733ca6a56ef167b5163ed33c5d593b359b996e74cb6335c626e993c9e2bd73 block=72777433 gas=38131
  ReadyMarked orderId=26 readyAt=1797477355
  events ReadyMarked (saw ReadyMarked): PASS
  evidence: 286-op-a-ready.json
[287 op-change-reviewing] client setContractor REVERT ErrInvalidState tx=0x97f1602b1e5fbb19b1157bbfc1be3e80f48ca06ac1269b7202144f79644e94ce block=72777468
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72777468: PASS
  not out of gas (31459 of 1500000): PASS
  evidence: 287-op-change-reviewing.json
[288 op-dispute] client raiseDispute ok tx=0x79765021c4ccc511dd75d768e4a0becb88b9d8905008f2eab70fa897073a079c block=72777498 gas=40710
  DisputeRaised orderId=26 by=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events DisputeRaised (saw DisputeRaised): PASS
  evidence: 288-op-dispute.json
[289 op-change-disputing] client setContractor REVERT ErrInvalidState tx=0x7ff144075b2154e5fe1a5cc9ea25d47153b1828580359312ff68d8e91c268b58 block=72777526
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72777526: PASS
  not out of gas (31459 of 1500000): PASS
  evidence: 289-op-change-disputing.json
[290 op-buyer-settles] client settle ok tx=0xe0d3251efd96fab650b72e69e93fd54a1b327d2e4218960654f8e062660fa753 block=72777557 gas=68875
  BalanceCredited orderId=26 to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Payout
  Settled orderId=26 amountToSeller=1000000000000 escrow=1000000000000 actor=Client
  events BalanceCredited,Settled (saw BalanceCredited,Settled): PASS
  evidence: 290-op-buyer-settles.json
[291 op-change-settled] client setContractor REVERT ErrInvalidState tx=0x882727069d500a28eb34aac48c67a963c2fc081010ad3aef6f5c67e5ca726a32 block=72777586
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72777586: PASS
  not out of gas (31459 of 1500000): PASS
  evidence: 291-op-change-settled.json
[292 op-change-forfeited] client setContractor REVERT ErrInvalidState tx=0xb0934a3d006f5a2db898f5e34bd55fd11ce13673274b0c7f21d3fab571c43ca9 block=72777617
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72777617: PASS
  not out of gas (31459 of 1500000): PASS
  evidence: 292-op-change-forfeited.json
[293 op-a-withdraw] contractor withdraw ok tx=0xbbb93de2773c79ba909643bd3efc8fb4b3f1a9fbca76862795b98e9a209cc336 block=72777647 gas=33160
  BalanceWithdrawn to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000
  events BalanceWithdrawn (saw BalanceWithdrawn): PASS
  evidence: 293-op-a-withdraw.json
[294 op-token-open] client createAndDeposit ok tx=0x4414e2eca5781f57da80f61eca3dcda7ab4d4e6bbbc62f4515d3c54f6aab0e2d block=72777676 gas=198262
  OrderCreated orderId=27 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x0000000000000000000000000000000000000000(ETH/zero) tokenAddr=0xe704eb055d6db3606ecc70de0a155330a3123e33(token) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  Transfer from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) to=0x17efa5cc7c4f41ee78248cf1160acc0c4b485b6c(core) value=1000000000000000000
  EscrowDeposited orderId=27 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000000000 newEscrow=1000000000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=27 policy=1
  events OrderCreated,Transfer,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,Transfer,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 294-op-token-open.json
[295 op-token-pending] order 27
  contractor   0x0000000000000000000000000000000000000000(ETH/zero), want 0x0000000000000000000000000000000000000000: PASS
  tokenAddr    0xe704eb055d6db3606ecc70de0a155330a3123e33(token), want 0xe704eb055d6db3606ecc70de0a155330a3123e33: PASS
  escrow       1000000000000000000, want 1000000000000000000: PASS
[296 op-token-assign] client setContractor ok tx=0x25bdc8a21444f95849e837a9942ab2c2f738189940b12a436ad83c9de51322aa block=72777720 gas=53136
  ContractorSet orderId=27 previousContractor=0x0000000000000000000000000000000000000000(ETH/zero) newContractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events ContractorSet (saw ContractorSet): PASS
  evidence: 296-op-token-assign.json
[297 op-token-cancel] client cancelOrder ok tx=0xf5aa816648a8287489d7a138be5d71a90330e7365b8e64285072b358a3f5d9d4 block=72777751 gas=62054
  BalanceCredited orderId=27 to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0xe704eb055d6db3606ecc70de0a155330a3123e33(token) amount=1000000000000000000 kind=Refund
  Cancelled orderId=27 cancelledBy=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) previousState=Initialized refund=1000000000000000000 viaDecrease=False
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  expect BalanceCredited.to=client: PASS
  evidence: 297-op-token-cancel.json
[298 op-token-refund] client withdraw ok tx=0xa9388b35a9cd9e37dcbc0539f157adfe66b482a6fce90db6e22407278d0c47f6 block=72777784 gas=44166
  Transfer from=0x17efa5cc7c4f41ee78248cf1160acc0c4b485b6c(core) to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) value=1000000000000000000
  BalanceWithdrawn to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0xe704eb055d6db3606ecc70de0a155330a3123e33(token) amount=1000000000000000000
  events Transfer,BalanceWithdrawn (saw Transfer,BalanceWithdrawn): PASS
  evidence: 298-op-token-refund.json
[299 op-wallet-client-open] outsider execute ok tx=0xa99ee7a788c9e10f3dfd1e5257925df81e663b7741b0a8c802e25c37ee6a9f53 block=72777818 gas=156607
  OrderCreated orderId=28 client=0xa226d5625d4dc2303faed32603c9b54cbb6e2bb1(wallet) contractor=0x0000000000000000000000000000000000000000(ETH/zero) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=28 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  expect OrderCreated.client=wallet: PASS
  evidence: 299-op-wallet-client-open.json
[300 op-wallet-client-gift] outsider depositEscrow ok tx=0xaa3678695cc0bf8c715d6aa2b60f40ee8e15cf1d2fd94f34fb20553df0f339b0 block=72777848 gas=55578
  EscrowDeposited orderId=28 from=0x96211b8c00003070da8740c280791774ec0caf7b(outsider) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  events EscrowDeposited (saw EscrowDeposited): PASS
  evidence: 300-op-wallet-client-gift.json
[301 op-wallet-client-assign] outsider execute ok tx=0x9442adc82d7b44f22acaa85973866332dc516ab46e5c6428bd32b743b2856727 block=72777878 gas=57751
  ContractorSet orderId=28 previousContractor=0x0000000000000000000000000000000000000000(ETH/zero) newContractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events ContractorSet (saw ContractorSet): PASS
  evidence: 301-op-wallet-client-assign.json
[302 op-wallet-client-fields] order 28
  client       0xa226d5625d4dc2303faed32603c9b54cbb6e2bb1(wallet), want 0xa226d5625d4dc2303faed32603c9b54cbb6e2bb1: PASS
  contractor   0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor), want 0x44a77F4efb6449f12D6fd899e64F16Ba09a3F252: PASS
  escrow       1000000000000, want 1000000000000: PASS
[303 op-wallet-client-cancel] outsider execute ok tx=0x7c054413544e42c003f0021d3843d0cdc7e48c7e595a1b988b94fdc24ed0277b block=72777921 gas=66645
  BalanceCredited orderId=28 to=0xa226d5625d4dc2303faed32603c9b54cbb6e2bb1(wallet) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Refund
  Cancelled orderId=28 cancelledBy=0xa226d5625d4dc2303faed32603c9b54cbb6e2bb1(wallet) previousState=Initialized refund=1000000000000 viaDecrease=False
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  expect BalanceCredited.to=wallet: PASS
  evidence: 303-op-wallet-client-cancel.json
[304 op-wallet-client-refund] outsider execute ok tx=0x74a304252bf641bef5bab9b0e6e395d5aa60281d2cf01749e72a616bf344848c block=72777952 gas=37824
  BalanceWithdrawn to=0xa226d5625d4dc2303faed32603c9b54cbb6e2bb1(wallet) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000
  events BalanceWithdrawn (saw BalanceWithdrawn): PASS
  expect BalanceWithdrawn.to=wallet: PASS
  evidence: 304-op-wallet-client-refund.json
[305 op-wallet-seller-open] client createAndDeposit ok tx=0x06714034d953dec810e58255f46d5e3b29b0c252357ff27bb1d217a2a0bd0d8b block=72777983 gas=177534
  OrderCreated orderId=29 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x0000000000000000000000000000000000000000(ETH/zero) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=29 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=29 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 305-op-wallet-seller-open.json
[306 op-wallet-seller-assign] client setContractor ok tx=0x1f6ab63d39939b0f6385ddae836188bc623a710773bb6e66ee5f227794bc3c2e block=72778014 gas=53136
  ContractorSet orderId=29 previousContractor=0x0000000000000000000000000000000000000000(ETH/zero) newContractor=0xa226d5625d4dc2303faed32603c9b54cbb6e2bb1(wallet)
  events ContractorSet (saw ContractorSet): PASS
  evidence: 306-op-wallet-seller-assign.json
[307 op-wallet-seller-accept] outsider execute ok tx=0x898112506256cb28cba1a4d8b6cd6105902aeb62ead50eadb2ed0b02f69f583c block=72778044 gas=44621
  Accepted orderId=29 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 307-op-wallet-seller-accept.json
[308 op-wallet-seller-fixed] order 29
  contractor   0xa226d5625d4dc2303faed32603c9b54cbb6e2bb1(wallet), want 0xa226d5625d4dc2303faed32603c9b54cbb6e2bb1: PASS
  state        Executing, want Executing: PASS
  escrow       1000000000000, want 1000000000000: PASS
[309 op-wallet-seller-approve] client settle ok tx=0xe786e7ea4dd64349d4eaab1334eba57916d4abe3e9b29b5b7ae63aac70ed7e6c block=72778089 gas=65924
  BalanceCredited orderId=29 to=0xa226d5625d4dc2303faed32603c9b54cbb6e2bb1(wallet) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Payout
  Settled orderId=29 amountToSeller=1000000000000 escrow=1000000000000 actor=Client
  events BalanceCredited,Settled (saw BalanceCredited,Settled): PASS
  evidence: 309-op-wallet-seller-approve.json
[310 op-wallet-seller-withdraw] outsider execute ok tx=0x001554af097647d41c339e57f6001665f22f2f61aeeec932bf7a42c67a11551b block=72778120 gas=37824
  BalanceWithdrawn to=0xa226d5625d4dc2303faed32603c9b54cbb6e2bb1(wallet) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000
  events BalanceWithdrawn (saw BalanceWithdrawn): PASS
  expect BalanceWithdrawn.to=wallet: PASS
  evidence: 310-op-wallet-seller-withdraw.json
[311 op-final-balances] balances (wei)
  who                               eth                      token       withdrawable_eth     withdrawable_token
  gov                  2659099095577557  1000000000000000000000000                      0                      0
  client               1031058057240641   999998000000000000000000                      0                      0
  contractor            351134268788635  1000001000000000000000000                      0                      0
  newgov                 27244531214546                          0                      0                      0
  outsider              341278744819979  1000000000000000000000000                      0                      0
  feeto                  83664670672571                          0                      0                      0
  core                    3000000000001        1000000000000000000                      0                      0
  donationBalance eth=0 token=0
  lockedForfeitBalance eth=1000000000000 token=1000000000000000000
[312 cap-empty] client createOrder REVERT ErrUnauthorized tx=0x80a3bd43790a53ba29dcd1872ae55a124f4be75636c45485243f4f64fcff5563 block=72778297
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72778297: PASS
  not out of gas (25611 of 1500000): PASS
  evidence: 312-cap-empty.json
[313 cap-funded] client createAndDeposit REVERT ErrUnauthorized tx=0xfb6d64d4450417bbbc3858058b887b98166a20e06780e2927dabe9896c245750 block=72778326
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72778326: PASS
  not out of gas (30930 of 1500000): PASS
  evidence: 313-cap-funded.json
[314 close-order] client createAndDeposit ok tx=0x6d78ff791aca23db76d985315de2e06123bc58e2909c60f9b8da41ccdfce1e08 block=72778361 gas=197638
  OrderCreated orderId=30 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=30 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=100 newEscrow=100 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=30 policy=1
  evidence: 314-close-order.json
[315 close-accept] contractor acceptOrder ok tx=0x0ea89b7cbe48110bac013a0e6856dd4f18907c9168f1410e180968f0ed09cd87 block=72778392 gas=40012
  Accepted orderId=30 escrow=100
  evidence: 315-close-accept.json
[316 close-cut] contractor decreaseAmount ok tx=0x3d71df7151c288831d45e184e414a08d7582389b9b5eb7317bb89608560269eb block=72778422 gas=67785
  AmountAdjusted orderId=30 actor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) previousAmount=100 newAmount=60
  BalanceCredited orderId=30 to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=40 kind=Refund
  events AmountAdjusted,BalanceCredited (saw AmountAdjusted,BalanceCredited): PASS
  evidence: 316-close-cut.json
[317 close-ready] contractor markReady ok tx=0x48067f4329d2fe6084fe5604a53b9e588c9b708e97c1a8e7ccd243942d4fdab4 block=72778452 gas=38131
  ReadyMarked orderId=30 readyAt=1797477559
  evidence: 317-close-ready.json
[318 close-dispute] client raiseDispute ok tx=0x1a431400b768ef2e6ce6bc42bfc2797d549011929950a197f3cdfc7c2b84d515 block=72778483 gas=40710
  DisputeRaised orderId=30 by=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  evidence: 318-close-dispute.json
[319 close-stale] contractor cancelOrder REVERT ErrInvalidAmount tx=0xbc8f5d3f40b357f757921b05cdd595bf8ea7f363c8b174c2bbbc3d2d8805bb85 block=72778512
  expected revert ErrInvalidAmount: PASS
  mined and reverted in block 72778512: PASS
  not out of gas (36433 of 1500000): PASS
  evidence: 319-close-stale.json
[320 close-refund] contractor cancelOrder ok tx=0x0dc7ea11fefd9f9b5613507737685b04a7132c261400a2125d365c7e58eb4f55 block=72778542 gas=49981
  BalanceCredited orderId=30 to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=60 kind=Refund
  Cancelled orderId=30 cancelledBy=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) previousState=Disputing refund=60 viaDecrease=False
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  expect Cancelled.refund=60: PASS
  expect Cancelled.previousState=Disputing: PASS
  expect Cancelled.viaDecrease=false: PASS
  evidence: 320-close-refund.json
[321 close-final] order 30
  state        Cancelled, want Cancelled: PASS
  escrow       0, want 0: PASS
[322 close-pull] client withdraw ok tx=0xf4d1abb7a07e4ae1ed542295aba3229655a9c44996ab668698bd33305ea04551 block=72778587 gas=33160
  BalanceWithdrawn to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=100
  events BalanceWithdrawn (saw BalanceWithdrawn): PASS
  evidence: 322-close-pull.json
[323 free-order] client createOrder ok tx=0x55d7501ee5fbb5e3d6dfe4b422186e0ab3a5be9a696a1d3abc0a30c911fbae76 block=72778618 gas=171978
  OrderCreated orderId=31 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=10000
  ForfeitPolicySet orderId=31 policy=1
  evidence: 323-free-order.json
[324 free-accept] contractor acceptOrder ok tx=0x57c49ca2b9667544c83108a77d32c6dfa1e0712e85b0ea4435b3b5ddb1dda855 block=72778648 gas=40012
  Accepted orderId=31 escrow=0
  evidence: 324-free-accept.json
[325 free-pay] client settle ok tx=0x36fdf2cf0cc45348829011be0598b9ea4430795b81be2bf46a0a578fa511c21d block=72778681 gas=40704
  Settled orderId=31 amountToSeller=0 escrow=0 actor=Client
  events Settled (saw Settled): PASS
  expect Settled.amountToSeller=0: PASS
  evidence: 325-free-pay.json
[326 free-final] order 31
  state        Settled, want Settled: PASS
  escrow       0, want 0: PASS
[327 rp-create] client createAndDeposit ok tx=0x9fa6453ae7661137407fffd70d17a4b447beafb4a86e4164a31337cb81e4880b block=72778727 gas=218402
  OrderCreated orderId=32 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0xe704eb055d6db3606ecc70de0a155330a3123e33(token) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  Transfer from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) to=0x17efa5cc7c4f41ee78248cf1160acc0c4b485b6c(core) value=1000000000000000000
  EscrowDeposited orderId=32 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000000000 newEscrow=1000000000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=32 policy=1
  evidence: 327-rp-create.json
[328 rp-no-window] client depositEscrow REVERT ErrInvalidState tx=0x3caf062c89fa1e4baabafb51e3e25022983cdd10c2f8a0fa0b33363037085304 block=72778757
  expected revert ErrInvalidState: PASS
  mined and reverted in block 72778757: PASS
  not out of gas (29587 of 1500000): PASS
  evidence: 328-rp-no-window.json
[329 rp-accept] contractor acceptOrder ok tx=0xa65c46b083b78859cf17d5f8391f78fae7f34a008d125f2e6da458248e6eb9d2 block=72778787 gas=40012
  Accepted orderId=32 escrow=1000000000000000000
  evidence: 329-rp-accept.json
[330 rp-gift] outsider depositEscrow REVERT ErrUnauthorized tx=0x53274144738775267e1be1104bc8f3294136e6640011bce146ba14971ec26c86 block=72778815
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72778815: PASS
  not out of gas (33796 of 1500000): PASS
  evidence: 330-rp-gift.json
[331 rp-stale-add] client depositEscrow REVERT ErrInvalidAmount tx=0x336b1bd4ea521486b21a09a648974b0847329db452d9c29ef2edf2379c9f5a8e block=72778844
  expected revert ErrInvalidAmount: PASS
  mined and reverted in block 72778844: PASS
  not out of gas (35853 of 1500000): PASS
  evidence: 331-rp-stale-add.json
[332 rp-wrong-cut] client decreaseAmount REVERT ErrUnauthorized tx=0x636e39c1ac7f78deb7973240d59ef268c61a18c4e7c3f90bd0b3bd67b351cc48 block=72778873
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 72778873: PASS
  not out of gas (33849 of 1500000): PASS
  evidence: 332-rp-wrong-cut.json
[333 rp-equal] contractor decreaseAmount REVERT ErrInvalidAmount tx=0x9cbdc4063f870c1b7e375c0ffabb55b3bd7f8fe31a69e12dfd546f5a2bb61042 block=72778902
  expected revert ErrInvalidAmount: PASS
  mined and reverted in block 72778902: PASS
  not out of gas (36075 of 1500000): PASS
  evidence: 333-rp-equal.json
[334 rp-stale-cut] contractor decreaseAmount REVERT ErrInvalidAmount tx=0x500978437726d220ec6a1438e76d2788fa4d2ce12e9e22f2eab3d208aaceab74 block=72778930
  expected revert ErrInvalidAmount: PASS
  mined and reverted in block 72778930: PASS
  not out of gas (35929 of 1500000): PASS
  evidence: 334-rp-stale-cut.json
[335 rp-top] client depositEscrow ok tx=0xf215de91305dc8fc62e102ac6a68451b0e8582706cc4172ad0d1bf2b8595059c block=72778962 gas=86324
  Transfer from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) to=0x17efa5cc7c4f41ee78248cf1160acc0c4b485b6c(core) value=1000000000000000000
  EscrowDeposited orderId=32 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000000000 newEscrow=2000000000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  AmountAdjusted orderId=32 actor=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) previousAmount=1000000000000000000 newAmount=2000000000000000000
  events Transfer,EscrowDeposited,AmountAdjusted (saw Transfer,EscrowDeposited,AmountAdjusted): PASS
  evidence: 335-rp-top.json
[336 rp-grant] contractorCanSettle 32 = true, want true: PASS
[337 rp-stale-settle] client settle REVERT ErrInvalidAmount tx=0xf4c8495b23dc3fe15f9c189f33ae52b9658097947c5d56f501c6c04b401fcee5 block=72779005
  expected revert ErrInvalidAmount: PASS
  mined and reverted in block 72779005: PASS
  not out of gas (33405 of 1500000): PASS
  evidence: 337-rp-stale-settle.json
[338 rp-cut] contractor decreaseAmount ok tx=0x87fa7afe788f3b224454d284665ad0233df1b28d9ce1e3a7e9ab988a06575d3f block=72779035 gas=65905
  AmountAdjusted orderId=32 actor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) previousAmount=2000000000000000000 newAmount=1000000000000000000
  BalanceCredited orderId=32 to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0xe704eb055d6db3606ecc70de0a155330a3123e33(token) amount=1000000000000000000 kind=Refund
  events AmountAdjusted,BalanceCredited (saw AmountAdjusted,BalanceCredited): PASS
  evidence: 338-rp-cut.json
[339 rp-no-grant] contractorCanSettle 32 = false, want false: PASS
[340 rp-withdraw] client withdraw ok tx=0xa7dd4bcec121b983554fba2a4107811896cbb5a07e210093094b010f39cbe1f2 block=72779080 gas=44166
  Transfer from=0x17efa5cc7c4f41ee78248cf1160acc0c4b485b6c(core) to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) value=1000000000000000000
  BalanceWithdrawn to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0xe704eb055d6db3606ecc70de0a155330a3123e33(token) amount=1000000000000000000
  evidence: 340-rp-withdraw.json
[341 rp-top-again] client depositEscrow ok tx=0xc5a48850e566bc5b3a34bbc7723452eb74c27ebfe8955f8409d6408ad3177879 block=72779109 gas=86264
  Transfer from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) to=0x17efa5cc7c4f41ee78248cf1160acc0c4b485b6c(core) value=1
  EscrowDeposited orderId=32 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1 newEscrow=1000000000000000001 via=0x0000000000000000000000000000000000000000(ETH/zero)
  AmountAdjusted orderId=32 actor=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) previousAmount=1000000000000000000 newAmount=1000000000000000001
  evidence: 341-rp-top-again.json
[342 rp-ready] contractor markReady ok tx=0xb1d1d7d43b87e9e0c4d7b67461925691fe060bb9371a5486b8c0a008f55b0da0 block=72779140 gas=38131
  ReadyMarked orderId=32 readyAt=1797477696
  evidence: 342-rp-ready.json
[343 rp-dispute] client raiseDispute ok tx=0x0dd9c1c79f1e3c18de94aab14da740c3593fcf28584d4b0d8c614aabf66ad149 block=72779171 gas=40710
  DisputeRaised orderId=32 by=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  evidence: 343-rp-dispute.json
[344 rp-collect] contractor settle ok tx=0x7e866ad716f80704e528a8c0a722c599cb018e857df4f396114aac3288aae8f5 block=72779202 gas=67074
  BalanceCredited orderId=32 to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0xe704eb055d6db3606ecc70de0a155330a3123e33(token) amount=1000000000000000001 kind=Payout
  Settled orderId=32 amountToSeller=1000000000000000001 escrow=1000000000000000001 actor=Contractor
  events BalanceCredited,Settled (saw BalanceCredited,Settled): PASS
  expect Settled.actor=Contractor: PASS
  evidence: 344-rp-collect.json
[345 rp-terminal] contractorCanSettle 32 = false, want false: PASS
[346 rp-payout] contractor withdraw ok tx=0xf30c43972964d5f9f944f5be209a14c631ed67ca5284663d48c10a168dafca7d block=72779245 gas=44166
  Transfer from=0x17efa5cc7c4f41ee78248cf1160acc0c4b485b6c(core) to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) value=1000000000000000001
  BalanceWithdrawn to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0xe704eb055d6db3606ecc70de0a155330a3123e33(token) amount=1000000000000000001
  evidence: 346-rp-payout.json
[347 core2-pause-eta] call pauseEta()(uint256)  -> 1797563294 [1.797e9]
[recover] 0 unrecorded transaction(s) since block 72779296: []
[348 wait] until 1797563294, block time 1797562707 -> 1797563295
[349 core2-execute-pause] outsider executePause ok tx=0x1bf3be6cb096625209e8ec33d7961fed6190ee886ae7463e1da890a48e26a6b2 block=73207149 gas=28146
  PauseExecuted paused=True actor=0x96211b8c00003070da8740c280791774ec0caf7b(outsider)
  events PauseExecuted (saw PauseExecuted): PASS
  evidence: 349-core2-execute-pause.json
[350 core2-paused] paused  = true, want true: PASS
[351 core2-create-while-paused] client createOrder REVERT ErrPaused tx=0xa8788323b27b460d7bfb813e352dd86fe357df977122ad53517b3d5de3883ef3 block=73207191
  expected revert ErrPaused: PASS
  mined and reverted in block 73207191: PASS
  not out of gas (25407 of 1500000): PASS
  evidence: 351-core2-create-while-paused.json
[352 core2-deposit-while-paused] client depositEscrow REVERT ErrPaused tx=0x717f5592c35b94944311e962ad121980adbd3696fd200a589cb3fc622fbc1e4b block=73207219
  expected revert ErrPaused: PASS
  mined and reverted in block 73207219: PASS
  not out of gas (31168 of 1500000): PASS
  evidence: 352-core2-deposit-while-paused.json
[353 core2-set-policy-while-paused] client setForfeitPolicy ok tx=0xd3c20486674b2abf6c8864aad23652589be426d0b94b74570f2642c2061f9f95 block=73207247 gas=35098
  ForfeitPolicySet orderId=1 policy=2
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  expect ForfeitPolicySet.policy=2: PASS
  evidence: 353-core2-set-policy-while-paused.json
[354 core2-set-contractor-while-paused] client setContractor ok tx=0x3eb646bdb83799c27dcb31d0da902081b90b1ce2c1b41d04325dfc07c6f724af block=73207277 gas=36012
  ContractorSet orderId=1 previousContractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) newContractor=0x96211b8c00003070da8740c280791774ec0caf7b(outsider)
  events ContractorSet (saw ContractorSet): PASS
  evidence: 354-core2-set-contractor-while-paused.json
[355 core2-restore-contractor-while-paused] client setContractor ok tx=0x98b262a5b739aedae30a08b11ff787a4201fcda8e5867f4322f65cdc25ace7d5 block=73207306 gas=36036
  ContractorSet orderId=1 previousContractor=0x96211b8c00003070da8740c280791774ec0caf7b(outsider) newContractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events ContractorSet (saw ContractorSet): PASS
  evidence: 355-core2-restore-contractor-while-paused.json
[356 core2-assignment-unchanged-funds] order 1
  contractor   0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor), want 0x44a77F4efb6449f12D6fd899e64F16Ba09a3F252: PASS
  escrow       0, want 0: PASS
  state        Initialized, want Initialized: PASS
[357 core2-outsider-schedules-unpause] outsider schedulePause REVERT ErrUnauthorized tx=0xc0c8f84493ceac47c4ad57e7e1bcd57aa54d9783b49fab9f4e1eba900cef7279 block=73207348
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 73207348: PASS
  not out of gas (23787 of 1500000): PASS
  evidence: 357-core2-outsider-schedules-unpause.json
[358 core2-schedule-unpause] newgov schedulePause ok tx=0x21ac0f7602ebb41558400f721a00d4c426efcfee771b55a2a6c61dc3c885fdae block=73207377 gas=49797
  PauseScheduled pauseState=False eta=1797649744 actor=0x91dd932de72414e6f0a510ef17695e6a2ce63077(newgov)
  events PauseScheduled (saw PauseScheduled): PASS
  evidence: 358-core2-schedule-unpause.json
[359 core2-execute-unpause-before-eta] outsider executePause REVERT ErrTimelockNotReady tx=0x10338cea1f96ba9ab3be98aa8734ebcb160d75bf46f6cf6810eb50ddc68ceda9 block=73207404
  expected revert ErrTimelockNotReady: PASS
  mined and reverted in block 73207404: PASS
  not out of gas (23605 of 1500000): PASS
  evidence: 359-core2-execute-unpause-before-eta.json
[360 core2-unpause-eta] call pauseEta()(uint256)  -> 1797649744 [1.797e9]
[recover] 0 unrecorded transaction(s) since block 73207454: []
[361 wait] until 1797649744, block time 1797649519 -> 1797649745
[362 core2-execute-unpause] outsider executePause ok tx=0x4e3f20cdee93fa09d8e1b8514cf090e97535672f8b7c961caac451d701133da9 block=73639397 gas=26357
  PauseExecuted paused=False actor=0x96211b8c00003070da8740c280791774ec0caf7b(outsider)
  events PauseExecuted (saw PauseExecuted): PASS
  evidence: 362-core2-execute-unpause.json
[363 core2-unpaused] paused  = false, want false: PASS
[364 core2-no-pending-eta] pauseEta  = 0, want 0: PASS
[365 core2-no-pending-flag] pendingPause  = false, want false: PASS
[366 core2-final-governance] governance  = 0x91dD932de72414e6f0A510eF17695e6a2Ce63077, want 0x91dD932de72414e6f0A510eF17695e6a2Ce63077: PASS
[367 core-never-paused] paused  = false, want false: PASS
[368 core-final-governance] governance  = 0xf78137cDb920BF021ffCe964bf4D48E729991DCA, want 0xf78137cDb920BF021ffCe964bf4D48E729991DCA: PASS
[369 core2-deposit-after-unpause] client depositEscrow ok tx=0xed1ea8826017d459f44a3821addd06c2bdab7c3206aa62fa81dca21163421d8f block=73639503 gas=55578
  EscrowDeposited orderId=1 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  events EscrowDeposited (saw EscrowDeposited): PASS
  expect EscrowDeposited.newEscrow=1000000000000: PASS
  evidence: 369-core2-deposit-after-unpause.json
[370 core2-client-cancel-after-unpause] client cancelOrder ok tx=0x7cdd682f10d91ba7f55133f4f41277d2cbe66625f699c567fae85722a376e70f block=73639531 gas=62030
  BalanceCredited orderId=1 to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Refund
  Cancelled orderId=1 cancelledBy=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) previousState=Initialized refund=1000000000000 viaDecrease=False
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  expect BalanceCredited.amount=1000000000000: PASS
  evidence: 370-core2-client-cancel-after-unpause.json
[371 core2-client-withdraw-after-unpause] client withdraw ok tx=0xc247f1a4bf511f4998558f73ad0477dbb342e536d68b1cc09eb6b20f6572a419 block=73639559 gas=33160
  BalanceWithdrawn to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000
  events BalanceWithdrawn (saw BalanceWithdrawn): PASS
  evidence: 371-core2-client-withdraw-after-unpause.json
export-replay: 373 steps (310 transactions, 106 mined reverts), runtime code of 9 contracts matches the build -> /tmp/nesp-runner/_work/nesp/nesp/TESTS/onchain/runs/testnet-bs-202612170245-d70448d.json
[sweep] back to gov 0xf78137cDb920BF021ffCe964bf4D48E729991DCA: client 1011972212694146 wei tx=0x4007b380466914dc1ab495982d2d0c98135efb8cbe2cb31e26ba7225476e5f46, contractor 337295232954188 wei tx=0x515e4d650da04141525f49622548a8ed3301a02de2e8967510c3fb019a3e329e, newgov 16945748112246 wei tx=0xa97520e6f7b0e1b4e052066cc7ed820b24f9573aa595f1da0f9a041addbad926, outsider 330443837255010 wei tx=0x59c4d657986b8b0d2e259ceb6921ed40d19552c29fdc1a5f46c286773a5882be, feeto 73664670672571 wei tx=0xd7fd148ddcdd94a3899e4c007417f9b9385d6e35c0dca256875c0700c22e3e62
