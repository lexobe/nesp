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
