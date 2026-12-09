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
