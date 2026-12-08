from app.infrastructure.binance_web3.client import extract_unsigned_transaction


def test_extract_nested_tx_data() -> None:
    assert extract_unsigned_transaction({"tx": {"data": "base64tx"}}) == "base64tx"


def test_extract_direct_data() -> None:
    assert extract_unsigned_transaction({"data": "base64tx"}) == "base64tx"


def test_extract_data_list() -> None:
    payload = {"dataList": [{"data": "base64tx"}]}
    assert extract_unsigned_transaction(payload) == "base64tx"


def test_extract_missing() -> None:
    assert extract_unsigned_transaction({"tx": {}}) is None
