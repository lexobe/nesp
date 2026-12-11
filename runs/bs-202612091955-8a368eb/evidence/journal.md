# nespv run bs-202612091955-8a368eb
attached to base-sepolia (chain 84532) via https://sepolia.base.org, core 0x355cf406f859b2fd7fb0355364e7f98d37ddf774, build 8a368eb
[recover] 0 unrecorded transaction(s) since block 69621532: []
[001 rejector] outsider deployed TESTS/helpers/Fixtures.sol:EthRejectingCaller at 0x739868e9ee22cd02cf7754ec2912b9be0add2931
[002 skim] gov deployed TESTS/helpers/Fixtures.sol:SkimToken at 0x699e56cce52a9d56211e6162e027302832912e73
[003 probe] gov deployed TESTS/helpers/Fixtures.sol:ReentryProbeToken at 0x6937b199b93f323aae9f6dec9e8d191782dc4093
[004 rejectv] gov deployed TESTS/helpers/Fixtures.sol:RejectAllValidator at 0x779dacd7436b3faf39424b7213fc258a84162d38
[005 wallet] outsider deployed CONTRACTS/mocks/MockERC1271Wallet.sol:MockERC1271Wallet at 0x0b38d50151a458b7d2952173dc72a37ddc4dfd05
[006 core2] gov deployed CONTRACTS/core/NESPCore.sol:NESPCore at 0xd23baef41f6e870c5e3c41601a9fe9912fb8e103
[007 ctor-zero-governance] gov create REVERT ErrZeroAddress tx=0x49c5a60f7ca26467e0b69db70da02f21d4af116eb6bd0c3e835d891ac4745ac2 block=69621901
  expected revert ErrZeroAddress: PASS
  mined and reverted in block 69621901: PASS
  not out of gas (611540 of 8000000): PASS
  evidence: 007-ctor-zero-governance.json
[008 client-approves-token] client approve ok tx=0xa769ad2dabfd65138c057197c0195dbd7ac80af1f0b233c11651d12ebb81b7e6 block=69621913 gas=46679
  Approval owner=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) spender=0x355cf406f859b2fd7fb0355364e7f98d37ddf774(core) value=115792089237316195423570985008687907853269984665640564039457584007913129639935
  evidence: 008-client-approves-token.json
[009 skim-mint] gov mint ok tx=0x2d77c4dc4d250b63a0030505c7aaccaa691045be874f9d3a68a04abf6080a4f0 block=69621925 gas=70950
  Transfer from=0x0000000000000000000000000000000000000000(ETH/zero) to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) value=10000000000000000000
  evidence: 009-skim-mint.json
[010 skim-approve] client approve ok tx=0x2c12a1cad435fa5d078e9d7b12d27eb1638b5fb40aa48d3fde9fef496228b5d3 block=69621937 gas=46702
  Approval owner=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) spender=0x355cf406f859b2fd7fb0355364e7f98d37ddf774(core) value=115792089237316195423570985008687907853269984665640564039457584007913129639935
  evidence: 010-skim-approve.json
[011 skim-plain] gov configure ok tx=0x8969dea246d1df9bf47289e382402fa2772adf5481c948c9bdcd249bab1b880b block=69621950 gas=44482
  evidence: 011-skim-plain.json
[012 probe-mint] gov mint ok tx=0x31230de7297a25ec2fcb8cf7cefc0c4cfca3ed4718a922a3492751d280275884 block=69621962 gas=68483
  Transfer from=0x0000000000000000000000000000000000000000(ETH/zero) to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) value=10000000000000000000
  evidence: 012-probe-mint.json
[013 probe-approve] client approve ok tx=0x60f6537e42162ede4cec859fc30e1f89b1b6b8853b82e77fae8d7b45c4bef6b8 block=69621974 gas=46702
  Approval owner=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) spender=0x355cf406f859b2fd7fb0355364e7f98d37ddf774(core) value=115792089237316195423570985008687907853269984665640564039457584007913129639935
  evidence: 013-probe-approve.json
[014 t1-create] client createAndDeposit ok tx=0x15efc083ff8403e3c609cac9c5337e006341366ed0d975ad0d323163c83714ac block=69621986 gas=198463
  OrderCreated orderId=1 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=120 revSec=120 disSec=120 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=1 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=1 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 014-t1-create.json
[015 t1-accept] contractor acceptOrder ok tx=0x2a4586d8e6ae02ad5f2513fe665a23d93b4cbb4ff6fc3b266a2f9585dd84f721 block=69621998 gas=39857
  Accepted orderId=1 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 015-t1-accept.json
[016 t1-client-cancel-before-due] client cancelOrder REVERT ErrInvalidState tx=0x8b6984f2a0a5836bf8c9b008c6719f75c468cb331044eabb7e6fdceb10af6ad9 block=69622011
  expected revert ErrInvalidState: PASS
  mined and reverted in block 69622011: PASS
  not out of gas (33482 of 1500000): PASS
  evidence: 016-t1-client-cancel-before-due.json
[017 t1-outsider-cancel-executing] outsider cancelOrder REVERT ErrUnauthorized tx=0x94b7913391008c43be3e74a9231d5edcd26132506838965760af75c4c566b646 block=69622023
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 69622023: PASS
  not out of gas (33145 of 1500000): PASS
  evidence: 017-t1-outsider-cancel-executing.json
[018 t2-create] client createAndDeposit ok tx=0x1fe25ce7bd3830f9eae4d02874f40ed4f96dc3d551f3404d7d6ffe0b88108208 block=69622035 gas=198463
  OrderCreated orderId=2 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=120 revSec=120 disSec=120 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=2 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=2 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 018-t2-create.json
[019 t2-accept] contractor acceptOrder ok tx=0x4599af7e78acf9d9a0257c5003f33dbe64abf4bcc67c7753627e8f5ce3ac2a5d block=69622047 gas=39857
  Accepted orderId=2 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 019-t2-accept.json
[020 t3-create] client createAndDeposit ok tx=0x329cd0d53571404d43cfd4c3b7254c8449d1697333a3c6c4d7d91cfcb35164ea block=69622060 gas=198463
  OrderCreated orderId=3 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=120 revSec=120 disSec=120 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=3 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=3 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 020-t3-create.json
[021 t3-accept] contractor acceptOrder ok tx=0xf6e2282c287890af22abbe4b18481f186e0dc925faa66b30f48dd3b7004ee8eb block=69622072 gas=39857
  Accepted orderId=3 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 021-t3-accept.json
[022 t3-ready] contractor markReady ok tx=0xf39c04e6d00c2fac127efc8b078eca69731e898a44bc0a7a211a5fb2ffcc0482 block=69622085 gas=38219
  ReadyMarked orderId=3 readyAt=1796846285
  events ReadyMarked (saw ReadyMarked): PASS
  evidence: 022-t3-ready.json
[023 t3-client-cancel-reviewing] client cancelOrder REVERT ErrUnauthorized tx=0x29797924396690bee4f1eeb826d53d4e08d317a5afcab75293d4df12279a5687 block=69622097
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 69622097: PASS
  not out of gas (35564 of 1500000): PASS
  evidence: 023-t3-client-cancel-reviewing.json
[024 t3-timeout-settle-early] outsider timeoutSettle REVERT ErrInvalidState tx=0xb4be6b23447f5b4c70e263604d7792810dbaf37fad5ae3de78fd6e31ec9bb804 block=69622109
  expected revert ErrInvalidState: PASS
  mined and reverted in block 69622109: PASS
  not out of gas (33201 of 1500000): PASS
  evidence: 024-t3-timeout-settle-early.json
[025 t4-create] client createAndDeposit ok tx=0xf4a94f32fc2e97df92daf07988ae49f8e3b3c0e4025d9ee302e1ac18f92544c1 block=69622121 gas=198463
  OrderCreated orderId=4 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=120 revSec=120 disSec=120 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=4 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=4 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 025-t4-create.json
[026 t4-accept] contractor acceptOrder ok tx=0xa6fbcb6d60fa9bfce8a672aea530d6b95473ee38545acb1d147ba05b4eb7ebe8 block=69622134 gas=39857
  Accepted orderId=4 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 026-t4-accept.json
[027 t4-dispute] client raiseDispute ok tx=0x691b3116bed70ce10c8c2f3f2f42d6f874a66b0e6e237758346981c894113ccb block=69622146 gas=38674
  DisputeRaised orderId=4 by=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events DisputeRaised (saw DisputeRaised): PASS
  evidence: 027-t4-dispute.json
[028 t4-forfeit-early] outsider timeoutForfeit REVERT ErrInvalidState tx=0x8b9602b6b4c26d81ceea4fc989a95f212ddcf8bb718ce26d40ad6d763b8bca53 block=69622158
  expected revert ErrInvalidState: PASS
  mined and reverted in block 69622158: PASS
  not out of gas (31104 of 1500000): PASS
  evidence: 028-t4-forfeit-early.json
[029 sig-t4-client] client signed Settlement order=4 amount=1000000000000 proposer=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) acceptor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) nonce=0 deadline=1796932702
[030 sig-t4-contractor] contractor signed Settlement order=4 amount=1000000000000 proposer=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) acceptor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) nonce=0 deadline=1796932702
[031 t5-create] client createOrder ok tx=0x677a5704cd4ef3965abdf7695b86d4315d813576758df7782bfdf5c8bdbbec5e block=69622173 gas=171902
  OrderCreated orderId=5 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=120 revSec=120 disSec=120 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=5 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  evidence: 031-t5-create.json
[032 t5-accept-unfunded] contractor acceptOrder ok tx=0x5b6b09561451f9af8da5d22a67e0c70502c71d999ff1bae3c266a59fa88f9740 block=69622185 gas=39857
  Accepted orderId=5 escrow=0
  events Accepted (saw Accepted): PASS
  evidence: 032-t5-accept-unfunded.json
[033 t5-dispute] contractor raiseDispute ok tx=0xf36913cd0c6c9ed660043c318973cbe97ba8d72fb88d258270769df33a4eef94 block=69622197 gas=40811
  DisputeRaised orderId=5 by=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events DisputeRaised (saw DisputeRaised): PASS
  evidence: 033-t5-dispute.json
[034 k1-create] client createAndDeposit ok tx=0xf3d37883fc38a713251d6d41a231c6aea4929517e9898ffc3673550e12b1c37b block=69622209 gas=198463
  OrderCreated orderId=6 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=120 revSec=120 disSec=120 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=6 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=6 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  expect ForfeitPolicySet.policy=1: PASS
  evidence: 034-k1-create.json
[035 k1-created-donate] order 6
  state        Initialized, want Initialized: PASS
  forfeitPolicy Donate, want Donate: PASS
[036 k1-set-lock-funded] client setForfeitPolicy ok tx=0xba05f21ebe03f2a448ab4d4dede00afbff4cdd01903834366de879c85bd5a2d9 block=69622223 gas=35053
  ForfeitPolicySet orderId=6 policy=2
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  expect ForfeitPolicySet.policy=2: PASS
  evidence: 036-k1-set-lock-funded.json
[037 k1-policy-before-accept] order 6
  state        Initialized, want Initialized: PASS
  escrow       1000000000000, want 1000000000000: PASS
  forfeitPolicy Lock, want Lock: PASS
[038 k1-accept] contractor acceptOrder ok tx=0x0b2cc2c15e0dda2b85ef22746beedc3bc84f2d6f52984a8f0d25abac226dc358 block=69622237 gas=39857
  Accepted orderId=6 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 038-k1-accept.json
[039 k1-set-after-accept] client setForfeitPolicy REVERT ErrInvalidState tx=0x0f97e23aac7e90eeda6cbfdaba3da67cc800b6df6bd4b1ea5b3ff73220040941 block=69622249
  expected revert ErrInvalidState: PASS
  mined and reverted in block 69622249: PASS
  not out of gas (28985 of 1500000): PASS
  evidence: 039-k1-set-after-accept.json
