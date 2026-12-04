"""Import a V1 SQLite snapshot as closed rooms. Dry-run rolls back by default."""

import argparse
import asyncio
import hashlib
import re
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

from app.core.config import Settings
from app.modules.auth.domain.entities.telegram_identity import (
    clean_profile_text,
    public_telegram_username,
    telegram_subject,
)
from app.modules.auth.infrastructure.persistence.models import UserIdentityModel
from app.modules.rooms.domain.entities.room import ExchangeType, RoomStatus
from app.modules.rooms.infrastructure.persistence.assignment import AssignmentModel
from app.modules.rooms.infrastructure.persistence.models import (
    MembershipModel,
    RoomAuditModel,
    RoomModel,
)
from app.modules.users.infrastructure.persistence.models import UserModel
from app.modules.wishlists.infrastructure.persistence.models import WishlistModel
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

IMPORT_ACTION = "legacy_sqlite_import"


@dataclass(frozen=True)
class LegacyRoom:
    key: str
    admin: int
    members: dict[int, tuple[bool, bool]]
    wishes: dict[int, str]
    pairs: dict[int, int]
    budget: str
    event: str
    exchange: ExchangeType

    @property
    def id(self) -> UUID:
        return uuid5(NAMESPACE_URL, f"kotanta.ru/legacy/rooms/{self.key}")

    def membership_id(self, subject: int) -> UUID:
        return uuid5(self.id, str(subject))


@dataclass(frozen=True)
class Snapshot:
    digest: str
    users: dict[int, tuple[str, str, str]]
    rooms: list[LegacyRoom]


def read_snapshot(path: Path) -> Snapshot:
    # Take a consistent logical snapshot and hash the same data we validate and import.
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("BEGIN")
        if db.execute("PRAGMA quick_check").fetchone() != ("ok",):
            raise ValueError("SQLite integrity check failed")
        digest = hashlib.sha256()
        users: dict[int, tuple[str, str, str]] = {}
        for subject, first, last, username in db.execute(
            "SELECT tg_id, first_name, last_name, username FROM users ORDER BY tg_id"
        ):
            if type(subject) is not int or telegram_subject(str(subject)) != str(
                subject
            ):
                raise ValueError("Invalid source account")
            users[subject] = (first or "", last or "", username or "")
        digest.update(repr(users).encode())
        memberships: dict[str, dict[int, tuple[bool, bool]]] = {}
        for subject, key, member, admin in db.execute(
            "SELECT tg_id, room_iden, is_member, is_admin FROM user_rooms ORDER BY room_iden, tg_id"
        ):
            flags = memberships.setdefault(key, {})
            if (
                subject not in users
                or subject in flags
                or (member, admin) not in ((1, 0), (0, 1), (1, 1))
            ):
                raise ValueError("Invalid source membership")
            flags[subject] = (bool(member), bool(admin))
        rooms = []
        for key, started, admin, budget, event, exchange in db.execute(
            "SELECT room_iden, status, admin, gift_price_range, event_time, exchange_type "
            "FROM rooms ORDER BY room_iden"
        ):
            if not isinstance(key, str) or not re.fullmatch(
                r".+[0-9]{4}", key, re.DOTALL
            ):
                raise ValueError("Invalid legacy room identifier")
            flags = memberships.pop(key, {})
            room = read_room(db, key, started, admin, budget, event, exchange, flags)
            rooms.append(room)
            digest.update(repr(room).encode())
        if memberships or not rooms:
            raise ValueError("Orphan memberships or empty source")
        return Snapshot(digest.hexdigest(), users, rooms)


