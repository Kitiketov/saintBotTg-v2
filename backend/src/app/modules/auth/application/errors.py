class InvalidCredentials(Exception):
    pass


class ExpiredTelegramLaunch(InvalidCredentials):
    def __init__(self, subject: str) -> None:
        self.subject = subject


class AuthUnavailable(Exception):
    pass