[040 k1-dispute] client raiseDispute ok tx=0x65a63466aadddd6aea731e29de4c8285e308a020bb3e5c979aff70d7d9c4ce73 block=69622261 gas=38674
  DisputeRaised orderId=6 by=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events DisputeRaised (saw DisputeRaised): PASS
  evidence: 040-k1-dispute.json
[041 k1-set-disputing] client setForfeitPolicy REVERT ErrInvalidState tx=0xe0a9b77fcb5eb097da1282dcdf11977c6cbe592a8021536eab684c597a3b47cb block=69622273
  expected revert ErrInvalidState: PASS
  mined and reverted in block 69622273: PASS
  not out of gas (28985 of 1500000): PASS
  evidence: 041-k1-set-disputing.json
[042 k2-create] client createAndDeposit ok tx=0x4af15d4a75ad7cf19483bbf75749cf7aaf6e8622d20dfd512c978389533b9239 block=69622285 gas=236291
  OrderCreated orderId=7 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0343cbd33bd4a96313b5e54a3532bb724d1fb9b2(token) dueSec=120 revSec=120 disSec=120 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  Transfer from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) to=0x355cf406f859b2fd7fb0355364e7f98d37ddf774(core) value=1000000000000000000
  EscrowDeposited orderId=7 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000000000 newEscrow=1000000000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=7 policy=1
  events OrderCreated,Transfer,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,Transfer,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 042-k2-create.json
[043 k2-set-lock] client setForfeitPolicy ok tx=0x60d8ec43d6a8a9dc8cfad94b0130932d4123bf94a129ef7c4e1672974477b63c block=69622297 gas=35053
  ForfeitPolicySet orderId=7 policy=2
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  expect ForfeitPolicySet.policy=2: PASS
  evidence: 043-k2-set-lock.json
[044 k2-accept] contractor acceptOrder ok tx=0xbe2edd3501fa2485101e49a487d6cf17d71dedf89715e5ef6b02366689c8abf8 block=69622310 gas=39857
  Accepted orderId=7 escrow=1000000000000000000
  events Accepted (saw Accepted): PASS
  evidence: 044-k2-accept.json
[045 k2-dispute] contractor raiseDispute ok tx=0x9530a1966ffec4bf0a8235348da97b024ff6b308f9554e7ad3b49f4dd3000b49 block=69622322 gas=40811
  DisputeRaised orderId=7 by=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events DisputeRaised (saw DisputeRaised): PASS
  evidence: 045-k2-dispute.json
[046 k3-create] client createOrder ok tx=0xc11f5da23193738100341913c6337bab09f864a89cc2315f53b860cf3e6c11cf block=69622334 gas=171890
  OrderCreated orderId=8 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=8 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  expect OrderCreated.client=client: PASS
  expect ForfeitPolicySet.policy=1: PASS
  evidence: 046-k3-create.json
[047 k3-set-lock] client setForfeitPolicy ok tx=0xfee89f52ce973b075152aab26be6cabe0e7de5c8e13cb003b28ad50d38148b4f block=69622347 gas=35053
  ForfeitPolicySet orderId=8 policy=2
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  expect ForfeitPolicySet.policy=2: PASS
  evidence: 047-k3-set-lock.json
[048 k3-set-donate] client setForfeitPolicy ok tx=0xa5261d4d09d96c8e05ae511f3cd82bbb8244d42471f587ad7d12c77bad63ebe2 block=69622359 gas=35053
  ForfeitPolicySet orderId=8 policy=1
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  expect ForfeitPolicySet.policy=1: PASS
  evidence: 048-k3-set-donate.json
[049 k3-set-lock-again] client setForfeitPolicy ok tx=0x28a23dae2e86d2b44eec3bd79b63f98cc69ef13fa42a7ed07a0b03fc3061d08e block=69622371 gas=35053
  ForfeitPolicySet orderId=8 policy=2
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  expect ForfeitPolicySet.policy=2: PASS
  evidence: 049-k3-set-lock-again.json
[050 k3-set-same-value] client setForfeitPolicy ok tx=0xaf0d0d01dd3d288c2b414e2d2baddda8a1ad3fbe43985f1e4c681676c53fdd14 block=69622383 gas=32253
  ForfeitPolicySet orderId=8 policy=2
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  expect ForfeitPolicySet.policy=2: PASS
  evidence: 050-k3-set-same-value.json
[051 k3-contractor-sets] contractor setForfeitPolicy REVERT ErrUnauthorized tx=0x6d47fd481b5a5f507c0c88c2219d2d42dfb506358a831560d4351f7b4e9aba1a block=69622395
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 69622395: PASS
  not out of gas (31125 of 1500000): PASS
  evidence: 051-k3-contractor-sets.json
[052 k3-outsider-sets] outsider setForfeitPolicy REVERT ErrUnauthorized tx=0x9efee850dca9046d72a15e37f4775ac0a6a254468291adfab84c399849207c81 block=69622407
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 69622407: PASS
  not out of gas (31125 of 1500000): PASS
  evidence: 052-k3-outsider-sets.json
[053 k3-governance-sets] gov setForfeitPolicy REVERT ErrUnauthorized tx=0x16135e8bf200b19fb2935e9f6ce58c513b7999e070fdb156cf5a348311419020 block=69622419
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 69622419: PASS
  not out of gas (31125 of 1500000): PASS
  evidence: 053-k3-governance-sets.json
[054 k3-set-default] client setForfeitPolicy REVERT ErrInvalidState tx=0xfe745f7be383c73602f925b3cb4c083c6a800967f4252c744fbbe010472cc7e0 block=69622431
  expected revert ErrInvalidState: PASS
  mined and reverted in block 69622431: PASS
  not out of gas (31161 of 1500000): PASS
  evidence: 054-k3-set-default.json
[055 set-policy-unknown-order] client setForfeitPolicy REVERT ErrUnauthorized tx=0xf02a07e4e8b60cb62b306c5701199bdff21ec5ac8523821a281f0b90472454ad block=69622443
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 69622443: PASS
  not out of gas (31149 of 1500000): PASS
  evidence: 055-set-policy-unknown-order.json
[056 k3-keeps-choice] order 8
  client       0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client), want client: PASS
  forfeitPolicy Lock, want Lock: PASS
[057 k3-client-cancel] client cancelOrder ok tx=0x55a0de58964d81c6a193fec5e4366a4a89567d80148ce2523753e382a044332a block=69622457 gas=34868
  Cancelled orderId=8 cancelledBy=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events Cancelled (saw Cancelled): PASS
  evidence: 057-k3-client-cancel.json
[058 k3-set-after-cancel] client setForfeitPolicy REVERT ErrInvalidState tx=0x73bbc3324d2c776900ca941511ba4916602989b8be64cf74060f6a1747f7cb1d block=69622469
  expected revert ErrInvalidState: PASS
  mined and reverted in block 69622469: PASS
  not out of gas (28985 of 1500000): PASS
  evidence: 058-k3-set-after-cancel.json
[059 k3-frozen-after-cancel] order 8
  state        Cancelled, want Cancelled: PASS
  forfeitPolicy Lock, want Lock: PASS
[060 t4-default-is-donate] order 4
  forfeitPolicy Donate, want Donate: PASS
[061 k5-create] client createAndDeposit ok tx=0x8c05cc808aed710c71a8b124d008cfaa5baadd53c88c52e99b0292ccaa7f268d block=69622484 gas=198463
  OrderCreated orderId=9 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=120 revSec=120 disSec=120 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=9 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=9 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 061-k5-create.json
[062 k5-set-lock] client setForfeitPolicy ok tx=0x4f774bc96280fa9f870b485f335e6446e977ce0e736d1605736ecdde8c911e00 block=69622497 gas=35053
  ForfeitPolicySet orderId=9 policy=2
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  evidence: 062-k5-set-lock.json
[063 k5-contractor-reads-lock] order 9
  state        Initialized, want Initialized: PASS
  forfeitPolicy Lock, want Lock: PASS
[064 k5-client-sets-donate-first] client setForfeitPolicy ok tx=0xbe67f96cde52085d1f8dfed734fe3bb65c48486a75df78026ef15904436023ae block=69622511 gas=35053
  ForfeitPolicySet orderId=9 policy=1
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  expect ForfeitPolicySet.policy=1: PASS
  evidence: 064-k5-client-sets-donate-first.json
[065 k5-accept-freezes-donate] contractor acceptOrder ok tx=0xbd248ca1d29fb1e6f7264050db8604e3b6ca75228bd467b5a557ff8646c887f6 block=69622523 gas=39857
  Accepted orderId=9 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 065-k5-accept-freezes-donate.json
[066 k5-frozen-donate] order 9
  state        Executing, want Executing: PASS
  forfeitPolicy Donate, want Donate: PASS
[067 k5-dispute] contractor raiseDispute ok tx=0x667c237bada4e93e5afd60fda9275bdbb391978b6e9738f871ffb0f3d339706e block=69622536 gas=40811
  DisputeRaised orderId=9 by=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events DisputeRaised (saw DisputeRaised): PASS
  evidence: 067-k5-dispute.json
[068 s1-create] client createAndDeposit ok tx=0x56ce992636c2af68e9f138d9286befcf3b373a4079b1f8cae36bf7997bfa550c block=69622549 gas=238760
  OrderCreated orderId=10 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x699e56cce52a9d56211e6162e027302832912e73(skim) dueSec=120 revSec=120 disSec=120 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  Transfer from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) to=0x355cf406f859b2fd7fb0355364e7f98d37ddf774(core) value=1000000000000000000
  EscrowDeposited orderId=10 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000000000 newEscrow=1000000000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=10 policy=1
  evidence: 068-s1-create.json
[069 s1-accept] contractor acceptOrder ok tx=0xf252e1549aac77af2d36fce91a31c3859de6389356dc0e0f841b23f8b1a3c350 block=69622561 gas=39857
  Accepted orderId=10 escrow=1000000000000000000
  events Accepted (saw Accepted): PASS
  evidence: 069-s1-accept.json
[070 s1-dispute] client raiseDispute ok tx=0xb39e9d282ac6294d687c594d3cb48339914bc261e1fc35ff45dc18b4c8d9f57d block=69622573 gas=38674
  DisputeRaised orderId=10 by=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events DisputeRaised (saw DisputeRaised): PASS
  evidence: 070-s1-dispute.json
[071 create-zero-contractor] client createOrder REVERT ErrZeroAddress tx=0xc39c70934e64ffb6e2acbb43d0e72420610e09b45920a849267d38bc6453a484 block=69622586
  expected revert ErrZeroAddress: PASS
  mined and reverted in block 69622586: PASS
  not out of gas (25135 of 1500000): PASS
  evidence: 071-create-zero-contractor.json
[072 create-self-dealing] client createOrder REVERT ErrSelfDealing tx=0x55479285ed3e1ed17f2992e9dbee3c1db41e297437d131aa7e496e148fe80ebe block=69622598
  expected revert ErrSelfDealing: PASS
  mined and reverted in block 69622598: PASS
  not out of gas (25415 of 1500000): PASS
  evidence: 072-create-self-dealing.json
[073 create-fee-over-100pct] client createOrder REVERT ErrUnauthorized tx=0x4b841d935caba884ef8db2d1bd55efe8276783c0639c275e5e8020dce8c00edd block=69622610
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 69622610: PASS
  not out of gas (25898 of 1500000): PASS
  evidence: 073-create-fee-over-100pct.json
[074 direct-eth-to-core] outsider - ok tx=0x41db5a7ab1663fa8f39245e12eeef5c97243f9d23d41f4a635815f1f6d81dd3f block=69622622 gas=21055
  evidence: 074-direct-eth-to-core.json
[075 u1-create] client createAndDeposit ok tx=0xeff816939f07b829f88872d1a406816a67e6670e8858e58fd97561d83c0332ea block=69622635 gas=204211
  OrderCreated orderId=11 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0xf437675214dbbfd8ed937a6ed3231a914745e4f7(feeto) feeBps=250
  EscrowDeposited orderId=11 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=11 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 075-u1-create.json