def read_room(
    db: sqlite3.Connection,
    key: str,
    started: int,
    admin: int,
    budget: str,
    event: str,
    exchange: str,
    members: dict[int, tuple[bool, bool]],
) -> LegacyRoom:
    name = key[:-4].strip()
    if not name or len(name) > 30 or "\x00" in name:
        raise ValueError("Room name exceeds storage constraints")
    if started not in (0, 1) or not members.get(admin, (False, False))[1]:
        raise ValueError("Invalid room status or owner")
    exchange_type = {
        "централизованый": ExchangeType.TOGETHER,
        "централизованный": ExchangeType.TOGETHER,
        "тайный": ExchangeType.SECRET,
    }.get((exchange or "").lower())
    if exchange_type is None:
        raise ValueError("Unknown legacy exchange type")
    quoted = key.replace('"', '""')
    wishes = dict(
        db.execute(f'SELECT user_id, wishes FROM "{quoted}_mem" ORDER BY user_id')
    )
    pairs: dict[int, int] = dict(
        db.execute(
            f'SELECT saint_user_id, reciver_user_id FROM "{quoted}_saint" ORDER BY saint_user_id'
        )
    )
    participants = {subject for subject, flags in members.items() if flags[0]}
    if set(wishes) != participants or bool(pairs) != bool(started):
        raise ValueError("Legacy participants or draw status disagree")
    if pairs and (
        set(pairs) != participants
        or set(pairs.values()) != participants
        or any(giver == recipient for giver, recipient in pairs.items())
    ):
        raise ValueError("Legacy draw is not a complete set of distinct pairs")
    return LegacyRoom(
        key,
        admin,
        members,
        {k: v for k, v in wishes.items() if v},
        pairs,
        budget or "",
        event or "",
        exchange_type,
    )


async def resolve_users(
    db: AsyncSession, snapshot: Snapshot, now: datetime
) -> tuple[dict[int, UUID], int]:
    existing = {
        int(subject): user_id
        for subject, user_id in await db.execute(
            select(UserIdentityModel.provider_subject, UserIdentityModel.user_id).where(
                UserIdentityModel.provider == "telegram",
                UserIdentityModel.provider_subject.in_(
                    [str(user) for user in snapshot.users]
                ),
            )
        )
    }
    reused = len(existing)
    identities = []
    for subject, (first, last, username) in snapshot.users.items():
        if subject in existing:
            continue
        user_id = uuid4()
        existing[subject] = user_id
        name = " ".join(
            filter(None, (clean_profile_text(first), clean_profile_text(last)))
        )
        profile = (
            {"username": valid} if (valid := public_telegram_username(username)) else {}
        )
        db.add(
            UserModel(
                id=user_id,
                display_name=name or "Участник",
                created_at=now,
                updated_at=now,
            )
        )
        identities.append(
            UserIdentityModel(
                id=uuid4(),
                user_id=user_id,
                provider="telegram",
                provider_subject=str(subject),
                profile_data=profile,
            )
        )
    await db.flush()
    db.add_all(identities)
    await db.flush()
    return existing, reused


async def write_rooms(
    db: AsyncSession, snapshot: Snapshot, users: dict[int, UUID], now: datetime
) -> None:
    for room in snapshot.rooms:
        match = re.fullmatch(r"(\d+)-(\d+)", room.budget)
        db.add(
            RoomModel(
                id=room.id,
                created_by=users[room.admin],
                name=room.key[:-4].strip(),
                status=RoomStatus.COMPLETED if room.pairs else RoomStatus.CANCELLED,
                budget_min=Decimal(match[1]) if match else None,
                budget_max=Decimal(match[2]) if match else None,
                currency="XXX",
                exchange_date=None,
                exchange_type=room.exchange,
                created_at=now,
                completed_at=now,
                started_at=None,
            )
        )
    await db.flush()
    for room in snapshot.rooms:
        db.add(
            RoomAuditModel(
                id=uuid5(room.id, IMPORT_ACTION),
                room_id=room.id,
                actor_id=users[room.admin],
                action=IMPORT_ACTION,
                created_at=now,
                safe_metadata={
                    "snapshot": snapshot.digest,
                    "budget": room.budget,
                    "event": room.event,
                },
            )
        )
        db.add_all(
            MembershipModel(
                id=room.membership_id(subject),
                room_id=room.id,
                user_id=users[subject],
                role="admin" if admin else "member",
                participates=participates,
                status="active",
                joined_at=now,
            )
            for subject, (participates, admin) in room.members.items()
        )
    await db.flush()
    for room in snapshot.rooms:
        db.add_all(
            WishlistModel(
                id=uuid5(room.membership_id(subject), "wishlist"),
                membership_id=room.membership_id(subject),
                comment=wish,
                updated_at=now,
            )
            for subject, wish in room.wishes.items()
        )
        db.add_all(
            AssignmentModel(
                id=uuid5(room.membership_id(giver), "assignment"),
                room_id=room.id,
                giver_membership_id=room.membership_id(giver),
                recipient_membership_id=room.membership_id(recipient),
            )
            for giver, recipient in room.pairs.items()
        )
    await db.flush()


