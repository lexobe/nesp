#!/usr/bin/env bash
# 链上全覆盖验收流程。在 nespv 的一次运行里（本地 launch，或测试链 attach）按用户路径走遍 NESPCore 和三个 mock 的
# 每个入口、每个回滚点和每个分支，回滚也作为真实交易上链。跑完用 nespv export-replay 导出，
# 再用 TESTS/onchain/OnchainReplay.t.sol 回放并量覆盖率。
#
#   onchain-coverage.sh a   第一天：除暂停生效以外的全部路径（测试链上约 30 分钟，含一次约 W 秒的等待）
#   onchain-coverage.sh b   暂停时间锁到期后：executePause 和 ErrPaused，然后 newgov 排期取消暂停。PAUSE_DELAY 是 1 天，
#                           测试链上要隔天再跑；本地 launch 的链会直接把时间拨过去
#   onchain-coverage.sh c   取消暂停的时间锁到期后：executePause 恢复到未暂停，核对最终治理与暂停状态，并验证充值恢复可用
#
# b、c 都先读链上的 pauseEta：离到期超过 NESPV_MAX_WAIT 秒就以退出码 100 结束，不空等，由调用方（定时任务）到期后再跑。
#
# 退出码是失败的步骤数（0 表示全部通过）。某一步失败不会中断后面的步骤。
set -uo pipefail
: "${NESPV_RUN:?export NESPV_RUN first (nespv launch / nespv attach prints it)}"
# shellcheck disable=SC1091
source "$NESPV_RUN/state/env.sh"
PART=${1:-a}
W=${NESPV_WINDOW:-120}          # 计时订单的履约、评审、争议窗口（秒）
E=1000000000000                 # ETH 订单金额 1e12 wei
T=1000000000000000000           # 代币订单金额 1e18
T10=10000000000000000000        # 10 个代币。超出 bash 的 64 位整数，只能写成字面量
MAXU=115792089237316195423570985008687907853269984665640564039457584007913129639935
TOP_UP='depositEscrow(uint256,uint256,uint256)'
DECREASE='decreaseAmount(uint256,uint256,uint256)'
SETTLE='settle(uint256,uint256)'
WITHDRAW_DONATION='withdrawDonation(address,address,uint256)'
DEPOSIT='depositEscrow(uint256,uint256)'
VARS="$NESPV_RUN/state/journey.env"
FAILS=0

n() { "$NESPV" "$@" || { FAILS=$((FAILS + 1)); echo "!! step failed: $1 $2" >&2; }; }
oid() { "$NESPV" last OrderCreated orderId; }
now() { "$NESPV" now; }
first() { echo "${1%% *}"; }

