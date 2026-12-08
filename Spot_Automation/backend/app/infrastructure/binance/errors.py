class ExchangeError(Exception):
    def __init__(self, message: str, code: int | None = None) -> None:
        self.message = message
        self.code = code
        super().__init__(message if code is None else f"{message} (code: {code})")
