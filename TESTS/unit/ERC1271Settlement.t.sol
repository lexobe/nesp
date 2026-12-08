// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {SigTestBase} from "../SigTestBase.sol";
import {NESPCore} from "../../CONTRACTS/core/NESPCore.sol";
import {OrderState, ForfeitPolicy} from "../../CONTRACTS/core/Types.sol";
import {MockERC1271Wallet} from "../../CONTRACTS/mocks/MockERC1271Wallet.sol";

contract StateChangingWallet {
    uint256 public calls;

    function isValidSignature(bytes32, bytes calldata) external returns (bytes4) {
        calls += 1;
        return 0x1626ba7e;
    }
}

contract NoERC1271 {}

contract ERC1271SettlementTest is SigTestBase {
    /// @notice 测试钱包只听 owner 的：别人不能改模式，也不能借它发交易
    function test_WalletMock_OnlyOwnerControls() public {
        vm.startPrank(seller);
        vm.expectRevert(bytes("wallet: not owner"));
        clientWallet.setMode(MockERC1271Wallet.Mode.Reject);
        vm.expectRevert(bytes("wallet: not owner"));
        clientWallet.execute(address(core), 0, "");
        vm.stopPrank();
        assertEq(uint8(clientWallet.mode()), uint8(MockERC1271Wallet.Mode.Valid));
    }

    /// @notice 钱包代发的调用失败时，原样抛出目标合约的回滚数据
    function test_WalletMock_ExecuteBubblesRevert() public {
        bytes memory call = abi.encodeCall(
            NESPCore.createOrder, (address(0), address(0), uint48(0), uint48(0), uint48(0), address(0), uint16(0), ForfeitPolicy.Default)
        );
        vm.prank(buyer);
        vm.expectRevert(NESPCore.ErrZeroAddress.selector);
        clientWallet.execute(address(core), 0, call);
    }

    uint256 internal constant SECP256K1_N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141;

    uint256 internal buyerPk = 0xA11CE;
    uint256 internal sellerPk = 0xB0B;
    uint256 internal strangerPk = 0xBAD;
    address internal buyer;
    address internal seller;
    MockERC1271Wallet internal clientWallet;

    function setUp() public override {
        super.setUp();
        buyer = vm.addr(buyerPk);
        seller = vm.addr(sellerPk);
        clientWallet = new MockERC1271Wallet(buyer);
        vm.deal(buyer, INITIAL_BALANCE);
        vm.deal(seller, INITIAL_BALANCE);
        vm.label(buyer, "Buyer");
        vm.label(seller, "Seller");
        vm.label(address(clientWallet), "ClientWallet");
    }

    function _disputed(address clientAddr, address contractorAddr, address tokenAddr, address feeRecipient, uint16 feeBps)
        internal
        returns (uint256 orderId)
    {
        // Issue #9: the client creates and funds the order from its own wallet, an EOA or the ERC-1271 wallet.
        uint256 value = tokenAddr == address(0) ? ESCROW_AMOUNT : 0;
        if (tokenAddr == address(0)) {
            vm.deal(clientAddr, clientAddr.balance + ESCROW_AMOUNT);
        } else {
            token.mint(clientAddr, ESCROW_AMOUNT);
            _callAs(clientAddr, tokenAddr, 0, abi.encodeCall(token.approve, (address(core), ESCROW_AMOUNT)));
        }
        bytes memory ret = _callAs(
            clientAddr,
            address(core),
            value,
            abi.encodeCall(
                core.createAndDeposit,
                (tokenAddr, contractorAddr, DUE_SEC, REV_SEC, DIS_SEC, feeRecipient, feeBps, ForfeitPolicy.Default, ESCROW_AMOUNT)
            )
        );
        orderId = abi.decode(ret, (uint256));
        assertEq(core.getOrder(orderId).client, clientAddr, "client is the calling wallet");
        vm.startPrank(contractorAddr);
        core.acceptOrder(orderId);
        core.markReady(orderId);
        core.raiseDispute(orderId);
        vm.stopPrank();
    }

    /// Calls `target` from `from`: the ERC-1271 wallet through its owner's execute, anyone else directly.
    function _callAs(address from, address target, uint256 value, bytes memory data) internal returns (bytes memory ret) {
        if (from == address(clientWallet)) {
            vm.prank(buyer, buyer);
            return clientWallet.execute(target, value, data);
        }
        bool ok;
        vm.prank(from, from);
        (ok, ret) = target.call{value: value}(data);
        if (!ok) {
            assembly ("memory-safe") {
                revert(add(ret, 0x20), mload(ret))
            }
        }
    }

    function _walletOrder() internal returns (uint256) {
        return _disputed(address(clientWallet), seller, address(0), address(0), 0);
    }

    function _later() internal view returns (uint256) {
        return block.timestamp + 1 hours;
    }

    function _assertStillDisputing(uint256 orderId, address proposer) internal view {
        assertEq(uint256(core.getOrder(orderId).state), uint256(OrderState.Disputing), "state changed");
        assertEq(core.getOrder(orderId).escrow, ESCROW_AMOUNT, "escrow changed");
        assertEq(core.nonces(orderId, proposer), 0, "nonce consumed");
    }

    function test_ClientWallet_Proposes_ETH() public {
        uint256 id = _walletOrder();
        uint256 a = 6 ether;
        Settlement memory s = _settlement(id, a, address(clientWallet), buyerPk, seller, sellerPk, _later());

        vm.prank(thirdParty);
        _submit(s);

        assertEq(uint256(core.getOrder(id).state), uint256(OrderState.Settled));
        assertEq(core.withdrawableOf(address(0), address(clientWallet)), ESCROW_AMOUNT - a, "clientWallet refund");
        assertEq(core.withdrawableOf(address(0), seller), a, "contractor payout");
        assertEq(core.withdrawableOf(address(0), thirdParty), 0, "submitter credited");
        assertEq(core.nonces(id, address(clientWallet)), 1, "clientWallet nonce not consumed");

        uint256 before = address(clientWallet).balance;
        vm.prank(buyer);
        clientWallet.execute(address(core), 0, abi.encodeCall(core.withdraw, (address(0))));
        assertEq(address(clientWallet).balance - before, ESCROW_AMOUNT - a, "clientWallet withdraw");
    }

    function test_ClientWallet_Accepts_ERC20_WithFee() public {
        uint256 id = _disputed(address(clientWallet), seller, address(token), provider, uint16(FEE_BPS));
        uint256 a = 4 ether;
        uint256 fee = (a * FEE_BPS) / 10_000;
        Settlement memory s = _settlement(id, a, seller, sellerPk, address(clientWallet), buyerPk, _later());

        _submit(s);

        assertEq(core.withdrawableOf(address(token), seller), a - fee, "payout");
        assertEq(core.withdrawableOf(address(token), provider), fee, "fee");
        assertEq(core.withdrawableOf(address(token), address(clientWallet)), ESCROW_AMOUNT - a, "refund");
        assertEq(core.nonces(id, seller), 1, "proposer nonce");
        assertEq(core.nonces(id, address(clientWallet)), 0, "acceptor nonce untouched");
    }

    function test_ContractorWallet_ActsThroughExecute() public {
        MockERC1271Wallet cw = new MockERC1271Wallet(seller);
        vm.prank(buyer);
        uint256 id = core.createAndDeposit{value: ESCROW_AMOUNT}(
            address(0), address(cw), DUE_SEC, REV_SEC, DIS_SEC, address(0), 0, ForfeitPolicy.Default, ESCROW_AMOUNT
        );
        vm.startPrank(seller);
        cw.execute(address(core), 0, abi.encodeCall(core.acceptOrder, (id)));
        cw.execute(address(core), 0, abi.encodeCall(core.markReady, (id)));
        vm.stopPrank();
        vm.prank(buyer);
        core.raiseDispute(id);

        uint256 a = 7 ether;
        Settlement memory s = _settlement(id, a, address(cw), sellerPk, buyer, buyerPk, _later());
        _submit(s);

        assertEq(core.withdrawableOf(address(0), address(cw)), a, "clientWallet payout");
        assertEq(core.withdrawableOf(address(0), buyer), ESCROW_AMOUNT - a, "client refund");

        uint256 before = address(cw).balance;
        vm.prank(seller);
        cw.execute(address(core), 0, abi.encodeCall(core.withdraw, (address(0))));
        assertEq(address(cw).balance - before, a, "clientWallet withdraw");
    }

    function test_BothPartiesWallets_ERC20_WithFee() public {
        MockERC1271Wallet cw = new MockERC1271Wallet(seller);
        uint256 id = _disputed(address(clientWallet), address(cw), address(token), provider, uint16(FEE_BPS));
        uint256 a = 9 ether;
        Settlement memory s = _settlement(id, a, address(clientWallet), buyerPk, address(cw), sellerPk, _later());

        _submit(s);

        uint256 total = core.withdrawableOf(address(token), address(cw))
            + core.withdrawableOf(address(token), provider) + core.withdrawableOf(address(token), address(clientWallet));
        assertEq(total, ESCROW_AMOUNT, "conservation");
        assertEq(core.withdrawableOf(address(token), provider), (a * FEE_BPS) / 10_000, "fee");
    }

    function testFuzz_ClientWallet_Conservation(uint256 a, bool walletProposes) public {
        a = bound(a, 0, ESCROW_AMOUNT);
        uint256 id = _walletOrder();
        Settlement memory s = walletProposes
            ? _settlement(id, a, address(clientWallet), buyerPk, seller, sellerPk, _later())
            : _settlement(id, a, seller, sellerPk, address(clientWallet), buyerPk, _later());

        _submit(s);

        assertEq(core.withdrawableOf(address(0), seller), a, "payout");
        assertEq(core.withdrawableOf(address(0), address(clientWallet)), ESCROW_AMOUNT - a, "refund");
        assertEq(core.getOrder(id).escrow, 0, "escrow cleared");
    }

    function test_RevertWhen_WalletSignatureFromNonOwner() public {
        uint256 id = _walletOrder();
        Settlement memory s = _settlement(id, 5 ether, address(clientWallet), strangerPk, seller, sellerPk, _later());

        vm.expectRevert(NESPCore.ErrBadSig.selector);
        _submit(s);
        _assertStillDisputing(id, address(clientWallet));
    }

    function test_WalletRevocation_CheckedAtSubmission() public {
        uint256 id = _walletOrder();
        Settlement memory s = _settlement(id, 5 ether, seller, sellerPk, address(clientWallet), buyerPk, _later());

        vm.prank(buyer);
        clientWallet.setMode(MockERC1271Wallet.Mode.Reject);
        vm.expectRevert(NESPCore.ErrBadSig.selector);
        _submit(s);
        _assertStillDisputing(id, seller);

        vm.prank(buyer);
        clientWallet.setMode(MockERC1271Wallet.Mode.Valid);
        _submit(s);
        assertEq(uint256(core.getOrder(id).state), uint256(OrderState.Settled));
    }

    function test_RevertWhen_WalletReverts() public {
        uint256 id = _walletOrder();
        Settlement memory s = _settlement(id, 5 ether, address(clientWallet), buyerPk, seller, sellerPk, _later());
        vm.prank(buyer);
        clientWallet.setMode(MockERC1271Wallet.Mode.Revert);

        vm.expectRevert(NESPCore.ErrBadSig.selector);
        _submit(s);
        _assertStillDisputing(id, address(clientWallet));
    }

    function test_RevertWhen_WalletReturnsShortData() public {
        uint256 id = _walletOrder();
        Settlement memory s = _settlement(id, 5 ether, address(clientWallet), buyerPk, seller, sellerPk, _later());
        vm.prank(buyer);
        clientWallet.setMode(MockERC1271Wallet.Mode.ShortReturn);

        vm.expectRevert(NESPCore.ErrBadSig.selector);
        _submit(s);
        _assertStillDisputing(id, address(clientWallet));
    }

    function test_RevertWhen_ValidatorWritesState() public {
        StateChangingWallet sw = new StateChangingWallet();
        uint256 id = _disputed(address(sw), seller, address(0), address(0), 0);
        Settlement memory s = _settlement(id, 5 ether, address(sw), buyerPk, seller, sellerPk, _later());

        vm.expectRevert(NESPCore.ErrBadSig.selector);
        _submit(s);
        assertEq(sw.calls(), 0, "validator state written");
        _assertStillDisputing(id, address(sw));
    }

    function test_RevertWhen_SignerContractLacksERC1271() public {
        NoERC1271 plain = new NoERC1271();
        uint256 id = _disputed(address(plain), seller, address(0), address(0), 0);
        Settlement memory s = _settlement(id, 5 ether, address(plain), buyerPk, seller, sellerPk, _later());

        vm.expectRevert(NESPCore.ErrBadSig.selector);
        _submit(s);
    }

    function test_SignerWithCode_NoECDSAFallback() public {
        uint256 id = _disputed(buyer, seller, address(0), address(0), 0);
        Settlement memory s = _settlement(id, 5 ether, buyer, buyerPk, seller, sellerPk, _later());

        vm.etch(buyer, address(new NoERC1271()).code);
        vm.expectRevert(NESPCore.ErrBadSig.selector);
        _submit(s);

        vm.etch(buyer, "");
        _submit(s);
        assertEq(uint256(core.getOrder(id).state), uint256(OrderState.Settled));
    }

    function test_RevertWhen_WalletSignatureReplayedOnAnotherOrder() public {
        uint256 id1 = _walletOrder();
        uint256 id2 = _walletOrder();
        Settlement memory s = _settlement(id1, 5 ether, address(clientWallet), buyerPk, seller, sellerPk, _later());
        s.orderId = id2;

        vm.expectRevert(NESPCore.ErrBadSig.selector);
        _submit(s);
        _assertStillDisputing(id2, address(clientWallet));
    }

    function test_RevertWhen_WalletNonceMismatch() public {
        uint256 id = _walletOrder();
        Settlement memory s = _settlement(id, 5 ether, address(clientWallet), buyerPk, seller, sellerPk, _later());
        s.nonce = 1;

        vm.expectRevert(NESPCore.ErrReplay.selector);
        _submit(s);
    }

    function test_RevertWhen_OutsiderActsAsParty() public {
        uint256 id = _walletOrder();
        Settlement memory s = _settlement(id, 5 ether, thirdParty, strangerPk, address(clientWallet), buyerPk, _later());

        vm.expectRevert(NESPCore.ErrUnauthorized.selector);
        _submit(s);
    }

    function test_RevertWhen_WalletSettlesAtDisputeExpiry() public {
        uint256 id = _walletOrder();
        vm.warp(core.getOrder(id).disputeStart + DIS_SEC);
        Settlement memory s =
            _settlement(id, 5 ether, address(clientWallet), buyerPk, seller, sellerPk, block.timestamp + 30 days);

        vm.expectRevert(NESPCore.ErrExpired.selector);
        _submit(s);
    }

    function test_EOA_MalleableSignatureRejected() public {
        uint256 id = _disputed(buyer, seller, address(0), address(0), 0);
        uint256 a = 5 ether;
        uint256 deadline = _later();
        Settlement memory s = _settlement(id, a, buyer, buyerPk, seller, sellerPk, deadline);

        bytes32 d = _digest(id, a, buyer, seller, 0, deadline);
        (uint8 v, bytes32 r, bytes32 sv) = vm.sign(buyerPk, d);
        s.proposerSig = abi.encodePacked(r, bytes32(SECP256K1_N - uint256(sv)), v == 27 ? uint8(28) : uint8(27));

        vm.expectRevert(NESPCore.ErrBadSig.selector);
        _submit(s);

        s.proposerSig = abi.encodePacked(r, sv, v);
        _submit(s);
        assertEq(uint256(core.getOrder(id).state), uint256(OrderState.Settled));
    }
}