part_a() {
    # ---------------------------------------------------------------- 0. 测试用合约与授权
    REJECTOR=$("$NESPV" deploy rejector outsider TESTS/helpers/Fixtures.sol:EthRejectingCaller)
    SKM=$("$NESPV" deploy skim gov TESTS/helpers/Fixtures.sol:SkimToken)
    PROBE=$("$NESPV" deploy probe gov TESTS/helpers/Fixtures.sol:ReentryProbeToken)
    REJECT_V=$("$NESPV" deploy rejectv gov TESTS/helpers/Fixtures.sol:RejectAllValidator)
    WALLET=$("$NESPV" deploy wallet outsider CONTRACTS/mocks/MockERC1271Wallet.sol:MockERC1271Wallet "$OUTSIDER")
    "$NESPV" deploy core2 gov CONTRACTS/core/NESPCore.sol:NESPCore "$GOV" >/dev/null || FAILS=$((FAILS + 1))
    n expect-revert-deploy ctor-zero-governance ErrZeroAddress gov CONTRACTS/core/NESPCore.sol:NESPCore "$ZERO"
    n send client-approves-token client token "approve(address,uint256)" "$CORE" $MAXU
    n send skim-mint gov skim "mint(address,uint256)" "$CLIENT" $T10
    n send skim-approve client skim "approve(address,uint256)" "$CORE" $MAXU
    n send skim-plain gov skim "configure(address,bool,bool)" "$CORE" false false
    n send probe-mint gov probe "mint(address,uint256)" "$CLIENT" $T10
    n send probe-approve client probe "approve(address,uint256)" "$CORE" $MAXU

    # ---------------------------------------------------------------- 1. 计时订单：迁移后马上验“窗口内”的拒绝
    n send t1-create client core "$CREATE_AND_DEPOSIT" $ETH $CONTRACTOR $W $W $W $ZERO 0 $E --value $E --events OrderCreated,EscrowDeposited,ForfeitPolicySet
    T1=$(oid)
    n send t1-accept contractor core "acceptOrder(uint256)" $T1 --events Accepted
    n expect-revert t1-client-cancel-before-due ErrInvalidState client core "cancelOrder(uint256,uint256)" $T1 $E
    n expect-revert t1-outsider-cancel-executing ErrUnauthorized outsider core "cancelOrder(uint256,uint256)" $T1 $E

    n send t2-create client core "$CREATE_AND_DEPOSIT" $ETH $CONTRACTOR $W $W $W $ZERO 0 $E --value $E --events OrderCreated,EscrowDeposited,ForfeitPolicySet
    T2=$(oid)
    n send t2-accept contractor core "acceptOrder(uint256)" $T2 --events Accepted

    n send t3-create client core "$CREATE_AND_DEPOSIT" $ETH $CONTRACTOR $W $W $W $ZERO 0 $E --value $E --events OrderCreated,EscrowDeposited,ForfeitPolicySet
    T3=$(oid)
    n send t3-accept contractor core "acceptOrder(uint256)" $T3 --events Accepted
    n send t3-ready contractor core "markReady(uint256)" $T3 --events ReadyMarked
    n expect-revert t3-client-cancel-reviewing ErrUnauthorized client core "cancelOrder(uint256,uint256)" $T3 $E
    n expect-revert t3-timeout-settle-early ErrInvalidState outsider core "timeoutSettle(uint256)" $T3

    n send t4-create client core "$CREATE_AND_DEPOSIT" $ETH $CONTRACTOR $W $W $W $ZERO 0 $E --value $E --events OrderCreated,EscrowDeposited,ForfeitPolicySet
    T4=$(oid)
    n send t4-accept contractor core "acceptOrder(uint256)" $T4 --events Accepted
    n send t4-ready contractor core "markReady(uint256)" $T4 --events ReadyMarked
    n send t4-dispute client core "raiseDispute(uint256)" $T4 --events DisputeRaised
    n expect-revert t4-forfeit-early ErrInvalidState outsider core "timeoutForfeit(uint256)" $T4

    n send t5-create client core "$CREATE_ORDER" $ETH $CONTRACTOR $W $W $W $ZERO 0 --events OrderCreated,ForfeitPolicySet
    T5=$(oid)
    n send t5-accept-unfunded contractor core "acceptOrder(uint256)" $T5 --events Accepted
    n send t5-ready contractor core "markReady(uint256)" $T5 --events ReadyMarked
    n send t5-dispute client core "raiseDispute(uint256)" $T5 --events DisputeRaised

    # 罚没去向（#8、#11）：建单一律存 Donate；接单前只有买方能改，双向、可多次、已注资也行；接单或取消后冻结
    n send k1-create client core "$CREATE_AND_DEPOSIT" $ETH $CONTRACTOR $W $W $W $ZERO 0 $E --value $E --events OrderCreated,EscrowDeposited,ForfeitPolicySet --expect ForfeitPolicySet.policy=1
    K1=$(oid)
    n check-order k1-created-donate $K1 state=Initialized forfeitPolicy=Donate
    n send k1-set-lock-funded client core "$SET_FORFEIT_POLICY" $K1 2 --events ForfeitPolicySet --expect ForfeitPolicySet.policy=2
    n check-order k1-policy-before-accept $K1 state=Initialized escrow=$E forfeitPolicy=Lock
    n send k1-accept contractor core "acceptOrder(uint256)" $K1 --events Accepted
    n expect-revert k1-set-after-accept ErrInvalidState client core "$SET_FORFEIT_POLICY" $K1 1
    n send k1-ready contractor core "markReady(uint256)" $K1 --events ReadyMarked
    n send k1-dispute client core "raiseDispute(uint256)" $K1 --events DisputeRaised
    n expect-revert k1-set-disputing ErrInvalidState client core "$SET_FORFEIT_POLICY" $K1 1
    n send k2-create client core "$CREATE_AND_DEPOSIT" $TOKEN $CONTRACTOR $W $W $W $ZERO 0 $T --events OrderCreated,Transfer,EscrowDeposited,ForfeitPolicySet
    K2=$(oid)
    n send k2-set-lock client core "$SET_FORFEIT_POLICY" $K2 2 --events ForfeitPolicySet --expect ForfeitPolicySet.policy=2
    n send k2-accept contractor core "acceptOrder(uint256)" $K2 --events Accepted
    n send k2-ready contractor core "markReady(uint256)" $K2 --events ReadyMarked
    n send k2-dispute client core "raiseDispute(uint256)" $K2 --events DisputeRaised
    # 未注资的订单：买方来回改、改成同一个值也成功；卖方、外人、治理、不存在的订单和 Default 都被拒绝；取消后冻结
    n send k3-create client core "$CREATE_ORDER" $ETH $CONTRACTOR 0 0 0 $ZERO 0 --events OrderCreated,ForfeitPolicySet --expect OrderCreated.client=client --expect ForfeitPolicySet.policy=1
    K3=$(oid)
    n send k3-set-lock client core "$SET_FORFEIT_POLICY" $K3 2 --events ForfeitPolicySet --expect ForfeitPolicySet.policy=2
    n send k3-set-donate client core "$SET_FORFEIT_POLICY" $K3 1 --events ForfeitPolicySet --expect ForfeitPolicySet.policy=1
    n send k3-set-lock-again client core "$SET_FORFEIT_POLICY" $K3 2 --events ForfeitPolicySet --expect ForfeitPolicySet.policy=2
    n send k3-set-same-value client core "$SET_FORFEIT_POLICY" $K3 2 --events ForfeitPolicySet --expect ForfeitPolicySet.policy=2
    n expect-revert k3-contractor-sets ErrUnauthorized contractor core "$SET_FORFEIT_POLICY" $K3 1
    n expect-revert k3-outsider-sets ErrUnauthorized outsider core "$SET_FORFEIT_POLICY" $K3 1
    n expect-revert k3-governance-sets ErrUnauthorized gov core "$SET_FORFEIT_POLICY" $K3 1
    n expect-revert k3-set-default ErrInvalidState client core "$SET_FORFEIT_POLICY" $K3 0
    n expect-revert set-policy-unknown-order ErrUnauthorized client core "$SET_FORFEIT_POLICY" 999999 2
    n check-order k3-keeps-choice $K3 client=client forfeitPolicy=Lock
    n send k3-client-cancel client core "cancelOrder(uint256,uint256)" $K3 0 --events Cancelled
    n expect-revert k3-set-after-cancel ErrInvalidState client core "$SET_FORFEIT_POLICY" $K3 1
    n check-order k3-frozen-after-cancel $K3 state=Cancelled forfeitPolicy=Lock
    n check-order t4-default-is-donate $T4 forfeitPolicy=Donate
    # 卖方读到 Lock 后，买方改回 Donate 的交易先执行：接单照常成功，冻结 Donate（允许的顺序，接单不核对预期值）
    n send k5-create client core "$CREATE_AND_DEPOSIT" $ETH $CONTRACTOR $W $W $W $ZERO 0 $E --value $E --events OrderCreated,EscrowDeposited,ForfeitPolicySet
    K5=$(oid)
    n send k5-set-lock client core "$SET_FORFEIT_POLICY" $K5 2 --events ForfeitPolicySet
    n check-order k5-contractor-reads-lock $K5 state=Initialized forfeitPolicy=Lock
    n send k5-client-sets-donate-first client core "$SET_FORFEIT_POLICY" $K5 1 --events ForfeitPolicySet --expect ForfeitPolicySet.policy=1
    n send k5-accept-freezes-donate contractor core "acceptOrder(uint256)" $K5 --events Accepted
    n check-order k5-frozen-donate $K5 state=Executing forfeitPolicy=Donate
    n send k5-ready contractor core "markReady(uint256)" $K5 --events ReadyMarked
    n send k5-dispute client core "raiseDispute(uint256)" $K5 --events DisputeRaised

    n send s1-create client core "$CREATE_AND_DEPOSIT" $SKM $CONTRACTOR $W $W $W $ZERO 0 $T
    S1=$(oid)
    n send s1-accept contractor core "acceptOrder(uint256)" $S1 --events Accepted
    n send s1-ready contractor core "markReady(uint256)" $S1 --events ReadyMarked
    n send s1-dispute client core "raiseDispute(uint256)" $S1 --events DisputeRaised
    PHASE3_AT=$(( $(now) + W + 10 ))

    # ---------------------------------------------------------------- 2. 不计时的路径（默认窗口 1 天 / 1 天 / 7 天）
    n send create-unassigned client core "$CREATE_ORDER" $ETH $ZERO 0 0 0 $ZERO 0 --events OrderCreated,ForfeitPolicySet
    OPEN_EMPTY=$(oid)
    n check-order create-unassigned-order $OPEN_EMPTY contractor=$ZERO escrow=0 state=Initialized
    n send cancel-unassigned-empty client core "cancelOrder(uint256,uint256)" $OPEN_EMPTY 0 --events Cancelled
    n expect-revert create-self-dealing ErrSelfDealing client core "$CREATE_ORDER" $ETH $CLIENT 0 0 0 $ZERO 0
    n expect-revert create-fee-over-100pct ErrUnauthorized client core "$CREATE_ORDER" $ETH $CONTRACTOR 0 0 0 $FEETO 10001
    n send direct-eth-to-core outsider core - --value 1

    # 带手续费的 ETH 订单，执行中直接验收
    n send u1-create client core "$CREATE_AND_DEPOSIT" $ETH $CONTRACTOR 0 0 0 $FEETO 250 $E --value $E --events OrderCreated,EscrowDeposited,ForfeitPolicySet
    U1=$(oid)
    n send u1-accept contractor core "acceptOrder(uint256)" $U1 --events Accepted
    n expect-revert u1-outsider-approve ErrUnauthorized outsider core "$SETTLE" $U1 $E
    n send u1-approve-executing client core "$SETTLE" $U1 $E --events BalanceCredited,BalanceCredited,Settled --expect Settled.actor=Client
    n check u1-fee-credited core "withdrawableOf(address,address)(uint256)" $ETH $FEETO --equals $((E / 40))
    n send u1-feeto-withdraw feeto core "withdraw(address)" $ETH --events BalanceWithdrawn
    n expect-revert u1-feeto-withdraw-again ErrZeroAmount feeto core "withdraw(address)" $ETH

    # 代币订单，评审中验收
    n send u2-create client core "$CREATE_AND_DEPOSIT" $TOKEN $CONTRACTOR 0 0 0 $FEETO 0 $T
    U2=$(oid)
    n expect-revert u2-eth-into-token-order "No ETH for ERC20" client core "$DEPOSIT" $U2 $T --value 1
    n send u2-accept contractor core "acceptOrder(uint256)" $U2 --events Accepted
    n expect-revert u2-outsider-ready ErrUnauthorized outsider core "markReady(uint256)" $U2
    n send u2-ready contractor core "markReady(uint256)" $U2 --events ReadyMarked
    n send u2-approve-reviewing client core "$SETTLE" $U2 $T --events BalanceCredited,Settled
    n send u2-contractor-withdraw-token contractor core "withdraw(address)" $TOKEN

    # 充值守卫，接单守卫，延期，承接方执行中取消
    n send u3-create client core "$CREATE_AND_DEPOSIT" $ETH $CONTRACTOR 0 0 0 $ZERO 0 $E --value $E --events OrderCreated,EscrowDeposited,ForfeitPolicySet
    U3=$(oid)
    n expect-revert u3-eth-mismatch "ETH mismatch" client core "$DEPOSIT" $U3 $E --value 1
    n expect-revert u3-zero-deposit ErrZeroAmount client core "$DEPOSIT" $U3 0
    n expect-revert deposit-unknown-order ErrOrderNotFound client core "$DEPOSIT" 999999 $E --value $E
    n expect-revert u3-outsider-accept ErrUnauthorized outsider core "acceptOrder(uint256)" $U3
    n send u3-accept contractor core "acceptOrder(uint256)" $U3 --events Accepted
    n expect-revert u3-accept-twice ErrInvalidState contractor core "acceptOrder(uint256)" $U3
    n send u3-top-up client core "$TOP_UP" $U3 $E $E --value $E --events EscrowDeposited,AmountAdjusted
    n expect-revert u3-outsider-extend-due ErrUnauthorized outsider core "extendDue(uint256,uint48)" $U3 172800
    n expect-revert u3-extend-due-not-later ErrInvalidState client core "extendDue(uint256,uint48)" $U3 86400
    n send u3-extend-due client core "extendDue(uint256,uint48)" $U3 172800 --events DueExtended
    n expect-revert u3-client-extend-review ErrUnauthorized client core "extendReview(uint256,uint48)" $U3 172800
    n expect-revert u3-extend-review-not-later ErrInvalidState contractor core "extendReview(uint256,uint48)" $U3 86400
    n send u3-extend-review-executing contractor core "extendReview(uint256,uint48)" $U3 172800 --events ReviewExtended
    n send u3-contractor-cancel-executing contractor core "cancelOrder(uint256,uint256)" $U3 $((E*2)) --events BalanceCredited,Cancelled
    n expect-revert u3-deposit-cancelled ErrFrozen client core "$DEPOSIT" $U3 $E --value $E
    n expect-revert u3-cancel-cancelled ErrInvalidState client core "cancelOrder(uint256,uint256)" $U3 0

    # 未充值、未接单的订单上，每个需要其它状态的入口都拒绝
    n send u4-create client core "$CREATE_ORDER" $ETH $CONTRACTOR 0 0 0 $ZERO 0 --events OrderCreated,ForfeitPolicySet
    U4=$(oid)
    n expect-revert u4-ready-initialized ErrInvalidState contractor core "markReady(uint256)" $U4
    n expect-revert u4-approve-initialized ErrInvalidState client core "$SETTLE" $U4 0
    n expect-revert u4-dispute-initialized ErrInvalidState client core "raiseDispute(uint256)" $U4
    n expect-revert u4-extend-due-initialized ErrInvalidState client core "extendDue(uint256,uint48)" $U4 172800
    n expect-revert u4-extend-review-initialized ErrInvalidState contractor core "extendReview(uint256,uint48)" $U4 172800
    n expect-revert u4-timeout-settle-initialized ErrInvalidState outsider core "timeoutSettle(uint256)" $U4
    n expect-revert u4-forfeit-initialized ErrInvalidState outsider core "timeoutForfeit(uint256)" $U4
    n expect-revert u4-outsider-cancel-initialized ErrUnauthorized outsider core "cancelOrder(uint256,uint256)" $U4 0
    n send u4-contractor-cancel-unfunded contractor core "cancelOrder(uint256,uint256)" $U4 0 --events Cancelled

    # 买方建单不充值，第三方赠与托管款；赠与方没有任何权限，买方在初始状态取消，退款记给买方
    n send u5-create client core "$CREATE_ORDER" $ETH $CONTRACTOR 0 0 0 $ZERO 0 --events OrderCreated,ForfeitPolicySet
    U5=$(oid)
    n send u5-gift outsider core "$DEPOSIT" $U5 $E --value $E --events EscrowDeposited --expect EscrowDeposited.from=outsider
    n expect-revert u5-gifter-cancel ErrUnauthorized outsider core "cancelOrder(uint256,uint256)" $U5 $E
    n send u5-client-cancel-initialized client core "cancelOrder(uint256,uint256)" $U5 $E --events BalanceCredited,Cancelled --expect BalanceCredited.to=client --expect BalanceCredited.amount=$E
    n check u5-gifter-credited-nothing core "withdrawableOf(address,address)(uint256)" $ETH $OUTSIDER --equals 0

    # 评审中延长评审期，承接方在评审中取消
    n send u6-create client core "$CREATE_AND_DEPOSIT" $ETH $CONTRACTOR 0 0 0 $ZERO 0 $E --value $E --events OrderCreated,EscrowDeposited,ForfeitPolicySet
    U6=$(oid)
    n send u6-accept contractor core "acceptOrder(uint256)" $U6 --events Accepted
    n send u6-ready contractor core "markReady(uint256)" $U6 --events ReadyMarked
    n send u6-extend-review-reviewing contractor core "extendReview(uint256,uint48)" $U6 172800 --events ReviewExtended
    n send u6-contractor-cancel-reviewing contractor core "cancelOrder(uint256,uint256)" $U6 $E --events BalanceCredited,Cancelled

    # 买方主动按原额结束争议
    n send d1-create client core "$CREATE_AND_DEPOSIT" $ETH $CONTRACTOR 0 0 0 $ZERO 0 $E --value $E --events OrderCreated,EscrowDeposited,ForfeitPolicySet
    D1=$(oid)
    n send d1-accept contractor core "acceptOrder(uint256)" $D1 --events Accepted
    n expect-revert d1-too-early ErrInvalidState client core "raiseDispute(uint256)" $D1
    n expect-revert d1-no-grant ErrUnauthorized contractor core "$SETTLE" $D1 $E
    n send d1-ready contractor core "markReady(uint256)" $D1 --events ReadyMarked
    n expect-revert d1-wrong-party ErrUnauthorized contractor core "raiseDispute(uint256)" $D1
    n send d1-dispute client core "raiseDispute(uint256)" $D1 --events DisputeRaised
    n expect-revert d1-ordinary-deposit ErrFrozen client core "$DEPOSIT" $D1 $E --value $E
    n send d1-full client core "$SETTLE" $D1 $E --events BalanceCredited,Settled --expect Settled.actor=Client
    n expect-revert d1-deposit-settled ErrFrozen client core "$DEPOSIT" $D1 $E --value $E
    n expect-revert d1-cancel-settled ErrInvalidState client core "cancelOrder(uint256,uint256)" $D1 0

    # 卖方全退
    n send d2-create client core "$CREATE_AND_DEPOSIT" $ETH $CONTRACTOR 0 0 0 $FEETO 100 $E --value $E --events OrderCreated,EscrowDeposited,ForfeitPolicySet
    D2=$(oid)
    n send d2-accept contractor core "acceptOrder(uint256)" $D2 --events Accepted
    n send d2-ready contractor core "markReady(uint256)" $D2 --events ReadyMarked
    n send d2-dispute client core "raiseDispute(uint256)" $D2 --events DisputeRaised
    n send d2-refund contractor core "$DECREASE" $D2 $E 0 --events BalanceCredited,Cancelled --expect Cancelled.refund=$E --expect Cancelled.previousState=Disputing

    # ERC-1271 合约钱包自己建单（持有人经 execute 调用），成为买方，第三方赠与托管款：
    n send w1-wallet-creates outsider wallet "execute(address,uint256,bytes)" $CORE 0 "$(cast calldata "$CREATE_ORDER" $ETH $CONTRACTOR 0 0 0 $ZERO 0)" --events OrderCreated,ForfeitPolicySet --expect OrderCreated.client=wallet
    W1=$(oid)
    n check-order w1-wallet-is-client $W1 client=wallet
    n send w1-gift outsider core "$DEPOSIT" $W1 $E --value $E --events EscrowDeposited
    n send w1-accept contractor core "acceptOrder(uint256)" $W1 --events Accepted
    n send w1-ready contractor core "markReady(uint256)" $W1 --events ReadyMarked
    n send w1-dispute outsider wallet "execute(address,uint256,bytes)" $CORE 0 "$(cast calldata "raiseDispute(uint256)" $W1)" --events DisputeRaised
    n send w1-cut contractor core "$DECREASE" $W1 $E $((E*3/10)) --events AmountAdjusted,BalanceCredited
    n send w1-settle outsider wallet "execute(address,uint256,bytes)" $CORE 0 "$(cast calldata "$SETTLE" $W1 $((E*3/10)))" --events BalanceCredited,Settled
    WD=$(cast calldata "withdraw(address)" $ETH)
    n send w1-wallet-withdraw outsider wallet "execute(address,uint256,bytes)" $CORE 0 $WD --events BalanceWithdrawn --expect BalanceWithdrawn.to=wallet
    n expect-revert w1-wallet-withdraw-again ErrZeroAmount outsider wallet "execute(address,uint256,bytes)" $CORE 0 $WD

    # 重入：代币在 transferFrom 回调里依次重入 14 个带锁入口，全部 ErrReentrant，外层充值照常完成
    n send p-create client core "$CREATE_ORDER" $PROBE $CONTRACTOR 0 0 0 $ZERO 0 --events OrderCreated,ForfeitPolicySet
    P=$(oid)
    CALLS=(
        "$(cast calldata "$CREATE_AND_DEPOSIT" $ETH $CONTRACTOR 0 0 0 $ZERO 0 1)"
        "$(cast calldata "$DEPOSIT" $P 1)"
        "$(cast calldata "acceptOrder(uint256)" $P)"
        "$(cast calldata "cancelOrder(uint256,uint256)" $P 0)"
        "$(cast calldata "markReady(uint256)" $P)"
        "$(cast calldata "$SETTLE" $P 0)"
        "$(cast calldata "raiseDispute(uint256)" $P)"
        "$(cast calldata "timeoutSettle(uint256)" $P)"
        "$(cast calldata "$TOP_UP" $P 0 1)"
        "$(cast calldata "$DECREASE" $P 1 0)"
        "$(cast calldata "timeoutForfeit(uint256)" $P)"
        "$(cast calldata "withdraw(address)" $ETH)"
        "$(cast calldata "$WITHDRAW_DONATION" $ETH $GOV 1)"
        "$(cast calldata "$SET_FORFEIT_POLICY" $P 2)"
        "$(cast calldata "$SET_CONTRACTOR" $P $CONTRACTOR)"
    )
    ARR="[$(IFS=,; echo "${CALLS[*]}")]"
    n send p-arm client probe "arm(address,bytes[])" "$CORE" "$ARR"
    n send p-deposit-reenters client core "$DEPOSIT" $P $T
    n check p-reentries-refused probe "errorCount()(uint256)" --equals 15
    n check p-reentries-succeeded probe "succeeded()(uint256)" --equals 0
    SEL=$(cast sig "ErrReentrant()")
    for i in $(seq 0 14); do n check p-reentry-$i probe "errors(uint256)(bytes)" $i --equals "$SEL"; done
    n check-order p-order $P state=Initialized escrow=$T forfeitPolicy=Donate

    # 收不了 ETH 的合约账户自己建单（经 exec）成为买方，第三方赠与托管款：退款记上了，提现时 ETH 转账失败
    n send r-rejector-creates outsider rejector "exec(address,bytes)" $CORE "$(cast calldata "$CREATE_ORDER" $ETH $CONTRACTOR 0 0 0 $ZERO 0)" --events OrderCreated,ForfeitPolicySet --expect OrderCreated.client=rejector
    R=$(oid)
    n send r-gift outsider core "$DEPOSIT" $R $E --value $E --events EscrowDeposited
    n send r-contractor-cancel contractor core "cancelOrder(uint256,uint256)" $R $E --events BalanceCredited,Cancelled
    n expect-revert r-withdraw-eth-fails "ETH transfer failed" outsider rejector "exec(address,bytes)" $CORE $WD

    # 转账数额不符的代币：转出时多扣、转入时少到，都被拒绝
    n send s2-create client core "$CREATE_AND_DEPOSIT" $SKM $CONTRACTOR 0 0 0 $ZERO 0 $T
    S2=$(oid)
    n send s2-contractor-cancel contractor core "cancelOrder(uint256,uint256)" $S2 $T --events BalanceCredited,Cancelled
    n send skim-extra-out gov skim "configure(address,bool,bool)" "$CORE" false true
    n expect-revert s2-withdraw-extra-out "Fee-on-transfer not supported" client core "withdraw(address)" $SKM
    n send skim-in gov skim "configure(address,bool,bool)" "$CORE" true false
    n send s3-create client core "$CREATE_ORDER" $SKM $CONTRACTOR 0 0 0 $ZERO 0 --events OrderCreated,ForfeitPolicySet
    S3=$(oid)
    n expect-revert s3-deposit-short "Transfer amount mismatch" client core "$DEPOSIT" $S3 $T
    n send skim-plain-again gov skim "configure(address,bool,bool)" "$CORE" false false
    n send s2-withdraw client core "withdraw(address)" $SKM

    # 第二个实例：手续费校验器、治理两步转移、暂停时间锁（第二天在 part b 生效）
    n expect-revert core2-fee-without-validator ErrUnauthorized client core2 "$CREATE_ORDER" $ETH $CONTRACTOR 0 0 0 $FEETO 100
    n expect-revert core2-outsider-set-validator ErrUnauthorized outsider core2 "setFeeValidator(address)" $REJECT_V
    n send core2-set-reject-validator gov core2 "setFeeValidator(address)" $REJECT_V --events FeeValidatorUpdated
    n expect-revert core2-fee-rejected ErrUnauthorized client core2 "$CREATE_ORDER" $ETH $CONTRACTOR 0 0 0 $FEETO 100
    n send core2-order client core2 "$CREATE_ORDER" $ETH $CONTRACTOR 0 0 0 $ZERO 0 --events OrderCreated,ForfeitPolicySet
    echo "CORE2_ORDER=$(oid)" > "$VARS"
    n expect-revert core2-outsider-set-governance ErrUnauthorized outsider core2 "setGovernance(address)" $NEWGOV
    n expect-revert core2-set-governance-zero ErrZeroAddress gov core2 "setGovernance(address)" $ZERO
    n send core2-set-governance gov core2 "setGovernance(address)" $NEWGOV --events GovernanceTransferStarted
    n expect-revert core2-outsider-accept-governance ErrUnauthorized outsider core2 "acceptGovernance()"
    n send core2-accept-governance newgov core2 "acceptGovernance()" --events GovernanceTransferred
    n expect-revert core2-old-governance-schedules ErrUnauthorized gov core2 "schedulePause(bool)" true
    n expect-revert core2-execute-unscheduled ErrInvalidState outsider core2 "executePause()"
    n send core2-schedule-pause newgov core2 "schedulePause(bool)" true --events PauseScheduled
    n expect-revert core2-execute-before-eta ErrTimelockNotReady outsider core2 "executePause()"
    n expect-revert core2-outsider-cancel-pause ErrUnauthorized outsider core2 "cancelPause()"
    n send core2-cancel-pause newgov core2 "cancelPause()" --events PauseCancelled
    n send core2-schedule-pause-again newgov core2 "schedulePause(bool)" true --events PauseScheduled

    # ---------------------------------------------------------------- 3. 计时订单窗口过后
    n wait-until $PHASE3_AT
    n send t1-client-cancel-after-due client core "cancelOrder(uint256,uint256)" $T1 $E --events BalanceCredited,Cancelled
    n expect-revert t2-ready-after-due ErrExpired contractor core "markReady(uint256)" $T2
    n expect-revert t2-dispute-after-due ErrInvalidState client core "raiseDispute(uint256)" $T2
    n expect-revert t3-cancel-after-review ErrExpired contractor core "cancelOrder(uint256,uint256)" $T3 $E
    n expect-revert t3-approve-after-review ErrExpired client core "$SETTLE" $T3 $E
    n expect-revert t3-dispute-after-review ErrExpired client core "raiseDispute(uint256)" $T3
    n send t3-timeout-settle outsider core "timeoutSettle(uint256)" $T3 --events BalanceCredited,Settled --expect Settled.actor=Timeout
    n expect-revert t4-settle-after-window ErrExpired client core "$SETTLE" $T4 $E
    n send t4-forfeit outsider core "timeoutForfeit(uint256)" $T4 --events Forfeited
    n expect-revert t4-deposit-forfeited ErrFrozen client core "$DEPOSIT" $T4 $E --value $E
    n send t5-forfeit-empty outsider core "timeoutForfeit(uint256)" $T5 --events Forfeited
    n send s1-forfeit outsider core "timeoutForfeit(uint256)" $S1 --events Forfeited
    n send k1-forfeit-lock outsider core "timeoutForfeit(uint256)" $K1 --events Forfeited --expect Forfeited.amount=$E
    n send k2-forfeit-lock outsider core "timeoutForfeit(uint256)" $K2 --events Forfeited
    n send k5-forfeit-donate outsider core "timeoutForfeit(uint256)" $K5 --events Forfeited --expect Forfeited.amount=$E
    n check-order k1-final $K1 state=Forfeited escrow=0 forfeitPolicy=Lock
    n check-order k5-final $K5 state=Forfeited escrow=0 forfeitPolicy=Donate
    n check donation-eth core "donationBalance(address)(uint256)" $ETH --equals $((2 * E))
    n check donation-skim core "donationBalance(address)(uint256)" $SKM --equals $T
    n check donation-token-empty core "donationBalance(address)(uint256)" $TOKEN --equals 0
    n check locked-eth core "lockedForfeitBalance(address)(uint256)" $ETH --equals $E
    n check locked-token core "lockedForfeitBalance(address)(uint256)" $TOKEN --equals $T

    n expect-revert outsider-withdraw-donation ErrUnauthorized outsider core "$WITHDRAW_DONATION" $ETH $OUTSIDER 1
    n expect-revert withdraw-donation-zero ErrZeroAmount gov core "$WITHDRAW_DONATION" $ETH $GOV 0
    n expect-revert withdraw-donation-too-much ErrInsufficientDonation gov core "$WITHDRAW_DONATION" $ETH $GOV $((2 * E + 1))
    n expect-revert withdraw-donation-to-rejector "ETH transfer failed" gov core "$WITHDRAW_DONATION" $ETH $REJECTOR $E
    n send withdraw-donation-eth gov core "$WITHDRAW_DONATION" $ETH $FEETO $((2 * E)) --events DonationWithdrawn
    # 捐赠池提空后，锁定额和直接转入的 1 wei 都提不出来
    n check donation-eth-drained core "donationBalance(address)(uint256)" $ETH --equals 0
    n expect-revert withdraw-donation-locked-eth ErrInsufficientDonation gov core "$WITHDRAW_DONATION" $ETH $GOV 1
    n expect-revert withdraw-donation-locked-token ErrInsufficientDonation gov core "$WITHDRAW_DONATION" $TOKEN $GOV 1
    n check locked-eth-stays core "lockedForfeitBalance(address)(uint256)" $ETH --equals $E
    n send skim-extra-out-again gov skim "configure(address,bool,bool)" "$CORE" false true
    n expect-revert withdraw-donation-extra-out "Fee-on-transfer not supported" gov core "$WITHDRAW_DONATION" $SKM $GOV $((T / 2))
    n send skim-plain-last gov skim "configure(address,bool,bool)" "$CORE" false false
    n send withdraw-donation-skim gov core "$WITHDRAW_DONATION" $SKM $GOV $((T / 2))
    n send client-withdraw-eth client core "withdraw(address)" $ETH --events BalanceWithdrawn
    n send contractor-withdraw-eth contractor core "withdraw(address)" $ETH --events BalanceWithdrawn
    n check-order t3-final $T3 state=Settled escrow=0
    assignment_cases
    checked_cancellation_cases
    repricing_cases
}

