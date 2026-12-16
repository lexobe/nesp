// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {BaseTest} from "../BaseTest.t.sol";
import {NESPCore} from "../../CONTRACTS/core/NESPCore.sol";
import {OrderState, ForfeitPolicy} from "../../CONTRACTS/core/Types.sol";
import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";

contract FeeOnExitToken is ERC20 {
    address public immutable core;

    constructor(address core_) ERC20("FeeOnExit", "FOE") {
        core = core_;
    }

    function mint(address to, uint256 amount) external {
        _mint(to, amount);
    }

    function transfer(address to, uint256 amount) public override returns (bool) {
        if (msg.sender == core) _burn(msg.sender, 1);
        return super.transfer(to, amount);
    }
}

contract DisputeExpiryTest is BaseTest {
    address internal buyer;
    address internal seller;
    address internal treasury;

    function setUp() public override {
        super.setUp();
        buyer = client;
        seller = contractor;
        vm.deal(buyer, INITIAL_BALANCE);
        token.mint(buyer, INITIAL_BALANCE);
        treasury = makeAddr("treasury");
        vm.label(buyer, "Buyer");
        vm.label(seller, "Seller");
    }

    function _disputed(address tokenAddr) internal returns (uint256 orderId) {
        uint256 value = tokenAddr == address(0) ? ESCROW_AMOUNT : 0;
        // Issue #9: the buyer creates and funds the order from its own wallet.
        if (tokenAddr != address(0)) {
            vm.prank(buyer);
            IERC20(tokenAddr).approve(address(core), ESCROW_AMOUNT);
        }
        vm.prank(buyer);
        orderId = core.createAndDeposit{value: value}(
            tokenAddr, seller, DUE_SEC, REV_SEC, DIS_SEC, address(0), 0, ESCROW_AMOUNT
        );
        vm.startPrank(seller);
        core.acceptOrder(orderId);
        core.markReady(orderId);
        vm.stopPrank();
        vm.prank(buyer);
        core.raiseDispute(orderId);
    }

    function _expiry(uint256 orderId) internal view returns (uint256) {
        return core.getOrder(orderId).disputeStart + core.getOrder(orderId).disSec;
    }

    function _forfeited(address tokenAddr) internal returns (uint256 orderId) {
        orderId = _disputed(tokenAddr);
        vm.warp(_expiry(orderId));
        vm.prank(thirdParty);
        core.timeoutForfeit(orderId);
    }

    function test_AcceptOneSecondBeforeExpiry() public {
        uint256 id = _disputed(address(0));
        vm.warp(_expiry(id) - 1);
        vm.prank(seller);
        core.decreaseAmount(id, ESCROW_AMOUNT, 5 ether);
        vm.prank(buyer);
        core.settle(id, 5 ether);
        assertEq(uint256(core.getOrder(id).state), uint256(OrderState.Settled));
        assertEq(core.donationBalance(address(0)), 0);
    }

    function testFuzz_ExpiredDisputeRejectsBothDirections(uint256 delay, uint256 a, bool buyerProposes) public {
        uint256 id = _disputed(address(0));
        vm.warp(_expiry(id) + bound(delay, 0, 365 days));
        a = bound(a, 1, ESCROW_AMOUNT);
        vm.expectRevert(NESPCore.ErrExpired.selector);
        if (buyerProposes) {
            vm.prank(buyer);
            core.depositEscrow{value: a}(id, ESCROW_AMOUNT, a);
        } else {
            vm.prank(seller);
            core.decreaseAmount(id, ESCROW_AMOUNT, ESCROW_AMOUNT - a);
        }
        core.timeoutForfeit(id);
        assertEq(core.donationBalance(address(0)), ESCROW_AMOUNT);
        assertEq(core.withdrawableOf(address(0), buyer), 0);
        assertEq(core.withdrawableOf(address(0), seller), 0);
    }

    function test_AfterExpiry_OnlyGovernanceCanTakeEscrow() public {
        uint256 id = _forfeited(address(0));
        assertEq(core.donationBalance(address(0)), ESCROW_AMOUNT);

        vm.expectRevert(NESPCore.ErrInvalidState.selector);
        core.settle(id, 5 ether);

        address[3] memory others = [buyer, seller, thirdParty];
        for (uint256 i = 0; i < others.length; i++) {
            assertEq(core.withdrawableOf(address(0), others[i]), 0, "credited");
            vm.prank(others[i]);
            vm.expectRevert(NESPCore.ErrZeroAmount.selector);
            core.withdraw(address(0));
            vm.prank(others[i]);
            vm.expectRevert(NESPCore.ErrUnauthorized.selector);
            core.withdrawDonation(address(0), others[i], ESCROW_AMOUNT);
        }

        vm.prank(governance);
        core.withdrawDonation(address(0), treasury, ESCROW_AMOUNT);
        assertEq(treasury.balance, ESCROW_AMOUNT, "treasury");
        assertEq(core.donationBalance(address(0)), 0, "pool");
    }

    function testFuzz_WithdrawForfeit_RevertWhen_NotGovernance(address caller, uint256 amount) public {
        vm.assume(caller != governance);
        _forfeited(address(0));
        amount = bound(amount, 1, ESCROW_AMOUNT);

        vm.prank(caller);
        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        core.withdrawDonation(address(0), caller, amount);
        assertEq(core.donationBalance(address(0)), ESCROW_AMOUNT);
    }

    function test_WithdrawForfeit_ERC20_DebitsExactAmount() public {
        _forfeited(address(token));
        uint256 before = token.balanceOf(address(core));

        vm.prank(governance);
        core.withdrawDonation(address(token), treasury, ESCROW_AMOUNT);

        assertEq(before - token.balanceOf(address(core)), ESCROW_AMOUNT, "core debit");
        assertEq(token.balanceOf(treasury), ESCROW_AMOUNT, "treasury");
        assertEq(core.donationBalance(address(token)), 0, "pool");
    }

    function _depositUnrelatedEscrow(address tokenAddr) internal {
        vm.startPrank(buyer);
        IERC20(tokenAddr).approve(address(core), ESCROW_AMOUNT);
        core.createAndDeposit(tokenAddr, seller, DUE_SEC, REV_SEC, DIS_SEC, address(0), 0, ESCROW_AMOUNT);
        vm.stopPrank();
    }

    function test_WithdrawForfeit_RevertWhen_TokenDebitsMoreThanAmount() public {
        FeeOnExitToken foe = new FeeOnExitToken(address(core));
        foe.mint(buyer, INITIAL_BALANCE);
        _forfeited(address(foe));
        _depositUnrelatedEscrow(address(foe));
        uint256 coreBefore = foe.balanceOf(address(core));

        vm.prank(governance);
        vm.expectRevert(bytes("Fee-on-transfer not supported"));
        core.withdrawDonation(address(foe), treasury, ESCROW_AMOUNT);

        assertEq(core.donationBalance(address(foe)), ESCROW_AMOUNT, "pool debited");
        assertEq(foe.balanceOf(address(core)), coreBefore, "core balance moved");
        assertEq(foe.balanceOf(treasury), 0, "treasury paid");
    }
}
