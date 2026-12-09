// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {BaseTest} from "./BaseTest.t.sol";

abstract contract SigTestBase is BaseTest {
    struct Settlement {
        uint256 orderId;
        uint256 amountToSeller;
        address proposer;
        address acceptor;
        uint256 nonce;
        uint256 deadline;
        bytes proposerSig;
        bytes acceptorSig;
    }

    function _digest(
        uint256 orderId,
        uint256 amountToSeller,
        address proposer,
        address acceptor,
        uint256 nonce,
        uint256 deadline
    ) internal view returns (bytes32) {
        bytes32 structHash = keccak256(
            abi.encode(
                core.SETTLEMENT_TYPEHASH(),
                orderId,
                core.getOrder(orderId).tokenAddr,
                amountToSeller,
                proposer,
                acceptor,
                nonce,
                deadline
            )
        );
        return keccak256(abi.encodePacked("\x19\x01", core.DOMAIN_SEPARATOR(), structHash));
    }

    function _sign(uint256 pk, bytes32 digest) internal pure returns (bytes memory) {
        (uint8 v, bytes32 r, bytes32 s) = vm.sign(pk, digest);
        return abi.encodePacked(r, s, v);
    }

    function _settlement(
        uint256 orderId,
        uint256 amountToSeller,
        address proposer,
        uint256 proposerPk,
        address acceptor,
        uint256 acceptorPk,
        uint256 deadline
    ) internal view returns (Settlement memory s) {
        s.orderId = orderId;
        s.amountToSeller = amountToSeller;
        s.proposer = proposer;
        s.acceptor = acceptor;
        s.nonce = core.nonces(orderId, proposer);
        s.deadline = deadline;
        bytes32 d = _digest(orderId, amountToSeller, proposer, acceptor, s.nonce, deadline);
        s.proposerSig = _sign(proposerPk, d);
        s.acceptorSig = _sign(acceptorPk, d);
    }

    /// @dev The only external call is settleWithSigs, so a preceding vm.expectRevert applies to it.
    function _submit(Settlement memory s) internal {
        core.settleWithSigs(
            s.orderId, s.amountToSeller, s.proposer, s.acceptor, s.nonce, s.deadline, s.proposerSig, s.acceptorSig
        );
    }
}