checked_cancellation_cases() {
    local id
    n expect-revert cap-empty ErrUnauthorized client core "$CREATE_ORDER" $ETH $CONTRACTOR 0 0 0 $ZERO 10001
    n expect-revert cap-funded ErrUnauthorized client core "$CREATE_AND_DEPOSIT" $TOKEN $CONTRACTOR 0 0 0 $ZERO 65535 1
    n send close-order client core "$CREATE_AND_DEPOSIT" $ETH $CONTRACTOR 0 0 0 $ZERO 0 100 --value 100
    id=$(oid)
    n send close-accept contractor core "acceptOrder(uint256)" $id
    n send close-cut contractor core "$DECREASE" $id 100 60 --events AmountAdjusted,BalanceCredited
    n send close-ready contractor core "markReady(uint256)" $id
    n send close-dispute client core "raiseDispute(uint256)" $id
    n expect-revert close-stale ErrInvalidAmount contractor core "cancelOrder(uint256,uint256)" $id 100
    n send close-refund contractor core "cancelOrder(uint256,uint256)" $id 60 --events BalanceCredited,Cancelled --expect Cancelled.refund=60 --expect Cancelled.previousState=Disputing --expect Cancelled.viaDecrease=false
    n check-order close-final $id state=Cancelled escrow=0
    n send close-pull client core "withdraw(address)" $ETH --events BalanceWithdrawn
    n send free-order client core "$CREATE_ORDER" $ETH $CONTRACTOR 0 0 0 $ZERO 10000
    id=$(oid)
    n send free-accept contractor core "acceptOrder(uint256)" $id
    n send free-pay client core "$SETTLE" $id 0 --events Settled --expect Settled.amountToSeller=0
    n check-order free-final $id state=Settled escrow=0
}

