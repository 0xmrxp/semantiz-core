// SPDX-License-Identifier: Apache-2.0
pragma solidity ^0.8.24;

import "forge-std/Script.sol";
import "../src/NodeRegistry.sol";
import "../src/ProofOfContribution.sol";
import "../src/RewardDistributor.sol";

/// @notice Deploys all semantiz contracts in dependency order.
///         Set PRIVATE_KEY env var before running:
///           forge script script/Deploy.s.sol --rpc-url $RPC_URL --broadcast
contract Deploy is Script {
    function run() external {
        uint256 deployerKey = vm.envUint("PRIVATE_KEY");
        vm.startBroadcast(deployerKey);

        NodeRegistry registry = new NodeRegistry();
        ProofOfContribution poc = new ProofOfContribution(address(registry));
        RewardDistributor distributor = new RewardDistributor();

        console.log("NodeRegistry:        ", address(registry));
        console.log("ProofOfContribution: ", address(poc));
        console.log("RewardDistributor:   ", address(distributor));

        vm.stopBroadcast();
    }
}
