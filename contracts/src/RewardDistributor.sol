// SPDX-License-Identifier: Apache-2.0
pragma solidity ^0.8.24;

/// @title RewardDistributor
/// @notice Utility contract for distributing ETH to a list of recipients
///         proportionally to their weights in a single transaction.
contract RewardDistributor {
    event Distributed(uint256 total, uint256 recipientCount);

    /// @notice Distribute msg.value to recipients according to weights.
    ///         The last recipient receives any remainder from integer division.
    /// @param recipients Array of payable addresses.
    /// @param weights    Relative weights (need not sum to any specific value).
    function distribute(
        address[] calldata recipients,
        uint256[] calldata weights
    ) external payable {
        require(recipients.length == weights.length, "length mismatch");
        require(msg.value > 0, "no value");

        uint256 totalWeight = 0;
        for (uint256 i = 0; i < weights.length; i++) totalWeight += weights[i];
        require(totalWeight > 0, "zero total weight");

        uint256 distributed = 0;
        for (uint256 i = 0; i < recipients.length; i++) {
            uint256 amount = (i == recipients.length - 1)
                ? msg.value - distributed       // sweep remainder to last recipient
                : (msg.value * weights[i]) / totalWeight;
            distributed += amount;
            (bool ok,) = recipients[i].call{value: amount}("");
            require(ok, "transfer failed");
        }

        emit Distributed(msg.value, recipients.length);
    }
}