[076 u1-accept] contractor acceptOrder ok tx=0x96142ce02030e69121719d403466ab60cba4e4e582309a70b9194288f2715051 block=69622647 gas=39857
  Accepted orderId=11 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 076-u1-accept.json
[077 u1-outsider-approve] outsider approveReceipt REVERT ErrUnauthorized tx=0x088f670dd2a7989d98e9a611570c1d30d716d32e3f5fb63a85a7eecc19101efa block=69622659
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 69622659: PASS
  not out of gas (31176 of 1500000): PASS
  evidence: 077-u1-outsider-approve.json
[078 u1-approve-executing] client approveReceipt ok tx=0x9afcd0f9b0c1b61d1fc99e91743af5c9b0c5a99f1c1791ed659b36deba405151 block=69622672 gas=89327
  BalanceCredited orderId=11 to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=975000000000 kind=Payout
  BalanceCredited orderId=11 to=0xf437675214dbbfd8ed937a6ed3231a914745e4f7(feeto) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=25000000000 kind=Fee
  Settled orderId=11 amountToSeller=1000000000000 escrow=1000000000000 actor=Client
  events BalanceCredited,BalanceCredited,Settled (saw BalanceCredited,BalanceCredited,Settled): PASS
  expect Settled.actor=Client: PASS
  evidence: 078-u1-approve-executing.json
[079 u1-fee-credited] withdrawableOf 0x0000000000000000000000000000000000000000 0xf437675214dBbFD8ed937A6eD3231a914745e4f7 = 25000000000 [2.5e10], want 25000000000: PASS
[080 u1-feeto-withdraw] feeto withdraw ok tx=0x8481e706b0da7048d7795ad23f599254ceae191fbf59fc1bfaf94aa32cf2df30 block=69622686 gas=33137
  BalanceWithdrawn to=0xf437675214dbbfd8ed937a6ed3231a914745e4f7(feeto) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=25000000000
  events BalanceWithdrawn (saw BalanceWithdrawn): PASS
  evidence: 080-u1-feeto-withdraw.json
[081 u1-feeto-withdraw-again] feeto withdraw REVERT ErrZeroAmount tx=0xa5f29560aa575069dec7aa19b2d209b533f2ef29d94c14814ecde45495c6381b block=69622698
  expected revert ErrZeroAmount: PASS
  mined and reverted in block 69622698: PASS
  not out of gas (28936 of 1500000): PASS
  evidence: 081-u1-feeto-withdraw-again.json
[082 u2-create] client createAndDeposit ok tx=0x37f56e6b6d804c8b01dd2a03e7d22587c8641624a5eb31ff7632f548c1efe80c block=69622711 gas=219435
  OrderCreated orderId=12 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0343cbd33bd4a96313b5e54a3532bb724d1fb9b2(token) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0xf437675214dbbfd8ed937a6ed3231a914745e4f7(feeto) feeBps=0
  Transfer from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) to=0x355cf406f859b2fd7fb0355364e7f98d37ddf774(core) value=1000000000000000000
  EscrowDeposited orderId=12 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000000000 newEscrow=1000000000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=12 policy=1
  evidence: 082-u2-create.json
[083 u2-eth-into-token-order] client depositEscrow REVERT No ETH for ERC20 tx=0x2637e9df2f3d108f365e6a8b720ca42d93ba1566eb5f95793e73dd28674f80cd block=69622723
  expected revert No ETH for ERC20: PASS
  mined and reverted in block 69622723: PASS
  not out of gas (34110 of 1500000): PASS
  evidence: 083-u2-eth-into-token-order.json
[084 u2-accept] contractor acceptOrder ok tx=0xc0f36e512523c14ee6f47f96ac10ffb91ead1a81fa74e9a548856d98e5a4722c block=69622736 gas=39857
  Accepted orderId=12 escrow=1000000000000000000
  events Accepted (saw Accepted): PASS
  evidence: 084-u2-accept.json
[085 u2-outsider-ready] outsider markReady REVERT ErrUnauthorized tx=0xe96d9810199443307ae58d3f6840a299f1f71acfa821a67aa088e4efdceabc4e block=69622748
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 69622748: PASS
  not out of gas (33365 of 1500000): PASS
  evidence: 085-u2-outsider-ready.json
[086 u2-ready] contractor markReady ok tx=0x8f8000b2fe99684c80d8fd597b3a138c9b5de80a8cf7e17e2c7b3642ffcea4cf block=69622760 gas=38219
  ReadyMarked orderId=12 readyAt=1796846420
  events ReadyMarked (saw ReadyMarked): PASS
  evidence: 086-u2-ready.json
[087 u2-approve-reviewing] client approveReceipt ok tx=0x458bc83ec6b8284374aee789f2b879bad63c6f9bb4ae8302407af16ca48f9f3a block=69622772 gas=68491
  BalanceCredited orderId=12 to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0343cbd33bd4a96313b5e54a3532bb724d1fb9b2(token) amount=1000000000000000000 kind=Payout
  Settled orderId=12 amountToSeller=1000000000000000000 escrow=1000000000000000000 actor=Client
  events BalanceCredited,Settled (saw BalanceCredited,Settled): PASS
  evidence: 087-u2-approve-reviewing.json
[088 u2-contractor-withdraw-token] contractor withdraw ok tx=0x5311a1368a520a6d3b03684af55d0d145fe50e130050d74975662579231de1b1 block=69622785 gas=44143
  Transfer from=0x355cf406f859b2fd7fb0355364e7f98d37ddf774(core) to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) value=1000000000000000000
  BalanceWithdrawn to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0343cbd33bd4a96313b5e54a3532bb724d1fb9b2(token) amount=1000000000000000000
  evidence: 088-u2-contractor-withdraw-token.json
[089 u3-create] client createAndDeposit ok tx=0x7ec34f0dcc14484aae4c69102aa46a21ea549612da27f05f9549dadbe2cb6597 block=69622797 gas=198451
  OrderCreated orderId=13 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=13 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=13 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 089-u3-create.json
[090 u3-eth-mismatch] client depositEscrow REVERT ETH mismatch tx=0x27c4964b28911c896599209b41cd1f8f6ad12d7c2c0655979bb42773e216ba81 block=69622809
  expected revert ETH mismatch: PASS
  mined and reverted in block 69622809: PASS
  not out of gas (34088 of 1500000): PASS
  evidence: 090-u3-eth-mismatch.json
[091 u3-zero-deposit] client depositEscrow REVERT ErrZeroAmount tx=0xae900373934216eec6c2c8c89e916548016d03950f4c70ffde04a967f0ad68ce block=69622822
  expected revert ErrZeroAmount: PASS
  mined and reverted in block 69622822: PASS
  not out of gas (31076 of 1500000): PASS
  evidence: 091-u3-zero-deposit.json
[092 deposit-unknown-order] client depositEscrow REVERT ErrOrderNotFound tx=0x942eb83b20b5aff45b21c8661c0a7f3511563814fac938b1e72d2d1936b55f74 block=69622834
  expected revert ErrOrderNotFound: PASS
  mined and reverted in block 69622834: PASS
  not out of gas (31126 of 1500000): PASS
  evidence: 092-deposit-unknown-order.json
[093 u3-outsider-accept] outsider acceptOrder REVERT ErrUnauthorized tx=0xa6720df46f7ba88b0ff90adc02a64b42ed719820f8b9ea6eb81e65df35f1790f block=69622846
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 69622846: PASS
  not out of gas (30953 of 1500000): PASS
  evidence: 093-u3-outsider-accept.json
[094 u3-accept] contractor acceptOrder ok tx=0x7a608520aa652685d99eec7067865934150a4ad807732b68246eb6005be813d5 block=69622859 gas=39857
  Accepted orderId=13 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 094-u3-accept.json
[095 u3-accept-twice] contractor acceptOrder REVERT ErrInvalidState tx=0x95844ec577c695220e2d7504a05857bcaa1bf629e6cab3903412e819cf41c874 block=69622871
  expected revert ErrInvalidState: PASS
  mined and reverted in block 69622871: PASS
  not out of gas (28807 of 1500000): PASS
  evidence: 095-u3-accept-twice.json
[096 u3-top-up] client depositEscrow ok tx=0x2f8a76fef0ce3aabb009b94238126d465b43599b0700bb384c0774695f1b71f6 block=69622884 gas=38939
  EscrowDeposited orderId=13 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=2000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  events EscrowDeposited (saw EscrowDeposited): PASS
  evidence: 096-u3-top-up.json
[097 u3-outsider-extend-due] outsider extendDue REVERT ErrUnauthorized tx=0x52c9dbfcdf744d7c25ab7825be351f68fe01f38086e115c528103a0237e91d89 block=69622896
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 69622896: PASS
  not out of gas (24031 of 1500000): PASS
  evidence: 097-u3-outsider-extend-due.json
[098 u3-extend-due-not-later] client extendDue REVERT ErrInvalidState tx=0xaad4f666a4c0fac37dd09099e629cfa5225be68ad6016d5eda80bb8d817d8e67 block=69622908
  expected revert ErrInvalidState: PASS
  mined and reverted in block 69622908: PASS
  not out of gas (26385 of 1500000): PASS
  evidence: 098-u3-extend-due-not-later.json
[099 u3-extend-due] client extendDue ok tx=0x1f0f6e8edde28e6cca0ca1bb718ddbac2eab06091cfa3fcccb6bfe10ff155dd3 block=69622921 gas=31441
  DueExtended orderId=13 oldDueSec=86400 newDueSec=172800 actor=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events DueExtended (saw DueExtended): PASS
  evidence: 099-u3-extend-due.json
[100 u3-client-extend-review] client extendReview REVERT ErrUnauthorized tx=0x0a5680e887fd4e9d5141bf68e5eb457c749a9d7b293d5fbb5fea3a04f41aa3a1 block=69622933
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 69622933: PASS
  not out of gas (24014 of 1500000): PASS
  evidence: 100-u3-client-extend-review.json
[101 u3-extend-review-not-later] contractor extendReview REVERT ErrInvalidState tx=0x430445ecaf4b812b6476cb6defc6716a4ea87e0a90780bb953c40eda090808f9 block=69622946
  expected revert ErrInvalidState: PASS
  mined and reverted in block 69622946: PASS
  not out of gas (28377 of 1500000): PASS
  evidence: 101-u3-extend-review-not-later.json
[102 u3-extend-review-executing] contractor extendReview ok tx=0xcaf346a4b6cb9eb9b752ea93ac23bc5b04c59a5f71b7937f62a6435e8ca6ec91 block=69622958 gas=33407
  ReviewExtended orderId=13 oldRevSec=86400 newRevSec=172800 actor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events ReviewExtended (saw ReviewExtended): PASS
  evidence: 102-u3-extend-review-executing.json
[103 u3-contractor-cancel-executing] contractor cancelOrder ok tx=0x60e18909429162e60d61113263dd554b7b1c7e7521eb3606a7246380a9f3951a block=69622971 gas=60321
  BalanceCredited orderId=13 to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=2000000000000 kind=Refund
  Cancelled orderId=13 cancelledBy=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  evidence: 103-u3-contractor-cancel-executing.json
[104 u3-deposit-cancelled] client depositEscrow REVERT ErrFrozen tx=0xf75f1e72e68731ae3b033769e4efc53fe8fcb9cc96f9875a9e9fc3d4d681b43f block=69622983
  expected revert ErrFrozen: PASS
  mined and reverted in block 69622983: PASS
  not out of gas (33854 of 1500000): PASS
  evidence: 104-u3-deposit-cancelled.json
[105 u3-cancel-cancelled] client cancelOrder REVERT ErrInvalidState tx=0x0619d1b721379f94879733e0c48666b01aac28bf23dd4703cb8ce909c8fdc559 block=69622995
  expected revert ErrInvalidState: PASS
  mined and reverted in block 69622995: PASS
  not out of gas (28910 of 1500000): PASS
  evidence: 105-u3-cancel-cancelled.json
