from datetime import timedelta


class TryLater(Exception):
    def __init__(self, after: timedelta | None = None) -> None:
        super().__init__("Try later")
        self.after = after


class Outside(Exception):
    pass


class Blocked(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class Final(Exception):
    pass


class HoldLost(Exception):
    pass
