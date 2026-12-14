# nespv run bs-202612120356-3c68703
attached to base-sepolia (chain 84532) via https://sepolia.base.org, core 0x3265184df14cabee884be34219df15dfb6e7d3bd, build 3c68703
[recover] 0 unrecorded transaction(s) since block 70629937: []
[001 rejector] outsider deployed TESTS/helpers/Fixtures.sol:EthRejectingCaller at 0x6299f4ffedfebb6a9e3ac0e65f1b5553be2fe3b8
[002 skim] gov deployed TESTS/helpers/Fixtures.sol:SkimToken at 0xb6aae3cc308bbd859853bffe2b49b3088ae683f0
[003 probe] gov deployed TESTS/helpers/Fixtures.sol:ReentryProbeToken at 0xadbfe8da25abc599be472f767f8ddfa591776d42
[004 rejectv] gov deployed TESTS/helpers/Fixtures.sol:RejectAllValidator at 0x041f18ad74183ad1bc487aab134f12b275520aaa
[005 wallet] outsider deployed CONTRACTS/mocks/MockERC1271Wallet.sol:MockERC1271Wallet at 0xdfb70aa24c0b585cc6c4dcd4fceb40279df16ab3
[006 core2] gov deployed CONTRACTS/core/NESPCore.sol:NESPCore at 0x1fc2a435366aa6015c6c5aa985cf6d06095338fd
[007 ctor-zero-governance] gov create REVERT ErrZeroAddress tx=0x245be5c29a2cc6dc64d27757f95969a0fe49a5171135dbe366087277afa934b1 block=70630298
  expected revert ErrZeroAddress: PASS
  mined and reverted in block 70630298: PASS
  not out of gas (625920 of 8000000): PASS
  evidence: 007-ctor-zero-governance.json
[008 client-approves-token] client approve ok tx=0xc0637bdd2645fa27228682fedd625cf2aa68e74eb860b3d4913e57d99dd23f79 block=70630310 gas=46679
  Approval owner=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) spender=0x3265184df14cabee884be34219df15dfb6e7d3bd(core) value=115792089237316195423570985008687907853269984665640564039457584007913129639935
  evidence: 008-client-approves-token.json
[009 skim-mint] gov mint ok tx=0x509078bb8b73a3671fd9cdc155d7ccb0a62452a7b5fd2e967cd09a710975b759 block=70630322 gas=70950
  Transfer from=0x0000000000000000000000000000000000000000(ETH/zero) to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) value=10000000000000000000
  evidence: 009-skim-mint.json
[010 skim-approve] client approve ok tx=0xbc4d4f9d2f614772f8ee3677a362493358ea9e81c8eb3d0219abeebed9434d4a block=70630334 gas=46702
  Approval owner=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) spender=0x3265184df14cabee884be34219df15dfb6e7d3bd(core) value=115792089237316195423570985008687907853269984665640564039457584007913129639935
  evidence: 010-skim-approve.json
[011 skim-plain] gov configure ok tx=0x382634f53e61451f71ca5771cf2b2d29cf107a2e439238ef49c1c391234fb764 block=70630346 gas=44482
  evidence: 011-skim-plain.json
[012 probe-mint] gov mint ok tx=0x7f676c9ffdc5dfcb9bc6dfa16ba13e02ba29de06b81b554aa9b3cab96920e56d block=70630358 gas=68483
  Transfer from=0x0000000000000000000000000000000000000000(ETH/zero) to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) value=10000000000000000000
  evidence: 012-probe-mint.json
[013 probe-approve] client approve ok tx=0x6b0019ad614e495b48bfdc44e6a38ac65c5e70b263bc6999ad6173570bb8e988 block=70630370 gas=46702
  Approval owner=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) spender=0x3265184df14cabee884be34219df15dfb6e7d3bd(core) value=115792089237316195423570985008687907853269984665640564039457584007913129639935
  evidence: 013-probe-approve.json
[014 t1-create] client createAndDeposit ok tx=0xd846271d08fa2704d1d7c31891efd0bace2c0ea0d5a1edf94bbbe451e7b10c66 block=70630382 gas=198428
  OrderCreated orderId=1 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=120 revSec=120 disSec=120 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=1 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=1 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 014-t1-create.json
[015 t1-accept] contractor acceptOrder ok tx=0x5daf53481ebc66162c956691520f60ae21ca510d21db2bb9d07814d46402f39d block=70630394 gas=40012
  Accepted orderId=1 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 015-t1-accept.json
[016 t1-client-cancel-before-due] client cancelOrder REVERT ErrInvalidState tx=0xdbe37e7a1680557ae19990753499666156594ec7f3ff1e75ab1d8aa7b3c02788 block=70630406
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70630406: PASS
  not out of gas (33482 of 1500000): PASS
  evidence: 016-t1-client-cancel-before-due.json
[017 t1-outsider-cancel-executing] outsider cancelOrder REVERT ErrUnauthorized tx=0x987a5f1cffcacf6f0631d523da9646f8ac50523af5866ff8e521f49dffeb17ed block=70630418
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70630418: PASS
  not out of gas (33145 of 1500000): PASS
  evidence: 017-t1-outsider-cancel-executing.json
[018 t2-create] client createAndDeposit ok tx=0xae499d1431372704de737769c0f9a267f799172138425cd66b797f4f5f3932a6 block=70630430 gas=198428
  OrderCreated orderId=2 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=120 revSec=120 disSec=120 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=2 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=2 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 018-t2-create.json
[019 t2-accept] contractor acceptOrder ok tx=0xbc6e8077a15838858134a62ef6d14fc8654f5d33e92a16003b3e3f78cf6f2dc3 block=70630442 gas=40012
  Accepted orderId=2 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 019-t2-accept.json
[020 t3-create] client createAndDeposit ok tx=0x5cf6e3a60b052e1953b7c7db4400e6500667efd65e659caf46e0a3d74489474d block=70630454 gas=198428
  OrderCreated orderId=3 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=120 revSec=120 disSec=120 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=3 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=3 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 020-t3-create.json
[021 t3-accept] contractor acceptOrder ok tx=0x346518fb2270773051350af41ac078b320e875af941dbacd5ff9a0208bd8bd36 block=70630466 gas=40012
  Accepted orderId=3 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 021-t3-accept.json
[022 t3-ready] contractor markReady ok tx=0x7fc9d2637961a7c2459bad9f4be3b34d953c76cbee55e9afcb7366f3efdd678a block=70630478 gas=38197
  ReadyMarked orderId=3 readyAt=1797047964
  events ReadyMarked (saw ReadyMarked): PASS
  evidence: 022-t3-ready.json
[023 t3-client-cancel-reviewing] client cancelOrder REVERT ErrUnauthorized tx=0x91ac46d1c66a5b600774fca0c857c7a555c88d787ff01b0b3f9bf35ea8302c70 block=70630490
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70630490: PASS
  not out of gas (35564 of 1500000): PASS
  evidence: 023-t3-client-cancel-reviewing.json
[024 t3-timeout-settle-early] outsider timeoutSettle REVERT ErrInvalidState tx=0xc6c1bd770f76f99110e5efc460586c152d622eb7bcdf421c82ce21d4a83872ac block=70630502
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70630502: PASS
  not out of gas (33201 of 1500000): PASS
  evidence: 024-t3-timeout-settle-early.json
[025 t4-create] client createAndDeposit ok tx=0xed3433d035dbefe20ec231d21749f109cbebda6fba6f3f0b1ee34dabaffd384e block=70630514 gas=198428
  OrderCreated orderId=4 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=120 revSec=120 disSec=120 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=4 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=4 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 025-t4-create.json
[026 t4-accept] contractor acceptOrder ok tx=0x900b47721f9f9cb32d42c209467ebf0612a1923ef7bf15caa63efd8dbb424945 block=70630527 gas=40012
  Accepted orderId=4 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 026-t4-accept.json
[027 t4-dispute] client raiseDispute ok tx=0x4cbd9c1cedd7cbde66e9b9a505db3e627db9ccfd7e92fd94bb6a49d67bb343d9 block=70630539 gas=38652
  DisputeRaised orderId=4 by=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events DisputeRaised (saw DisputeRaised): PASS
  evidence: 027-t4-dispute.json
[028 t4-forfeit-early] outsider timeoutForfeit REVERT ErrInvalidState tx=0x9c73755d147576c979d551801ecb5eea22c4129232cd4bb3c611040a8f788149 block=70630550
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70630550: PASS
  not out of gas (31082 of 1500000): PASS
  evidence: 028-t4-forfeit-early.json
[029 sig-t4-client] client signed Settlement order=4 amount=1000000000000 proposer=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) acceptor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) nonce=0 deadline=1797134380
[030 sig-t4-contractor] contractor signed Settlement order=4 amount=1000000000000 proposer=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) acceptor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) nonce=0 deadline=1797134380
[031 t5-create] client createOrder ok tx=0xdc132053bac85e031c1a4e29c93bf595c8809bce03446591c16eaf802269a137 block=70630565 gas=171845
  OrderCreated orderId=5 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=120 revSec=120 disSec=120 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=5 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  evidence: 031-t5-create.json
[032 t5-accept-unfunded] contractor acceptOrder ok tx=0x0eb3efac5ce05a225f65b801f49171acd897fb0f16183d700815db70e66547e7 block=70630577 gas=40012
  Accepted orderId=5 escrow=0
  events Accepted (saw Accepted): PASS
  evidence: 032-t5-accept-unfunded.json
[033 t5-dispute] contractor raiseDispute ok tx=0x240cd7c04126658bd951a518026cb358db5c7307a8291ac8bc4843a8dae89972 block=70630589 gas=40789
  DisputeRaised orderId=5 by=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events DisputeRaised (saw DisputeRaised): PASS
  evidence: 033-t5-dispute.json
[034 k1-create] client createAndDeposit ok tx=0xcd342e0c0453a65b018425bc9625659f3f705e41e3bceb2c71920fcb43bbf094 block=70630601 gas=198428
  OrderCreated orderId=6 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=120 revSec=120 disSec=120 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=6 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=6 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  expect ForfeitPolicySet.policy=1: PASS
  evidence: 034-k1-create.json
[035 k1-created-donate] order 6
  state        Initialized, want Initialized: PASS
  forfeitPolicy Donate, want Donate: PASS
[036 k1-set-lock-funded] client setForfeitPolicy ok tx=0x9e81f4e1a1b8cda13ff76135bde4b320505021f1b28b9bd1d96499f4dfd63959 block=70630614 gas=35142
  ForfeitPolicySet orderId=6 policy=2
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  expect ForfeitPolicySet.policy=2: PASS
  evidence: 036-k1-set-lock-funded.json
[037 k1-policy-before-accept] order 6
  state        Initialized, want Initialized: PASS
  escrow       1000000000000, want 1000000000000: PASS
  forfeitPolicy Lock, want Lock: PASS
[038 k1-accept] contractor acceptOrder ok tx=0xfe63ab4e4b1f662f3016594d1153993f42a9e8415729acaee8b7035bebb8df04 block=70630627 gas=40012
  Accepted orderId=6 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 038-k1-accept.json
[039 k1-set-after-accept] client setForfeitPolicy REVERT ErrInvalidState tx=0x1b691482cca62e889fe3d47979cfc76d85e642ef7f01966ac951b6799fa6a451 block=70630639
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70630639: PASS
  not out of gas (29074 of 1500000): PASS
  evidence: 039-k1-set-after-accept.json
[040 k1-dispute] client raiseDispute ok tx=0xfceff07338c02b4e00346b4ca5d6f1aeae62af8d1487537f0cf6d2a7e9d59a51 block=70630651 gas=38652
  DisputeRaised orderId=6 by=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events DisputeRaised (saw DisputeRaised): PASS
  evidence: 040-k1-dispute.json
[041 k1-set-disputing] client setForfeitPolicy REVERT ErrInvalidState tx=0x4fb3129f9694005e8be11903e3d3b7b9c5e21e42e3954b48ac4030dcf1cfe81f block=70630663
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70630663: PASS
  not out of gas (29074 of 1500000): PASS
  evidence: 041-k1-set-disputing.json
[042 k2-create] client createAndDeposit ok tx=0x1232021fedc144cbb29aadbe10de340cbdab6abbe408196c88d575acc996086a block=70630675 gas=236256
  OrderCreated orderId=7 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x17b4d9a74e867f97ad91fc1588340cfac384c385(token) dueSec=120 revSec=120 disSec=120 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  Transfer from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) to=0x3265184df14cabee884be34219df15dfb6e7d3bd(core) value=1000000000000000000
  EscrowDeposited orderId=7 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000000000 newEscrow=1000000000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=7 policy=1
  events OrderCreated,Transfer,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,Transfer,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 042-k2-create.json
[043 k2-set-lock] client setForfeitPolicy ok tx=0x0e8569b64a5dab802708c7765a01a5035797f0c1f65db08d04cb964a3e33596a block=70630688 gas=35142
  ForfeitPolicySet orderId=7 policy=2
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  expect ForfeitPolicySet.policy=2: PASS
  evidence: 043-k2-set-lock.json
[044 k2-accept] contractor acceptOrder ok tx=0xe04f20898594abcd49f41e2fc6730631a5a070f21e94bdd29570b44c9e512d22 block=70630700 gas=40012
  Accepted orderId=7 escrow=1000000000000000000
  events Accepted (saw Accepted): PASS
  evidence: 044-k2-accept.json
[045 k2-dispute] contractor raiseDispute ok tx=0xeea9bb2fcf7a8a4582ed57e4cb5633c3972e15962577f3245e15b0d8ea1a6c45 block=70630712 gas=40789
  DisputeRaised orderId=7 by=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events DisputeRaised (saw DisputeRaised): PASS
  evidence: 045-k2-dispute.json
[046 k3-create] client createOrder ok tx=0x87bab6958e7256878e3921a554286df6534e0f51123f0239936c3885bc1238a4 block=70630724 gas=171833
  OrderCreated orderId=8 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=8 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  expect OrderCreated.client=client: PASS
  expect ForfeitPolicySet.policy=1: PASS
  evidence: 046-k3-create.json
[047 k3-set-lock] client setForfeitPolicy ok tx=0x8b44f6877228e8339986bd4217fd4c4a87dc4a1a89499bb1c4e8038e8a742435 block=70630736 gas=35142
  ForfeitPolicySet orderId=8 policy=2
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  expect ForfeitPolicySet.policy=2: PASS
  evidence: 047-k3-set-lock.json
[048 k3-set-donate] client setForfeitPolicy ok tx=0x006b513e028901d2497596579c1839997eb24a835d15df83e6c4393eaa27d2b3 block=70630748 gas=35142
  ForfeitPolicySet orderId=8 policy=1
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  expect ForfeitPolicySet.policy=1: PASS
  evidence: 048-k3-set-donate.json
[049 k3-set-lock-again] client setForfeitPolicy ok tx=0x65c36e5b1a025c464c4e506a980fb81d62b4c370a35805a36dc2bca612b11b87 block=70630760 gas=35142
  ForfeitPolicySet orderId=8 policy=2
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  expect ForfeitPolicySet.policy=2: PASS
  evidence: 049-k3-set-lock-again.json