[106 u4-create] client createOrder ok tx=0xff0b0d6c321a30ae800ca7738eca0a478e7090e643ae87e94c5a729bc4d2d856 block=69623007 gas=171890
  OrderCreated orderId=14 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=14 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  evidence: 106-u4-create.json
[107 u4-ready-initialized] contractor markReady REVERT ErrInvalidState tx=0xb7db5600e07c40858fae4205d5b492c873a6a3734107af28bb15804aa1db2974 block=69623020
  expected revert ErrInvalidState: PASS
  mined and reverted in block 69623020: PASS
  not out of gas (28875 of 1500000): PASS
  evidence: 107-u4-ready-initialized.json
[108 u4-approve-initialized] client approveReceipt REVERT ErrInvalidState tx=0x4a6c835148858777bfdc7f956b27e7f59e47ce8b15e728baebdfb45e4517691a block=69623032
  expected revert ErrInvalidState: PASS
  mined and reverted in block 69623032: PASS
  not out of gas (29004 of 1500000): PASS
  evidence: 108-u4-approve-initialized.json
[109 u4-dispute-initialized] client raiseDispute REVERT ErrInvalidState tx=0x4e010815452f93a997eb95772f59f30fb5b2ce47441432abca3150ca6236ef1e block=69623044
  expected revert ErrInvalidState: PASS
  mined and reverted in block 69623044: PASS
  not out of gas (29047 of 1500000): PASS
  evidence: 109-u4-dispute-initialized.json
[110 u4-extend-due-initialized] client extendDue REVERT ErrInvalidState tx=0x28b27877cfae0c2b0462bbe6517cb9b179a339f87126b8ba83c503c2ce0061a2 block=69623056
  expected revert ErrInvalidState: PASS
  mined and reverted in block 69623056: PASS
  not out of gas (26209 of 1500000): PASS
  evidence: 110-u4-extend-due-initialized.json
[111 u4-extend-review-initialized] contractor extendReview REVERT ErrInvalidState tx=0x869adc96c6aa899634b1182a9532f8dc1760af5f8566a05c26892f9a5dee1a42 block=69623069
  expected revert ErrInvalidState: PASS
  mined and reverted in block 69623069: PASS
  not out of gas (26387 of 1500000): PASS
  evidence: 111-u4-extend-review-initialized.json
[112 u4-timeout-settle-initialized] outsider timeoutSettle REVERT ErrInvalidState tx=0xc0839ebf7eb2827e46c3432b2b5d55f3a6329adb5e544e87d33aa7a2f6bd0ea1 block=69623081
  expected revert ErrInvalidState: PASS
  mined and reverted in block 69623081: PASS
  not out of gas (28854 of 1500000): PASS
  evidence: 112-u4-timeout-settle-initialized.json
[113 u4-settle-initialized] outsider settleWithSigs REVERT ErrInvalidState tx=0xa652a63cb16fbd28538a5f011384a90a7abd678d4c5cef48115ab9103655787c block=69623093
  expected revert ErrInvalidState: PASS
  mined and reverted in block 69623093: PASS
  not out of gas (31360 of 1500000): PASS
  evidence: 113-u4-settle-initialized.json
[114 u4-forfeit-initialized] outsider timeoutForfeit REVERT ErrInvalidState tx=0x9847a5d44db1e0bdefb3f532efdd1d5ba6e782fd34af8dc36797a68b42555c82 block=69623105
  expected revert ErrInvalidState: PASS
  mined and reverted in block 69623105: PASS
  not out of gas (28852 of 1500000): PASS
  evidence: 114-u4-forfeit-initialized.json
[115 u4-outsider-cancel-initialized] outsider cancelOrder REVERT ErrUnauthorized tx=0x3ddc09ea8ff9387e872628c84d91b2f42af87a6be62e165e0c6b7db19cf08b36 block=69623117
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 69623117: PASS
  not out of gas (33113 of 1500000): PASS
  evidence: 115-u4-outsider-cancel-initialized.json
[116 u4-contractor-cancel-unfunded] contractor cancelOrder ok tx=0x7b45911e0b5bce5c9a9617c41d5d4d51483d9e836b8a49f7e392f523b6c28a28 block=69623130 gas=37005
  Cancelled orderId=14 cancelledBy=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events Cancelled (saw Cancelled): PASS
  evidence: 116-u4-contractor-cancel-unfunded.json
[117 u5-create] client createOrder ok tx=0xd50110b2e7a64b98b8c960e2c07fcd70eedc0cc7e32413efc9b78a908295c958 block=69623142 gas=171890
  OrderCreated orderId=15 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=15 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  evidence: 117-u5-create.json
[118 u5-gift] outsider depositEscrow ok tx=0xe0de02c39b989e2e28c144ba3ed9f2c169b47869ba00b1685566358ff5301eff block=69623154 gas=56039
  EscrowDeposited orderId=15 from=0x96211b8c00003070da8740c280791774ec0caf7b(outsider) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  events EscrowDeposited (saw EscrowDeposited): PASS
  expect EscrowDeposited.from=outsider: PASS
  evidence: 118-u5-gift.json
[119 u5-gifter-cancel] outsider cancelOrder REVERT ErrUnauthorized tx=0x49988930eb8ceb9f4e9f82162d01af314fff313d5533edf92f1927b4875819bb block=69623166
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 69623166: PASS
  not out of gas (33113 of 1500000): PASS
  evidence: 119-u5-gifter-cancel.json
[120 u5-client-cancel-initialized] client cancelOrder ok tx=0xd42e1ddf39dceeed371367d2c8e1329bc634eff4144e7a5d7a4d8448df6e9f3b block=69623178 gas=41052
  BalanceCredited orderId=15 to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Refund
  Cancelled orderId=15 cancelledBy=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  expect BalanceCredited.to=client: PASS
  expect BalanceCredited.amount=1000000000000: PASS
  evidence: 120-u5-client-cancel-initialized.json
[121 u5-gifter-credited-nothing] withdrawableOf 0x0000000000000000000000000000000000000000 0x96211B8C00003070DA8740c280791774Ec0CAf7B = 0, want 0: PASS
[122 u6-create] client createAndDeposit ok tx=0x35853de0eeea1f11f6daeff11422f9c6138aa10ed38eeff8be601e500f84b0f0 block=69623192 gas=198451
  OrderCreated orderId=16 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=16 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=16 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 122-u6-create.json
[123 u6-accept] contractor acceptOrder ok tx=0xc80cf946a71b348d92019f7676178e1c726e0cfc15a12afa27a7655db390bd66 block=69623204 gas=39857
  Accepted orderId=16 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 123-u6-accept.json
[124 u6-ready] contractor markReady ok tx=0x0dc44a224675ce19e475184eacbb54f16ff7c0381621cb64b4b239502b79c5bc block=69623217 gas=38219
  ReadyMarked orderId=16 readyAt=1796846512
  events ReadyMarked (saw ReadyMarked): PASS
  evidence: 124-u6-ready.json
[125 u6-extend-review-reviewing] contractor extendReview ok tx=0x252f49716bc8a65ecb9212ab13ce95863adc4876243a719e799f57fd5c6d9e47 block=69623229 gas=33576
  ReviewExtended orderId=16 oldRevSec=86400 newRevSec=172800 actor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events ReviewExtended (saw ReviewExtended): PASS
  evidence: 125-u6-extend-review-reviewing.json
[126 u6-contractor-cancel-reviewing] contractor cancelOrder ok tx=0xf32ec5e02182f72ad2d29625922d54ef28284f10ca278d32e55741775b54d5c4 block=69623241 gas=47640
  BalanceCredited orderId=16 to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Refund
  Cancelled orderId=16 cancelledBy=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  evidence: 126-u6-contractor-cancel-reviewing.json
[127 d1-create] client createAndDeposit ok tx=0x44dc3e03106b216204c4a3bd251c50ea2838c7a87ef8f84aaacdf92c55128f9d block=69623253 gas=198451
  OrderCreated orderId=17 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=17 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=17 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 127-d1-create.json
[128 d1-accept] contractor acceptOrder ok tx=0xb437d63f3bb2f5937f822bd841f6fef420ba3f4ae71553c34ca3ae5cad97d7c6 block=69623266 gas=39857
  Accepted orderId=17 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 128-d1-accept.json
[129 d1-settle-executing] outsider settleWithSigs REVERT ErrInvalidState tx=0x95f7bad376811bb94519dcfc4c34ec5dd7e6d211d321e4ca7620af125682e6e2 block=69623278
  expected revert ErrInvalidState: PASS
  mined and reverted in block 69623278: PASS
  not out of gas (31360 of 1500000): PASS
  evidence: 129-d1-settle-executing.json
[130 d1-outsider-dispute] outsider raiseDispute REVERT ErrUnauthorized tx=0xf2f351234016aa5129af679133ed90522a4afa2b47e1110d893a3ac015823fa1 block=69623290
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 69623290: PASS
  not out of gas (35918 of 1500000): PASS
  evidence: 130-d1-outsider-dispute.json
[131 d1-dispute] client raiseDispute ok tx=0x1a07c6c99aa144a3e2d220f12238062d3407bfba8debc59cdf0d13de0e62ab86 block=69623302 gas=38674
  DisputeRaised orderId=17 by=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events DisputeRaised (saw DisputeRaised): PASS
  expect DisputeRaised.by=client: PASS
  evidence: 131-d1-dispute.json
[132 d1-deposit-disputing] client depositEscrow REVERT ErrFrozen tx=0xfb3b23b930b2434d4ef6bc0d5a3aba6a0077e6d2f1f8bb52f3cb08f7e165886c block=69623315
  expected revert ErrFrozen: PASS
  mined and reverted in block 69623315: PASS
  not out of gas (33356 of 1500000): PASS
  evidence: 132-d1-deposit-disputing.json
[133 sig-d1-contractor] contractor signed Settlement order=17 amount=1000000000000 proposer=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) acceptor=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) nonce=0 deadline=1796932933
[134 sig-d1-client] client signed Settlement order=17 amount=1000000000000 proposer=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) acceptor=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) nonce=0 deadline=1796932933
[135 sig-d1-outsider] outsider signed Settlement order=17 amount=1000000000000 proposer=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) acceptor=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) nonce=0 deadline=1796932933
[136 d1-deadline-passed] outsider settleWithSigs REVERT ErrExpired tx=0xc3d653dba76fa00aba5a6119f59b4e815437b20e14a4de99682e27fb2bd4822e block=69623330
  expected revert ErrExpired: PASS
  mined and reverted in block 69623330: PASS
  not out of gas (35983 of 1500000): PASS
  evidence: 136-d1-deadline-passed.json
[137 d1-over-escrow] outsider settleWithSigs REVERT ErrOverEscrow tx=0x7999f33e0f7aba7044f0f4e4572cbe701939ce8d35a6cd1e28896fd9475a1c6c block=69623342
  expected revert ErrOverEscrow: PASS
  mined and reverted in block 69623342: PASS
  not out of gas (38163 of 1500000): PASS
  evidence: 137-d1-over-escrow.json
[138 d1-outsider-as-proposer] outsider settleWithSigs REVERT ErrUnauthorized tx=0xa9ff95b5d8ed4a602d6ca4ea579a76f86a53c819022a0b60c96ec9eb13790f92 block=69623354
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 69623354: PASS
  not out of gas (42477 of 1500000): PASS
  evidence: 138-d1-outsider-as-proposer.json
[139 d1-wrong-nonce] outsider settleWithSigs REVERT ErrReplay tx=0x66476aa293a87ee660f044810453f71233b8b65b5c7dcd590add2e2ff02a0e95 block=69623367
  expected revert ErrReplay: PASS
  mined and reverted in block 69623367: PASS
  not out of gas (44929 of 1500000): PASS
  evidence: 139-d1-wrong-nonce.json
