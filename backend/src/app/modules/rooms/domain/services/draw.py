from random import SystemRandom
from uuid import UUID


def draw_pairs(membership_ids: tuple[UUID, ...]) -> tuple[tuple[UUID, UUID], ...]:
    if len(membership_ids) < 2 or len(set(membership_ids)) != len(membership_ids):
        raise ValueError("A draw requires at least two distinct participants")
    recipients = list(membership_ids)
    random = SystemRandom()
    while True:
        random.shuffle(recipients)
        pairs = tuple(zip(membership_ids, recipients, strict=True))
        if all(giver != recipient for giver, recipient in pairs):
            return pairs
