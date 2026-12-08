from typing import Any

from app.core.config import Settings


def _finding(
    rule_code: str,
    category: str,
    result: str,
    severity: str,
    reason: str,
    observed: Any = None,
    expected: Any = None,
) -> dict[str, Any]:
    return {
        "rule_code": rule_code,
        "category": category,
        "result": result,
        "severity": severity,
        "observed_value": observed,
        "expected_value": expected,
        "reason": reason,
    }


def _value(data: Any, *keys: str) -> Any:
    if not isinstance(data, dict):
        return None
    for key in keys:
        if key in data and data[key] is not None:
            return data[key]
        for nested in ("data", "result", "advancedInfo", "devInfo"):
            child = data.get(nested)
            if isinstance(child, dict) and child.get(key) is not None:
                return child[key]
    return None


def _number(value: Any) -> float | None:
    try:
        if value is None or isinstance(value, bool):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _flag(value: Any) -> bool | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    lowered = str(value).strip().lower()
    if lowered in {"true", "yes", "1", "high", "critical"}:
        return True
    if lowered in {"false", "no", "0", "low", "none", "safe"}:
        return False
    return None


def evaluate_token(
    token: dict[str, Any],
    mint: dict[str, Any] | None,
    holders: list[dict[str, Any]] | None,
    advanced: dict[str, Any] | None,
    dev: dict[str, Any] | None,
    settings: Settings,
) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    liquidity = float(token.get("liquidity") or 0)
    volume_24h = float(token.get("volume_24h") or 0)
    market_cap = float(token.get("market_cap") or 0)
    holder_count = int(token.get("holders") or 0)
    price_change = float(token.get("percent_change_24h") or 0)

    findings.append(
        _finding(
            "MIN_LIQUIDITY",
            "LIQUIDITY",
            "PASS" if liquidity >= settings.min_liquidity_usd else "FAIL",
            "HIGH",
            "Token liquidity must meet the 7T minimum.",
            liquidity,
            settings.min_liquidity_usd,
        )
    )
    ratio = liquidity / market_cap if market_cap > 0 else 0
    findings.append(
        _finding(
            "LIQUIDITY_MARKET_CAP_RATIO",
            "LIQUIDITY",
            "PASS" if ratio >= settings.min_liquidity_market_cap_ratio else "FAIL",
            "HIGH",
            "Liquidity must be sufficient relative to market capitalization.",
            round(ratio, 6),
            settings.min_liquidity_market_cap_ratio,
        )
    )
    findings.append(
        _finding(
            "MIN_VOLUME_24H",
            "VOLUME",
            "PASS" if volume_24h >= settings.min_volume_24h_usd else "FAIL",
            "HIGH",
            "24H trading volume must meet the 7T minimum.",
            volume_24h,
            settings.min_volume_24h_usd,
        )
    )
    volume_ratio = volume_24h / liquidity if liquidity > 0 else 0
    findings.append(
        _finding(
            "VOLUME_LIQUIDITY_SANITY",
            "MANIPULATION",
            "WARNING" if volume_ratio > 100 else "PASS",
            "MEDIUM",
            "Extremely high turnover relative to liquidity may indicate artificial volume.",
            round(volume_ratio, 4),
            100,
        )
    )
    findings.append(
        _finding(
            "MIN_HOLDERS",
            "HOLDERS",
            "PASS" if holder_count >= settings.min_holders else "FAIL",
            "MEDIUM",
            "Token holder count must meet the 7T minimum.",
            holder_count,
            settings.min_holders,
        )
    )
    findings.append(
        _finding(
            "PRICE_CHANGE_24H",
            "MARKET",
            "PASS" if abs(price_change) <= settings.max_price_change_24h_pct else "FAIL",
            "MEDIUM",
            "Abnormal 24H price movement is not eligible for automatic entry.",
            price_change,
            settings.max_price_change_24h_pct,
        )
    )

    if mint is None:
        findings.append(
            _finding(
                "MINT_ACCOUNT_VERIFIED",
                "SAFETY",
                "UNKNOWN",
                "CRITICAL",
                "Mint account could not be verified on Solana.",
            )
        )
    else:
        findings.append(
            _finding(
                "MINT_AUTHORITY",
                "SAFETY",
                "PASS" if not mint.get("mint_authority") else "FAIL",
                "CRITICAL",
                "Mint authority must be revoked.",
                mint.get("mint_authority"),
                None,
            )
        )
        findings.append(
            _finding(
                "FREEZE_AUTHORITY",
                "SAFETY",
                "PASS" if not mint.get("freeze_authority") else "FAIL",
                "CRITICAL",
                "Freeze authority must be revoked.",
                mint.get("freeze_authority"),
                None,
            )
        )
        if int(mint.get("supply") or 0) <= 0:
            findings.append(
                _finding(
                    "TOKEN_SUPPLY", "SAFETY", "FAIL", "CRITICAL", "Token supply is invalid.", 0
                )
            )

    supply = int((mint or {}).get("supply") or 0)
    if not holders or supply <= 0:
        findings.append(
            _finding(
                "HOLDER_CONCENTRATION",
                "HOLDERS",
                "UNKNOWN",
                "CRITICAL",
                "Holder concentration could not be verified on Solana.",
            )
        )
    else:
        amounts = sorted((int(item.get("amount") or 0) for item in holders), reverse=True)
        top = amounts[0] / supply * 100
        top10 = sum(amounts[:10]) / supply * 100
        findings.append(
            _finding(
                "TOP_HOLDER_CONCENTRATION",
                "HOLDERS",
                "PASS" if top <= settings.max_top_holder_pct else "FAIL",
                "HIGH",
                "Largest holder concentration exceeds the 7T limit.",
                round(top, 4),
                settings.max_top_holder_pct,
            )
        )
        findings.append(
            _finding(
                "TOP10_HOLDER_CONCENTRATION",
                "HOLDERS",
                "PASS" if top10 <= settings.max_top10_holder_pct else "FAIL",
                "HIGH",
                "Top 10 holder concentration exceeds the 7T limit.",
                round(top10, 4),
                settings.max_top10_holder_pct,
            )
        )

    honeypot = _flag(_value(advanced, "isHoneyPot", "honeypot", "isHoneypot"))
    if honeypot is None:
        findings.append(
            _finding(
                "HONEYPOT_CHECK",
                "FRAUD",
                "UNKNOWN",
                "HIGH",
                "Honeypot status is unavailable; automatic BUY is not permitted.",
            )
        )
    else:
        findings.append(
            _finding(
                "HONEYPOT_CHECK",
                "FRAUD",
                "FAIL" if honeypot else "PASS",
                "CRITICAL",
                "Token must not restrict selling.",
                honeypot,
                False,
            )
        )

    can_sell = _flag(_value(advanced, "canSell", "sellable", "isSellable"))
    if can_sell is False:
        findings.append(
            _finding(
                "SELL_RESTRICTION", "FRAUD", "FAIL", "CRITICAL", "Selling is restricted.", False
            )
        )

    tax_rate = _number(_value(advanced, "taxRate", "buyTax", "sellTax", "tax"))
    if tax_rate is not None:
        tax_pct = tax_rate * 100 if tax_rate <= 1 else tax_rate
        findings.append(
            _finding(
                "TOKEN_TAX",
                "FRAUD",
                "FAIL" if tax_pct > 10 else "PASS",
                "HIGH",
                "Token transfer tax must remain within the 7T limit.",
                round(tax_pct, 4),
                10,
            )
        )

    dev_pct = _number(
        _value(
            dev,
            "devHoldingPercent",
            "devHoldPercent",
            "creatorHoldingPercent",
            "devHoldingRate",
            "devHoldRate",
            "devBalancePercent",
            "holdingPercent",
        )
    )
    if dev_pct is not None and 0 < dev_pct < 1:
        dev_pct *= 100
    if dev_pct is None:
        findings.append(
            _finding(
                "DEV_WALLET_HOLDING",
                "HOLDERS",
                "UNKNOWN",
                "MEDIUM",
                "Developer wallet concentration is unavailable.",
            )
        )
    else:
        findings.append(
            _finding(
                "DEV_WALLET_HOLDING",
                "HOLDERS",
                "PASS" if dev_pct <= settings.max_dev_holder_pct else "FAIL",
                "HIGH",
                "Developer wallet concentration exceeds the 7T limit.",
                round(dev_pct, 4),
                settings.max_dev_holder_pct,
            )
        )

    risk_score = _number(_value(advanced, "riskScore", "riskLevel", "securityScore"))
    if risk_score is not None and risk_score >= 80:
        findings.append(
            _finding(
                "SECURITY_RISK_SCORE",
                "SAFETY",
                "FAIL",
                "HIGH",
                "Token security risk score is above the permitted range.",
                risk_score,
                80,
            )
        )

    failed = [item for item in findings if item["result"] == "FAIL"]
    unknown = [
        item
        for item in findings
        if item["result"] == "UNKNOWN" and item["severity"] in {"CRITICAL", "HIGH"}
    ]
    warnings = [item for item in findings if item["result"] == "WARNING"]
    if failed:
        decision = "REJECTED"
        summary = "Rejected by " + ", ".join(item["rule_code"] for item in failed[:6])
    elif unknown:
        decision = "PENDING"
        summary = "Verification incomplete for " + ", ".join(
            item["rule_code"] for item in unknown[:6]
        )
    else:
        decision = "QUALIFIED"
        summary = "All mandatory 7T rules passed."
        if warnings:
            summary += " Warnings: " + ", ".join(item["rule_code"] for item in warnings[:4])
    return {"decision": decision, "findings": findings, "summary": summary}
