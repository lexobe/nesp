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