[050 k3-set-same-value] client setForfeitPolicy ok tx=0x093d3d2041bc4ded7a0e3cddd3ce1c713d0e85159eb67f17ea8068c8885f7708 block=70630772 gas=32342
  ForfeitPolicySet orderId=8 policy=2
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  expect ForfeitPolicySet.policy=2: PASS
  evidence: 050-k3-set-same-value.json
[051 k3-contractor-sets] contractor setForfeitPolicy REVERT ErrUnauthorized tx=0xea62b8c97f1921ace9fc265690fcef663853220e4c4ad1d400f53b18bf568428 block=70630784
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70630784: PASS
  not out of gas (31214 of 1500000): PASS
  evidence: 051-k3-contractor-sets.json
[052 k3-outsider-sets] outsider setForfeitPolicy REVERT ErrUnauthorized tx=0x54ba4399345a8c02364ea6448dcadade59d0464d8fd8cb78a23202a6d2373e5a block=70630796
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70630796: PASS
  not out of gas (31214 of 1500000): PASS
  evidence: 052-k3-outsider-sets.json
[053 k3-governance-sets] gov setForfeitPolicy REVERT ErrUnauthorized tx=0x05c2d26eda7f6a0d431d55c3ba18fa1762b07256ccd134451eed6bc190dd66a6 block=70630808
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70630808: PASS
  not out of gas (31214 of 1500000): PASS
  evidence: 053-k3-governance-sets.json
[054 k3-set-default] client setForfeitPolicy REVERT ErrInvalidState tx=0x719ebde67e7240ccc201323b516b892342e1d66866f4dd7037bbd78f8c2769f0 block=70630820
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70630820: PASS
  not out of gas (31250 of 1500000): PASS
  evidence: 054-k3-set-default.json
[055 set-policy-unknown-order] client setForfeitPolicy REVERT ErrUnauthorized tx=0xc876d89b67c238cc55f60f085d300c89856810f9d315985d9a2d269f1cbaad80 block=70630833
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70630833: PASS
  not out of gas (31238 of 1500000): PASS
  evidence: 055-set-policy-unknown-order.json
[056 k3-keeps-choice] order 8
  client       0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client), want client: PASS
  forfeitPolicy Lock, want Lock: PASS
[057 k3-client-cancel] client cancelOrder ok tx=0x34ccdb1271ca0da28b17ea51de8ab534f6abf611246235bb08012117267d352d block=70630847 gas=34868
  Cancelled orderId=8 cancelledBy=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events Cancelled (saw Cancelled): PASS
  evidence: 057-k3-client-cancel.json
[058 k3-set-after-cancel] client setForfeitPolicy REVERT ErrInvalidState tx=0xc64d22bd213a3255842d4f29354146ce722a4de4f05b7c4adc6c97f79873a718 block=70630858
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70630858: PASS
  not out of gas (29074 of 1500000): PASS
  evidence: 058-k3-set-after-cancel.json
[059 k3-frozen-after-cancel] order 8
  state        Cancelled, want Cancelled: PASS
  forfeitPolicy Lock, want Lock: PASS
[060 t4-default-is-donate] order 4
  forfeitPolicy Donate, want Donate: PASS
[061 k5-create] client createAndDeposit ok tx=0x49c8b911a2b77396601a0ebc01734ce496b9a0513b9c1f4f24b43ec416f61404 block=70630873 gas=198428
  OrderCreated orderId=9 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=120 revSec=120 disSec=120 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=9 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=9 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 061-k5-create.json
[062 k5-set-lock] client setForfeitPolicy ok tx=0xb8387a0fa6a8fe2c846c36f898fb9c4f74c042028ff086e32acd59563daebbad block=70630885 gas=35142
  ForfeitPolicySet orderId=9 policy=2
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  evidence: 062-k5-set-lock.json
[063 k5-contractor-reads-lock] order 9
  state        Initialized, want Initialized: PASS
  forfeitPolicy Lock, want Lock: PASS
[064 k5-client-sets-donate-first] client setForfeitPolicy ok tx=0x690383ee3f781ed969fecd3b068a2b13d243e60924cf786e47e933351487ceb2 block=70630898 gas=35142
  ForfeitPolicySet orderId=9 policy=1
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  expect ForfeitPolicySet.policy=1: PASS
  evidence: 064-k5-client-sets-donate-first.json
[065 k5-accept-freezes-donate] contractor acceptOrder ok tx=0x161420d748a62acffe56074fa11c6f199a332ab9eef941737eeeaf4024377a5d block=70630910 gas=40012
  Accepted orderId=9 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 065-k5-accept-freezes-donate.json
[066 k5-frozen-donate] order 9
  state        Executing, want Executing: PASS
  forfeitPolicy Donate, want Donate: PASS
[067 k5-dispute] contractor raiseDispute ok tx=0x5a11a7596b32c537bef29366cca684931ee03d758bf08c40c6c1e275d69c7e49 block=70630923 gas=40789
  DisputeRaised orderId=9 by=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events DisputeRaised (saw DisputeRaised): PASS
  evidence: 067-k5-dispute.json
[068 s1-create] client createAndDeposit ok tx=0x1d735c44d3a5a93507912bc1845fe8932b04b108d76953667f9cabc0422c66ed block=70630935 gas=238725
  OrderCreated orderId=10 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0xb6aae3cc308bbd859853bffe2b49b3088ae683f0(skim) dueSec=120 revSec=120 disSec=120 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  Transfer from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) to=0x3265184df14cabee884be34219df15dfb6e7d3bd(core) value=1000000000000000000
  EscrowDeposited orderId=10 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000000000 newEscrow=1000000000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=10 policy=1
  evidence: 068-s1-create.json
[069 s1-accept] contractor acceptOrder ok tx=0xc286c600431325dafaa59aa30de0c120683bf13bd84a71c4daf5f4da7b8781b0 block=70630948 gas=40012
  Accepted orderId=10 escrow=1000000000000000000
  events Accepted (saw Accepted): PASS
  evidence: 069-s1-accept.json
[070 s1-dispute] client raiseDispute ok tx=0xb0baff7722eb59c8f0989e7e10f34e03ab8441fa37fc908ad8396a219ec35698 block=70630960 gas=38652
  DisputeRaised orderId=10 by=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events DisputeRaised (saw DisputeRaised): PASS
  evidence: 070-s1-dispute.json
[071 create-unassigned] client createOrder ok tx=0xd9b8506d368ec73966840e4d56dc0fb7cb9d29b8bb94e4c9ef2c6d9ec33cbb27 block=70630972 gas=151693
  OrderCreated orderId=11 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x0000000000000000000000000000000000000000(ETH/zero) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=11 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  evidence: 071-create-unassigned.json
[072 create-unassigned-order] order 11
  contractor   0x0000000000000000000000000000000000000000(ETH/zero), want 0x0000000000000000000000000000000000000000: PASS
  escrow       0, want 0: PASS
  state        Initialized, want Initialized: PASS
[073 cancel-unassigned-empty] client cancelOrder ok tx=0x7f9714e26d1f4f6f4fa8eaab996e55fad40383ff5459f04cf8e289c1927709be block=70630986 gas=34868
  Cancelled orderId=11 cancelledBy=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events Cancelled (saw Cancelled): PASS
  evidence: 073-cancel-unassigned-empty.json
[074 create-self-dealing] client createOrder REVERT ErrSelfDealing tx=0xb85cafd155a6d57c036258142ade3007c5818817872c9e6a4b71c264f2d13c0c block=70630998
  expected revert ErrSelfDealing: PASS
  mined and reverted in block 70630998: PASS
  not out of gas (25358 of 1500000): PASS
  evidence: 074-create-self-dealing.json
[075 create-fee-over-100pct] client createOrder REVERT ErrUnauthorized tx=0x05a470781081cb6e5ca7e1860db9b8402642915556bb1537a757bdb1abfee49f block=70631010
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70631010: PASS
  not out of gas (25841 of 1500000): PASS
  evidence: 075-create-fee-over-100pct.json
[076 direct-eth-to-core] outsider - ok tx=0xe9946c5efddb1a6e61d4f101f5f98807b850334afd4fc8c9d5f94bdbda195b26 block=70631022 gas=21055
  evidence: 076-direct-eth-to-core.json
[077 u1-create] client createAndDeposit ok tx=0x86715a3199eaff933d478c48e65d58bd4c9547777243657c8748e85979a59aaa block=70631034 gas=204176
  OrderCreated orderId=12 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0xf437675214dbbfd8ed937a6ed3231a914745e4f7(feeto) feeBps=250
  EscrowDeposited orderId=12 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=12 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 077-u1-create.json
[078 u1-accept] contractor acceptOrder ok tx=0xd2d56d41fe601ab2feda9a56ef90d13e3c1526d3bead61fc5dda94b6000b533d block=70631046 gas=40012
  Accepted orderId=12 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 078-u1-accept.json
[079 u1-outsider-approve] outsider approveReceipt REVERT ErrUnauthorized tx=0x9e7405c15513f91e5540a4e10aeab6f0dc9f487f604a15b1a871bcdf6cd1a7f9 block=70631058
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70631058: PASS
  not out of gas (31176 of 1500000): PASS
  evidence: 079-u1-outsider-approve.json
[080 u1-approve-executing] client approveReceipt ok tx=0xab0602319260391754f121df7e8c10ae2e2092d1f233a190a217007b35fffe5e block=70631070 gas=89327
  BalanceCredited orderId=12 to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=975000000000 kind=Payout
  BalanceCredited orderId=12 to=0xf437675214dbbfd8ed937a6ed3231a914745e4f7(feeto) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=25000000000 kind=Fee
  Settled orderId=12 amountToSeller=1000000000000 escrow=1000000000000 actor=Client
  events BalanceCredited,BalanceCredited,Settled (saw BalanceCredited,BalanceCredited,Settled): PASS
  expect Settled.actor=Client: PASS
  evidence: 080-u1-approve-executing.json
[081 u1-fee-credited] withdrawableOf 0x0000000000000000000000000000000000000000 0xf437675214dBbFD8ed937A6eD3231a914745e4f7 = 25000000000 [2.5e10], want 25000000000: PASS
[082 u1-feeto-withdraw] feeto withdraw ok tx=0x1f8d185a94327d6e6b0ffb4f472cdde8f6bb3807f92dab33451d15ec946a741e block=70631084 gas=33137
  BalanceWithdrawn to=0xf437675214dbbfd8ed937a6ed3231a914745e4f7(feeto) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=25000000000
  events BalanceWithdrawn (saw BalanceWithdrawn): PASS
  evidence: 082-u1-feeto-withdraw.json
[083 u1-feeto-withdraw-again] feeto withdraw REVERT ErrZeroAmount tx=0x95caa2a728cde3023f6d92a49c7607ed9ff9ef3d21dc1d01de32901b4a0b5e30 block=70631096
  expected revert ErrZeroAmount: PASS
  mined and reverted in block 70631096: PASS
  not out of gas (28936 of 1500000): PASS
  evidence: 083-u1-feeto-withdraw-again.json
[084 u2-create] client createAndDeposit ok tx=0xa15ccf1f5742f5d9a8fdd275ccf13cb5486566f6488fb6277f692cfb2fcf7e18 block=70631108 gas=219400
  OrderCreated orderId=13 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x17b4d9a74e867f97ad91fc1588340cfac384c385(token) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0xf437675214dbbfd8ed937a6ed3231a914745e4f7(feeto) feeBps=0
  Transfer from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) to=0x3265184df14cabee884be34219df15dfb6e7d3bd(core) value=1000000000000000000
  EscrowDeposited orderId=13 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000000000 newEscrow=1000000000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=13 policy=1
  evidence: 084-u2-create.json
[085 u2-eth-into-token-order] client depositEscrow REVERT No ETH for ERC20 tx=0xc5c0e2482bf45b2473c22f29a4eeadefeb3bf18bee4677d6560debf49556b394 block=70631120
  expected revert No ETH for ERC20: PASS
  mined and reverted in block 70631120: PASS
  not out of gas (34110 of 1500000): PASS
  evidence: 085-u2-eth-into-token-order.json
[086 u2-accept] contractor acceptOrder ok tx=0x2ab5bd30f5a8394f8a63cd25a47836d8f8d6dc9d40c6c6f0a686ca3c4ce37ae2 block=70631132 gas=40012
  Accepted orderId=13 escrow=1000000000000000000
  events Accepted (saw Accepted): PASS
  evidence: 086-u2-accept.json
[087 u2-outsider-ready] outsider markReady REVERT ErrUnauthorized tx=0x395e8357835dcd958d59ead66b220c46415e47fd7d081a97bd1b6f5c8aa76dea block=70631144
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70631144: PASS
  not out of gas (33343 of 1500000): PASS
  evidence: 087-u2-outsider-ready.json
[088 u2-ready] contractor markReady ok tx=0x34c9b245b2da03ab1f35a3737e93f97503d6f77980765d4904f0f7451c391e5c block=70631156 gas=38197
  ReadyMarked orderId=13 readyAt=1797048100
  events ReadyMarked (saw ReadyMarked): PASS
  evidence: 088-u2-ready.json
[089 u2-approve-reviewing] client approveReceipt ok tx=0x6dfc050938b88867452d03a6aae57803e2ba109bbcbfb4b297adcffbbb716662 block=70631168 gas=68491
  BalanceCredited orderId=13 to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x17b4d9a74e867f97ad91fc1588340cfac384c385(token) amount=1000000000000000000 kind=Payout
  Settled orderId=13 amountToSeller=1000000000000000000 escrow=1000000000000000000 actor=Client
  events BalanceCredited,Settled (saw BalanceCredited,Settled): PASS
  evidence: 089-u2-approve-reviewing.json
[090 u2-contractor-withdraw-token] contractor withdraw ok tx=0x8cfe6ebb9a1510bf2fce618b3efcb22f17437c31eb7c043619268f049a5c9e80 block=70631180 gas=44143
  Transfer from=0x3265184df14cabee884be34219df15dfb6e7d3bd(core) to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) value=1000000000000000000
  BalanceWithdrawn to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x17b4d9a74e867f97ad91fc1588340cfac384c385(token) amount=1000000000000000000
  evidence: 090-u2-contractor-withdraw-token.json
[091 u3-create] client createAndDeposit ok tx=0x169b1fb4040c225cb6d8748f9fec215bda49edcee76da3df6582d4d18fcf3145 block=70631192 gas=198416
  OrderCreated orderId=14 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=14 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=14 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 091-u3-create.json
[092 u3-eth-mismatch] client depositEscrow REVERT ETH mismatch tx=0xa65e477eb8273040f7899e8544744598df933cc06ad27a38eedbf8a9192f4a70 block=70631205
  expected revert ETH mismatch: PASS
  mined and reverted in block 70631205: PASS
  not out of gas (34088 of 1500000): PASS
  evidence: 092-u3-eth-mismatch.json
[093 u3-zero-deposit] client depositEscrow REVERT ErrZeroAmount tx=0x2f0e03e9a4c6697597db2f95f9fbd2389fa0794cd0db142fca98ba9d7fb1155a block=70631217
  expected revert ErrZeroAmount: PASS
  mined and reverted in block 70631217: PASS
  not out of gas (31076 of 1500000): PASS
  evidence: 093-u3-zero-deposit.json
