// SPDX-License-Identifier: Apache-2.0
pragma solidity ^0.8.24;

import "forge-std/Test.sol";
import "../src/NodeRegistry.sol";
import "../src/ProofOfContribution.sol";

contract ProofOfContributionTest is Test {
    NodeRegistry registry;
    ProofOfContribution poc;
    address owner = address(0xBEEF);

    function setUp() public {
        registry = new NodeRegistry();
        poc = new ProofOfContribution(address(registry));
    }

    function test_register_and_submit_proof() public {
        vm.prank(owner);
        registry.register("QmTestPeer", "/ip4/127.0.0.1/tcp/4001");

        bytes32 indexHash = keccak256("test_index");
        vm.deal(owner, 1 ether);
        vm.prank(owner);
        poc.submitProof{value: 0.1 ether}("QmTestPeer", indexHash, 100);

        uint256 epoch = poc.currentEpoch();
        bytes32 nodeId = keccak256(bytes("QmTestPeer"));
        (,, uint256 coverage,,,) = poc.proofs(epoch, nodeId);
        assertEq(coverage, 100);
    }

    function test_double_submit_reverts() public {
        vm.startPrank(owner);
        registry.register("QmDuplicate", "/ip4/127.0.0.1/tcp/4002");
        poc.submitProof("QmDuplicate", keccak256("a"), 10);
        vm.expectRevert("proof already submitted this epoch");
        poc.submitProof("QmDuplicate", keccak256("b"), 20);
        vm.stopPrank();
    }

    function test_slash_on_invalid_proof() public {
        vm.startPrank(owner);
        registry.register("QmBadNode", "/ip4/127.0.0.1/tcp/4003");
        poc.submitProof("QmBadNode", keccak256("fake"), 999);
        vm.stopPrank();

        uint256 epoch = poc.currentEpoch();
        bytes32 nodeId = keccak256(bytes("QmBadNode"));
        poc.verifyProof(epoch, nodeId, false);

        (,,,, bool verified, bool slashed) = poc.proofs(epoch, nodeId);
        assertTrue(verified);
        assertTrue(slashed);
    }

    function test_reward_claim_flow() public {
        address nodeOwner = address(0xCAFE);
        vm.deal(nodeOwner, 2 ether);

        vm.startPrank(nodeOwner);
        registry.register("QmGoodNode", "/ip4/127.0.0.1/tcp/4004");
        poc.submitProof{value: 1 ether}("QmGoodNode", keccak256("valid"), 50);
        vm.stopPrank();

        uint256 epoch = poc.currentEpoch();
        bytes32 nodeId = keccak256(bytes("QmGoodNode"));

        poc.verifyProof(epoch, nodeId, true);
        poc.distributeRewards(epoch);

        uint256 before = nodeOwner.balance;
        vm.prank(nodeOwner);
        poc.claimReward(epoch, "QmGoodNode");
        uint256 after_ = nodeOwner.balance;

        // Node should receive the full reward pool (it's the only contributor)
        assertEq(after_ - before, 1 ether);
    }

    function test_unregistered_node_cannot_submit() public {
        vm.expectRevert("node not registered");
        poc.submitProof("QmGhost", keccak256("x"), 1);
    }
}
