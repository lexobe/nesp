// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {IFeeValidator} from "../../CONTRACTS/interfaces/IFeeValidator.sol";
import {MockERC20} from "../../CONTRACTS/mocks/MockERC20.sol";

// 单元测试和测试链验收流程共用的测试合约。都只用于测试，不能用于生产。

/// 拒绝一切手续费配置的校验器
contract RejectAllValidator is IFeeValidator {
    function validate(address, uint16) external pure returns (bool) {
        return false;
    }
}

/// 能代发调用、但收不了 ETH 的合约账户（没有 receive/fallback）。调用失败时原样抛出回滚数据
contract EthRejectingCaller {
    function exec(address target, bytes calldata data) external returns (bytes memory ret) {
        bool ok;
        (ok, ret) = target.call(data);
        if (!ok) {
            assembly ("memory-safe") {
                revert(add(ret, 0x20), mload(ret))
            }
        }
    }
}

/// 转入 core 时少到账 1%，或从 core 转出时额外扣 core 1%
contract SkimToken is MockERC20 {
    address public core;
    bool public skimIn;
    bool public extraOut;

    constructor() MockERC20("Skim", "SKM") {}

    function configure(address core_, bool skimIn_, bool extraOut_) external {
        core = core_;
        skimIn = skimIn_;
        extraOut = extraOut_;
    }

    function _update(address from, address to, uint256 value) internal override {
        uint256 cut = value / 100;
        if (skimIn && to == core && from != address(0)) {
            super._update(from, address(0xdead), cut);
            super._update(from, to, value - cut);
            return;
        }
        if (extraOut && from == core) super._update(from, address(0xdead), cut);
        super._update(from, to, value);
    }
}

/// 在 transferFrom 回调里逐个重入给定的调用，把每次的回滚数据记下来，不让外层调用失败
contract ReentryProbeToken is MockERC20 {
    address public core;
    bytes[] internal calls;
    bytes[] public errors;
    uint256 public succeeded;

    constructor() MockERC20("Probe", "PRB") {}

    function arm(address core_, bytes[] calldata calls_) external {
        core = core_;
        for (uint256 i = 0; i < calls_.length; i++) calls.push(calls_[i]);
    }

    function errorCount() external view returns (uint256) {
        return errors.length;
    }

    function transferFrom(address from, address to, uint256 value) public override returns (bool) {
        for (uint256 i = 0; i < calls.length; i++) {
            (bool ok, bytes memory err) = core.call(calls[i]);
            if (ok) succeeded++;
            else errors.push(err);
        }
        delete calls;
        return super.transferFrom(from, to, value);
    }
}