[094 deposit-unknown-order] client depositEscrow REVERT ErrOrderNotFound tx=0xb8c3dc6038c366544165ef334a63fe3abca5e51638696168952d8500d3826f15 block=70631229
  expected revert ErrOrderNotFound: PASS
  mined and reverted in block 70631229: PASS
  not out of gas (31126 of 1500000): PASS
  evidence: 094-deposit-unknown-order.json
[095 u3-outsider-accept] outsider acceptOrder REVERT ErrUnauthorized tx=0x40c3be080ffecf4f18b0d64891494f5f8a908181739b028e0648bf698fa332f7 block=70631241
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70631241: PASS
  not out of gas (31108 of 1500000): PASS
  evidence: 095-u3-outsider-accept.json
[096 u3-accept] contractor acceptOrder ok tx=0x82f14cea9d9bc347d503a147042f585eb1268825b51f1a1f7f6cd3fd035297b3 block=70631253 gas=40012
  Accepted orderId=14 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 096-u3-accept.json
[097 u3-accept-twice] contractor acceptOrder REVERT ErrInvalidState tx=0x10d95f167c6094ffc2a6228cad9127e3861d3d11bf4c55cc2095d44d70316f8b block=70631265
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70631265: PASS
  not out of gas (28807 of 1500000): PASS
  evidence: 097-u3-accept-twice.json
[098 u3-top-up] client depositEscrow ok tx=0x9926e1b20957154f85afe144ddcf8cecb03f184be504184f9859d0670a3574ec block=70631277 gas=38939
  EscrowDeposited orderId=14 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=2000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  events EscrowDeposited (saw EscrowDeposited): PASS
  evidence: 098-u3-top-up.json
[099 u3-outsider-extend-due] outsider extendDue REVERT ErrUnauthorized tx=0x9ede374c350dcaad286c020c13765cc319fac342b02879e8f893416696fc4498 block=70631289
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70631289: PASS
  not out of gas (24009 of 1500000): PASS
  evidence: 099-u3-outsider-extend-due.json
[100 u3-extend-due-not-later] client extendDue REVERT ErrInvalidState tx=0xaa5a4555f279d325c8109fc851f01239117fb99377aad7578c245858b551caee block=70631301
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70631301: PASS
  not out of gas (26363 of 1500000): PASS
  evidence: 100-u3-extend-due-not-later.json
[101 u3-extend-due] client extendDue ok tx=0x31d7d19a953b697823f27e1a5aa054d776311ba085a310a9690750a2d9f8caef block=70631313 gas=31419
  DueExtended orderId=14 oldDueSec=86400 newDueSec=172800 actor=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events DueExtended (saw DueExtended): PASS
  evidence: 101-u3-extend-due.json
[102 u3-client-extend-review] client extendReview REVERT ErrUnauthorized tx=0xbb6e2ecfd43f142992a7f16d0568e3e855dcc77886c52f61fe84ae32865d1c14 block=70631325
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70631325: PASS
  not out of gas (23992 of 1500000): PASS
  evidence: 102-u3-client-extend-review.json
[103 u3-extend-review-not-later] contractor extendReview REVERT ErrInvalidState tx=0x03f33ceeddfe12b2c6e0695852d31ecc7365b2df2a0fe9e0a34df985f52fcbf8 block=70631337
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70631337: PASS
  not out of gas (28355 of 1500000): PASS
  evidence: 103-u3-extend-review-not-later.json
[104 u3-extend-review-executing] contractor extendReview ok tx=0xbc0fd1027dbabd5b4c882276c88f452a3085c237fce8c8916d6eb31032126e17 block=70631349 gas=33385
  ReviewExtended orderId=14 oldRevSec=86400 newRevSec=172800 actor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events ReviewExtended (saw ReviewExtended): PASS
  evidence: 104-u3-extend-review-executing.json
[105 u3-contractor-cancel-executing] contractor cancelOrder ok tx=0x8a9509fa8b2bfd588db2f7ec5acecce33c2cf9b016b03f61a5591c0ca89760b0 block=70631361 gas=60321
  BalanceCredited orderId=14 to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=2000000000000 kind=Refund
  Cancelled orderId=14 cancelledBy=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  evidence: 105-u3-contractor-cancel-executing.json
[106 u3-deposit-cancelled] client depositEscrow REVERT ErrFrozen tx=0xf2f450f8d33aa184f9e2e4b500d5acb29a84b59e6d57cdb04cd3513c9167e960 block=70631373
  expected revert ErrFrozen: PASS
  mined and reverted in block 70631373: PASS
  not out of gas (33854 of 1500000): PASS
  evidence: 106-u3-deposit-cancelled.json
[107 u3-cancel-cancelled] client cancelOrder REVERT ErrInvalidState tx=0x89900f687f0dc7392c81e7e2131a1ff955a1409dfa0d69553f795e39dc8badae block=70631385
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70631385: PASS
  not out of gas (28910 of 1500000): PASS
  evidence: 107-u3-cancel-cancelled.json
[108 u4-create] client createOrder ok tx=0xaa9a567f3e42d52aac9a5638bc62c67eb81ab32cac2b94365f415cd538216bf1 block=70631397 gas=171833
  OrderCreated orderId=15 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=15 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  evidence: 108-u4-create.json
[109 u4-ready-initialized] contractor markReady REVERT ErrInvalidState tx=0x8a0db78980d3d8ccc3cb53b0fc101b2d103a7eea432c02cd4847e685607ba8dd block=70631409
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70631409: PASS
  not out of gas (28853 of 1500000): PASS
  evidence: 109-u4-ready-initialized.json
[110 u4-approve-initialized] client approveReceipt REVERT ErrInvalidState tx=0x672940bfc0b49d11db9d6caf12c2f980688b4c64353fb9f40d6268c735ff91ce block=70631421
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70631421: PASS
  not out of gas (29004 of 1500000): PASS
  evidence: 110-u4-approve-initialized.json
[111 u4-dispute-initialized] client raiseDispute REVERT ErrInvalidState tx=0xd55fc6d920ff45cc12af47dea09889bb2a59b1357462f8aa403dfba9b98f2ae2 block=70631433
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70631433: PASS
  not out of gas (29025 of 1500000): PASS
  evidence: 111-u4-dispute-initialized.json
[112 u4-extend-due-initialized] client extendDue REVERT ErrInvalidState tx=0xf903ca9c3fe44ac3d2353d8396210f93ebce0523862a73fcfb8e682e73284e43 block=70631445
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70631445: PASS
  not out of gas (26187 of 1500000): PASS
  evidence: 112-u4-extend-due-initialized.json
[113 u4-extend-review-initialized] contractor extendReview REVERT ErrInvalidState tx=0x8344809c2fb840e6d3876d0a2f03c0103b22672f3f344565fe6e19079d84eacb block=70631457
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70631457: PASS
  not out of gas (26365 of 1500000): PASS
  evidence: 113-u4-extend-review-initialized.json
[114 u4-timeout-settle-initialized] outsider timeoutSettle REVERT ErrInvalidState tx=0x8bdbe923110de7c9d7e23dae7fd8a6de8b910545a905a52380b83e93f0705f62 block=70631469
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70631469: PASS
  not out of gas (28854 of 1500000): PASS
  evidence: 114-u4-timeout-settle-initialized.json
[115 u4-settle-initialized] outsider settleWithSigs REVERT ErrInvalidState tx=0xc72ece74f558c6cfe80f4e14d36cf072ffa419b401a52c3c9c659721c9686825 block=70631481
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70631481: PASS
  not out of gas (31360 of 1500000): PASS
  evidence: 115-u4-settle-initialized.json
[116 u4-forfeit-initialized] outsider timeoutForfeit REVERT ErrInvalidState tx=0x37116afb33e358ea4e192d47388cbe680a0144a63460b738283506ca658d2133 block=70631493
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70631493: PASS
  not out of gas (28830 of 1500000): PASS
  evidence: 116-u4-forfeit-initialized.json
[117 u4-outsider-cancel-initialized] outsider cancelOrder REVERT ErrUnauthorized tx=0xdf3b150a8b5f7574847140571898031e05dc78658ee942c89ba0af8b8304865d block=70631505
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70631505: PASS
  not out of gas (33113 of 1500000): PASS
  evidence: 117-u4-outsider-cancel-initialized.json
[118 u4-contractor-cancel-unfunded] contractor cancelOrder ok tx=0x36875de9ef1d48d86b5766be0ea8de6fca77251d183d36cbcbec6688cc7b8ed6 block=70631517 gas=37005
  Cancelled orderId=15 cancelledBy=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events Cancelled (saw Cancelled): PASS
  evidence: 118-u4-contractor-cancel-unfunded.json
[119 u5-create] client createOrder ok tx=0x5f51e43ad7356d4dd0bd61ebd0e1da96c8737843a8b7eff9d72afc33f84bde55 block=70631529 gas=171833
  OrderCreated orderId=16 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=16 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  evidence: 119-u5-create.json
[120 u5-gift] outsider depositEscrow ok tx=0x2ca468f3f649eeb7fbb970f6bf914e9850c42a5b0fe3112716f56e11b36ad837 block=70631541 gas=56039
  EscrowDeposited orderId=16 from=0x96211b8c00003070da8740c280791774ec0caf7b(outsider) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  events EscrowDeposited (saw EscrowDeposited): PASS
  expect EscrowDeposited.from=outsider: PASS
  evidence: 120-u5-gift.json
[121 u5-gifter-cancel] outsider cancelOrder REVERT ErrUnauthorized tx=0xbff15d75571c4750ea845a131fddd2253238867c34cc44dd82fce8503941c5af block=70631553
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70631553: PASS
  not out of gas (33113 of 1500000): PASS
  evidence: 121-u5-gifter-cancel.json
[122 u5-client-cancel-initialized] client cancelOrder ok tx=0xc15e02719b35e7dc6555c49f7ac25101c627140d9d5375bbfb6049303d7f12ad block=70631565 gas=41052
  BalanceCredited orderId=16 to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Refund
  Cancelled orderId=16 cancelledBy=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  expect BalanceCredited.to=client: PASS
  expect BalanceCredited.amount=1000000000000: PASS
  evidence: 122-u5-client-cancel-initialized.json
[123 u5-gifter-credited-nothing] withdrawableOf 0x0000000000000000000000000000000000000000 0x96211B8C00003070DA8740c280791774Ec0CAf7B = 0, want 0: PASS
[124 u6-create] client createAndDeposit ok tx=0x5d5c08628f4e5cd02a107c99e5c7be9682f3219f713893176b1c4a5047acc4c6 block=70631578 gas=198416
  OrderCreated orderId=17 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=17 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=17 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 124-u6-create.json
[125 u6-accept] contractor acceptOrder ok tx=0x3646dd31e342fbeabeb994c74545d2439135d1d08b62b8d911116f2dafc7608f block=70631591 gas=40012
  Accepted orderId=17 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 125-u6-accept.json
[126 u6-ready] contractor markReady ok tx=0xb189ff65b58fe9ef3559e061a1aef036ba7562e7e80ef52462a030d1aeaeaaf6 block=70631603 gas=38197
  ReadyMarked orderId=17 readyAt=1797048189
  events ReadyMarked (saw ReadyMarked): PASS
  evidence: 126-u6-ready.json
[127 u6-extend-review-reviewing] contractor extendReview ok tx=0x8aa9de9ae2a5d96652289700c19e8c7118758aae728bd133f03642532d296d73 block=70631615 gas=33554
  ReviewExtended orderId=17 oldRevSec=86400 newRevSec=172800 actor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events ReviewExtended (saw ReviewExtended): PASS
  evidence: 127-u6-extend-review-reviewing.json
[128 u6-contractor-cancel-reviewing] contractor cancelOrder ok tx=0x8c3f83076e66b2482cf6714ccf47059e13e192985518b8e3c80554374e8d47bb block=70631627 gas=47640
  BalanceCredited orderId=17 to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Refund
  Cancelled orderId=17 cancelledBy=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  evidence: 128-u6-contractor-cancel-reviewing.json
[129 d1-create] client createAndDeposit ok tx=0x2ef2cf54f82ea03327ce6a1c3072b084aaf154c537a6ad214fa32694728e47b6 block=70631639 gas=198416
  OrderCreated orderId=18 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=18 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=18 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 129-d1-create.json
[130 d1-accept] contractor acceptOrder ok tx=0xd75bae2a4c90135fc7f5ba514bfd49b6de54fb5e9048a0d9ae4b88b4886a4c63 block=70631651 gas=40012
  Accepted orderId=18 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 130-d1-accept.json
[131 d1-settle-executing] outsider settleWithSigs REVERT ErrInvalidState tx=0x1640ba1a2264fab3f4f886153f532cf3a9bbb0e988a43b7ff13d61147a8db1a4 block=70631663
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70631663: PASS
  not out of gas (31360 of 1500000): PASS
  evidence: 131-d1-settle-executing.json
[132 d1-outsider-dispute] outsider raiseDispute REVERT ErrUnauthorized tx=0xf1e2146fff1e98feffcc590b7c77c53efc7a06ac79fdd91826ed4ed1f6a27001 block=70631675
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70631675: PASS
  not out of gas (35896 of 1500000): PASS
  evidence: 132-d1-outsider-dispute.json
[133 d1-dispute] client raiseDispute ok tx=0x3ef9852c85d0f71f18020cfac35e51c1b6891bdd20a3a1f0e153319c388fda67 block=70631687 gas=38652
  DisputeRaised orderId=18 by=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events DisputeRaised (saw DisputeRaised): PASS
  expect DisputeRaised.by=client: PASS
  evidence: 133-d1-dispute.json
[134 d1-deposit-disputing] client depositEscrow REVERT ErrFrozen tx=0x2dc640ebef7c844bfc42a2b0db1e03e58b02c7e7521bbc6c72c7ccb39eef9b2f block=70631699
  expected revert ErrFrozen: PASS
  mined and reverted in block 70631699: PASS
  not out of gas (33356 of 1500000): PASS
  evidence: 134-d1-deposit-disputing.json
[135 sig-d1-contractor] contractor signed Settlement order=18 amount=1000000000000 proposer=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) acceptor=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) nonce=0 deadline=1797134610
[136 sig-d1-client] client signed Settlement order=18 amount=1000000000000 proposer=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) acceptor=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) nonce=0 deadline=1797134610
[137 sig-d1-outsider] outsider signed Settlement order=18 amount=1000000000000 proposer=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) acceptor=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) nonce=0 deadline=1797134610
[138 d1-deadline-passed] outsider settleWithSigs REVERT ErrExpired tx=0x9e61c44de8660724fde6f469603444740ef59e34e811cfc9499bab52bb042bfb block=70631714
  expected revert ErrExpired: PASS
  mined and reverted in block 70631714: PASS
  not out of gas (35971 of 1500000): PASS
  evidence: 138-d1-deadline-passed.json
[139 d1-over-escrow] outsider settleWithSigs REVERT ErrOverEscrow tx=0x17d592aceea13e486c50077d511e0a80398aa801cf53c3669b8a10fac3a360f7 block=70631726
  expected revert ErrOverEscrow: PASS
  mined and reverted in block 70631726: PASS
  not out of gas (38151 of 1500000): PASS
  evidence: 139-d1-over-escrow.json
[140 d1-outsider-as-proposer] outsider settleWithSigs REVERT ErrUnauthorized tx=0xd939372e3ac2ccff6b0cdf5b3277b23f6c87400bd8bc743ab5a6042533f0d449 block=70631738
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70631738: PASS
  not out of gas (42465 of 1500000): PASS
  evidence: 140-d1-outsider-as-proposer.json
