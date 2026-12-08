from typing import Any

from app.core.config import Settings, get_settings


class PaymentVerificationError(Exception):
    pass


class BscUsdtVerifier:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def verify_transaction(self, tx_hash: str, expected_amount: float) -> dict[str, Any]:
        if not self.settings.bsc_rpc_url or not self.settings.bsc_receiving_address:
            raise PaymentVerificationError("BSC verification is not configured.")
        try:
            from web3 import Web3
            from web3.types import HexStr
        except ImportError as exc:
            raise PaymentVerificationError("Web3 is not installed.") from exc

        web3 = Web3(Web3.HTTPProvider(self.settings.bsc_rpc_url))
        if not web3.is_connected():
            raise PaymentVerificationError("BSC RPC is unavailable.")
        try:
            receipt = web3.eth.get_transaction_receipt(HexStr(tx_hash))
        except Exception as exc:
            raise PaymentVerificationError("Transaction receipt is unavailable.") from exc
        if receipt is None or receipt.get("status") != 1:
            raise PaymentVerificationError("Transaction failed or is not mined.")

        latest = web3.eth.block_number
        confirmations = latest - int(receipt["blockNumber"]) + 1
        if confirmations < self.settings.bsc_confirmations:
            raise PaymentVerificationError("Transaction does not have enough confirmations.")

        contract = Web3.to_checksum_address(self.settings.bsc_usdt_contract)
        receiver = Web3.to_checksum_address(self.settings.bsc_receiving_address)
        transfer_topic = Web3.keccak(text="Transfer(address,address,uint256)").hex()
        expected_wei = int(expected_amount * 10**18)

        for log in receipt["logs"]:
            topics = log.get("topics", [])
            if str(log.get("address", "")).lower() != contract.lower():
                continue
            if not topics or topics[0].hex() != transfer_topic:
                continue
            if len(topics) < 3 or len(topics[2]) < 32:
                continue
            to_address = Web3.to_checksum_address("0x" + topics[2].hex()[-40:])
            if to_address != receiver:
                continue
            if int(log["data"].hex(), 16) >= expected_wei:
                return {
                    "transaction_hash": tx_hash,
                    "amount": expected_amount,
                    "block_number": int(receipt["blockNumber"]),
                    "confirmations": confirmations,
                }
        raise PaymentVerificationError("No matching USDT transfer to the receiving address.")