[140 d1-forged-proposer-sig] outsider settleWithSigs REVERT ErrBadSig tx=0xc4eccc766908152573e840c7c94063a3b2098866cb0188135dc10b869c858a5b block=69623379
  expected revert ErrBadSig: PASS
  mined and reverted in block 69623379: PASS
  not out of gas (72428 of 1500000): PASS
  evidence: 140-d1-forged-proposer-sig.json
[141 d1-forged-acceptor-sig] outsider settleWithSigs REVERT ErrBadSig tx=0xdaac03b8ef25f44059fc0ca4d867e8778fc5f07a65b1632869e58c394a159afd block=69623391
  expected revert ErrBadSig: PASS
  mined and reverted in block 69623391: PASS
  not out of gas (78950 of 1500000): PASS
  evidence: 141-d1-forged-acceptor-sig.json
[142 d1-settle] outsider settleWithSigs ok tx=0xe3a5898667552e037655b155e7fabe69b2c8059ec198c44997935972467ee008 block=69623403 gas=92560
  AmountSettled orderId=17 proposer=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) acceptor=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amountToSeller=1000000000000 nonce=0
  BalanceCredited orderId=17 to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Payout
  Settled orderId=17 amountToSeller=1000000000000 escrow=1000000000000 actor=Negotiated
  events AmountSettled,BalanceCredited,Settled (saw AmountSettled,BalanceCredited,Settled): PASS
  expect Settled.actor=Negotiated: PASS
  evidence: 142-d1-settle.json
[143 d1-nonce-used] nonces 17 0x44a77F4efb6449f12D6fd899e64F16Ba09a3F252 = 1, want 1: PASS
[144 d1-replay] outsider settleWithSigs REVERT ErrInvalidState tx=0x4d63c178c20ca253a66e9287a274ca671d80144f2f5d46f97bc0bc75b87f598e block=69623417
  expected revert ErrInvalidState: PASS
  mined and reverted in block 69623417: PASS
  not out of gas (33748 of 1500000): PASS
  evidence: 144-d1-replay.json
[145 d1-deposit-settled] client depositEscrow REVERT ErrFrozen tx=0xa70376305ee05424fdf310d9affb986e2a07f82f27a2519514948cbc909e8443 block=69623429
  expected revert ErrFrozen: PASS
  mined and reverted in block 69623429: PASS
  not out of gas (33522 of 1500000): PASS
  evidence: 145-d1-deposit-settled.json
[146 d1-cancel-settled] client cancelOrder REVERT ErrInvalidState tx=0x47e8e829a1f1ece75b10f321e5663a827f77b3a302b8d1982ac77b388b2b5d34 block=69623441
  expected revert ErrInvalidState: PASS
  mined and reverted in block 69623441: PASS
  not out of gas (28910 of 1500000): PASS
  evidence: 146-d1-cancel-settled.json
[147 d2-create] client createAndDeposit ok tx=0x05fbfc30e8c74fb67ccc368dafd6f1d38cd51cceba7f1410ab9826301276f6c5 block=69623453 gas=204211
  OrderCreated orderId=18 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0xf437675214dbbfd8ed937a6ed3231a914745e4f7(feeto) feeBps=100
  EscrowDeposited orderId=18 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=18 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 147-d2-create.json
[148 d2-accept] contractor acceptOrder ok tx=0x0084e74bffdc9e9174f4bfa8916d0c0b406bdf205832864be6e2acfe29838e62 block=69623466 gas=39857
  Accepted orderId=18 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 148-d2-accept.json
[149 d2-ready] contractor markReady ok tx=0x303b3ee2d64f3e18a32dc63448f32d84ec1174ebbe2c689ca1033fff814186bd block=69623478 gas=38219
  ReadyMarked orderId=18 readyAt=1796846564
  events ReadyMarked (saw ReadyMarked): PASS
  evidence: 149-d2-ready.json
[150 d2-dispute-reviewing] contractor raiseDispute ok tx=0xd7ce9d9c0cbfa9f823fb2330535d63664a33c82f24d8249d575cc262aac10b99 block=69623490 gas=42980
  DisputeRaised orderId=18 by=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events DisputeRaised (saw DisputeRaised): PASS
  expect DisputeRaised.by=contractor: PASS
  evidence: 150-d2-dispute-reviewing.json
[151 sig-d2-client] client signed Settlement order=18 amount=0 proposer=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) acceptor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) nonce=0 deadline=1796932968
[152 sig-d2-contractor] contractor signed Settlement order=18 amount=0 proposer=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) acceptor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) nonce=0 deadline=1796932968
[153 d2-settle-nothing-to-seller] contractor settleWithSigs ok tx=0x80ddfb5985dae681e9567d0cac35ad1e4eb9cbe29d1d02d06c97035241c144e6 block=69623504 gas=90162
  AmountSettled orderId=18 proposer=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) acceptor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) amountToSeller=0 nonce=0
  BalanceCredited orderId=18 to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Refund
  Settled orderId=18 amountToSeller=0 escrow=1000000000000 actor=Negotiated
  events AmountSettled,BalanceCredited,Settled (saw AmountSettled,BalanceCredited,Settled): PASS
  evidence: 153-d2-settle-nothing-to-seller.json
[154 w1-wallet-creates] outsider execute ok tx=0x87fb1d48524acb21bcb21fb8a20937257c3c46d779ccd98dede10d3c122df616 block=69623516 gas=176683
  OrderCreated orderId=19 client=0x0b38d50151a458b7d2952173dc72a37ddc4dfd05(wallet) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=19 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  expect OrderCreated.client=wallet: PASS
  evidence: 154-w1-wallet-creates.json
[155 w1-wallet-is-client] order 19
  client       0x0b38d50151a458b7d2952173dc72a37ddc4dfd05(wallet), want wallet: PASS
[156 w1-gift] outsider depositEscrow ok tx=0xe2d95981e3cbd796c4c8912747944fc15b70f15ea4c91859d31120db5f8b81c5 block=69623530 gas=56039
  EscrowDeposited orderId=19 from=0x96211b8c00003070da8740c280791774ec0caf7b(outsider) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  events EscrowDeposited (saw EscrowDeposited): PASS
  evidence: 156-w1-gift.json
[157 w1-accept] contractor acceptOrder ok tx=0xb12d060da096407d93a23c94d33fa211fd610c96fdb5e7cf7249e0553f50d04b block=69623542 gas=39857
  Accepted orderId=19 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 157-w1-accept.json
[158 w1-dispute] contractor raiseDispute ok tx=0x1f2457177d8e22273dc91e6b91b674068cd4f4633903a03c5ac9cff09abe7dc2 block=69623554 gas=40811
  DisputeRaised orderId=19 by=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events DisputeRaised (saw DisputeRaised): PASS
  evidence: 158-w1-dispute.json
[159 sig-w1-owner] outsider signed Settlement order=19 amount=300000000000 proposer=0x0b38d50151a458b7d2952173dc72a37ddc4dfd05(wallet) acceptor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) nonce=0 deadline=1796932981
[160 sig-w1-not-owner] client signed Settlement order=19 amount=300000000000 proposer=0x0b38d50151a458b7d2952173dc72a37ddc4dfd05(wallet) acceptor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) nonce=0 deadline=1796932981
[161 sig-w1-contractor] contractor signed Settlement order=19 amount=300000000000 proposer=0x0b38d50151a458b7d2952173dc72a37ddc4dfd05(wallet) acceptor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) nonce=0 deadline=1796932981
[162 w1-non-owner-set-mode] contractor setMode REVERT wallet: not owner tx=0xaf525859b62c1f9176ebfe9674cb866f2e49defffeb5443ebe7d8f5b5cbe81cf block=69623569
  expected revert wallet: not owner: PASS
  mined and reverted in block 69623569: PASS
  not out of gas (21604 of 1500000): PASS
  evidence: 162-w1-non-owner-set-mode.json
[163 w1-non-owner-execute] contractor execute REVERT wallet: not owner tx=0xabddac59954e774a948a658de4e4c5599a1dc31838a586d608cd80dd3195869f block=69623582
  expected revert wallet: not owner: PASS
  mined and reverted in block 69623582: PASS
  not out of gas (23070 of 1500000): PASS
  evidence: 163-w1-non-owner-execute.json
[164 w1-not-owner-signature] contractor settleWithSigs REVERT ErrBadSig tx=0x98c537ddd33633ff31efe78525ae36c59ac93ef7775adb2bb8420668c6a60aa4 block=69623594
  expected revert ErrBadSig: PASS
  mined and reverted in block 69623594: PASS
  not out of gas (75427 of 1500000): PASS
  evidence: 164-w1-not-owner-signature.json
[165 w1-malformed-signature] contractor settleWithSigs REVERT ErrBadSig tx=0x7584984abed6ef8a8129f15efb75d1b29dd69a8042ffcd0ae07cb2fde42c771a block=69623606
  expected revert ErrBadSig: PASS
  mined and reverted in block 69623606: PASS
  not out of gas (70849 of 1500000): PASS
  evidence: 165-w1-malformed-signature.json
[166 w1-mode-1] outsider setMode ok tx=0x1a845b0147b9621a7750d7756ee3926be9528422be3fc20e78655a01cd19ed5d block=69623618 gas=43661
  evidence: 166-w1-mode-1.json
[167 w1-mode-1-refuses] contractor settleWithSigs REVERT ErrBadSig tx=0x34c5816171655bb343f78f54688964c426d933d32dd901fa53a896a721ac6042 block=69623630
  expected revert ErrBadSig: PASS
  mined and reverted in block 69623630: PASS
  not out of gas (71662 of 1500000): PASS
  evidence: 167-w1-mode-1-refuses.json
[168 w1-mode-2] outsider setMode ok tx=0x865c1032c5216fb945aa427d43fe3772813136f25261e7730b9991e793d8200a block=69623642 gas=26561
  evidence: 168-w1-mode-2.json
[169 w1-mode-2-refuses] contractor settleWithSigs REVERT ErrBadSig tx=0x95e78284270d58524c8f326b08838904c9c638f2fa76ff869243fee3fc2e4387 block=69623654
  expected revert ErrBadSig: PASS
  mined and reverted in block 69623654: PASS
  not out of gas (71548 of 1500000): PASS
  evidence: 169-w1-mode-2-refuses.json
[170 w1-mode-3] outsider setMode ok tx=0xfcca8f21b66e5d6891ed7be210ec9cb41cb24d39013dbee019bfac603d6901d1 block=69623666 gas=26561
  evidence: 170-w1-mode-3.json
[171 w1-mode-3-refuses] contractor settleWithSigs REVERT ErrBadSig tx=0x08b574185a00e49fdc5fe27306ccb2adee5890e08f87b243feb3e701f9f70ade block=69623678
  expected revert ErrBadSig: PASS
  mined and reverted in block 69623678: PASS
  not out of gas (71511 of 1500000): PASS
  evidence: 171-w1-mode-3-refuses.json
[172 w1-mode-valid] outsider setMode ok tx=0x95716523be3b0335eea1edd88ea154d70dc79fc3fbf69f34d5a212214b258af7 block=69623690 gas=21749
  evidence: 172-w1-mode-valid.json
[173 w1-settle] contractor settleWithSigs ok tx=0x05be30d428958923a880b7132f647556de47dcfc062d5cbe605befb311e24b52 block=69623702 gas=118377
  AmountSettled orderId=19 proposer=0x0b38d50151a458b7d2952173dc72a37ddc4dfd05(wallet) acceptor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) amountToSeller=300000000000 nonce=0
  BalanceCredited orderId=19 to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=300000000000 kind=Payout
  BalanceCredited orderId=19 to=0x0b38d50151a458b7d2952173dc72a37ddc4dfd05(wallet) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=700000000000 kind=Refund
  Settled orderId=19 amountToSeller=300000000000 escrow=1000000000000 actor=Negotiated
  events AmountSettled,BalanceCredited,BalanceCredited,Settled (saw AmountSettled,BalanceCredited,BalanceCredited,Settled): PASS
  expect AmountSettled.proposer=wallet: PASS
  evidence: 173-w1-settle.json
