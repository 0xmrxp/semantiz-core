// SPDX-License-Identifier: Apache-2.0
pragma solidity ^0.8.24;

import "./NodeRegistry.sol";

/// @title ProofOfContribution
/// @notice Epoch-based proof submission and reward distribution for semantiz nodes.
///         Each epoch is one day. Nodes submit a merkle root of their indexed CIDs
///         plus a coverage count. A validator verifies the proof off-chain and calls
///         verifyProof(). Rewards are distributed proportionally to coverage.
contract ProofOfContribution {
    NodeRegistry public registry;

    struct Proof {
        bytes32 nodeId;
        bytes32 indexHash;      // merkle root of indexed CIDs
        uint256 coverageCount;  // number of unique CIDs indexed this epoch
        uint256 submittedAt;
        bool verified;
        bool slashed;
    }

    struct EpochStats {
        uint256 totalProofs;
        uint256 totalCoverage;
        uint256 rewardPool;     // accumulated ETH in wei
        bool distributed;
    }

    uint256 public constant EPOCH_DURATION = 1 days;
    uint256 public constant SLASH_PENALTY = 10; // percent of stake slashed on bad proof

    /// @dev epoch → nodeId → Proof
    mapping(uint256 => mapping(bytes32 => Proof)) public proofs;
    mapping(uint256 => EpochStats) public epochs;
    /// @dev nodeId → staked wei
    mapping(bytes32 => uint256) public stakes;

    event ProofSubmitted(uint256 indexed epoch, bytes32 indexed nodeId, uint256 coverageCount);
    event ProofVerified(uint256 indexed epoch, bytes32 indexed nodeId, bool accepted);
    event RewardDistributed(uint256 indexed epoch, bytes32 indexed nodeId, uint256 amount);
    event NodeSlashed(bytes32 indexed nodeId, uint256 amount);

    constructor(address registryAddress) {
        registry = NodeRegistry(registryAddress);
    }

    /// @notice Return the current epoch number (seconds since epoch / EPOCH_DURATION).
    function currentEpoch() public view returns (uint256) {
        return block.timestamp / EPOCH_DURATION;
    }

    /// @notice Submit a proof for the current epoch.
    ///         Optionally attach ETH to contribute to the reward pool.
    function submitProof(
        string calldata peerId,
        bytes32 indexHash,
        uint256 coverageCount
    ) external payable {
        bytes32 nodeId = keccak256(bytes(peerId));
        require(registry.nodes(nodeId).active, "node not registered");

        uint256 epoch = currentEpoch();
        require(proofs[epoch][nodeId].submittedAt == 0, "proof already submitted this epoch");

        proofs[epoch][nodeId] = Proof({
            nodeId: nodeId,
            indexHash: indexHash,
            coverageCount: coverageCount,
            submittedAt: block.timestamp,
            verified: false,
            slashed: false
        });

        epochs[epoch].totalProofs++;
        epochs[epoch].totalCoverage += coverageCount;
        if (msg.value > 0) epochs[epoch].rewardPool += msg.value;

        emit ProofSubmitted(epoch, nodeId, coverageCount);
    }

    /// @notice Called by a trusted validator after off-chain verification.
    ///         If accepted=false the node is slashed SLASH_PENALTY% of its stake.
    function verifyProof(
        uint256 epoch,
        bytes32 nodeId,
        bool accepted
    ) external {
        Proof storage p = proofs[epoch][nodeId];
        require(p.submittedAt > 0, "no proof");
        require(!p.verified, "already verified");

        p.verified = true;

        if (!accepted) {
            p.slashed = true;
            uint256 penalty = (stakes[nodeId] * SLASH_PENALTY) / 100;
            stakes[nodeId] -= penalty;
            emit NodeSlashed(nodeId, penalty);
        }

        emit ProofVerified(epoch, nodeId, accepted);
    }

    /// @notice Mark an epoch's rewards as ready for claiming.
    ///         Must be called before claimReward() succeeds.
    function distributeRewards(uint256 epoch) external {
        EpochStats storage stats = epochs[epoch];
        require(!stats.distributed, "already distributed");
        require(stats.rewardPool > 0 && stats.totalCoverage > 0, "nothing to distribute");
        stats.distributed = true;
        // Per-node amounts are calculated lazily in claimReward() to avoid O(n) gas loops
    }

    /// @notice Pull-pattern reward claim for a verified, non-slashed proof.
    function claimReward(uint256 epoch, string calldata peerId) external {
        bytes32 nodeId = keccak256(bytes(peerId));
        require(registry.nodes(nodeId).owner == msg.sender, "not owner");

        Proof storage p = proofs[epoch][nodeId];
        require(p.verified && !p.slashed, "not eligible");

        EpochStats storage stats = epochs[epoch];
        require(stats.distributed, "not distributed yet");
        require(p.coverageCount > 0, "already claimed");

        uint256 share = (p.coverageCount * stats.rewardPool) / stats.totalCoverage;
        // Zero out before transfer to prevent re-entrancy double-claim
        p.coverageCount = 0;

        (bool ok,) = msg.sender.call{value: share}("");
        require(ok, "transfer failed");

        emit RewardDistributed(epoch, nodeId, share);
    }

    /// @notice Accept ETH contributions to the current epoch reward pool.
    receive() external payable {
        epochs[currentEpoch()].rewardPool += msg.value;
    }
}
