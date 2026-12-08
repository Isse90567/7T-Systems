class StrategyError(Exception):
    pass


class DataValidationError(StrategyError):
    pass


class RejectedSetup(StrategyError):
    def __init__(self, reason: str, failed_condition: str) -> None:
        self.reason = reason
        self.failed_condition = failed_condition
        super().__init__(f"{reason}: {failed_condition}")