[174 w1-wallet-withdraw] outsider execute ok tx=0x50a0d1136bbfb38e4e7f60380e84f177d15f4fc2bfbe135eb8db3b4f2adf49b0 block=69623715 gas=37801
  BalanceWithdrawn to=0x0b38d50151a458b7d2952173dc72a37ddc4dfd05(wallet) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=700000000000
  events BalanceWithdrawn (saw BalanceWithdrawn): PASS
  expect BalanceWithdrawn.to=wallet: PASS
  evidence: 174-w1-wallet-withdraw.json
[175 w1-wallet-withdraw-again] outsider execute REVERT ErrZeroAmount tx=0x8c8ab783134d73fbda3f6a3ad2a80ec216fed3f337d77fbe2c09183a34d6f8cd block=69623728
  expected revert ErrZeroAmount: PASS
  mined and reverted in block 69623728: PASS
  not out of gas (33414 of 1500000): PASS
  evidence: 175-w1-wallet-withdraw-again.json
[176 p-create] client createOrder ok tx=0x652e6c9e8a173121e3a0ecc935cae2c8c2820c61a542efb5eddfce0b6c62f41f block=69623740 gas=172130
  OrderCreated orderId=20 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x6937b199b93f323aae9f6dec9e8d191782dc4093(probe) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=20 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  evidence: 176-p-create.json
[177 p-arm] client arm ok tx=0x43165a6ddd8e5f3d6df252e2c1bb9a845d27981bf76c4999d0f8f861c2df01b2 block=69623753 gas=1238847
  evidence: 177-p-arm.json
[178 p-deposit-reenters] client depositEscrow ok tx=0x0e9139e55bf5e842ee47c66bc1e77fe1daa4904a71ec7d78905c786a3a58a5b6 block=69623765 gas=581442
  Transfer from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) to=0x355cf406f859b2fd7fb0355364e7f98d37ddf774(core) value=1000000000000000000
  EscrowDeposited orderId=20 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000000000 newEscrow=1000000000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  evidence: 178-p-deposit-reenters.json
[179 p-reentries-refused] errorCount  = 13, want 13: PASS
[180 p-reentries-succeeded] succeeded  = 0, want 0: PASS
[181 p-reentry-0] errors 0 = 0x4aca85c5, want 0x4aca85c5: PASS
[182 p-reentry-1] errors 1 = 0x4aca85c5, want 0x4aca85c5: PASS
[183 p-reentry-2] errors 2 = 0x4aca85c5, want 0x4aca85c5: PASS
[184 p-reentry-3] errors 3 = 0x4aca85c5, want 0x4aca85c5: PASS
[185 p-reentry-4] errors 4 = 0x4aca85c5, want 0x4aca85c5: PASS
[186 p-reentry-5] errors 5 = 0x4aca85c5, want 0x4aca85c5: PASS
[187 p-reentry-6] errors 6 = 0x4aca85c5, want 0x4aca85c5: PASS
[188 p-reentry-7] errors 7 = 0x4aca85c5, want 0x4aca85c5: PASS
[189 p-reentry-8] errors 8 = 0x4aca85c5, want 0x4aca85c5: PASS
[190 p-reentry-9] errors 9 = 0x4aca85c5, want 0x4aca85c5: PASS
[191 p-reentry-10] errors 10 = 0x4aca85c5, want 0x4aca85c5: PASS
[192 p-reentry-11] errors 11 = 0x4aca85c5, want 0x4aca85c5: PASS
[193 p-reentry-12] errors 12 = 0x4aca85c5, want 0x4aca85c5: PASS
[194 p-order] order 20
  state        Initialized, want Initialized: PASS
  escrow       1000000000000000000, want 1000000000000000000: PASS
  forfeitPolicy Donate, want Donate: PASS
[195 r-rejector-creates] outsider exec ok tx=0xa54847fe5aa8c9cd8bf4223812adb1442f8d46ba6cca5972208f4dfaf8cd5b66 block=69623799 gas=176362
  OrderCreated orderId=21 client=0x739868e9ee22cd02cf7754ec2912b9be0add2931(rejector) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=21 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  expect OrderCreated.client=rejector: PASS
  evidence: 195-r-rejector-creates.json
[196 r-gift] outsider depositEscrow ok tx=0xb63f7e39228281493c99b246066fe0f92e11a48bffeba998964629432b58b82f block=69623812 gas=56039
  EscrowDeposited orderId=21 from=0x96211b8c00003070da8740c280791774ec0caf7b(outsider) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  events EscrowDeposited (saw EscrowDeposited): PASS
  evidence: 196-r-gift.json
[197 r-contractor-cancel] contractor cancelOrder ok tx=0x8045bfda765818f1c0ef684d5e333b65c9e449f432f9afb568a971b6290a06c0 block=69623824 gas=60289
  BalanceCredited orderId=21 to=0x739868e9ee22cd02cf7754ec2912b9be0add2931(rejector) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Refund
  Cancelled orderId=21 cancelledBy=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  evidence: 197-r-contractor-cancel.json
[198 r-withdraw-eth-fails] outsider exec REVERT ETH transfer failed tx=0xa365f72ce476d2fc08d8a0149a7408a08e593da5808ac71309a873016212b4a8 block=69623836
  expected revert ETH transfer failed: PASS
  mined and reverted in block 69623836: PASS
  not out of gas (43201 of 1500000): PASS
  evidence: 198-r-withdraw-eth-fails.json
[199 s2-create] client createAndDeposit ok tx=0x9ab251e7c27107a2ca3cf929b8f3db697487ceef016316ef6893b10493927338 block=69623848 gas=221648
  OrderCreated orderId=22 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x699e56cce52a9d56211e6162e027302832912e73(skim) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  Transfer from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) to=0x355cf406f859b2fd7fb0355364e7f98d37ddf774(core) value=1000000000000000000
  EscrowDeposited orderId=22 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000000000 newEscrow=1000000000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=22 policy=1
  evidence: 199-s2-create.json
[200 s2-contractor-cancel] contractor cancelOrder ok tx=0x2c50a1ab2a3dddc1f4d40aec078050c31264b80a398e575ad44f16b4c0e44c66 block=69624011 gas=60289
  BalanceCredited orderId=22 to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x699e56cce52a9d56211e6162e027302832912e73(skim) amount=1000000000000000000 kind=Refund
  Cancelled orderId=22 cancelledBy=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  evidence: 200-s2-contractor-cancel.json
[201 skim-extra-out] gov configure ok tx=0xea7e36b93a644ec1232de2e254f74894bbcd191fcb299017c8220722f0d87bd1 block=69624023 gas=27394
  evidence: 201-skim-extra-out.json
[202 s2-withdraw-extra-out] client withdraw REVERT Fee-on-transfer not supported tx=0xccfcca5969ecb79952432c28f3588455a2eec607029bce8347601732f0d3e024 block=69624035
  expected revert Fee-on-transfer not supported: PASS
  mined and reverted in block 69624035: PASS
  not out of gas (77207 of 1500000): PASS
  evidence: 202-s2-withdraw-extra-out.json
[203 skim-in] gov configure ok tx=0x215eac334ff7e268ce79d6f1e9973818d23661c96989042a107c205fde7147ec block=69624047 gas=27394
  evidence: 203-skim-in.json
[204 s3-create] client createOrder ok tx=0x6b199e6e4b6302c7fa6c180e4cc3b8a84fd55c92aab79c097de75bee59829f79 block=69624059 gas=172130
  OrderCreated orderId=23 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x699e56cce52a9d56211e6162e027302832912e73(skim) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=23 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  evidence: 204-s3-create.json
[205 s3-deposit-short] client depositEscrow REVERT Transfer amount mismatch tx=0xf9a9a4f4665e21bb305ed5573eeab358fe8c222cf5f0a74703a3c6854df31600 block=69624072
  expected revert Transfer amount mismatch: PASS
  mined and reverted in block 69624072: PASS
  not out of gas (81736 of 1500000): PASS
  evidence: 205-s3-deposit-short.json
[206 skim-plain-again] gov configure ok tx=0x3287dfb817ca35572fbcb3164f7167c34c22a7918c453b17b61a297a35a15987 block=69624084 gas=27382
  evidence: 206-skim-plain-again.json
[207 s2-withdraw] client withdraw ok tx=0x6dc38747c87c555e7ec13ff86137b54347d705385a9d74449161132593f36676 block=69624096 gas=46612
  Transfer from=0x355cf406f859b2fd7fb0355364e7f98d37ddf774(core) to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) value=1000000000000000000
  BalanceWithdrawn to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x699e56cce52a9d56211e6162e027302832912e73(skim) amount=1000000000000000000
  evidence: 207-s2-withdraw.json
[208 core2-fee-without-validator] client createOrder REVERT ErrUnauthorized tx=0xa15829629b98c3da0627e7bd164e1c376f0943f1a60066ba4eb0174f4a46d2c1 block=69624108
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 69624108: PASS
  not out of gas (28024 of 1500000): PASS
  evidence: 208-core2-fee-without-validator.json
[209 core2-outsider-set-validator] outsider setFeeValidator REVERT ErrUnauthorized tx=0x47cd58969ea0f9d41ea573e193dd619678c88b67e146b46824e8ee4427a9f496 block=69624120
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 69624120: PASS
  not out of gas (24002 of 1500000): PASS
  evidence: 209-core2-outsider-set-validator.json
[210 core2-set-reject-validator] gov setFeeValidator ok tx=0x89a007414d26057bf5d6f4439c493b1b30c6fb05eda8a451cecf780d8be09e21 block=69624132 gas=47480
  FeeValidatorUpdated prev=0x0000000000000000000000000000000000000000(ETH/zero) next=0x779dacd7436b3faf39424b7213fc258a84162d38(rejectv)
  events FeeValidatorUpdated (saw FeeValidatorUpdated): PASS
  evidence: 210-core2-set-reject-validator.json
[211 core2-fee-rejected] client createOrder REVERT ErrUnauthorized tx=0xaeb928fe34171a30c6ef1480e181b16871b7c5b2c6062d469b74029ae83096be block=69624144
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 69624144: PASS
  not out of gas (31346 of 1500000): PASS
  evidence: 211-core2-fee-rejected.json
[212 core2-order] client createOrder ok tx=0x691aa041d67a6146bab3df4b1c99f8ea074547f9c7bbcdf514712eccec1390f5 block=69624156 gas=171890
  OrderCreated orderId=1 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=1 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  evidence: 212-core2-order.json
[213 core2-outsider-set-governance] outsider setGovernance REVERT ErrUnauthorized tx=0x97048c6ab96a4094ac29d590542fc609496beaa9abec24870450b5d174fb3d3f block=69624169
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 69624169: PASS
  not out of gas (23958 of 1500000): PASS
  evidence: 213-core2-outsider-set-governance.json
[214 core2-set-governance-zero] gov setGovernance REVERT ErrZeroAddress tx=0x975c2b68baefb71fdd3db88e58378eabce4948c4780ba1b9dfaa27cb780dd5b4 block=69624181
  expected revert ErrZeroAddress: PASS
  mined and reverted in block 69624181: PASS
  not out of gas (23753 of 1500000): PASS
  evidence: 214-core2-set-governance-zero.json
[215 core2-set-governance] gov setGovernance ok tx=0x1555560fca452ff05eef61e64675b1364c7c57de2699a2d7641ace5e3d40f673 block=69624193 gas=47752
  GovernanceTransferStarted prevGovernance=0xf78137cdb920bf021ffce964bf4d48e729991dca(gov) newGovernance=0x91dd932de72414e6f0a510ef17695e6a2ce63077(newgov)
  events GovernanceTransferStarted (saw GovernanceTransferStarted): PASS
  evidence: 215-core2-set-governance.json