[141 d1-wrong-nonce] outsider settleWithSigs REVERT ErrReplay tx=0x9eaeb2489e988cded701e55026444dfeedd66ca3a380883298fd591305e6bf2c block=70631750
  expected revert ErrReplay: PASS
  mined and reverted in block 70631750: PASS
  not out of gas (44917 of 1500000): PASS
  evidence: 141-d1-wrong-nonce.json
[142 d1-forged-proposer-sig] outsider settleWithSigs REVERT ErrBadSig tx=0xf702cceb4d00a0c8111fffdbd8193d9aa6c1aaf913fc1ab1565b7f9899ef5d3c block=70631762
  expected revert ErrBadSig: PASS
  mined and reverted in block 70631762: PASS
  not out of gas (72416 of 1500000): PASS
  evidence: 142-d1-forged-proposer-sig.json
[143 d1-forged-acceptor-sig] outsider settleWithSigs REVERT ErrBadSig tx=0x2aea8a0a701b12fe8b32d2d1d71b5e704c93f0efa6bb47399624d55d1e037609 block=70631774
  expected revert ErrBadSig: PASS
  mined and reverted in block 70631774: PASS
  not out of gas (78950 of 1500000): PASS
  evidence: 143-d1-forged-acceptor-sig.json
[144 d1-settle] outsider settleWithSigs ok tx=0xe87936bd31ec77a8f7642b8f3f072ef5e0e3cda3f32fda53e4262e4270e54040 block=70631786 gas=92548
  AmountSettled orderId=18 proposer=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) acceptor=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amountToSeller=1000000000000 nonce=0
  BalanceCredited orderId=18 to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Payout
  Settled orderId=18 amountToSeller=1000000000000 escrow=1000000000000 actor=Negotiated
  events AmountSettled,BalanceCredited,Settled (saw AmountSettled,BalanceCredited,Settled): PASS
  expect Settled.actor=Negotiated: PASS
  evidence: 144-d1-settle.json
[145 d1-nonce-used] nonces 18 0x44a77F4efb6449f12D6fd899e64F16Ba09a3F252 = 1, want 1: PASS
[146 d1-replay] outsider settleWithSigs REVERT ErrInvalidState tx=0x51c65d0594dde69591092bef40feb53fdcc36b13f40448635c2cc5cc49e9b575 block=70631799
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70631799: PASS
  not out of gas (33736 of 1500000): PASS
  evidence: 146-d1-replay.json
[147 d1-deposit-settled] client depositEscrow REVERT ErrFrozen tx=0x344e86cf539d2e7325009923f7cd3a6c5eb2b03a2ca914a0047d635d701df117 block=70631811
  expected revert ErrFrozen: PASS
  mined and reverted in block 70631811: PASS
  not out of gas (33522 of 1500000): PASS
  evidence: 147-d1-deposit-settled.json
[148 d1-cancel-settled] client cancelOrder REVERT ErrInvalidState tx=0x080eb1b98e420e3d54fbe03c13fd07f633223cab5a5bf41a7452e33c1d143920 block=70631823
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70631823: PASS
  not out of gas (28910 of 1500000): PASS
  evidence: 148-d1-cancel-settled.json
[149 d2-create] client createAndDeposit ok tx=0x1c5cf8e1c027d6589d5d894965a377392ba21768d53ed61c548b2830a122c123 block=70631835 gas=204176
  OrderCreated orderId=19 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0xf437675214dbbfd8ed937a6ed3231a914745e4f7(feeto) feeBps=100
  EscrowDeposited orderId=19 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=19 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 149-d2-create.json
[150 d2-accept] contractor acceptOrder ok tx=0x33c49a9ad1ef8ca38d285fee79cf9473dd4e97c3201dde4b7e46854b3abdfd04 block=70631847 gas=40012
  Accepted orderId=19 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 150-d2-accept.json
[151 d2-ready] contractor markReady ok tx=0x3d25257cd9634b8f3d3307295c0170ceec9e253332674b17cf83c3146f47cac7 block=70631860 gas=38197
  ReadyMarked orderId=19 readyAt=1797048240
  events ReadyMarked (saw ReadyMarked): PASS
  evidence: 151-d2-ready.json
[152 d2-dispute-reviewing] contractor raiseDispute ok tx=0x6a97f710fc5ec4dae1d4724e175dc4f87156c13161bb7b0197ab62c42e8a4204 block=70631872 gas=42958
  DisputeRaised orderId=19 by=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events DisputeRaised (saw DisputeRaised): PASS
  expect DisputeRaised.by=contractor: PASS
  evidence: 152-d2-dispute-reviewing.json
[153 sig-d2-client] client signed Settlement order=19 amount=0 proposer=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) acceptor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) nonce=0 deadline=1797134645
[154 sig-d2-contractor] contractor signed Settlement order=19 amount=0 proposer=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) acceptor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) nonce=0 deadline=1797134645
[155 d2-settle-nothing-to-seller] contractor settleWithSigs ok tx=0x0a76ae8b9e2f66ce52b98da80f0c3fc1e8fa3d65ae95f949046b09d0b6204355 block=70631886 gas=90162
  AmountSettled orderId=19 proposer=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) acceptor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) amountToSeller=0 nonce=0
  BalanceCredited orderId=19 to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Refund
  Settled orderId=19 amountToSeller=0 escrow=1000000000000 actor=Negotiated
  events AmountSettled,BalanceCredited,Settled (saw AmountSettled,BalanceCredited,Settled): PASS
  evidence: 155-d2-settle-nothing-to-seller.json
[156 w1-wallet-creates] outsider execute ok tx=0x5cdcebeee27e613ae88a93f9a3bd680e4b4e61ca300e8c7cb3eacc6a9b269890 block=70631898 gas=176626
  OrderCreated orderId=20 client=0xdfb70aa24c0b585cc6c4dcd4fceb40279df16ab3(wallet) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=20 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  expect OrderCreated.client=wallet: PASS
  evidence: 156-w1-wallet-creates.json
[157 w1-wallet-is-client] order 20
  client       0xdfb70aa24c0b585cc6c4dcd4fceb40279df16ab3(wallet), want wallet: PASS
[158 w1-gift] outsider depositEscrow ok tx=0x255b475948376be7a04f47f7b199a78a68fb1a8f6418a31b9a018c35354455ff block=70631912 gas=56039
  EscrowDeposited orderId=20 from=0x96211b8c00003070da8740c280791774ec0caf7b(outsider) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  events EscrowDeposited (saw EscrowDeposited): PASS
  evidence: 158-w1-gift.json
[159 w1-accept] contractor acceptOrder ok tx=0x5a8cf25c9779a3c63589be6a4a3e029813020a88d7fc7482124654baae818f06 block=70631924 gas=40012
  Accepted orderId=20 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 159-w1-accept.json
[160 w1-dispute] contractor raiseDispute ok tx=0xba70d565df56737f3f7a3794b5b0a77e534005da16973748b17ca54367274da6 block=70631936 gas=40789
  DisputeRaised orderId=20 by=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events DisputeRaised (saw DisputeRaised): PASS
  evidence: 160-w1-dispute.json
[161 sig-w1-owner] outsider signed Settlement order=20 amount=300000000000 proposer=0xdfb70aa24c0b585cc6c4dcd4fceb40279df16ab3(wallet) acceptor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) nonce=0 deadline=1797134657
[162 sig-w1-not-owner] client signed Settlement order=20 amount=300000000000 proposer=0xdfb70aa24c0b585cc6c4dcd4fceb40279df16ab3(wallet) acceptor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) nonce=0 deadline=1797134657
[163 sig-w1-contractor] contractor signed Settlement order=20 amount=300000000000 proposer=0xdfb70aa24c0b585cc6c4dcd4fceb40279df16ab3(wallet) acceptor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) nonce=0 deadline=1797134657
[164 w1-non-owner-set-mode] contractor setMode REVERT wallet: not owner tx=0xbdae87340f722fdc012b5c9b0abde9f35c1d759ae36745582fd80f025bb0cb39 block=70631951
  expected revert wallet: not owner: PASS
  mined and reverted in block 70631951: PASS
  not out of gas (21604 of 1500000): PASS
  evidence: 164-w1-non-owner-set-mode.json
[165 w1-non-owner-execute] contractor execute REVERT wallet: not owner tx=0xa4a7feab63763490eb83d58e1cc64a1a6feb1c7f4b67bd8a0b222a0b0094c481 block=70631963
  expected revert wallet: not owner: PASS
  mined and reverted in block 70631963: PASS
  not out of gas (23070 of 1500000): PASS
  evidence: 165-w1-non-owner-execute.json
[166 w1-not-owner-signature] contractor settleWithSigs REVERT ErrBadSig tx=0x7fc593acb3c23f67a8d41bcfaf1d8b209e548d6999675e6889aef9c8320f9ea2 block=70631975
  expected revert ErrBadSig: PASS
  mined and reverted in block 70631975: PASS
  not out of gas (75439 of 1500000): PASS
  evidence: 166-w1-not-owner-signature.json
[167 w1-malformed-signature] contractor settleWithSigs REVERT ErrBadSig tx=0xee07d0833610cf696d3aace73f1c0f01db65921ef2dc8244d1b7d95d1a195d1a block=70631987
  expected revert ErrBadSig: PASS
  mined and reverted in block 70631987: PASS
  not out of gas (70861 of 1500000): PASS
  evidence: 167-w1-malformed-signature.json
[168 w1-mode-1] outsider setMode ok tx=0x32c8074fea02dba39fcce0b538d1497d6e6bdeeaa8f20953d93f9fa4967f6639 block=70631999 gas=43661
  evidence: 168-w1-mode-1.json
[169 w1-mode-1-refuses] contractor settleWithSigs REVERT ErrBadSig tx=0xc63e418378f94d9ccaa3154a6f746354431dd340cf85bce0416b0bd0d92e62e2 block=70632011
  expected revert ErrBadSig: PASS
  mined and reverted in block 70632011: PASS
  not out of gas (71674 of 1500000): PASS
  evidence: 169-w1-mode-1-refuses.json
[170 w1-mode-2] outsider setMode ok tx=0x1416239a898278fc779052cb397f84d711ad7e82b97584ccd5c9e74f469e76f3 block=70632023 gas=26561
  evidence: 170-w1-mode-2.json
[171 w1-mode-2-refuses] contractor settleWithSigs REVERT ErrBadSig tx=0x9c889546fcda1cfe5afcdfccd48c3e2494811c52f9da11a0f88d73970cba553c block=70632035
  expected revert ErrBadSig: PASS
  mined and reverted in block 70632035: PASS
  not out of gas (71560 of 1500000): PASS
  evidence: 171-w1-mode-2-refuses.json
[172 w1-mode-3] outsider setMode ok tx=0x9e0df93f216f152add8c55a49fcc83f3a471042cbec204f9348816dd881d2948 block=70632047 gas=26561
  evidence: 172-w1-mode-3.json
[173 w1-mode-3-refuses] contractor settleWithSigs REVERT ErrBadSig tx=0x7b7050481b2eba153bbf17227d58ddc0657cc31b5359402272b5fe58784a6325 block=70632059
  expected revert ErrBadSig: PASS
  mined and reverted in block 70632059: PASS
  not out of gas (71523 of 1500000): PASS
  evidence: 173-w1-mode-3-refuses.json
[174 w1-mode-valid] outsider setMode ok tx=0xef3bba9d5669b8deb20f4bcaa5155900d210e934a38428e4458dcf9b207a3219 block=70632071 gas=21749
  evidence: 174-w1-mode-valid.json
[175 w1-settle] contractor settleWithSigs ok tx=0x3d93da6cca98d2fab88bd26f872d7d2e1ef34318188a9bf4d77194be0eb625fc block=70632083 gas=118389
  AmountSettled orderId=20 proposer=0xdfb70aa24c0b585cc6c4dcd4fceb40279df16ab3(wallet) acceptor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) amountToSeller=300000000000 nonce=0
  BalanceCredited orderId=20 to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=300000000000 kind=Payout
  BalanceCredited orderId=20 to=0xdfb70aa24c0b585cc6c4dcd4fceb40279df16ab3(wallet) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=700000000000 kind=Refund
  Settled orderId=20 amountToSeller=300000000000 escrow=1000000000000 actor=Negotiated
  events AmountSettled,BalanceCredited,BalanceCredited,Settled (saw AmountSettled,BalanceCredited,BalanceCredited,Settled): PASS
  expect AmountSettled.proposer=wallet: PASS
  evidence: 175-w1-settle.json
[176 w1-wallet-withdraw] outsider execute ok tx=0x1389acad18c56583a4c8ea0b0bfe2fb75d7cf1967c1f76afabcff82329d71e82 block=70632095 gas=37801
  BalanceWithdrawn to=0xdfb70aa24c0b585cc6c4dcd4fceb40279df16ab3(wallet) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=700000000000
  events BalanceWithdrawn (saw BalanceWithdrawn): PASS
  expect BalanceWithdrawn.to=wallet: PASS
  evidence: 176-w1-wallet-withdraw.json
[177 w1-wallet-withdraw-again] outsider execute REVERT ErrZeroAmount tx=0x3a1f0afb452ae0c5e979f9ff7c129662bfe50fd62fa29c4b13f865143c953d7f block=70632107
  expected revert ErrZeroAmount: PASS
  mined and reverted in block 70632107: PASS
  not out of gas (33414 of 1500000): PASS
  evidence: 177-w1-wallet-withdraw-again.json
[178 p-create] client createOrder ok tx=0x8830e5c602a483983086b1b453158213c437bb4e0728553f1066a70223676120 block=70632119 gas=172073
  OrderCreated orderId=21 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0xadbfe8da25abc599be472f767f8ddfa591776d42(probe) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=21 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  evidence: 178-p-create.json
[179 p-arm] client arm ok tx=0x225e11e669514d28732d7bef970254640abd1edc253b60af66fe4b2304f6b52e block=70632132 gas=1329390
  evidence: 179-p-arm.json
[180 p-deposit-reenters] client depositEscrow ok tx=0x9f5a85205a7e49434ebba3de277fe448c4e14b2fdee69d78693944e4d3007d34 block=70632143 gas=617637
  Transfer from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) to=0x3265184df14cabee884be34219df15dfb6e7d3bd(core) value=1000000000000000000
  EscrowDeposited orderId=21 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000000000 newEscrow=1000000000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  evidence: 180-p-deposit-reenters.json
