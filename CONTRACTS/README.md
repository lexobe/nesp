<!-- 依据 SPEC/zh/spec-full.md §§3、4、7、10，#25 工作树，基线 #24。 -->
# NESP 合约入口

生产接口以 [NESPCore](core/NESPCore.sol) 的编译 ABI 为准。结构和枚举见 [Types](core/Types.sol)，事件见 [INESPEvents](interfaces/INESPEvents.sol)。根目录 NESP.sol 与 interfaces/INESP.sol 是历史占位文件。

```sh
forge inspect --offline NESPCore abi
forge inspect --offline NESPCore methods
```

按[权限表](../SPEC/commons/permissions-25.md)及[守卫](../SPEC/zh/spec-full.md)选择完整函数签名。两参 `depositEscrow` 限接单前。接单后三参版本仅供买方实补，卖方随即可在窗口内收取全部新托管额。卖方降价退差，降零转 Cancelled。所有普通取消均核额，卖方在有效争议期也可调用 `cancelOrder(uint256,uint256)`。买方只可在验收期内争议。争议期间买方可直接按当前金额付款。

索引按链、地址和版本区分。取消时按 Refund 入账，Cancelled.refund 只供核对。零额取消没有退款分录。加价时仅按 `EscrowDeposited` 记一次入金。旧双签源码、测试和事件解释保留在 `7b1eb5b`。见[双语示例](../EXAMPLES/README.md)及[旧版 #24 本地验收](../TESTS/onchain/results/issue24-local/README.md)。