[216 core2-outsider-accept-governance] outsider acceptGovernance REVERT ErrUnauthorized tx=0x99132dac3c51ada792fdce3296bdb7aad8bdef1f0ee637fad65a9b68f6f9457c block=69624205
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 69624205: PASS
  not out of gas (23478 of 1500000): PASS
  evidence: 216-core2-outsider-accept-governance.json
[217 core2-accept-governance] newgov acceptGovernance ok tx=0xc020b1e6461b0c7f02d964887247e4742b1c46d8e18e6446a9ccf2b1ad38dc40 block=69624218 gas=28267
  GovernanceTransferred prevGovernance=0xf78137cdb920bf021ffce964bf4d48e729991dca(gov) newGovernance=0x91dd932de72414e6f0a510ef17695e6a2ce63077(newgov)
  events GovernanceTransferred (saw GovernanceTransferred): PASS
  evidence: 217-core2-accept-governance.json
[218 core2-old-governance-schedules] gov schedulePause REVERT ErrUnauthorized tx=0xe82c29dadf355314d3a60acf336e6982e0f89bcf1007283f18af80e882926174 block=69624230
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 69624230: PASS
  not out of gas (23799 of 1500000): PASS
  evidence: 218-core2-old-governance-schedules.json
[219 core2-execute-unscheduled] outsider executePause REVERT ErrInvalidState tx=0x586ab97a52a7a288ebae707ed826f42b57dc02e42e6861df3436b644d8215d7b block=69624242
  expected revert ErrInvalidState: PASS
  mined and reverted in block 69624242: PASS
  not out of gas (23480 of 1500000): PASS
  evidence: 219-core2-execute-unscheduled.json
[220 core2-schedule-pause] newgov schedulePause ok tx=0xafac7d12c758450d97a54894ed7cc56e4fe25200c18e71d0ecf9229b06505b63 block=69624254 gas=69709
  PauseScheduled pauseState=True eta=1796933119 actor=0x91dd932de72414e6f0a510ef17695e6a2ce63077(newgov)
  events PauseScheduled (saw PauseScheduled): PASS
  evidence: 220-core2-schedule-pause.json
[221 core2-execute-before-eta] outsider executePause REVERT ErrTimelockNotReady tx=0x3bf962c8a2e3b63c0c880e363c1decb7c02b95e9b17344683f96b2031ee11451 block=69624266
  expected revert ErrTimelockNotReady: PASS
  mined and reverted in block 69624266: PASS
  not out of gas (23605 of 1500000): PASS
  evidence: 221-core2-execute-before-eta.json
[222 core2-outsider-cancel-pause] outsider cancelPause REVERT ErrUnauthorized tx=0x22c3274ddd446ab354abf097da34e2d13ffa543594cb2ccd0cfa9bf40f36ac6f block=69624278
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 69624278: PASS
  not out of gas (23435 of 1500000): PASS
  evidence: 222-core2-outsider-cancel-pause.json
[223 core2-cancel-pause] newgov cancelPause ok tx=0x4f762db5343c23bcf0cdce0b58c559d67aa779ecdaf4bc26157e8b05e4533a2f block=69624290 gas=27584
  PauseCancelled actor=0x91dd932de72414e6f0a510ef17695e6a2ce63077(newgov)
  events PauseCancelled (saw PauseCancelled): PASS
  evidence: 223-core2-cancel-pause.json
[224 core2-schedule-pause-again] newgov schedulePause ok tx=0xd6995ffabc90b37f463e1bd2cce1b870c06f9c2382ecee00b6812192939249fd block=69624302 gas=69709
  PauseScheduled pauseState=True eta=1796933129 actor=0x91dd932de72414e6f0a510ef17695e6a2ce63077(newgov)
  events PauseScheduled (saw PauseScheduled): PASS
  evidence: 224-core2-schedule-pause-again.json
[225 wait] until 1796846515, block time 1796846731 -> 1796846731
[226 t1-client-cancel-after-due] client cancelOrder ok tx=0x0a52f7e0d774690f37cc4e20d6459bbc963fbac7140ab3ca097b24e40a6da6f9 block=69624315 gas=43558
  BalanceCredited orderId=1 to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Refund
  Cancelled orderId=1 cancelledBy=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  evidence: 226-t1-client-cancel-after-due.json
[227 t2-ready-after-due] contractor markReady REVERT ErrExpired tx=0x423544d0040187a40d9b7b854d992a6030c880f8a599ac1c4e84dfeb0cb0252b block=69624327
  expected revert ErrExpired: PASS
  mined and reverted in block 69624327: PASS
  not out of gas (31219 of 1500000): PASS
  evidence: 227-t2-ready-after-due.json
[228 t2-dispute-after-due] client raiseDispute REVERT ErrExpired tx=0x6f45d0d202abac8112411bcc1f2845b80300a85ee719d1f54105e6a1ed67c7dd block=69624339
  expected revert ErrExpired: PASS
  mined and reverted in block 69624339: PASS
  not out of gas (31414 of 1500000): PASS
  evidence: 228-t2-dispute-after-due.json
[229 t3-cancel-after-review] contractor cancelOrder REVERT ErrExpired tx=0x16435a030bf93fcf159b73bee294d688f00a0a32fe8ed5d712d4da171f99d19f block=69624351
  expected revert ErrExpired: PASS
  mined and reverted in block 69624351: PASS
  not out of gas (33418 of 1500000): PASS
  evidence: 229-t3-cancel-after-review.json
[230 t3-approve-after-review] client approveReceipt REVERT ErrExpired tx=0x7cd3adb44d3cf144c0ce3ca9609cbe31cfee708ae1d3ed03e91ca35bc8b0a3d9 block=69624363
  expected revert ErrExpired: PASS
  mined and reverted in block 69624363: PASS
  not out of gas (33688 of 1500000): PASS
  evidence: 230-t3-approve-after-review.json
[231 t3-dispute-after-review] client raiseDispute REVERT ErrExpired tx=0xd1235002d34f02be905c907427ee9860526565e493ad69d6fe7be82370eec4b6 block=69624375
  expected revert ErrExpired: PASS
  mined and reverted in block 69624375: PASS
  not out of gas (33784 of 1500000): PASS
  evidence: 231-t3-dispute-after-review.json
[232 t3-timeout-settle] outsider timeoutSettle ok tx=0x4eed3135f040baa3c881c9c1393f735cf5ac818ef77f0cb1a4552e16f54f0cfa block=69624387 gas=48625
  BalanceCredited orderId=3 to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Payout
  Settled orderId=3 amountToSeller=1000000000000 escrow=1000000000000 actor=Timeout
  events BalanceCredited,Settled (saw BalanceCredited,Settled): PASS
  expect Settled.actor=Timeout: PASS
  evidence: 232-t3-timeout-settle.json
[233 t4-settle-after-window] outsider settleWithSigs REVERT ErrExpired tx=0x69c01f0e53170ddc52b2606def0ab871dd23c77ceccabd4d4d84d48c6ff51bbe block=69624399
  expected revert ErrExpired: PASS
  mined and reverted in block 69624399: PASS
  not out of gas (35997 of 1500000): PASS
  evidence: 233-t4-settle-after-window.json
[234 t4-forfeit] outsider timeoutForfeit ok tx=0x76475dd8070b081614e5903b2fe0940e2d90feeadcb47d5fde0e77bae1ffc330 block=69624412 gas=58086
  Forfeited orderId=4 tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000
  events Forfeited (saw Forfeited): PASS
  evidence: 234-t4-forfeit.json
[235 t4-deposit-forfeited] client depositEscrow REVERT ErrFrozen tx=0x3d95a52cb91d3b93829f02cf38dc5430090e44d4283928eda4707aac4c1c88ca block=69624424
  expected revert ErrFrozen: PASS
  mined and reverted in block 69624424: PASS
  not out of gas (33688 of 1500000): PASS
  evidence: 235-t4-deposit-forfeited.json
[236 t5-forfeit-empty] outsider timeoutForfeit ok tx=0x1e40b968b86f1707ef336074b08c4d8d17e4c29e9221afc36b8c3a851f2724b0 block=69624436 gas=35402
  Forfeited orderId=5 tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=0
  events Forfeited (saw Forfeited): PASS
  evidence: 236-t5-forfeit-empty.json
[237 s1-forfeit] outsider timeoutForfeit ok tx=0xec86590bf9184dfe3eca9274b59af248fc2fe340b9e641efa658f8fe27e354e1 block=69624448 gas=58086
  Forfeited orderId=10 tokenAddr=0x699e56cce52a9d56211e6162e027302832912e73(skim) amount=1000000000000000000
  events Forfeited (saw Forfeited): PASS
  evidence: 237-s1-forfeit.json
[238 k1-forfeit-lock] outsider timeoutForfeit ok tx=0xb6976f0b11ea52eaa10512cb581e6dde7fcacf20536a9781ccc7520604b96d56 block=69624460 gas=58099
  Forfeited orderId=6 tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000
  events Forfeited (saw Forfeited): PASS
  expect Forfeited.amount=1000000000000: PASS
  evidence: 238-k1-forfeit-lock.json
[239 k2-forfeit-lock] outsider timeoutForfeit ok tx=0x94ab97e2065ab39f27257f2032f71d93638e1943be3a22262e8cfd15ece3541f block=69624473 gas=58099
  Forfeited orderId=7 tokenAddr=0x0343cbd33bd4a96313b5e54a3532bb724d1fb9b2(token) amount=1000000000000000000
  events Forfeited (saw Forfeited): PASS
  evidence: 239-k2-forfeit-lock.json
[240 k5-forfeit-donate] outsider timeoutForfeit ok tx=0xc4eabd098514de774bf52c669e35c83099a819157893721856122aefee5c45ff block=69624485 gas=40986
  Forfeited orderId=9 tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000
  events Forfeited (saw Forfeited): PASS
  expect Forfeited.amount=1000000000000: PASS
  evidence: 240-k5-forfeit-donate.json
[241 k1-final] order 6
  state        Forfeited, want Forfeited: PASS
  escrow       0, want 0: PASS
  forfeitPolicy Lock, want Lock: PASS
[242 k5-final] order 9
  state        Forfeited, want Forfeited: PASS
  escrow       0, want 0: PASS
  forfeitPolicy Donate, want Donate: PASS
[243 donation-eth] donationBalance 0x0000000000000000000000000000000000000000 = 2000000000000 [2e12], want 2000000000000: PASS
[244 donation-skim] donationBalance 0x699e56cce52a9d56211e6162e027302832912e73 = 1000000000000000000 [1e18], want 1000000000000000000: PASS
[245 donation-token-empty] donationBalance 0x0343cbd33bd4a96313b5e54a3532bb724d1fb9b2 = 0, want 0: PASS
[246 locked-eth] lockedForfeitBalance 0x0000000000000000000000000000000000000000 = 1000000000000 [1e12], want 1000000000000: PASS
[247 locked-token] lockedForfeitBalance 0x0343cbd33bd4a96313b5e54a3532bb724d1fb9b2 = 1000000000000000000 [1e18], want 1000000000000000000: PASS
[248 outsider-withdraw-donation] outsider withdrawDonation REVERT ErrUnauthorized tx=0x16ad1dac761d3bfebf66769866f1799f4eb2739504404783cee91b58e0c4ed3b block=69624506
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 69624506: PASS
  not out of gas (29349 of 1500000): PASS
  evidence: 248-outsider-withdraw-donation.json
[249 withdraw-donation-zero] gov withdrawDonation REVERT ErrZeroAmount tx=0x9413525468737f93f342d149e06e85c4c1a2293b96a7e037aaa8e4090309f4f1 block=69624518
  expected revert ErrZeroAmount: PASS
  mined and reverted in block 69624518: PASS
  not out of gas (29383 of 1500000): PASS
  evidence: 249-withdraw-donation-zero.json