[181 p-reentries-refused] errorCount  = 14, want 14: PASS
[182 p-reentries-succeeded] succeeded  = 0, want 0: PASS
[183 p-reentry-0] errors 0 = 0x4aca85c5, want 0x4aca85c5: PASS
[184 p-reentry-1] errors 1 = 0x4aca85c5, want 0x4aca85c5: PASS
[185 p-reentry-2] errors 2 = 0x4aca85c5, want 0x4aca85c5: PASS
[186 p-reentry-3] errors 3 = 0x4aca85c5, want 0x4aca85c5: PASS
[187 p-reentry-4] errors 4 = 0x4aca85c5, want 0x4aca85c5: PASS
[188 p-reentry-5] errors 5 = 0x4aca85c5, want 0x4aca85c5: PASS
[189 p-reentry-6] errors 6 = 0x4aca85c5, want 0x4aca85c5: PASS
[190 p-reentry-7] errors 7 = 0x4aca85c5, want 0x4aca85c5: PASS
[191 p-reentry-8] errors 8 = 0x4aca85c5, want 0x4aca85c5: PASS
[192 p-reentry-9] errors 9 = 0x4aca85c5, want 0x4aca85c5: PASS
[193 p-reentry-10] errors 10 = 0x4aca85c5, want 0x4aca85c5: PASS
[194 p-reentry-11] errors 11 = 0x4aca85c5, want 0x4aca85c5: PASS
[195 p-reentry-12] errors 12 = 0x4aca85c5, want 0x4aca85c5: PASS
[196 p-reentry-13] errors 13 = 0x4aca85c5, want 0x4aca85c5: PASS
[197 p-order] order 21
  state        Initialized, want Initialized: PASS
  escrow       1000000000000000000, want 1000000000000000000: PASS
  forfeitPolicy Donate, want Donate: PASS
[198 r-rejector-creates] outsider exec ok tx=0x7b825133a289f485470e479a93821a40eb1355862489ffbad63c8324ea284db0 block=70632177 gas=176305
  OrderCreated orderId=22 client=0x6299f4ffedfebb6a9e3ac0e65f1b5553be2fe3b8(rejector) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=22 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  expect OrderCreated.client=rejector: PASS
  evidence: 198-r-rejector-creates.json
[199 r-gift] outsider depositEscrow ok tx=0xa539dc4729959aaaaa20c76b80bc669be81bc4bba831b06e53e3f17dd1636458 block=70632189 gas=56039
  EscrowDeposited orderId=22 from=0x96211b8c00003070da8740c280791774ec0caf7b(outsider) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  events EscrowDeposited (saw EscrowDeposited): PASS
  evidence: 199-r-gift.json
[200 r-contractor-cancel] contractor cancelOrder ok tx=0xacc2ebf8966ddfac0ca788027aba422842685efc09d7e5e7abef3a659795e7d4 block=70632201 gas=60289
  BalanceCredited orderId=22 to=0x6299f4ffedfebb6a9e3ac0e65f1b5553be2fe3b8(rejector) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Refund
  Cancelled orderId=22 cancelledBy=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  evidence: 200-r-contractor-cancel.json
[201 r-withdraw-eth-fails] outsider exec REVERT ETH transfer failed tx=0x9fe0d14e99667ea54df51ba20adf9375ece9d3467fdd8d6eaf33ee132ae11bad block=70632213
  expected revert ETH transfer failed: PASS
  mined and reverted in block 70632213: PASS
  not out of gas (43201 of 1500000): PASS
  evidence: 201-r-withdraw-eth-fails.json
[202 s2-create] client createAndDeposit ok tx=0xba81bcea993c5c2766697c003b9d20a74357629e8dc8a798f5e4616e398f98ce block=70632225 gas=221613
  OrderCreated orderId=23 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0xb6aae3cc308bbd859853bffe2b49b3088ae683f0(skim) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  Transfer from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) to=0x3265184df14cabee884be34219df15dfb6e7d3bd(core) value=1000000000000000000
  EscrowDeposited orderId=23 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000000000 newEscrow=1000000000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=23 policy=1
  evidence: 202-s2-create.json
[203 s2-contractor-cancel] contractor cancelOrder ok tx=0x0fd576cf54ce059009986a13c798e8b9f6e4781c67e97f32a7031f8a6bea682d block=70632237 gas=60289
  BalanceCredited orderId=23 to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0xb6aae3cc308bbd859853bffe2b49b3088ae683f0(skim) amount=1000000000000000000 kind=Refund
  Cancelled orderId=23 cancelledBy=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  evidence: 203-s2-contractor-cancel.json
[204 skim-extra-out] gov configure ok tx=0xe1d7e5e46b458c287f620cf96ddb5c0466f7e52399b7414629571faacaa75cc9 block=70632249 gas=27394
  evidence: 204-skim-extra-out.json
[205 s2-withdraw-extra-out] client withdraw REVERT Fee-on-transfer not supported tx=0x98b14e4ed6d7d79f279db00eb7af66e660969e2864fe8e7b4a25a0ea43ee7197 block=70632261
  expected revert Fee-on-transfer not supported: PASS
  mined and reverted in block 70632261: PASS
  not out of gas (77207 of 1500000): PASS
  evidence: 205-s2-withdraw-extra-out.json
[206 skim-in] gov configure ok tx=0x85c09383a4e8df5b319a9a613c424a6fcfdf85e5bd3ae28a6fc0238de34765f8 block=70632273 gas=27394
  evidence: 206-skim-in.json
[207 s3-create] client createOrder ok tx=0xb284c16f4e5a896b8386b3008a01a3e656b2af6ababec4b414b118aa37a71c95 block=70632285 gas=172073
  OrderCreated orderId=24 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0xb6aae3cc308bbd859853bffe2b49b3088ae683f0(skim) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=24 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  evidence: 207-s3-create.json
[208 s3-deposit-short] client depositEscrow REVERT Transfer amount mismatch tx=0x303c6fa39d6fac1d1af6fff39aad7a9066eb398076e1edf3142106174546a0cd block=70632297
  expected revert Transfer amount mismatch: PASS
  mined and reverted in block 70632297: PASS
  not out of gas (81736 of 1500000): PASS
  evidence: 208-s3-deposit-short.json
[209 skim-plain-again] gov configure ok tx=0x10520bd868246d9e444b0e65e6fc812ea7ae1eddc791a8c3d12035aae2294114 block=70632309 gas=27382
  evidence: 209-skim-plain-again.json
[210 s2-withdraw] client withdraw ok tx=0x41603f2046d5028f4526076157ca72f972fa5162d838a44d4b9afc5603b762fc block=70632321 gas=46612
  Transfer from=0x3265184df14cabee884be34219df15dfb6e7d3bd(core) to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) value=1000000000000000000
  BalanceWithdrawn to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0xb6aae3cc308bbd859853bffe2b49b3088ae683f0(skim) amount=1000000000000000000
  evidence: 210-s2-withdraw.json
[211 core2-fee-without-validator] client createOrder REVERT ErrUnauthorized tx=0x40799dfddb51b6f47c45950b58eb20cb3a1a1dbb426cc8e10cba3b267d24d339 block=70632333
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70632333: PASS
  not out of gas (27967 of 1500000): PASS
  evidence: 211-core2-fee-without-validator.json
[212 core2-outsider-set-validator] outsider setFeeValidator REVERT ErrUnauthorized tx=0xadb35571899af7bd4e61f8eb0d06738ea6b7dc65dee7a44546addc9e6661a5a3 block=70632345
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70632345: PASS
  not out of gas (23980 of 1500000): PASS
  evidence: 212-core2-outsider-set-validator.json
[213 core2-set-reject-validator] gov setFeeValidator ok tx=0xf3ed0bcca7b5a4aaadd83b7d34e7a223986509fcc77aae936dcf754baa3860cc block=70632357 gas=47458
  FeeValidatorUpdated prev=0x0000000000000000000000000000000000000000(ETH/zero) next=0x041f18ad74183ad1bc487aab134f12b275520aaa(rejectv)
  events FeeValidatorUpdated (saw FeeValidatorUpdated): PASS
  evidence: 213-core2-set-reject-validator.json
[214 core2-fee-rejected] client createOrder REVERT ErrUnauthorized tx=0x218a7fbda652c612cc536a171ab052bb44cc3f0e659ec846bcb14c526f8ac08e block=70632369
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70632369: PASS
  not out of gas (31289 of 1500000): PASS
  evidence: 214-core2-fee-rejected.json
[215 core2-order] client createOrder ok tx=0x322ae16703076e94dac9074f7954ff3225c811523b3506fca9e7de36647b99ce block=70632381 gas=171833
  OrderCreated orderId=1 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=1 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  evidence: 215-core2-order.json
[216 core2-outsider-set-governance] outsider setGovernance REVERT ErrUnauthorized tx=0xbd7c82b049939ea073e9ef203c3a18c8f93789fc5bbdc2755867cbcfb0eb3f87 block=70632393
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70632393: PASS
  not out of gas (24046 of 1500000): PASS
  evidence: 216-core2-outsider-set-governance.json
[217 core2-set-governance-zero] gov setGovernance REVERT ErrZeroAddress tx=0xdaaef90e702eff09aa44bc9402c36726ac40576c0e83fe618f5bd50cfc3adb31 block=70632405
  expected revert ErrZeroAddress: PASS
  mined and reverted in block 70632405: PASS
  not out of gas (23841 of 1500000): PASS
  evidence: 217-core2-set-governance-zero.json
[218 core2-set-governance] gov setGovernance ok tx=0xbd14413fcf23e2b6a89b246c4d8e0c7e079c7266e1c70d271a05be2a90335108 block=70632417 gas=47840
  GovernanceTransferStarted prevGovernance=0xf78137cdb920bf021ffce964bf4d48e729991dca(gov) newGovernance=0x91dd932de72414e6f0a510ef17695e6a2ce63077(newgov)
  events GovernanceTransferStarted (saw GovernanceTransferStarted): PASS
  evidence: 218-core2-set-governance.json
[219 core2-outsider-accept-governance] outsider acceptGovernance REVERT ErrUnauthorized tx=0x1e3225791038309789fabe566e3f60a5ca724d5fca7e20d77c0fed3176700754 block=70632429
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70632429: PASS
  not out of gas (23478 of 1500000): PASS
  evidence: 219-core2-outsider-accept-governance.json
[220 core2-accept-governance] newgov acceptGovernance ok tx=0x81da970b12aecf69674a7fde4a909b7367b909ca95b7663fc241917a024212c6 block=70632441 gas=28267
  GovernanceTransferred prevGovernance=0xf78137cdb920bf021ffce964bf4d48e729991dca(gov) newGovernance=0x91dd932de72414e6f0a510ef17695e6a2ce63077(newgov)
  events GovernanceTransferred (saw GovernanceTransferred): PASS
  evidence: 220-core2-accept-governance.json
[221 core2-old-governance-schedules] gov schedulePause REVERT ErrUnauthorized tx=0x9094120e20ab42841288baf8b0027140435ef5d154326727f36c8a5f392bfecd block=70632453
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70632453: PASS
  not out of gas (23799 of 1500000): PASS
  evidence: 221-core2-old-governance-schedules.json
[222 core2-execute-unscheduled] outsider executePause REVERT ErrInvalidState tx=0xe683c4c44cc41eebd6bbdb0cf6f1a7a5ddc264fd5490e05500d2cd590c060ae5 block=70632465
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70632465: PASS
  not out of gas (23480 of 1500000): PASS
  evidence: 222-core2-execute-unscheduled.json
[223 core2-schedule-pause] newgov schedulePause ok tx=0x81a2ff89c55525ddebee917786972d9514202ffe6d9c6b27408040e86eb55f56 block=70632477 gas=69709
  PauseScheduled pauseState=True eta=1797134764 actor=0x91dd932de72414e6f0a510ef17695e6a2ce63077(newgov)
  events PauseScheduled (saw PauseScheduled): PASS
  evidence: 223-core2-schedule-pause.json
[224 core2-execute-before-eta] outsider executePause REVERT ErrTimelockNotReady tx=0x746d2f89b3aae76b8429892e615b8a458c3efe92bc148ef402411d6247282943 block=70632489
  expected revert ErrTimelockNotReady: PASS
  mined and reverted in block 70632489: PASS
  not out of gas (23605 of 1500000): PASS
  evidence: 224-core2-execute-before-eta.json
[225 core2-outsider-cancel-pause] outsider cancelPause REVERT ErrUnauthorized tx=0x9e336b370f9a57605a5f9a600bac24137f01492a05bd96fca83262dca1f82960 block=70632501
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70632501: PASS
  not out of gas (23435 of 1500000): PASS
  evidence: 225-core2-outsider-cancel-pause.json
[226 core2-cancel-pause] newgov cancelPause ok tx=0x744682e6b0adaf91bf61ef03281a76ca0a47f74b7ef5ed5d0b74c7c95dc1603a block=70632513 gas=27584
  PauseCancelled actor=0x91dd932de72414e6f0a510ef17695e6a2ce63077(newgov)
  events PauseCancelled (saw PauseCancelled): PASS
  evidence: 226-core2-cancel-pause.json
[227 core2-schedule-pause-again] newgov schedulePause ok tx=0xcda8df2308c8d8afffb656be48d5fed36bcd8338d3f86ec542b4d4f425d964e0 block=70632525 gas=69709
  PauseScheduled pauseState=True eta=1797134773 actor=0x91dd932de72414e6f0a510ef17695e6a2ce63077(newgov)
  events PauseScheduled (saw PauseScheduled): PASS
  evidence: 227-core2-schedule-pause-again.json
[228 wait] until 1797048192, block time 1797048375 -> 1797048375
[229 t1-client-cancel-after-due] client cancelOrder ok tx=0x3a48888d6563f12f3b9002535b2b8d2ad646782a368e81d21df3489368e1f514 block=70632537 gas=43558
  BalanceCredited orderId=1 to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Refund
  Cancelled orderId=1 cancelledBy=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  evidence: 229-t1-client-cancel-after-due.json
[230 t2-ready-after-due] contractor markReady REVERT ErrExpired tx=0x559e95a8ead7f0efba038bd568bf3869be78a1380f1dc9ceddb69c8d192510b2 block=70632549
  expected revert ErrExpired: PASS
  mined and reverted in block 70632549: PASS
  not out of gas (31197 of 1500000): PASS
  evidence: 230-t2-ready-after-due.json
[231 t2-dispute-after-due] client raiseDispute REVERT ErrExpired tx=0xe46a5f33433c89624b12e6502fb12488855117eeb562601dd1051429feb27ab7 block=70632561
  expected revert ErrExpired: PASS
  mined and reverted in block 70632561: PASS
  not out of gas (31392 of 1500000): PASS
  evidence: 231-t2-dispute-after-due.json
[232 t3-cancel-after-review] contractor cancelOrder REVERT ErrExpired tx=0x4c5e050ecea4afe8181c701c8f05e15d6520818263ec2a06331cdf382b08bb66 block=70632573
  expected revert ErrExpired: PASS
  mined and reverted in block 70632573: PASS
  not out of gas (33418 of 1500000): PASS
  evidence: 232-t3-cancel-after-review.json
[233 t3-approve-after-review] client approveReceipt REVERT ErrExpired tx=0x2b1cd3ea975e29ef3b034a07456c47d25072942752630cafeeeed07551d4cbe5 block=70632585
  expected revert ErrExpired: PASS
  mined and reverted in block 70632585: PASS
  not out of gas (33688 of 1500000): PASS
  evidence: 233-t3-approve-after-review.json
[234 t3-dispute-after-review] client raiseDispute REVERT ErrExpired tx=0x254af780f93ca6acdf6a2c94581fa0a7eea41640f0eb7ea9a9243c4d3843e800 block=70632597
  expected revert ErrExpired: PASS
  mined and reverted in block 70632597: PASS
  not out of gas (33762 of 1500000): PASS
  evidence: 234-t3-dispute-after-review.json
