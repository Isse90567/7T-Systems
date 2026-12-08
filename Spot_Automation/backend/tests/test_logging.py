import json
import logging

from app.core.logging import JsonFormatter


def test_json_formatter_emits_structured_fields() -> None:
    formatter = JsonFormatter()
    record = logging.LogRecord("crypto", logging.INFO, __file__, 1, "hello", (), None)

    payload = json.loads(formatter.format(record))

    assert payload["level"] == "INFO"
    assert payload["logger"] == "crypto"
    assert payload["message"] == "hello"