repricing_cases() {
    n send rp-create client core "$CREATE_AND_DEPOSIT" $TOKEN $CONTRACTOR 0 0 0 $ZERO 0 $T
    RP=$(oid)
    n expect-revert rp-no-window ErrInvalidState client core "$TOP_UP" $RP $T 1
    n send rp-accept contractor core "acceptOrder(uint256)" $RP
    n expect-revert rp-gift ErrUnauthorized outsider core "$TOP_UP" $RP $T 1
    n expect-revert rp-stale-add ErrInvalidAmount client core "$TOP_UP" $RP 0 1
    n expect-revert rp-wrong-cut ErrUnauthorized client core "$DECREASE" $RP $T 1
    n expect-revert rp-equal ErrInvalidAmount contractor core "$DECREASE" $RP $T $T
    n expect-revert rp-stale-cut ErrInvalidAmount contractor core "$DECREASE" $RP 1 0
    n send rp-top client core "$TOP_UP" $RP $T $T --events Transfer,EscrowDeposited,AmountAdjusted
    n check rp-grant core "contractorCanSettle(uint256)(bool)" $RP --equals true
    n expect-revert rp-stale-settle ErrInvalidAmount client core "$SETTLE" $RP $T
    n send rp-cut contractor core "$DECREASE" $RP $((2*T)) $T --events AmountAdjusted,BalanceCredited
    n check rp-no-grant core "contractorCanSettle(uint256)(bool)" $RP --equals false
    n send rp-withdraw client core "withdraw(address)" $TOKEN
    n send rp-top-again client core "$TOP_UP" $RP $T 1
    n send rp-ready contractor core "markReady(uint256)" $RP
    n send rp-dispute client core "raiseDispute(uint256)" $RP
    n send rp-collect contractor core "$SETTLE" $RP $((T+1)) --events BalanceCredited,Settled --expect Settled.actor=Contractor
    n check rp-terminal core "contractorCanSettle(uint256)(bool)" $RP --equals false
    n send rp-payout contractor core "withdraw(address)" $TOKEN
}

