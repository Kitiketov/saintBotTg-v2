class RoomNotFound(Exception):
    pass


class RoomForbidden(Exception):
    pass


class RoomConflict(Exception):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message


class InvitationNotFound(Exception):
    pass


class InvitationUnavailable(Exception):
    pass


class ReminderLimited(Exception):
    def __init__(self, retry_after: int) -> None:
        self.retry_after = retry_after