[235 t3-timeout-settle] outsider timeoutSettle ok tx=0x326b2595a0cf8224b6e47e7c474fe8461cc477e1015e786e01687e34b5689042 block=70632609 gas=48625
  BalanceCredited orderId=3 to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Payout
  Settled orderId=3 amountToSeller=1000000000000 escrow=1000000000000 actor=Timeout
  events BalanceCredited,Settled (saw BalanceCredited,Settled): PASS
  expect Settled.actor=Timeout: PASS
  evidence: 235-t3-timeout-settle.json
[236 t4-settle-after-window] outsider settleWithSigs REVERT ErrExpired tx=0xa8d64a2076f7f90f7fd50cc3469ad04f0bb3519c851041747d27a3319df59c0e block=70632621
  expected revert ErrExpired: PASS
  mined and reverted in block 70632621: PASS
  not out of gas (35985 of 1500000): PASS
  evidence: 236-t4-settle-after-window.json
[237 t4-forfeit] outsider timeoutForfeit ok tx=0x52e778c3ac110a766a784d2364fb4b64ee500eb9bd3c4be5b6672d406df8c73d block=70632633 gas=58064
  Forfeited orderId=4 tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000
  events Forfeited (saw Forfeited): PASS
  evidence: 237-t4-forfeit.json
[238 t4-deposit-forfeited] client depositEscrow REVERT ErrFrozen tx=0x34132a342ae64c419adb15deacc203ee4a01a987847341cb9bcd226002df506d block=70632645
  expected revert ErrFrozen: PASS
  mined and reverted in block 70632645: PASS
  not out of gas (33688 of 1500000): PASS
  evidence: 238-t4-deposit-forfeited.json
[239 t5-forfeit-empty] outsider timeoutForfeit ok tx=0x217b5fd6bfd0b1174230d944e6b5ceb234ad358a09cbcf8d486a14aab826d362 block=70632657 gas=35380
  Forfeited orderId=5 tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=0
  events Forfeited (saw Forfeited): PASS
  evidence: 239-t5-forfeit-empty.json
[240 s1-forfeit] outsider timeoutForfeit ok tx=0x6f077075940bcf542d2a5dc553fc16278e7f0a76955c70211421ddbbd1d96c0e block=70632669 gas=58064
  Forfeited orderId=10 tokenAddr=0xb6aae3cc308bbd859853bffe2b49b3088ae683f0(skim) amount=1000000000000000000
  events Forfeited (saw Forfeited): PASS
  evidence: 240-s1-forfeit.json
[241 k1-forfeit-lock] outsider timeoutForfeit ok tx=0x60ff6318bf60c8039abcb496a83d604b4fe6428bfc77a4a5bd29a84c85577ca8 block=70632681 gas=58077
  Forfeited orderId=6 tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000
  events Forfeited (saw Forfeited): PASS
  expect Forfeited.amount=1000000000000: PASS
  evidence: 241-k1-forfeit-lock.json
[242 k2-forfeit-lock] outsider timeoutForfeit ok tx=0xcd932fa26ba7f267f3d1f309a2ba5c447f54e453c318c806c53f8037ae62ab92 block=70632693 gas=58077
  Forfeited orderId=7 tokenAddr=0x17b4d9a74e867f97ad91fc1588340cfac384c385(token) amount=1000000000000000000
  events Forfeited (saw Forfeited): PASS
  evidence: 242-k2-forfeit-lock.json
[243 k5-forfeit-donate] outsider timeoutForfeit ok tx=0x2035ac232908dc3e28c04c5a48be6f4843bc6abebfaf02b26209b52d0d826065 block=70632704 gas=40964
  Forfeited orderId=9 tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000
  events Forfeited (saw Forfeited): PASS
  expect Forfeited.amount=1000000000000: PASS
  evidence: 243-k5-forfeit-donate.json
[244 k1-final] order 6
  state        Forfeited, want Forfeited: PASS
  escrow       0, want 0: PASS
  forfeitPolicy Lock, want Lock: PASS
[245 k5-final] order 9
  state        Forfeited, want Forfeited: PASS
  escrow       0, want 0: PASS
  forfeitPolicy Donate, want Donate: PASS
[246 donation-eth] donationBalance 0x0000000000000000000000000000000000000000 = 2000000000000 [2e12], want 2000000000000: PASS
[247 donation-skim] donationBalance 0xb6aae3cc308bbd859853bffe2b49b3088ae683f0 = 1000000000000000000 [1e18], want 1000000000000000000: PASS
[248 donation-token-empty] donationBalance 0x17b4d9a74e867f97ad91fc1588340cfac384c385 = 0, want 0: PASS
[249 locked-eth] lockedForfeitBalance 0x0000000000000000000000000000000000000000 = 1000000000000 [1e12], want 1000000000000: PASS
[250 locked-token] lockedForfeitBalance 0x17b4d9a74e867f97ad91fc1588340cfac384c385 = 1000000000000000000 [1e18], want 1000000000000000000: PASS
[251 outsider-withdraw-donation] outsider withdrawDonation REVERT ErrUnauthorized tx=0x2c9870cc55cac70a4149c2485d15ce6615e3b8ffd4c5173a7df7ddd896457f78 block=70632725
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70632725: PASS
  not out of gas (29349 of 1500000): PASS
  evidence: 251-outsider-withdraw-donation.json
[252 withdraw-donation-zero] gov withdrawDonation REVERT ErrZeroAmount tx=0x1bda493db5ad292b3b8b2f63d6d46aa94cff4bdd99b517fdcc57199c5850de69 block=70632737
  expected revert ErrZeroAmount: PASS
  mined and reverted in block 70632737: PASS
  not out of gas (29383 of 1500000): PASS
  evidence: 252-withdraw-donation-zero.json
[253 withdraw-donation-too-much] gov withdrawDonation REVERT ErrInsufficientDonation tx=0x56b64c62db2676906374727366aaa0394f9e428250dd2b9708020d2325ea6ea1 block=70632749
  expected revert ErrInsufficientDonation: PASS
  mined and reverted in block 70632749: PASS
  not out of gas (31667 of 1500000): PASS
  evidence: 253-withdraw-donation-too-much.json
[254 withdraw-donation-to-rejector] gov withdrawDonation REVERT ETH transfer failed tx=0xa2adf20d588acfc63857623f24a94b4f96868f6a0f3b9c6b59eb0f8fca7db482 block=70632761
  expected revert ETH transfer failed: PASS
  mined and reverted in block 70632761: PASS
  not out of gas (44413 of 1500000): PASS
  evidence: 254-withdraw-donation-to-rejector.json
[255 withdraw-donation-eth] gov withdrawDonation ok tx=0x03c2079028c3130a04c0a194c8b61dd9bd9f626c5c482be39c9e9e4087a6bf19 block=70632773 gas=38832
  DonationWithdrawn tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) to=0xf437675214dbbfd8ed937a6ed3231a914745e4f7(feeto) amount=2000000000000 actor=0xf78137cdb920bf021ffce964bf4d48e729991dca(gov)
  events DonationWithdrawn (saw DonationWithdrawn): PASS
  evidence: 255-withdraw-donation-eth.json
[256 donation-eth-drained] donationBalance 0x0000000000000000000000000000000000000000 = 0, want 0: PASS
[257 withdraw-donation-locked-eth] gov withdrawDonation REVERT ErrInsufficientDonation tx=0x31a4b92d29ba55161ae9e3cc2b107bf1344f100bcfc9a03dbba1f8e3d202c29d block=70632786
  expected revert ErrInsufficientDonation: PASS
  mined and reverted in block 70632786: PASS
  not out of gas (31607 of 1500000): PASS
  evidence: 257-withdraw-donation-locked-eth.json
[258 withdraw-donation-locked-token] gov withdrawDonation REVERT ErrInsufficientDonation tx=0xfb4fef27813a8c3136aaf763039d01acd4093fd31d49558e19d990c842eb8269 block=70632798
  expected revert ErrInsufficientDonation: PASS
  mined and reverted in block 70632798: PASS
  not out of gas (31847 of 1500000): PASS
  evidence: 258-withdraw-donation-locked-token.json
[259 locked-eth-stays] lockedForfeitBalance 0x0000000000000000000000000000000000000000 = 1000000000000 [1e12], want 1000000000000: PASS
[260 skim-extra-out-again] gov configure ok tx=0x0264b67227689ac49d5cf4b0e60cc5bea9865eb595997cb5ee983c7b809ac7b7 block=70632811 gas=27394
  evidence: 260-skim-extra-out-again.json
[261 withdraw-donation-extra-out] gov withdrawDonation REVERT Fee-on-transfer not supported tx=0xde4236e6be99aed8caabdc593b76d815f6f1b9196e50d735592171089da7805b block=70632823
  expected revert Fee-on-transfer not supported: PASS
  mined and reverted in block 70632823: PASS
  not out of gas (97189 of 1500000): PASS
  evidence: 261-withdraw-donation-extra-out.json
[262 skim-plain-last] gov configure ok tx=0xf5021d09c9cea6f6e8634fc2601c5567b32d345cc0a924fb56bf51e0e0906bcb block=70632835 gas=27382
  evidence: 262-skim-plain-last.json
[263 withdraw-donation-skim] gov withdrawDonation ok tx=0x978414d93e8097167e7dde1780e192a30ddd2a4abf893a9835540c775cbd7473 block=70632847 gas=71702
  Transfer from=0x3265184df14cabee884be34219df15dfb6e7d3bd(core) to=0xf78137cdb920bf021ffce964bf4d48e729991dca(gov) value=500000000000000000
  DonationWithdrawn tokenAddr=0xb6aae3cc308bbd859853bffe2b49b3088ae683f0(skim) to=0xf78137cdb920bf021ffce964bf4d48e729991dca(gov) amount=500000000000000000 actor=0xf78137cdb920bf021ffce964bf4d48e729991dca(gov)
  evidence: 263-withdraw-donation-skim.json
[264 client-withdraw-eth] client withdraw ok tx=0xad499a0853daf136994c350991f16b65f8006e65aef51c8e4178a02d41c7df3f block=70632859 gas=33137
  BalanceWithdrawn to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=6000000000000
  events BalanceWithdrawn (saw BalanceWithdrawn): PASS
  evidence: 264-client-withdraw-eth.json
[265 contractor-withdraw-eth] contractor withdraw ok tx=0x3047316e77aceb5f24ffc40a338b41167fc76d1e23fbaaaf24d91206613d96a7 block=70632871 gas=33137
  BalanceWithdrawn to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=3275000000000
  events BalanceWithdrawn (saw BalanceWithdrawn): PASS
  evidence: 265-contractor-withdraw-eth.json
[266 t3-final] order 3
  state        Settled, want Settled: PASS
  escrow       0, want 0: PASS
[267 op-open] client createOrder ok tx=0x83a362388708811f315b07ea9c8abfc553695cfcc00be93d9e4ffc56e957e7cc block=70632884 gas=151693
  OrderCreated orderId=25 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x0000000000000000000000000000000000000000(ETH/zero) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=25 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  evidence: 267-op-open.json
[268 op-gift] outsider depositEscrow ok tx=0x035455693e0b20294b0da89197fd44c4455e632b6f01a0f913cfc92d4d793de8 block=70632897 gas=56039
  EscrowDeposited orderId=25 from=0x96211b8c00003070da8740c280791774ec0caf7b(outsider) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  events EscrowDeposited (saw EscrowDeposited): PASS
  expect EscrowDeposited.from=outsider: PASS
  evidence: 268-op-gift.json
[269 op-open-funded] order 25
  client       0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client), want 0x5eB349a9aC0AE85FeC62C51A05C79390C8D7b7F7: PASS
  contractor   0x0000000000000000000000000000000000000000(ETH/zero), want 0x0000000000000000000000000000000000000000: PASS
  state        Initialized, want Initialized: PASS
  escrow       1000000000000, want 1000000000000: PASS
[270 op-unassigned-accept-client] client acceptOrder REVERT ErrUnauthorized tx=0x2d1f0bf9cabf7c84416afc13b0ff1cca8d498d54f8552b6ea2f0eaf06006896d block=70632910
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70632910: PASS
  not out of gas (30971 of 1500000): PASS
  evidence: 270-op-unassigned-accept-client.json
[271 op-unassigned-accept-contractor] contractor acceptOrder REVERT ErrUnauthorized tx=0x3a36ca31f008a2d4650ab19195c150b703c9c55ce45564e9c6f029d25eecf58d block=70632922
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70632922: PASS
  not out of gas (30971 of 1500000): PASS
  evidence: 271-op-unassigned-accept-contractor.json
[272 op-unassigned-accept-outsider] outsider acceptOrder REVERT ErrUnauthorized tx=0xb0486526182070e4b1d9c4d49b218fe5927c8c045bb9629041c95fc4e7f843ff block=70632934
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70632934: PASS
  not out of gas (30971 of 1500000): PASS
  evidence: 272-op-unassigned-accept-outsider.json
[273 op-unauthorized-contractor] contractor setContractor REVERT ErrUnauthorized tx=0x5c1d35b62504000de7b7087b9382128027ac93a1706589b9e9adb653f55ca4a8 block=70632946
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70632946: PASS
  not out of gas (31623 of 1500000): PASS
  evidence: 273-op-unauthorized-contractor.json
[274 op-unauthorized-outsider] outsider setContractor REVERT ErrUnauthorized tx=0xf0a96f82b74fb165543716c1a81eeaf39cfc8b8e4e93d2419e85b388295280c9 block=70632958
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70632958: PASS
  not out of gas (31623 of 1500000): PASS
  evidence: 274-op-unauthorized-outsider.json
[275 op-unauthorized-gov] gov setContractor REVERT ErrUnauthorized tx=0x3d75130c442e6e9f1df613429869b5106eb8b7ef323c23650d4880477e575708 block=70632970
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70632970: PASS
  not out of gas (31623 of 1500000): PASS
  evidence: 275-op-unauthorized-gov.json
[276 op-unknown] client setContractor REVERT ErrOrderNotFound tx=0xe345a228ba06784dcb701dcb21dde53b5ace242e8c663abe1d73b9b0bc03012e block=70632982
  expected revert ErrOrderNotFound: PASS
  mined and reverted in block 70632982: PASS
  not out of gas (29342 of 1500000): PASS
  evidence: 276-op-unknown.json
[277 op-self] client setContractor REVERT ErrSelfDealing tx=0xaa5b9d04544bd92664af505c6ba9b0181a3f3c3282397a7e55eb88390c07c4d7 block=70632994
  expected revert ErrSelfDealing: PASS
  mined and reverted in block 70632994: PASS
  not out of gas (31776 of 1500000): PASS
  evidence: 277-op-self.json
[278 op-before-choice] balances (wei)
  who                               eth                      token       withdrawable_eth     withdrawable_token
  gov                  2940422722107963  1000000000000000000000000                      0                      0
  client                912432371757269   999998000000000000000000                      0                      0
  contractor            314040886425896  1000001000000000000000000                      0                      0
  newgov                 27288725772108                          0                      0                      0
  outsider              405614963500363  1000000000000000000000000                      0                      0
  feeto                  83687306852547                          0                      0                      0
  core                    4000000000001        1000000000000000000                      0                      0
  donationBalance eth=0 token=0
  lockedForfeitBalance eth=1000000000000 token=1000000000000000000