[250 withdraw-donation-too-much] gov withdrawDonation REVERT ErrInsufficientDonation tx=0x395953ec5614c3a76ad486bb0693b3288c90b2f63aedfdca395052adf7712579 block=69624531
  expected revert ErrInsufficientDonation: PASS
  mined and reverted in block 69624531: PASS
  not out of gas (31667 of 1500000): PASS
  evidence: 250-withdraw-donation-too-much.json
[251 withdraw-donation-to-rejector] gov withdrawDonation REVERT ETH transfer failed tx=0x631ccc506f02b04c7d0caeef46edf7fa4dc244ca59b2bf97cf15269970367f7a block=69624543
  expected revert ETH transfer failed: PASS
  mined and reverted in block 69624543: PASS
  not out of gas (44413 of 1500000): PASS
  evidence: 251-withdraw-donation-to-rejector.json
[252 withdraw-donation-eth] gov withdrawDonation ok tx=0x2dd6c59a7d2123e6745bb9090e09d561d432fbf564d2a9322a0764ded3a798f0 block=69624555 gas=38832
  DonationWithdrawn tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) to=0xf437675214dbbfd8ed937a6ed3231a914745e4f7(feeto) amount=2000000000000 actor=0xf78137cdb920bf021ffce964bf4d48e729991dca(gov)
  events DonationWithdrawn (saw DonationWithdrawn): PASS
  evidence: 252-withdraw-donation-eth.json
[253 donation-eth-drained] donationBalance 0x0000000000000000000000000000000000000000 = 0, want 0: PASS
[254 withdraw-donation-locked-eth] gov withdrawDonation REVERT ErrInsufficientDonation tx=0x59f3fd36e459d0119ced3e645cee7859ca0d1fa7855294be4219d6556bdd92c7 block=69624569
  expected revert ErrInsufficientDonation: PASS
  mined and reverted in block 69624569: PASS
  not out of gas (31607 of 1500000): PASS
  evidence: 254-withdraw-donation-locked-eth.json
[255 withdraw-donation-locked-token] gov withdrawDonation REVERT ErrInsufficientDonation tx=0x9d66a12cf69111d403211297216d19ca307853f3b87ce5aa20cb041a7d45d62e block=69624582
  expected revert ErrInsufficientDonation: PASS
  mined and reverted in block 69624582: PASS
  not out of gas (31847 of 1500000): PASS
  evidence: 255-withdraw-donation-locked-token.json
[256 locked-eth-stays] lockedForfeitBalance 0x0000000000000000000000000000000000000000 = 1000000000000 [1e12], want 1000000000000: PASS
[257 skim-extra-out-again] gov configure ok tx=0x700ebafe549806464d6689d38e61a1b96273688039905f60600b7e3ae371cbc7 block=69624595 gas=27394
  evidence: 257-skim-extra-out-again.json
[258 withdraw-donation-extra-out] gov withdrawDonation REVERT Fee-on-transfer not supported tx=0xb500d4edefb7f579d4f3b71632f2442e3a715a3a2e2ae749cf74abfc88ec46bc block=69624607
  expected revert Fee-on-transfer not supported: PASS
  mined and reverted in block 69624607: PASS
  not out of gas (97189 of 1500000): PASS
  evidence: 258-withdraw-donation-extra-out.json
[259 skim-plain-last] gov configure ok tx=0x303394671db81048a7eeedf9697bb89ba9f9622fb46d9206f8dafa49df609e56 block=69624619 gas=27382
  evidence: 259-skim-plain-last.json
[260 withdraw-donation-skim] gov withdrawDonation ok tx=0x5f72f71a0a71cc99a913b2ca88566da482d139e73da2866f789977c87e30186a block=69624632 gas=71702
  Transfer from=0x355cf406f859b2fd7fb0355364e7f98d37ddf774(core) to=0xf78137cdb920bf021ffce964bf4d48e729991dca(gov) value=500000000000000000
  DonationWithdrawn tokenAddr=0x699e56cce52a9d56211e6162e027302832912e73(skim) to=0xf78137cdb920bf021ffce964bf4d48e729991dca(gov) amount=500000000000000000 actor=0xf78137cdb920bf021ffce964bf4d48e729991dca(gov)
  evidence: 260-withdraw-donation-skim.json
[261 client-withdraw-eth] client withdraw ok tx=0xfb22d86b249f6535ba8f83d6890ac73ad31b242507edf7140b31d2d27a08c1d3 block=69624644 gas=33137
  BalanceWithdrawn to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=6000000000000
  events BalanceWithdrawn (saw BalanceWithdrawn): PASS
  evidence: 261-client-withdraw-eth.json
[262 contractor-withdraw-eth] contractor withdraw ok tx=0x1c67006bf4cadb7c4e80205b0c3aee4cd4ce22235a9a64add80a8f75e0dba445 block=69624661 gas=33137
  BalanceWithdrawn to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=3275000000000
  events BalanceWithdrawn (saw BalanceWithdrawn): PASS
  evidence: 262-contractor-withdraw-eth.json
[263 t3-final] order 3
  state        Settled, want Settled: PASS
  escrow       0, want 0: PASS
[264 core2-pause-eta] call pauseEta()(uint256)  -> 1796933129 [1.796e9]
[recover] 0 unrecorded transaction(s) since block 69624682: []
[265 wait] until 1796933129, block time 1796933524 -> 1796933524
[266 core2-execute-pause] outsider executePause ok tx=0x3011a579c6b54e7c5b8b1b93a7c7cb61558c7a7349932b676385e0a2f91c1713 block=70058279 gas=28146
  PauseExecuted paused=True actor=0x96211b8c00003070da8740c280791774ec0caf7b(outsider)
  events PauseExecuted (saw PauseExecuted): PASS
  evidence: 266-core2-execute-pause.json
[267 core2-paused] paused  = true, want true: PASS
[268 core2-create-while-paused] client createOrder REVERT ErrPaused tx=0x73f26086e989515d217d0d0f9e2d23ccde2e45cfee41ae64a173f0603fbbb72c block=70058293
  expected revert ErrPaused: PASS
  mined and reverted in block 70058293: PASS
  not out of gas (25340 of 1500000): PASS
  evidence: 268-core2-create-while-paused.json
[269 core2-deposit-while-paused] client depositEscrow REVERT ErrPaused tx=0xef6e43bd2a4d14f5f89524ee9d95c78d0d5b70f9034a2455ea4a488b6b588643 block=70058305
  expected revert ErrPaused: PASS
  mined and reverted in block 70058305: PASS
  not out of gas (28899 of 1500000): PASS
  evidence: 269-core2-deposit-while-paused.json
[270 core2-set-policy-while-paused] client setForfeitPolicy ok tx=0xb62e13cff0ecb5b926092ccb5476d4a93dd1b3f65f32fec4d4ebcab08ba0107d block=70058317 gas=35053
  ForfeitPolicySet orderId=1 policy=2
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  expect ForfeitPolicySet.policy=2: PASS
  evidence: 270-core2-set-policy-while-paused.json
[271 core2-outsider-schedules-unpause] outsider schedulePause REVERT ErrUnauthorized tx=0xe29eb1272076331d264e4904d70af33487555d2f53de02e9424d2c21c57ff7e8 block=70058329
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70058329: PASS
  not out of gas (23787 of 1500000): PASS
  evidence: 271-core2-outsider-schedules-unpause.json
[272 core2-schedule-unpause] newgov schedulePause ok tx=0x36ccb6602bc42d4c1d9b641ac701a7fa33b92149fec651219616cb586b781643 block=70058341 gas=49797
  PauseScheduled pauseState=False eta=1797019937 actor=0x91dd932de72414e6f0a510ef17695e6a2ce63077(newgov)
  events PauseScheduled (saw PauseScheduled): PASS
  evidence: 272-core2-schedule-unpause.json
[273 core2-execute-unpause-before-eta] outsider executePause REVERT ErrTimelockNotReady tx=0xe6d093a27a9201d9814846b9886cf2e260445df2340f73dab9969c03f370c643 block=70058353
  expected revert ErrTimelockNotReady: PASS
  mined and reverted in block 70058353: PASS
  not out of gas (23605 of 1500000): PASS
  evidence: 273-core2-execute-unpause-before-eta.json
[274 core2-unpause-eta] call pauseEta()(uint256)  -> 1797019937 [1.797e9]
[recover] 0 unrecorded transaction(s) since block 70058372: []
[275 wait] until 1797019937, block time 1797019924 -> 1797019937
[276 core2-execute-unpause] outsider executePause ok tx=0xf4e0bd91ec12542d03ce45d67f5939928342fbdc39b6ce8019578bbb52fc0f91 block=70490352 gas=26357
  PauseExecuted paused=False actor=0x96211b8c00003070da8740c280791774ec0caf7b(outsider)
  events PauseExecuted (saw PauseExecuted): PASS
  evidence: 276-core2-execute-unpause.json
[277 core2-unpaused] paused  = false, want false: PASS
[278 core2-no-pending-eta] pauseEta  = 0, want 0: PASS
[279 core2-no-pending-flag] pendingPause  = false, want false: PASS
[280 core2-final-governance] governance  = 0x91dD932de72414e6f0A510eF17695e6a2Ce63077, want 0x91dD932de72414e6f0A510eF17695e6a2Ce63077: PASS
[281 core-never-paused] paused  = false, want false: PASS
[282 core-final-governance] governance  = 0xf78137cDb920BF021ffCe964bf4D48E729991DCA, want 0xf78137cDb920BF021ffCe964bf4D48E729991DCA: PASS
[283 core2-deposit-after-unpause] client depositEscrow ok tx=0x1020a7b1be277746d1c33f9d0c34ce4cd3a8702c961cf8b05659c364fb5f50af block=70490396 gas=56039
  EscrowDeposited orderId=1 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  events EscrowDeposited (saw EscrowDeposited): PASS
  expect EscrowDeposited.newEscrow=1000000000000: PASS
  evidence: 283-core2-deposit-after-unpause.json
[284 core2-client-cancel-after-unpause] client cancelOrder ok tx=0x6025c70165aa916c1cab2f41c4790fdd1fc1946517b5e2a5153438f43e646856 block=70490413 gas=58152
  BalanceCredited orderId=1 to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Refund
  Cancelled orderId=1 cancelledBy=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  expect BalanceCredited.amount=1000000000000: PASS
  evidence: 284-core2-client-cancel-after-unpause.json
[285 core2-client-withdraw-after-unpause] client withdraw ok tx=0xbc5c0f9fd2d7914e4182d60eff09c8b719e6a7aab2952d70d9900c0f38ff86f9 block=70490430 gas=33137
  BalanceWithdrawn to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000
  events BalanceWithdrawn (saw BalanceWithdrawn): PASS
  evidence: 285-core2-client-withdraw-after-unpause.json
export-replay: 280 steps (234 transactions, 93 mined reverts), runtime code of 9 contracts matches the build -> /home/runner/work/nesp/nesp/TESTS/onchain/runs/testnet-bs-202612091955-8a368eb.json
[sweep] back to gov 0xf78137cDb920BF021ffCe964bf4D48E729991DCA: client 710983987208637 wei tx=0x31f91f0b22a277219641ae441f4f99f00d1b0839d6d5e8a00e1c9e35920a5957, contractor 274791705487307 wei tx=0xec038037cb5900b4d6840e3af2b7326bafe5af08b8ecfd20a322b90928aabf4b, newgov 16989939804149 wei tx=0x50be73cc106428d5dfe438e1ed3d170674f30a3cd54e29fc35bdbfc17ac224fb, outsider 324407990504253 wei tx=0x457fd032bdf2fc235e7bf6a979f72d9c5a81c4e3d745c4224355217ed68e2bff, feeto 73687306723778 wei tx=0x85cef94ef96f5b6fc1fce5e3e8e312fe011ca139670e977cedb72cef19842d73