assignment_cases() {
    # #20: these are new-version transactions. The predecessor run keeps its own journey/ABI and receipts.
    n send op-open client core "$CREATE_ORDER" $ETH $ZERO 0 0 0 $ZERO 0 --events OrderCreated,ForfeitPolicySet
    OP1=$(oid)
    n send op-gift outsider core "$DEPOSIT" $OP1 $E --value $E --events EscrowDeposited --expect EscrowDeposited.from=outsider
    n check-order op-open-funded $OP1 client=$CLIENT contractor=$ZERO state=Initialized escrow=$E
    for role in client contractor outsider; do
        n expect-revert op-unassigned-accept-$role ErrUnauthorized $role core "acceptOrder(uint256)" $OP1
    done
    for role in contractor outsider gov; do
        n expect-revert op-unauthorized-$role ErrUnauthorized $role core "$SET_CONTRACTOR" $OP1 $CONTRACTOR
    done
    n expect-revert op-unknown ErrOrderNotFound client core "$SET_CONTRACTOR" 99999999 $CONTRACTOR
    n expect-revert op-self ErrSelfDealing client core "$SET_CONTRACTOR" $OP1 $CLIENT
    n balances op-before-choice
    n send op-choose-a client core "$SET_CONTRACTOR" $OP1 $CONTRACTOR --events ContractorSet --expect ContractorSet.previousContractor=$ZERO --expect ContractorSet.newContractor=contractor
    n check-order op-chosen-a $OP1 contractor=$CONTRACTOR escrow=$E state=Initialized
    n balances op-after-choice
    n send op-change-to-b client core "$SET_CONTRACTOR" $OP1 $OUTSIDER --events ContractorSet --expect ContractorSet.previousContractor=contractor --expect ContractorSet.newContractor=outsider
    n expect-revert op-a-cannot-accept ErrUnauthorized contractor core "acceptOrder(uint256)" $OP1
    n expect-revert op-a-cannot-cancel ErrUnauthorized contractor core "cancelOrder(uint256,uint256)" $OP1 $E
    n send op-b-accept outsider core "acceptOrder(uint256)" $OP1 --events Accepted
    n expect-revert op-change-after-accept ErrInvalidState client core "$SET_CONTRACTOR" $OP1 $CONTRACTOR
    n check-order op-b-fixed $OP1 contractor=$OUTSIDER escrow=$E state=Executing
    n send op-b-cancels outsider core "cancelOrder(uint256,uint256)" $OP1 $E --events BalanceCredited,Cancelled --expect BalanceCredited.to=client
    n check-order op-refunded-order $OP1 contractor=$OUTSIDER escrow=0 state=Cancelled
    n send op-client-refund client core "withdraw(address)" $ETH --events BalanceWithdrawn --expect BalanceWithdrawn.to=client
    n expect-revert op-change-after-cancel ErrInvalidState client core "$SET_CONTRACTOR" $OP1 $CONTRACTOR

    n send op-eth-open client core "$CREATE_AND_DEPOSIT" $ETH $ZERO 0 0 0 $ZERO 0 $E --value $E --events OrderCreated,EscrowDeposited,ForfeitPolicySet
    OP2=$(oid)
    n send op-policy-lock client core "$SET_FORFEIT_POLICY" $OP2 2 --events ForfeitPolicySet
    n send op-a-first client core "$SET_CONTRACTOR" $OP2 $CONTRACTOR --events ContractorSet
    n send op-clear client core "$SET_CONTRACTOR" $OP2 $ZERO --events ContractorSet
    n send op-same-zero client core "$SET_CONTRACTOR" $OP2 $ZERO --events ContractorSet
    n expect-revert op-cleared-a-cannot-accept ErrUnauthorized contractor core "acceptOrder(uint256)" $OP2
    n send op-b-between client core "$SET_CONTRACTOR" $OP2 $OUTSIDER --events ContractorSet
    n send op-a-returns client core "$SET_CONTRACTOR" $OP2 $CONTRACTOR --events ContractorSet
    n send op-same-a client core "$SET_CONTRACTOR" $OP2 $CONTRACTOR --events ContractorSet
    n check-order op-aba-fields $OP2 contractor=$CONTRACTOR escrow=$E forfeitPolicy=Lock state=Initialized
    n check op-no-grant core "contractorCanSettle(uint256)(bool)" $OP2 --equals false
    n send op-a-accept contractor core "acceptOrder(uint256)" $OP2 --events Accepted
    n expect-revert op-b-cannot-change-after-a-accept ErrInvalidState client core "$SET_CONTRACTOR" $OP2 $OUTSIDER
    n send op-a-ready contractor core "markReady(uint256)" $OP2 --events ReadyMarked
    n expect-revert op-change-reviewing ErrInvalidState client core "$SET_CONTRACTOR" $OP2 $OUTSIDER
    n send op-dispute client core "raiseDispute(uint256)" $OP2 --events DisputeRaised
    n expect-revert op-change-disputing ErrInvalidState client core "$SET_CONTRACTOR" $OP2 $OUTSIDER
    n send op-buyer-settles client core "$SETTLE" $OP2 $E --events BalanceCredited,Settled
    n expect-revert op-change-settled ErrInvalidState client core "$SET_CONTRACTOR" $OP2 $OUTSIDER
    n expect-revert op-change-forfeited ErrInvalidState client core "$SET_CONTRACTOR" $T4 $OUTSIDER
    n send op-a-withdraw contractor core "withdraw(address)" $ETH --events BalanceWithdrawn

    n send op-token-open client core "$CREATE_AND_DEPOSIT" $TOKEN $ZERO 0 0 0 $ZERO 0 $T --events OrderCreated,Transfer,EscrowDeposited,ForfeitPolicySet
    OP3=$(oid)
    n check-order op-token-pending $OP3 contractor=$ZERO tokenAddr=$TOKEN escrow=$T
    n send op-token-assign client core "$SET_CONTRACTOR" $OP3 $CONTRACTOR --events ContractorSet
    n send op-token-cancel client core "cancelOrder(uint256,uint256)" $OP3 $T --events BalanceCredited,Cancelled --expect BalanceCredited.to=client
    n send op-token-refund client core "withdraw(address)" $TOKEN --events Transfer,BalanceWithdrawn

    n send op-wallet-client-open outsider wallet "execute(address,uint256,bytes)" $CORE 0 "$(cast calldata "$CREATE_ORDER" $ETH $ZERO 0 0 0 $ZERO 0)" --events OrderCreated,ForfeitPolicySet --expect OrderCreated.client=wallet
    OP4=$(oid)
    n send op-wallet-client-gift outsider core "$DEPOSIT" $OP4 $E --value $E --events EscrowDeposited
    n send op-wallet-client-assign outsider wallet "execute(address,uint256,bytes)" $CORE 0 "$(cast calldata "$SET_CONTRACTOR" $OP4 $CONTRACTOR)" --events ContractorSet
    n check-order op-wallet-client-fields $OP4 client=$WALLET contractor=$CONTRACTOR escrow=$E
    n send op-wallet-client-cancel outsider wallet "execute(address,uint256,bytes)" $CORE 0 "$(cast calldata "cancelOrder(uint256,uint256)" $OP4 $E)" --events BalanceCredited,Cancelled --expect BalanceCredited.to=wallet
    n send op-wallet-client-refund outsider wallet "execute(address,uint256,bytes)" $CORE 0 "$(cast calldata "withdraw(address)" $ETH)" --events BalanceWithdrawn --expect BalanceWithdrawn.to=wallet

    n send op-wallet-seller-open client core "$CREATE_AND_DEPOSIT" $ETH $ZERO 0 0 0 $ZERO 0 $E --value $E --events OrderCreated,EscrowDeposited,ForfeitPolicySet
    OP5=$(oid)
    n send op-wallet-seller-assign client core "$SET_CONTRACTOR" $OP5 $WALLET --events ContractorSet
    n send op-wallet-seller-accept outsider wallet "execute(address,uint256,bytes)" $CORE 0 "$(cast calldata "acceptOrder(uint256)" $OP5)" --events Accepted
    n check-order op-wallet-seller-fixed $OP5 contractor=$WALLET state=Executing escrow=$E
    n send op-wallet-seller-approve client core "$SETTLE" $OP5 $E --events BalanceCredited,Settled
    n send op-wallet-seller-withdraw outsider wallet "execute(address,uint256,bytes)" $CORE 0 "$(cast calldata "withdraw(address)" $ETH)" --events BalanceWithdrawn --expect BalanceWithdrawn.to=wallet
    n balances op-final-balances
}