[279 op-choose-a] client setContractor ok tx=0x61350a3b2dd418d0d5bf08ddf875140802a7f2c923e9a2af373d0356726d8356 block=70633016 gas=53136
  ContractorSet orderId=25 previousContractor=0x0000000000000000000000000000000000000000(ETH/zero) newContractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events ContractorSet (saw ContractorSet): PASS
  expect ContractorSet.previousContractor=0x0000000000000000000000000000000000000000: PASS
  expect ContractorSet.newContractor=contractor: PASS
  evidence: 279-op-choose-a.json
[280 op-chosen-a] order 25
  contractor   0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor), want 0x44a77F4efb6449f12D6fd899e64F16Ba09a3F252: PASS
  escrow       1000000000000, want 1000000000000: PASS
  state        Initialized, want Initialized: PASS
[281 op-after-choice] balances (wei)
  who                               eth                      token       withdrawable_eth     withdrawable_token
  gov                  2940422722107963  1000000000000000000000000                      0                      0
  client                912113555700025   999998000000000000000000                      0                      0
  contractor            314040886425896  1000001000000000000000000                      0                      0
  newgov                 27288725772108                          0                      0                      0
  outsider              405614963500363  1000000000000000000000000                      0                      0
  feeto                  83687306852547                          0                      0                      0
  core                    4000000000001        1000000000000000000                      0                      0
  donationBalance eth=0 token=0
  lockedForfeitBalance eth=1000000000000 token=1000000000000000000
[282 op-change-to-b] client setContractor ok tx=0x153f67f8d44adedc75fb45128f07591a7d1f0c3e7db0cb6a904cdc6f99d21ab4 block=70633039 gas=36012
  ContractorSet orderId=25 previousContractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) newContractor=0x96211b8c00003070da8740c280791774ec0caf7b(outsider)
  events ContractorSet (saw ContractorSet): PASS
  expect ContractorSet.previousContractor=contractor: PASS
  expect ContractorSet.newContractor=outsider: PASS
  evidence: 282-op-change-to-b.json
[283 op-a-cannot-accept] contractor acceptOrder REVERT ErrUnauthorized tx=0x922673d4aa61bdafcb60191f91db59826742f24fc7492475eca7a1ea6702a1f4 block=70633051
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70633051: PASS
  not out of gas (31108 of 1500000): PASS
  evidence: 283-op-a-cannot-accept.json
[284 op-a-cannot-cancel] contractor cancelOrder REVERT ErrUnauthorized tx=0x1a9f3bb971321ce60cace1eaa3d51fc59589a2519392efa4a8775e00ae27d940 block=70633063
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70633063: PASS
  not out of gas (33113 of 1500000): PASS
  evidence: 284-op-a-cannot-cancel.json
[285 op-b-accept] outsider acceptOrder ok tx=0x3293d728e1d699b855058a0f093954325d9ec4340077f0771f3cafe2d0740ba7 block=70633075 gas=40012
  Accepted orderId=25 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 285-op-b-accept.json
[286 op-change-after-accept] client setContractor REVERT ErrInvalidState tx=0x5f25f389457c230395668ecac4d6f6976f9ec6f5242494580d4069adea0a6672 block=70633087
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70633087: PASS
  not out of gas (31483 of 1500000): PASS
  evidence: 286-op-change-after-accept.json
[287 op-b-fixed] order 25
  contractor   0x96211b8c00003070da8740c280791774ec0caf7b(outsider), want 0x96211B8C00003070DA8740c280791774Ec0CAf7B: PASS
  escrow       1000000000000, want 1000000000000: PASS
  state        Executing, want Executing: PASS
[288 op-b-cancels] outsider cancelOrder ok tx=0xdf1915a3e3d648055fa514a85dc138923e08193929384cb698b96be48d4de7dd block=70633100 gas=60321
  BalanceCredited orderId=25 to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Refund
  Cancelled orderId=25 cancelledBy=0x96211b8c00003070da8740c280791774ec0caf7b(outsider)
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  expect BalanceCredited.to=client: PASS
  evidence: 288-op-b-cancels.json
[289 op-refunded-order] order 25
  contractor   0x96211b8c00003070da8740c280791774ec0caf7b(outsider), want 0x96211B8C00003070DA8740c280791774Ec0CAf7B: PASS
  escrow       0, want 0: PASS
  state        Cancelled, want Cancelled: PASS
[290 op-client-refund] client withdraw ok tx=0x5d3c9f52b38f7b21d79d89a879559e426e8efa75b7356fd95f97a9ae6623b4b5 block=70633113 gas=33137
  BalanceWithdrawn to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000
  events BalanceWithdrawn (saw BalanceWithdrawn): PASS
  expect BalanceWithdrawn.to=client: PASS
  evidence: 290-op-client-refund.json
[291 op-change-after-cancel] client setContractor REVERT ErrInvalidState tx=0xc46a19787324c2a1dc616d8007b7cc8181085145424c6da265401ee23f3a143b block=70633125
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70633125: PASS
  not out of gas (31483 of 1500000): PASS
  evidence: 291-op-change-after-cancel.json
[292 op-eth-open] client createAndDeposit ok tx=0xd82491a28656da285d0234189add8ea5d18fed5344f094caedff7be8f69b9d26 block=70633137 gas=178276
  OrderCreated orderId=26 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x0000000000000000000000000000000000000000(ETH/zero) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=26 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=26 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 292-op-eth-open.json
[293 op-policy-lock] client setForfeitPolicy ok tx=0x2c814405aed25a6dee30172b8693aece764908361429112b934f6cf7e5317840 block=70633150 gas=35142
  ForfeitPolicySet orderId=26 policy=2
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  evidence: 293-op-policy-lock.json
[294 op-a-first] client setContractor ok tx=0xdced93ac1508ae2bbc7faf6718ed76a4989d8c703870d853e729fcaec3531f21 block=70633162 gas=53136
  ContractorSet orderId=26 previousContractor=0x0000000000000000000000000000000000000000(ETH/zero) newContractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events ContractorSet (saw ContractorSet): PASS
  evidence: 294-op-a-first.json
[295 op-client-before-change] client signed Settlement order=26 amount=1000000000000 proposer=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) acceptor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) nonce=0 deadline=1797134903
[296 op-contractor-before-change] contractor signed Settlement order=26 amount=1000000000000 proposer=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) acceptor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) nonce=0 deadline=1797134903
[297 op-clear] client setContractor ok tx=0x0afc306ae5f5598adc6f1a15fc7eeb67d491a63ca8accef1add7ca72a0607614 block=70633176 gas=30996
  ContractorSet orderId=26 previousContractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) newContractor=0x0000000000000000000000000000000000000000(ETH/zero)
  events ContractorSet (saw ContractorSet): PASS
  evidence: 297-op-clear.json
[298 op-same-zero] client setContractor ok tx=0xb35a9f9ed33819111736756a903fa0e775719dc9eac23dff5d4b7818068c1d77 block=70633188 gas=32996
  ContractorSet orderId=26 previousContractor=0x0000000000000000000000000000000000000000(ETH/zero) newContractor=0x0000000000000000000000000000000000000000(ETH/zero)
  events ContractorSet (saw ContractorSet): PASS
  evidence: 298-op-same-zero.json
[299 op-cleared-a-cannot-accept] contractor acceptOrder REVERT ErrUnauthorized tx=0x59e0ad22a05c726574f70b7b3d2b1047f6661def124603fd3ec15e2804a8f923 block=70633200
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 70633200: PASS
  not out of gas (30971 of 1500000): PASS
  evidence: 299-op-cleared-a-cannot-accept.json
[300 op-b-between] client setContractor ok tx=0x825499cede3ad63dc8065037cd142a46f4d96da8635b6d3efe8ce214a53ee916 block=70633212 gas=53112
  ContractorSet orderId=26 previousContractor=0x0000000000000000000000000000000000000000(ETH/zero) newContractor=0x96211b8c00003070da8740c280791774ec0caf7b(outsider)
  events ContractorSet (saw ContractorSet): PASS
  evidence: 300-op-b-between.json
[301 op-a-returns] client setContractor ok tx=0xe040c0597c19f93cb5186f47da2ba47eca7501fa7b16d915c20dcb1acc67c059 block=70633224 gas=36036
  ContractorSet orderId=26 previousContractor=0x96211b8c00003070da8740c280791774ec0caf7b(outsider) newContractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events ContractorSet (saw ContractorSet): PASS
  evidence: 301-op-a-returns.json
[302 op-same-a] client setContractor ok tx=0x2c4728a64279f5cc66106d7838ac0302654c63807c6acf607d68aa6ef22f032a block=70633237 gas=33236
  ContractorSet orderId=26 previousContractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) newContractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events ContractorSet (saw ContractorSet): PASS
  evidence: 302-op-same-a.json
[303 op-aba-fields] order 26
  contractor   0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor), want 0x44a77F4efb6449f12D6fd899e64F16Ba09a3F252: PASS
  escrow       1000000000000, want 1000000000000: PASS
  forfeitPolicy Lock, want Lock: PASS
  state        Initialized, want Initialized: PASS
[304 op-client-nonce-unchanged] nonces 26 0x5eB349a9aC0AE85FeC62C51A05C79390C8D7b7F7 = 0, want 0: PASS
[305 op-a-accept] contractor acceptOrder ok tx=0xf1083c65d7be6e0f2891039fe19a2b2bb63d8d1b0267739adcb43e62f34a13fd block=70633251 gas=40012
  Accepted orderId=26 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 305-op-a-accept.json
[306 op-b-cannot-change-after-a-accept] client setContractor REVERT ErrInvalidState tx=0x290a6c8d63dbd194a4c47d3951617c0650b3da58add8ad5c7bca886f868fa361 block=70633263
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70633263: PASS
  not out of gas (31459 of 1500000): PASS
  evidence: 306-op-b-cannot-change-after-a-accept.json
[307 op-a-ready] contractor markReady ok tx=0x524c0a4a538553bc5d72a22fd6ece7f1dfb0df8da04ac97cf18109961b34218a block=70633275 gas=38197
  ReadyMarked orderId=26 readyAt=1797048523
  events ReadyMarked (saw ReadyMarked): PASS
  evidence: 307-op-a-ready.json
[308 op-change-reviewing] client setContractor REVERT ErrInvalidState tx=0xd7b0286d20c5b6a00ef3e8206e1be4e03c3271fc0df81206fefa30c7a1d0f176 block=70633287
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70633287: PASS
  not out of gas (31459 of 1500000): PASS
  evidence: 308-op-change-reviewing.json
[309 op-dispute] client raiseDispute ok tx=0x4f64939559fd8c64a092cc96dcf8cdad1ddcc43b2316933b1a630a19f6d20c3a block=70633299 gas=40821
  DisputeRaised orderId=26 by=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events DisputeRaised (saw DisputeRaised): PASS
  evidence: 309-op-dispute.json
[310 op-change-disputing] client setContractor REVERT ErrInvalidState tx=0xed6f1263a26d99dfa222b1b20b61155d3d7ca7c77c8b4c0687b1cbfa5472655e block=70633311
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70633311: PASS
  not out of gas (31459 of 1500000): PASS
  evidence: 310-op-change-disputing.json
[311 op-original-signatures-still-valid] outsider settleWithSigs ok tx=0x37eec6306a128a2a2cdba2c3f10bb8efc57366d4cc0e05ee54dd0d04d83c5beb block=70633323 gas=109491
  AmountSettled orderId=26 proposer=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) acceptor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) amountToSeller=1000000000000 nonce=0
  BalanceCredited orderId=26 to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Payout
  Settled orderId=26 amountToSeller=1000000000000 escrow=1000000000000 actor=Negotiated
  events AmountSettled,BalanceCredited,Settled (saw AmountSettled,BalanceCredited,Settled): PASS
  evidence: 311-op-original-signatures-still-valid.json
[312 op-change-settled] client setContractor REVERT ErrInvalidState tx=0x131dd630bad59dad208d0ff1595597d04d1f633916675d2f7e434dd99291a8d6 block=70633335
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70633335: PASS
  not out of gas (31459 of 1500000): PASS
  evidence: 312-op-change-settled.json
[313 op-change-forfeited] client setContractor REVERT ErrInvalidState tx=0x97fcc5f99e8073eb2353cbaa84c5c8bbd2e1294cd8d63675ed51d3e8bef11200 block=70633346
  expected revert ErrInvalidState: PASS
  mined and reverted in block 70633346: PASS
  not out of gas (31459 of 1500000): PASS
  evidence: 313-op-change-forfeited.json
[314 op-a-withdraw] contractor withdraw ok tx=0x51816ff896ee1fde85c3ba689e25e2d1f02278ba66dc9d1d9daa26d5b30b7b84 block=70633358 gas=33137
  BalanceWithdrawn to=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000
  events BalanceWithdrawn (saw BalanceWithdrawn): PASS
  evidence: 314-op-a-withdraw.json
[315 op-token-open] client createAndDeposit ok tx=0x96b43436afe527256fb4b6956a1c2dc1ef2cec255a00877eead478a10b4c17ea block=70633370 gas=199004
  OrderCreated orderId=27 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x0000000000000000000000000000000000000000(ETH/zero) tokenAddr=0x17b4d9a74e867f97ad91fc1588340cfac384c385(token) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  Transfer from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) to=0x3265184df14cabee884be34219df15dfb6e7d3bd(core) value=1000000000000000000
  EscrowDeposited orderId=27 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000000000 newEscrow=1000000000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=27 policy=1
  events OrderCreated,Transfer,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,Transfer,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 315-op-token-open.json
[316 op-token-pending] order 27
  contractor   0x0000000000000000000000000000000000000000(ETH/zero), want 0x0000000000000000000000000000000000000000: PASS
  tokenAddr    0x17b4d9a74e867f97ad91fc1588340cfac384c385(token), want 0x17b4d9a74e867f97ad91fc1588340cfac384c385: PASS
  escrow       1000000000000000000, want 1000000000000000000: PASS
[317 op-token-assign] client setContractor ok tx=0xbc054ae035fa8611cb32db00a8149839541a0b87f08ad8dea1b783c3ff73e329 block=70633384 gas=53136
  ContractorSet orderId=27 previousContractor=0x0000000000000000000000000000000000000000(ETH/zero) newContractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events ContractorSet (saw ContractorSet): PASS
  evidence: 317-op-token-assign.json
[318 op-token-cancel] client cancelOrder ok tx=0xc06f3757f4f907e85105b5493f244a50a9aa842a81e192e21d6a9650fd719332 block=70633396 gas=58152
  BalanceCredited orderId=27 to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x17b4d9a74e867f97ad91fc1588340cfac384c385(token) amount=1000000000000000000 kind=Refund
  Cancelled orderId=27 cancelledBy=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  expect BalanceCredited.to=client: PASS
  evidence: 318-op-token-cancel.json
[319 op-token-refund] client withdraw ok tx=0xc9f661ab5a74663fa98919e27f1df927f1c53dc5d79e3cd69e18976ff71782ef block=70633408 gas=44143
  Transfer from=0x3265184df14cabee884be34219df15dfb6e7d3bd(core) to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) value=1000000000000000000
  BalanceWithdrawn to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x17b4d9a74e867f97ad91fc1588340cfac384c385(token) amount=1000000000000000000
  events Transfer,BalanceWithdrawn (saw Transfer,BalanceWithdrawn): PASS
  evidence: 319-op-token-refund.json