async def verify(db: AsyncSession, snapshot: Snapshot) -> None:
    for room in snapshot.rooms:
        status = await db.scalar(
            select(RoomModel.status).where(RoomModel.id == room.id)
        )
        members = {
            member_id: (subject, role, participates, membership_status)
            for member_id, subject, role, participates, membership_status in await db.execute(
                select(
                    MembershipModel.id,
                    UserIdentityModel.provider_subject,
                    MembershipModel.role,
                    MembershipModel.participates,
                    MembershipModel.status,
                )
                .join(
                    UserIdentityModel,
                    UserIdentityModel.user_id == MembershipModel.user_id,
                )
                .where(
                    MembershipModel.room_id == room.id,
                    UserIdentityModel.provider == "telegram",
                )
            )
        }
        pairs = set(
            await db.execute(
                select(
                    AssignmentModel.giver_membership_id,
                    AssignmentModel.recipient_membership_id,
                ).where(AssignmentModel.room_id == room.id)
            )
        )
        wishes = {
            member_id: comment
            for member_id, comment in await db.execute(
                select(WishlistModel.membership_id, WishlistModel.comment)
                .join(
                    MembershipModel, MembershipModel.id == WishlistModel.membership_id
                )
                .where(MembershipModel.room_id == room.id)
            )
        }
        if (
            status != (RoomStatus.COMPLETED if room.pairs else RoomStatus.CANCELLED)
            or members
            != {
                room.membership_id(subject): (
                    str(subject),
                    "admin" if admin else "member",
                    participates,
                    "active",
                )
                for subject, (participates, admin) in room.members.items()
            }
            or pairs
            != {
                (room.membership_id(giver), room.membership_id(recipient))
                for giver, recipient in room.pairs.items()
            }
            or wishes
            != {
                room.membership_id(subject): wish
                for subject, wish in room.wishes.items()
            }
        ):
            raise ValueError("Imported data does not match the source snapshot")


async def run(snapshot: Snapshot, apply: bool) -> None:
    engine = create_async_engine(
        Settings().database_url.get_secret_value(), hide_parameters=True
    )
    try:
        async with AsyncSession(engine) as db:
            await db.execute(select(func.pg_advisory_xact_lock(740184921)))
            markers = list(
                await db.scalars(
                    select(RoomAuditModel).where(
                        RoomAuditModel.room_id.in_(
                            [room.id for room in snapshot.rooms]
                        ),
                        RoomAuditModel.action == IMPORT_ACTION,
                    )
                )
            )
            if markers:
                if len(markers) != len(snapshot.rooms) or any(
                    marker.safe_metadata.get("snapshot") != snapshot.digest
                    for marker in markers
                ):
                    raise ValueError(
                        "Target has a partial or different legacy snapshot"
                    )
                await verify(db, snapshot)
                print("Previously imported snapshot verified.")
                return
            users, reused = await resolve_users(db, snapshot, datetime.now(UTC))
            await write_rooms(db, snapshot, users, datetime.now(UTC))
            await verify(db, snapshot)
            if apply:
                await db.commit()
            else:
                await db.rollback()
            print(
                f"{'Committed' if apply else 'Dry-run rolled back'}: reused_users={reused}"
            )
    finally:
        await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sqlite", type=Path)
    parser.add_argument(
        "--apply", action="store_true", help="Commit the verified import"
    )
    args = parser.parse_args()
    try:
        snapshot = read_snapshot(args.sqlite)
        print(
            f"users={len(snapshot.users)} rooms={len(snapshot.rooms)} "
            f"memberships={sum(len(room.members) for room in snapshot.rooms)} "
            f"wishes={sum(len(room.wishes) for room in snapshot.rooms)} "
            f"pairs={sum(len(room.pairs) for room in snapshot.rooms)}"
        )
        asyncio.run(run(snapshot, args.apply))
    except (sqlite3.Error, SQLAlchemyError) as error:
        # Database exceptions can contain private values or source table names.
        parser.exit(1, f"Database operation failed ({type(error).__name__}).\n")
    except ValueError as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
