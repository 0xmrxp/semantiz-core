// SPDX-License-Identifier: Apache-2.0
pragma solidity ^0.8.24;

/// @title NodeRegistry
/// @notice On-chain registry for semantiz indexing nodes.
///         Each node registers its libp2p peer ID and multiaddr.
contract NodeRegistry {
    struct Node {
        address owner;
        string peerId;          // libp2p peer ID
        string multiaddr;       // connection address
        uint256 registeredAt;
        bool active;
    }

    /// @dev keccak256(peerId) → Node
    mapping(bytes32 => Node) public nodes;
    bytes32[] public nodeIds;

    event NodeRegistered(bytes32 indexed nodeId, address owner, string peerId);
    event NodeDeactivated(bytes32 indexed nodeId);

    /// @notice Register a new node. Reverts if the peer ID is already registered.
    function register(string calldata peerId, string calldata multiaddr) external {
        bytes32 id = keccak256(bytes(peerId));
        require(nodes[id].owner == address(0), "already registered");
        nodes[id] = Node(msg.sender, peerId, multiaddr, block.timestamp, true);
        nodeIds.push(id);
        emit NodeRegistered(id, msg.sender, peerId);
    }

    /// @notice Deactivate a node. Only the original registrant may call this.
    function deactivate(string calldata peerId) external {
        bytes32 id = keccak256(bytes(peerId));
        require(nodes[id].owner == msg.sender, "not owner");
        nodes[id].active = false;
        emit NodeDeactivated(id);
    }

    /// @notice Return the number of currently active nodes.
    function activeNodeCount() external view returns (uint256 count) {
        for (uint256 i = 0; i < nodeIds.length; i++) {
            if (nodes[nodeIds[i]].active) count++;
        }
    }
}