[320 op-wallet-client-open] outsider execute ok tx=0xa22ae27717f92720f0b2377f16d3d4cfb5286c07f78f664e20b9915090e5c8e0 block=70633420 gas=156486
  OrderCreated orderId=28 client=0xdfb70aa24c0b585cc6c4dcd4fceb40279df16ab3(wallet) contractor=0x0000000000000000000000000000000000000000(ETH/zero) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  ForfeitPolicySet orderId=28 policy=1
  events OrderCreated,ForfeitPolicySet (saw OrderCreated,ForfeitPolicySet): PASS
  expect OrderCreated.client=wallet: PASS
  evidence: 320-op-wallet-client-open.json
[321 op-wallet-client-gift] outsider depositEscrow ok tx=0x6b2add1537e45e89afc11ba997eaa456805b382f411027c10090da9c73787f71 block=70633432 gas=56039
  EscrowDeposited orderId=28 from=0x96211b8c00003070da8740c280791774ec0caf7b(outsider) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  events EscrowDeposited (saw EscrowDeposited): PASS
  evidence: 321-op-wallet-client-gift.json
[322 op-wallet-client-assign] outsider execute ok tx=0x45128de003c096b4af03cb08188b63d52c24e8be3ad3ba40ba5c7888b25ef3fd block=70633444 gas=57751
  ContractorSet orderId=28 previousContractor=0x0000000000000000000000000000000000000000(ETH/zero) newContractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events ContractorSet (saw ContractorSet): PASS
  evidence: 322-op-wallet-client-assign.json
[323 op-wallet-client-fields] order 28
  client       0xdfb70aa24c0b585cc6c4dcd4fceb40279df16ab3(wallet), want 0xdfb70aa24c0b585cc6c4dcd4fceb40279df16ab3: PASS
  contractor   0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor), want 0x44a77F4efb6449f12D6fd899e64F16Ba09a3F252: PASS
  escrow       1000000000000, want 1000000000000: PASS
[324 op-wallet-client-cancel] outsider execute ok tx=0x76bddb79e8799a729f4df6c4164f06e1f12492a983d394a9d047c5e2758dc4bd block=70633457 gas=62761
  BalanceCredited orderId=28 to=0xdfb70aa24c0b585cc6c4dcd4fceb40279df16ab3(wallet) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Refund
  Cancelled orderId=28 cancelledBy=0xdfb70aa24c0b585cc6c4dcd4fceb40279df16ab3(wallet)
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  expect BalanceCredited.to=wallet: PASS
  evidence: 324-op-wallet-client-cancel.json
[325 op-wallet-client-refund] outsider execute ok tx=0x1e0b1ecea038ae3ff1f14e2c87193e99bd40ea27d2c4ce97c732ef20098eef04 block=70633469 gas=37801
  BalanceWithdrawn to=0xdfb70aa24c0b585cc6c4dcd4fceb40279df16ab3(wallet) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000
  events BalanceWithdrawn (saw BalanceWithdrawn): PASS
  expect BalanceWithdrawn.to=wallet: PASS
  evidence: 325-op-wallet-client-refund.json
[326 op-wallet-seller-open] client createAndDeposit ok tx=0xbbedbcfabdbb7f6e98d675af369fb1dd15453e2b3dd18dcf879d4505fd496c38 block=70633481 gas=178276
  OrderCreated orderId=29 client=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) contractor=0x0000000000000000000000000000000000000000(ETH/zero) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) dueSec=86400 revSec=86400 disSec=604800 feeRecipient=0x0000000000000000000000000000000000000000(ETH/zero) feeBps=0
  EscrowDeposited orderId=29 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  ForfeitPolicySet orderId=29 policy=1
  events OrderCreated,EscrowDeposited,ForfeitPolicySet (saw OrderCreated,EscrowDeposited,ForfeitPolicySet): PASS
  evidence: 326-op-wallet-seller-open.json
[327 op-wallet-seller-assign] client setContractor ok tx=0x215d2f1ea166a48d5a046e596a2e3cdf7d957f1e8f7f9a6481aace303f54400c block=70633493 gas=53136
  ContractorSet orderId=29 previousContractor=0x0000000000000000000000000000000000000000(ETH/zero) newContractor=0xdfb70aa24c0b585cc6c4dcd4fceb40279df16ab3(wallet)
  events ContractorSet (saw ContractorSet): PASS
  evidence: 327-op-wallet-seller-assign.json
[328 op-wallet-seller-accept] outsider execute ok tx=0xe4306d1a036d14290919a3832afc4413a7132bb3c344f40e16677701cb4e9f78 block=70633505 gas=44621
  Accepted orderId=29 escrow=1000000000000
  events Accepted (saw Accepted): PASS
  evidence: 328-op-wallet-seller-accept.json
[329 op-wallet-seller-fixed] order 29
  contractor   0xdfb70aa24c0b585cc6c4dcd4fceb40279df16ab3(wallet), want 0xdfb70aa24c0b585cc6c4dcd4fceb40279df16ab3: PASS
  state        Executing, want Executing: PASS
  escrow       1000000000000, want 1000000000000: PASS
[330 op-wallet-seller-approve] client approveReceipt ok tx=0x9c137fb1b36638adb3e256eac82db30c9cd62fed9152b680651f29480c4af7b0 block=70633518 gas=63699
  BalanceCredited orderId=29 to=0xdfb70aa24c0b585cc6c4dcd4fceb40279df16ab3(wallet) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Payout
  Settled orderId=29 amountToSeller=1000000000000 escrow=1000000000000 actor=Client
  events BalanceCredited,Settled (saw BalanceCredited,Settled): PASS
  evidence: 330-op-wallet-seller-approve.json
[331 op-wallet-seller-withdraw] outsider execute ok tx=0xa27d5f6fd8bf7d883722421c30375669bcd0505e4d36c039375323c2e1ee53aa block=70633530 gas=37801
  BalanceWithdrawn to=0xdfb70aa24c0b585cc6c4dcd4fceb40279df16ab3(wallet) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000
  events BalanceWithdrawn (saw BalanceWithdrawn): PASS
  expect BalanceWithdrawn.to=wallet: PASS
  evidence: 331-op-wallet-seller-withdraw.json
[332 op-final-balances] balances (wei)
  who                               eth                      token       withdrawable_eth     withdrawable_token
  gov                  2940422722107963  1000000000000000000000000                      0                      0
  client                902517312395928   999998000000000000000000                      0                      0
  contractor            313801658108464  1000001000000000000000000                      0                      0
  newgov                 27288725772108                          0                      0                      0
  outsider              400636458879045  1000000000000000000000000                      0                      0
  feeto                  83687306852547                          0                      0                      0
  core                    3000000000001        1000000000000000000                      0                      0
  donationBalance eth=0 token=0
  lockedForfeitBalance eth=1000000000000 token=1000000000000000000
[333 core2-pause-eta] call pauseEta()(uint256)  -> 1797134773 [1.797e9]
[recover] 0 unrecorded transaction(s) since block 70633557: []
[334 wait] until 1797134773, block time 1797135722 -> 1797135722
[335 core2-execute-pause] outsider executePause ok tx=0xa1e94f6ea5eaa7105c83326cad1128321fca6fddac26e1e8c25d6437bea30f02 block=71069271 gas=28146
  PauseExecuted paused=True actor=0x96211b8c00003070da8740c280791774ec0caf7b(outsider)
  events PauseExecuted (saw PauseExecuted): PASS
  evidence: 335-core2-execute-pause.json
[336 core2-paused] paused  = true, want true: PASS
[337 core2-create-while-paused] client createOrder REVERT ErrPaused tx=0x662524cb2587ba94e6146a6b03e4209844c90dff054c0bcc3fc661f5d8166888 block=71069288
  expected revert ErrPaused: PASS
  mined and reverted in block 71069288: PASS
  not out of gas (25318 of 1500000): PASS
  evidence: 337-core2-create-while-paused.json
[338 core2-deposit-while-paused] client depositEscrow REVERT ErrPaused tx=0x1adbf531854e51f4a1aada6689a2d722de946ea2b29d89d98f14d424bf999654 block=71069303
  expected revert ErrPaused: PASS
  mined and reverted in block 71069303: PASS
  not out of gas (28899 of 1500000): PASS
  evidence: 338-core2-deposit-while-paused.json
[339 core2-set-policy-while-paused] client setForfeitPolicy ok tx=0xac5907de22e1109bc9814b411259f560717db95444f51277ec00083bcf27c3fa block=71069317 gas=35142
  ForfeitPolicySet orderId=1 policy=2
  events ForfeitPolicySet (saw ForfeitPolicySet): PASS
  expect ForfeitPolicySet.policy=2: PASS
  evidence: 339-core2-set-policy-while-paused.json
[340 core2-set-contractor-while-paused] client setContractor ok tx=0xb40089ce62802a90aba8c3515e4af8232f6929dbf7c859bcca609886a1527b7f block=71069333 gas=36012
  ContractorSet orderId=1 previousContractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor) newContractor=0x96211b8c00003070da8740c280791774ec0caf7b(outsider)
  events ContractorSet (saw ContractorSet): PASS
  evidence: 340-core2-set-contractor-while-paused.json
[341 core2-restore-contractor-while-paused] client setContractor ok tx=0xaeabe0c143f373765c9ed5b1af04ce12e85edd130e27b345d1e58a4ee4344b1a block=71069348 gas=36036
  ContractorSet orderId=1 previousContractor=0x96211b8c00003070da8740c280791774ec0caf7b(outsider) newContractor=0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor)
  events ContractorSet (saw ContractorSet): PASS
  evidence: 341-core2-restore-contractor-while-paused.json
[342 core2-assignment-unchanged-funds] order 1
  contractor   0x44a77f4efb6449f12d6fd899e64f16ba09a3f252(contractor), want 0x44a77F4efb6449f12D6fd899e64F16Ba09a3F252: PASS
  escrow       0, want 0: PASS
  state        Initialized, want Initialized: PASS
[343 core2-outsider-schedules-unpause] outsider schedulePause REVERT ErrUnauthorized tx=0xdce7c54c9cddd49a74d4bcab7e2c18207a9950ea4af45e19684f86256a337b83 block=71069365
  expected revert ErrUnauthorized: PASS
  mined and reverted in block 71069365: PASS
  not out of gas (23787 of 1500000): PASS
  evidence: 343-core2-outsider-schedules-unpause.json
[344 core2-schedule-unpause] newgov schedulePause ok tx=0xe912afafecd09a0c8966992c0114a9159695d8225a10715f9116d1d453a410b6 block=71069380 gas=49797
  PauseScheduled pauseState=False eta=1797222144 actor=0x91dd932de72414e6f0a510ef17695e6a2ce63077(newgov)
  events PauseScheduled (saw PauseScheduled): PASS
  evidence: 344-core2-schedule-unpause.json
[345 core2-execute-unpause-before-eta] outsider executePause REVERT ErrTimelockNotReady tx=0x5a33ff3017416ed4d6a5f733f4a0ca95c558fecaa52b735292b2e955fff39eba block=71069395
  expected revert ErrTimelockNotReady: PASS
  mined and reverted in block 71069395: PASS
  not out of gas (23605 of 1500000): PASS
  evidence: 345-core2-execute-unpause-before-eta.json
[346 core2-unpause-eta] call pauseEta()(uint256)  -> 1797222144 [1.797e9]
[recover] 0 unrecorded transaction(s) since block 71069416: []
[347 wait] until 1797222144, block time 1797222127 -> 1797222145
[348 core2-execute-unpause] outsider executePause ok tx=0x6c6b4a65e315f137bc353fea5c49bbb2747bcbc3301e47e883777086d455ecf8 block=71501384 gas=26357
  PauseExecuted paused=False actor=0x96211b8c00003070da8740c280791774ec0caf7b(outsider)
  events PauseExecuted (saw PauseExecuted): PASS
  evidence: 348-core2-execute-unpause.json
[349 core2-unpaused] paused  = false, want false: PASS
[350 core2-no-pending-eta] pauseEta  = 0, want 0: PASS
[351 core2-no-pending-flag] pendingPause  = false, want false: PASS
[352 core2-final-governance] governance  = 0x91dD932de72414e6f0A510eF17695e6a2Ce63077, want 0x91dD932de72414e6f0A510eF17695e6a2Ce63077: PASS
[353 core-never-paused] paused  = false, want false: PASS
[354 core-final-governance] governance  = 0xf78137cDb920BF021ffCe964bf4D48E729991DCA, want 0xf78137cDb920BF021ffCe964bf4D48E729991DCA: PASS
[355 core2-deposit-after-unpause] client depositEscrow ok tx=0x409e06907e9763e537a703aafbf24f267a7924fb36f4145710d5adff2ac366fc block=71501409 gas=56039
  EscrowDeposited orderId=1 from=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) amount=1000000000000 newEscrow=1000000000000 via=0x0000000000000000000000000000000000000000(ETH/zero)
  events EscrowDeposited (saw EscrowDeposited): PASS
  expect EscrowDeposited.newEscrow=1000000000000: PASS
  evidence: 355-core2-deposit-after-unpause.json
[356 core2-client-cancel-after-unpause] client cancelOrder ok tx=0xe8835e969e4bf3c445d85676d7fd17b06bd99ce1230daf4f7ad8578b7ec67e6b block=71501421 gas=58152
  BalanceCredited orderId=1 to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000 kind=Refund
  Cancelled orderId=1 cancelledBy=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client)
  events BalanceCredited,Cancelled (saw BalanceCredited,Cancelled): PASS
  expect BalanceCredited.amount=1000000000000: PASS
  evidence: 356-core2-client-cancel-after-unpause.json
[357 core2-client-withdraw-after-unpause] client withdraw ok tx=0x88fab2feeb9ea7fbc5017705f04cd31cbc447669eda9adcacb46520f8ceaf5b0 block=71501434 gas=33137
  BalanceWithdrawn to=0x5eb349a9ac0ae85fec62c51a05c79390c8d7b7f7(client) tokenAddr=0x0000000000000000000000000000000000000000(ETH/zero) amount=1000000000000
  events BalanceWithdrawn (saw BalanceWithdrawn): PASS
  evidence: 357-core2-client-withdraw-after-unpause.json
export-replay: 347 steps (289 transactions, 110 mined reverts), runtime code of 9 contracts matches the build -> /home/runner/work/nesp/nesp/TESTS/onchain/runs/testnet-bs-202612120356-3c68703.json
[sweep] back to gov 0xf78137cDb920BF021ffCe964bf4D48E729991DCA: client 890664860277907 wei tx=0x4cc21f4ee2d252cdf88e81d30f0f6e2624994d98d6b39c54f4318f328d9e0876, contractor 303801658108464 wei tx=0x027a289565851ae9821ca6eb8cc4cb3b7ecb721a0a0c4f4055f3a2fe2aa69fa5, newgov 16989943069980 wei tx=0x9946e8b1a6809e6d9d3fb17d51d0cb5541405bf726879dc0654f4e1332f4e326, outsider 390025072918395 wei tx=0x4c94f905c3d7c89a6884ee8faeb592c462cf2f7d385352b8a595875ceedd9504, feeto 73687306852547 wei tx=0x71f8ec9f29b2c3481cfbd485461d42fd7f45e1ae570dd86aa3dffbe6f1680c4b
