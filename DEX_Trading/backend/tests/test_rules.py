from app.core.config import Settings
from app.features.filtering.rules import evaluate_token


def token() -> dict:
    return {
        "address": "TokenMint111111111111111111111111111111111",
        "symbol": "TEST",
        "name": "Test Token",
        "liquidity": 100_000,
        "volume_24h": 200_000,
        "market_cap": 1_000_000,
        "holders": 500,
        "percent_change_24h": 10,
    }


def mint(authority: str | None = None) -> dict:
    return {
        "mint_authority": authority,
        "freeze_authority": None,
        "supply": 1_000_000_000,
        "decimals": 6,
    }


def holders() -> list[dict]:
    return [{"owner": f"wallet{i}", "amount": 10_000_000} for i in range(10)]


def test_qualified_token() -> None:
    result = evaluate_token(
        token(), mint(), holders(), {"isHoneyPot": False}, {"devHoldingPercent": 1}, Settings()
    )
    assert result["decision"] == "QUALIFIED"
    assert any(
        item["rule_code"] == "MINT_AUTHORITY" and item["result"] == "PASS"
        for item in result["findings"]
    )


def test_mint_authority_rejected() -> None:
    result = evaluate_token(
        token(), mint("authority"), holders(), {"isHoneyPot": False}, {}, Settings()
    )
    assert result["decision"] == "REJECTED"
    assert any(
        item["rule_code"] == "MINT_AUTHORITY" and item["result"] == "FAIL"
        for item in result["findings"]
    )


def test_unknown_honeypot_pending() -> None:
    result = evaluate_token(token(), mint(), holders(), None, {}, Settings())
    assert result["decision"] == "PENDING"


def test_honeypot_rejected() -> None:
    result = evaluate_token(
        token(), mint(), holders(), {"isHoneyPot": True}, {"devHoldingPercent": 1}, Settings()
    )
    assert result["decision"] == "REJECTED"


def test_low_liquidity_rejected() -> None:
    item = token()
    item["liquidity"] = 1_000
    result = evaluate_token(
        item, mint(), holders(), {"isHoneyPot": False}, {"devHoldingPercent": 1}, Settings()
    )
    assert result["decision"] == "REJECTED"


def test_top_holder_concentration_rejected() -> None:
    concentrated = [{"owner": "whale", "amount": 400_000_000}] + [
        {"owner": f"wallet{i}", "amount": 1_000_000} for i in range(9)
    ]
    result = evaluate_token(
        token(), mint(), concentrated, {"isHoneyPot": False}, {"devHoldingPercent": 1}, Settings()
    )
    assert result["decision"] == "REJECTED"