part_b() {
    # shellcheck disable=SC1090
    source "$VARS"
    ETA=$(first "$("$NESPV" call core2-pause-eta core2 "pauseEta()(uint256)")")
    NOW=$(now)
    if [ "$NESPV_NETWORK" != local ] && [ $((ETA - NOW)) -gt ${NESPV_MAX_WAIT:-1800} ]; then
        echo "part b can run once chain time reaches $ETA ($(date -d @"$ETA" '+%F %T %Z')); it is $NOW now" >&2
        exit 100
    fi
    n wait-until $ETA
    n send core2-execute-pause outsider core2 "executePause()" --events PauseExecuted
    n check core2-paused core2 "paused()(bool)" --equals true
    n expect-revert core2-create-while-paused ErrPaused client core2 "$CREATE_ORDER" $ETH $CONTRACTOR 0 0 0 $ZERO 0
    n expect-revert core2-deposit-while-paused ErrPaused client core2 "$DEPOSIT" $CORE2_ORDER $E --value $E
    # 受限暂停只拦新建与充值：既有待接单订单的买方仍可改罚没去向（不动资金）
    n send core2-set-policy-while-paused client core2 "$SET_FORFEIT_POLICY" $CORE2_ORDER 2 --events ForfeitPolicySet --expect ForfeitPolicySet.policy=2
    n send core2-set-contractor-while-paused client core2 "$SET_CONTRACTOR" $CORE2_ORDER $OUTSIDER --events ContractorSet
    n send core2-restore-contractor-while-paused client core2 "$SET_CONTRACTOR" $CORE2_ORDER $CONTRACTOR --events ContractorSet
    n check-order core2-assignment-unchanged-funds $CORE2_ORDER --to core2 contractor=$CONTRACTOR escrow=0 state=Initialized
    # 恢复：取消暂停同样走 1 天时间锁。只有现任治理能排期，到期前不能执行
    n expect-revert core2-outsider-schedules-unpause ErrUnauthorized outsider core2 "schedulePause(bool)" false
    n send core2-schedule-unpause newgov core2 "schedulePause(bool)" false --events PauseScheduled
    n expect-revert core2-execute-unpause-before-eta ErrTimelockNotReady outsider core2 "executePause()"
}

