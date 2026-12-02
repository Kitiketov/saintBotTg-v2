from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SystemStats:
    users: int
    participants: int
    rooms: int
    started_games: int
