"""web3.py client for ProvenanceRegistry.

Conventions for packing values into bytes32:
- wm_id (hex string of payload bits) -> int -> left-padded bytes32
- sha256 -> raw 32 bytes
- pHash (64-bit hex) -> int -> left-padded bytes32
"""

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

from web3 import Web3

_ARTIFACT = Path(__file__).parent / "artifacts/contracts/ProvenanceRegistry.sol/ProvenanceRegistry.json"


def _hex_to_bytes32(hex_str: str) -> bytes:
    return int(hex_str, 16).to_bytes(32, "big")


@dataclass
class RegistryRecord:
    owner: str
    timestamp: int
    sha256: str
    phash: str
    ipfs_cid: str


class RegistryClient:
    def __init__(self, rpc_url: Optional[str] = None, address: Optional[str] = None,
                 private_key: Optional[str] = None):
        self.w3 = Web3(Web3.HTTPProvider(rpc_url or os.environ.get("AMOY_RPC_URL",
                       "https://rpc-amoy.polygon.technology")))
        address = address or os.environ["REGISTRY_ADDRESS"]
        abi = json.loads(_ARTIFACT.read_text())["abi"]
        self.contract = self.w3.eth.contract(address=Web3.to_checksum_address(address), abi=abi)
        self._key = private_key or os.environ.get("DEPLOYER_PRIVATE_KEY")

    @property
    def account(self):
        return self.w3.eth.account.from_key(self._key)

    def register(self, wm_id: str, sha256: str, phash: str, ipfs_cid: str) -> str:
        """Send a register tx; returns the tx hash hex. Blocks until mined."""
        acct = self.account
        fn = self.contract.functions.register(
            _hex_to_bytes32(wm_id), bytes.fromhex(sha256), _hex_to_bytes32(phash), ipfs_cid
        )
        tx = fn.build_transaction({
            "from": acct.address,
            "nonce": self.w3.eth.get_transaction_count(acct.address),
        })
        signed = acct.sign_transaction(tx)
        tx_hash = self.w3.eth.send_raw_transaction(signed.raw_transaction)
        receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=300)
        if receipt.status != 1:
            raise RuntimeError(f"register tx reverted: {tx_hash.hex()}")
        return tx_hash.hex()

    def lookup(self, wm_id: str) -> Optional[RegistryRecord]:
        """Look up a record by watermark ID; None if not registered."""
        if not self.contract.functions.exists(_hex_to_bytes32(wm_id)).call():
            return None
        rec = self.contract.functions.lookup(_hex_to_bytes32(wm_id)).call()
        return RegistryRecord(
            owner=rec[0],
            timestamp=rec[1],
            sha256=rec[2].hex(),
            phash=hex(int.from_bytes(rec[3], "big"))[2:].zfill(16),
            ipfs_cid=rec[4],
        )

    def claims_for_phash(self, phash: str) -> List[str]:
        claims = self.contract.functions.claimsFor(_hex_to_bytes32(phash)).call()
        return [c.hex() for c in claims]
