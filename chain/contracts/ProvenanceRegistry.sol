// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title ProvenanceRegistry — hash-on-chain / data-off-chain image provenance
/// @notice Anchors watermark IDs and image fingerprints with owner + timestamp.
///
/// LIMITATION (by design, documented): this contract proves that an address
/// submitted a hash at a block time. It cannot prove the address belongs to
/// the rightful creator. First-registrant-wins establishes priority among
/// registrants, not truth. Conflicting claims on the same perceptual hash
/// are recorded as disputes rather than silently rejected.
contract ProvenanceRegistry {
    struct Record {
        address owner;
        uint64 timestamp;
        bytes32 sha256Hash; // exact-bytes hash of the watermarked image
        bytes32 pHash;      // 64-bit perceptual hash, left-padded to bytes32
        string ipfsCid;     // manifest with full fingerprint + metadata
    }

    // watermark ID (payload bits, left-padded to bytes32) => record
    mapping(bytes32 => Record) private records;

    // perceptual hash => watermark IDs claiming it (index for dispute view)
    mapping(bytes32 => bytes32[]) private claimsByPHash;

    event Registered(
        bytes32 indexed wmId,
        address indexed owner,
        bytes32 sha256Hash,
        bytes32 pHash,
        string ipfsCid,
        uint64 timestamp
    );

    event DisputeRecorded(
        bytes32 indexed pHash,
        bytes32 indexed existingWmId,
        bytes32 indexed newWmId,
        address claimant
    );

    error AlreadyRegistered(bytes32 wmId);
    error NotFound(bytes32 wmId);

    function register(
        bytes32 wmId,
        bytes32 sha256Hash,
        bytes32 pHash,
        string calldata ipfsCid
    ) external {
        if (records[wmId].owner != address(0)) revert AlreadyRegistered(wmId);

        records[wmId] = Record({
            owner: msg.sender,
            timestamp: uint64(block.timestamp),
            sha256Hash: sha256Hash,
            pHash: pHash,
            ipfsCid: ipfsCid
        });

        bytes32[] storage prior = claimsByPHash[pHash];
        if (prior.length > 0) {
            emit DisputeRecorded(pHash, prior[0], wmId, msg.sender);
        }
        prior.push(wmId);

        emit Registered(wmId, msg.sender, sha256Hash, pHash, ipfsCid, uint64(block.timestamp));
    }

    function lookup(bytes32 wmId) external view returns (Record memory rec) {
        rec = records[wmId];
        if (rec.owner == address(0)) revert NotFound(wmId);
    }

    function exists(bytes32 wmId) external view returns (bool) {
        return records[wmId].owner != address(0);
    }

    /// @notice All watermark IDs that registered the same perceptual hash —
    ///         more than one entry means the ownership is disputed.
    function claimsFor(bytes32 pHash) external view returns (bytes32[] memory) {
        return claimsByPHash[pHash];
    }
}
