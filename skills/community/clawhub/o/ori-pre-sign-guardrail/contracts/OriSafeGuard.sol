// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

interface IGolemFirewall {
    function isSafe(address target) external view returns (bool);
}

/**
 * @title OriSafeGuard
 * @notice Reference Safe (Gnosis Safe) Transaction Guard for AI Agent & DAO Treasuries on Base Mainnet.
 *         Enforces:
 *           1) Target address passes Base Mainnet Golem Autoimmune Firewall (#13)
 *           2) Blocks unlimited ERC-20 approve(spender, type(uint256).max)
 *           3) Requires an off-chain ECDSA co-signature from an authorized ORI Guardian signer
 */
contract OriSafeGuard {
    IGolemFirewall public constant GOLEM_FIREWALL = IGolemFirewall(0xb5Af7f0FC9659B034361C5F5B940c3e8E617DD4F);
    address public immutable oriGuardianSigner;

    error BlockedByGolemFirewall(address target);
    error UnlimitedApprovalBlocked();
    error InvalidGuardianSignature();

    constructor(address _oriGuardianSigner) {
        oriGuardianSigner = _oriGuardianSigner;
    }

    function checkTransaction(
        address to,
        uint256 value,
        bytes calldata data,
        uint8 operation,
        uint256,
        uint256,
        uint256,
        address,
        address payable,
        bytes calldata signatures,
        address
    ) external view {
        if (!GOLEM_FIREWALL.isSafe(to)) revert BlockedByGolemFirewall(to);

        // Block ERC-20 unlimited approve(address,uint256.max)
        if (data.length >= 68 && bytes4(data[:4]) == 0x095ea7b3) {
            uint256 amount = abi.decode(data[36:68], (uint256));
            if (amount == type(uint256).max) revert UnlimitedApprovalBlocked();
        }

        // Verify 65-byte trailing ORI Guardian co-signature over (chainid, safe, to, value, keccak256(data), operation)
        if (signatures.length < 65) revert InvalidGuardianSignature();
        bytes32 digest = keccak256(abi.encode(block.chainid, msg.sender, to, value, keccak256(data), operation));
        bytes memory sig = signatures[signatures.length - 65:];
        (bytes32 r, bytes32 s, uint8 v) = _split(sig);
        if (ecrecover(digest, v, r, s) != oriGuardianSigner) revert InvalidGuardianSignature();
    }

    function checkAfterExecution(bytes32, bool) external pure {}

    function _split(bytes memory sig) internal pure returns (bytes32 r, bytes32 s, uint8 v) {
        assembly {
            r := mload(add(sig, 32))
            s := mload(add(sig, 64))
            v := byte(0, mload(add(sig, 96)))
        }
    }
}
