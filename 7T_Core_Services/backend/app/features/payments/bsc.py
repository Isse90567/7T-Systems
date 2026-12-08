from decimal import Decimal

from web3 import Web3

from app.core.config import get_settings

ERC20_TRANSFER_ABI = [{
    "anonymous": False,
    "inputs": [
        {"indexed": True, "name": "from", "type": "address"},
        {"indexed": True, "name": "to", "type": "address"},
        {"indexed": False, "name": "value", "type": "uint256"},
    ],
    "name": "Transfer",
    "type": "event",
}]


class BscVerifier:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.web3 = Web3(Web3.HTTPProvider(self.settings.bsc_rpc_url))

    def verify_usdt_transfer(self, tx_hash: str, expected_amount: Decimal, expected_to: str) -> dict:
        if not self.settings.bsc_rpc_url or not self.settings.bsc_receiving_address:
            raise ValueError("BSC verification is not configured.")
        receipt = self.web3.eth.get_transaction_receipt(tx_hash)
        if receipt is None or receipt.status != 1:
            return {"ok": False, "reason": "transaction not confirmed"}
        current = self.web3.eth.block_number
        confirmations = max(0, current - int(receipt.blockNumber))
        if confirmations < self.settings.bsc_confirmations:
            return {"ok": False, "reason": "insufficient confirmations", "confirmations": confirmations}
        contract = self.web3.eth.contract(address=Web3.to_checksum_address(self.settings.bsc_usdt_contract), abi=ERC20_TRANSFER_ABI)
        expected_to = Web3.to_checksum_address(expected_to or self.settings.bsc_receiving_address)
        expected_wei = int((expected_amount * Decimal(10 ** 18)).quantize(Decimal(1)))
        for ev in contract.events.Transfer().process_receipt(receipt):
            args = ev["args"]
            if Web3.to_checksum_address(args["to"]) == expected_to and int(args["value"]) == expected_wei:
                return {"ok": True, "confirmations": confirmations, "block_number": int(receipt.blockNumber), "from": args["from"], "to": args["to"], "value": str(args["value"])}
        return {"ok": False, "reason": "matching USDT transfer not found", "confirmations": confirmations, "block_number": int(receipt.blockNumber)}
