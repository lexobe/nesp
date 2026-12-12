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
