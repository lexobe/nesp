// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {NESPCore} from "core/NESPCore.sol";
import {Order, OrderState, ForfeitPolicy} from "core/Types.sol";
import {MockERC20} from "mocks/MockERC20.sol";
import {AlwaysYesValidator} from "mocks/AlwaysYesValidator.sol";

/// @notice Shared deployment for the project-local verification skills.
///         Governance sets an always-yes fee validator so fee-bearing orders
///         can be created. Recipes that need the unset-validator path clear it.
abstract contract NESPHarness is Test {
    uint256 internal constant CLIENT_PK = 0xA11CE;
    uint256 internal constant CONTRACTOR_PK = 0xB0B;
    uint48 internal constant DUE = 100;
    uint48 internal constant REV = 80;
    uint48 internal constant DIS = 60;
    uint256 internal constant ONE = 1 ether;

    NESPCore internal core;
    MockERC20 internal token;
    address internal governance;
    address internal client;
    address internal contractor;
    address internal stranger;
    address internal feeTo;

    function setUp() public virtual {
        governance = makeAddr("governance");
        client = vm.addr(CLIENT_PK);
        contractor = vm.addr(CONTRACTOR_PK);
        stranger = makeAddr("stranger");
        feeTo = makeAddr("feeTo");
        vm.deal(client, 1000 ether);
        vm.deal(contractor, 1000 ether);
        vm.deal(stranger, 1000 ether);
        vm.deal(governance, 1000 ether);
        vm.deal(feeTo, 1000 ether);
        core = new NESPCore(governance);
        token = new MockERC20("NESP Test", "NEST");
        token.mint(client, 1000 ether);
        token.mint(contractor, 1000 ether);
        token.mint(stranger, 1000 ether);
        AlwaysYesValidator validator = new AlwaysYesValidator();
        vm.prank(governance);
        core.setFeeValidator(address(validator));
    }

    function _ethOrder() internal returns (uint256 id) {
        vm.prank(client);
        id = core.createOrder(address(0), contractor, DUE, REV, DIS, address(0), 0, ForfeitPolicy.Default);
    }

    function _ethOrderWithFee(uint16 bps) internal returns (uint256 id) {
        vm.prank(client);
        id = core.createOrder(address(0), contractor, DUE, REV, DIS, feeTo, bps, ForfeitPolicy.Default);
    }

    function _erc20Order() internal returns (uint256 id) {
        vm.prank(client);
        id = core.createOrder(address(token), contractor, DUE, REV, DIS, address(0), 0, ForfeitPolicy.Default);
    }

    function _depositEth(uint256 id, uint256 amount) internal {
        vm.prank(client);
        core.depositEscrow{value: amount}(id, amount);
    }

    function _depositErc20(uint256 id, uint256 amount) internal {
        vm.startPrank(client);
        token.approve(address(core), amount);
        core.depositEscrow(id, amount);
        vm.stopPrank();
    }

    function _accept(uint256 id) internal {
        vm.prank(contractor);
        core.acceptOrder(id);
    }

    function _ready(uint256 id) internal {
        vm.prank(contractor);
        core.markReady(id);
    }

    function _dispute(uint256 id) internal {
        vm.prank(client);
        core.raiseDispute(id);
    }

    function _toExecuting(uint256 id) internal {
        _accept(id);
    }

    function _toReviewing(uint256 id) internal {
        _accept(id);
        _ready(id);
    }

    function _toDisputing(uint256 id) internal {
        _accept(id);
        _dispute(id);
    }

    function _sign(
        uint256 pk,
        uint256 orderId,
        address tokenAddr,
        uint256 amount,
        address proposer,
        address acceptor,
        uint256 nonce,
        uint256 deadline
    ) internal view returns (bytes memory) {
        bytes32 structHash = keccak256(
            abi.encode(
                core.SETTLEMENT_TYPEHASH(), orderId, tokenAddr, amount, proposer, acceptor, nonce, deadline
            )
        );
        bytes32 digest = keccak256(abi.encodePacked("\x19\x01", core.DOMAIN_SEPARATOR(), structHash));
        (uint8 v, bytes32 r, bytes32 s) = vm.sign(pk, digest);
        return abi.encodePacked(r, s, v);
    }

    function _settleSigned(uint256 id, address tokenAddr, uint256 amount) internal {
        uint256 nonce = core.nonces(id, client);
        uint256 deadline = block.timestamp + 1000;
        bytes memory clientSig = _sign(CLIENT_PK, id, tokenAddr, amount, client, contractor, nonce, deadline);
        bytes memory contractorSig = _sign(CONTRACTOR_PK, id, tokenAddr, amount, client, contractor, nonce, deadline);
        vm.prank(stranger);
        core.settleWithSigs(id, amount, client, contractor, nonce, deadline, clientSig, contractorSig);
    }

    function _users() internal view returns (address[] memory users) {
        users = new address[](4);
        users[0] = client;
        users[1] = contractor;
        users[2] = stranger;
        users[3] = feeTo;
    }

    function _accounted(address tokenAddr, uint256[] memory ids) internal view returns (uint256 sum) {
        for (uint256 i; i < ids.length; i++) {
            Order memory order = core.getOrder(ids[i]);
            if (order.client == address(0) || order.tokenAddr != tokenAddr) continue;
            if (
                order.state == OrderState.Initialized || order.state == OrderState.Executing
                    || order.state == OrderState.Reviewing || order.state == OrderState.Disputing
            ) {
                sum += order.escrow;
            }
        }
        address[] memory users = _users();
        for (uint256 i; i < users.length; i++) {
            sum += core.withdrawableOf(tokenAddr, users[i]);
        }
        sum += core.donationBalance(tokenAddr);
        sum += core.lockedForfeitBalance(tokenAddr); // issue #8: forfeits of Lock orders stay in the contract
    }

    function _holdings(address tokenAddr) internal view returns (uint256) {
        if (tokenAddr == address(0)) return address(core).balance;
        return token.balanceOf(address(core));
    }
}