part_c() {
    # shellcheck disable=SC1090
    source "$VARS"
    ETA=$(first "$("$NESPV" call core2-unpause-eta core2 "pauseEta()(uint256)")")
    NOW=$(now)
    if [ "$ETA" = 0 ]; then
        echo "core2 has no scheduled pause change; run part b first" >&2
        exit 2
    fi
    if [ "$NESPV_NETWORK" != local ] && [ $((ETA - NOW)) -gt ${NESPV_MAX_WAIT:-1800} ]; then
        echo "part c can run once chain time reaches $ETA ($(date -d @"$ETA" '+%F %T %Z')); it is $NOW now" >&2
        exit 100
    fi
    n wait-until $ETA
    n send core2-execute-unpause outsider core2 "executePause()" --events PauseExecuted
    # 目标终态：core2 未暂停、没有待执行的排期、治理是 newgov；主合约 core 从未暂停、治理仍是 gov
    n check core2-unpaused core2 "paused()(bool)" --equals false
    n check core2-no-pending-eta core2 "pauseEta()(uint256)" --equals 0
    n check core2-no-pending-flag core2 "pendingPause()(bool)" --equals false
    n check core2-final-governance core2 "governance()(address)" --equals $NEWGOV
    n check core-never-paused core "paused()(bool)" --equals false
    n check core-final-governance core "governance()(address)" --equals $GOV
    # 恢复后充值重新可用；随后取消退款并提走，不在合约里留下这笔 ETH
    # check-order 只读主合约 core，core2 上的订单用事件参数核对：充值后托管为 E，取消时全额退回买方
    n send core2-deposit-after-unpause client core2 "$DEPOSIT" $CORE2_ORDER $E --value $E --events EscrowDeposited --expect EscrowDeposited.newEscrow=$E
    n send core2-client-cancel-after-unpause client core2 "cancelOrder(uint256,uint256)" $CORE2_ORDER $E --events BalanceCredited,Cancelled --expect BalanceCredited.amount=$E
    n send core2-client-withdraw-after-unpause client core2 "withdraw(address)" $ETH --events BalanceWithdrawn
}

case "$PART" in
    a) part_a ;;
    b) part_b ;;
    c) part_c ;;
    *) echo "usage: onchain-coverage.sh a|b|c" >&2; exit 2 ;;
esac
echo "onchain-coverage part $PART: $FAILS failed step(s)"
exit $FAILS
