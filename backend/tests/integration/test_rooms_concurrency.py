import asyncio
import os
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
import pytest_asyncio
from pydantic import SecretStr
from sqlalchemy import delete, func, insert, select, update
from sqlalchemy.ext.asyncio import AsyncEngine

from app.container_factory import create_container
from app.core.config import Settings
from app.di import AppContainer
from app.modules.auth.infrastructure.persistence.models import UserIdentityModel
from app.modules.notifications.application.ports.jobs import JobsUnitOfWork
from app.modules.notifications.domain.job import Delivery, Event, JobStatus
from app.modules.notifications.infrastructure.persistence.models import (
    NotificationJobModel,
    TelegramDispatchModel,
)
from app.modules.notifications.infrastructure.persistence.writer import SqlAlchemyJobWriter
from app.modules.rooms.application.ports.unit_of_work import RoomsUnitOfWork
from app.modules.rooms.application.use_cases.cancel_room import CancelRoom
from app.modules.rooms.application.use_cases.complete_room import CompleteRoom
from app.modules.rooms.application.use_cases.create_room import CreateRoom
from app.modules.rooms.application.use_cases.get_invitation import GetInvitation
from app.modules.rooms.application.use_cases.join_room import JoinRoom
from app.modules.rooms.application.use_cases.leave_room import LeaveRoom
from app.modules.rooms.application.use_cases.preview_invitation import PreviewInvitation
from app.modules.rooms.application.use_cases.promote_member import PromoteMember
from app.modules.rooms.application.use_cases.rotate_invitation import RotateInvitation
from app.modules.rooms.application.use_cases.start_draw import StartDraw
from app.modules.rooms.domain.entities.membership import MembershipStatus, Role
from app.modules.rooms.domain.entities.room import ExchangeType, RoomSettings, RoomStatus
from app.modules.rooms.domain.errors import InvitationNotFound, RoomConflict, RoomNotFound
from app.modules.rooms.infrastructure.persistence.assignment import AssignmentModel
from app.modules.rooms.infrastructure.persistence.models import (
    InvitationModel,
    MembershipModel,
    RoomAuditModel,
    RoomModel,
)
from app.modules.users.domain.entities.user import User
from app.modules.users.infrastructure.persistence.models import UserModel
from app.modules.wishlists.application.use_cases.update_my_wishlist import UpdateMyWishlist


@dataclass(frozen=True)
class RoomFixture:
    container: AppContainer
    engine: AsyncEngine
    room_id: UUID
    users: tuple[User, User, User]
    invitation_code: str


@pytest_asyncio.fixture
async def room() -> AsyncIterator[RoomFixture]:
    url = os.getenv("SANTA_TEST_DATABASE_URL")
    if not url:
        pytest.skip("SANTA_TEST_DATABASE_URL is required for rooms integration tests")
    settings = Settings(database_url=SecretStr(url), telegram_bot_username="SantaTestBot")
    container = create_container(settings)
    engine = container.get(AsyncEngine)
    first, second, third = (User(uuid4(), label) for label in ("First", "Second", "Third"))
    users = first, second, third
    now = datetime.now(UTC)
    try:
        async with engine.begin() as conn:
            await conn.execute(
                insert(UserModel),
                [
                    {
                        "id": user.id,
                        "display_name": user.display_name,
                        "created_at": now,
                        "updated_at": now,
                    }
                    for user in users
                ],
            )
        created = await container.get(CreateRoom).execute(
            first, "Room fixture", True, RoomSettings(None, None, "RUB", None, ExchangeType.SECRET)
        )
        invitation = await container.get(GetInvitation).execute(first.id, created.id)
        yield RoomFixture(container, engine, created.id, users, invitation.code)
    finally:
        try:
            async with engine.begin() as conn:
                await conn.execute(delete(RoomModel).where(RoomModel.created_by == first.id))
                await conn.execute(delete(UserModel).where(UserModel.id.in_([u.id for u in users])))
        finally:
            await engine.dispose()


@pytest.mark.asyncio
async def test_concurrent_creation_stops_at_ten_open_rooms(room: RoomFixture) -> None:
    owner = room.users[0]
    rules = RoomSettings(None, None, "RUB", None, ExchangeType.SECRET)
    for _ in range(8):
        await room.container.get(CreateRoom).execute(owner, "Open", True, rules)

    results = await asyncio.gather(
        *(room.container.get(CreateRoom).execute(owner, "Last", True, rules) for _ in range(4)),
        return_exceptions=True,
    )
    assert [r.code for r in results if isinstance(r, RoomConflict)] == ["created_rooms_full"] * 3
    async with room.engine.connect() as conn:
        assert (
            await conn.scalar(
                select(func.count()).select_from(RoomModel).where(RoomModel.created_by == owner.id)
            )
            == 10
        )
    await room.container.get(CancelRoom).execute(owner.id, room.room_id)
    await room.container.get(CreateRoom).execute(owner, "Replacement", True, rules)


@pytest.mark.asyncio
async def test_concurrent_join_stops_at_a_thousand_active_members(room: RoomFixture) -> None:
    owner, second, third = room.users
    extra_ids = [uuid4() for _ in range(998)]
    now = datetime.now(UTC)
    try:
        async with room.engine.begin() as conn:
            await conn.execute(
                insert(UserModel),
                [
                    dict(id=user_id, display_name="Synthetic", created_at=now, updated_at=now)
                    for user_id in extra_ids
                ],
            )
            await conn.execute(
                insert(MembershipModel),
                [
                    dict(
                        id=uuid4(),
                        room_id=room.room_id,
                        user_id=user_id,
                        role=Role.ADMIN,
                        participates=True,
                        status=MembershipStatus.ACTIVE,
                        joined_at=now,
                    )
                    for user_id in extra_ids
                ],
            )
        results = await asyncio.gather(
            *(
                room.container.get(JoinRoom).execute(user.id, room.invitation_code)
                for user in (second, third)
            ),
            return_exceptions=True,
        )
        (failure,) = (r for r in results if isinstance(r, RoomConflict))
        assert failure.code == "room_full"
        winner, loser = (second, third) if results[1] is failure else (third, second)
        full = await room.container.get(JoinRoom).execute(winner.id, room.invitation_code)
        assert len(full.active_members) == 1_000
        preview = await room.container.get(PreviewInvitation).execute(
            loser.id, room.invitation_code
        )
        assert not preview.can_join
        await room.container.get(PromoteMember).execute(
            owner.id, room.room_id, full.require_member(winner.id).id
        )
        await room.container.get(LeaveRoom).execute(winner.id, room.room_id)
        await room.container.get(JoinRoom).execute(loser.id, room.invitation_code)
        started = await room.container.get(StartDraw).execute(owner.id, room.room_id)
        assert len(started.participants) == 1_000
        assert all(member.assignment is not None for member in started.participants)
    finally:
        async with room.engine.begin() as conn:
            await conn.execute(delete(RoomModel).where(RoomModel.id == room.room_id))
            await conn.execute(delete(UserModel).where(UserModel.id.in_(extra_ids)))


@pytest.mark.asyncio
async def test_outsider_writes_do_not_wait_for_a_locked_room(room: RoomFixture) -> None:
    _, outsider, _ = room.users
    async with room.engine.begin() as conn:
        await conn.execute(
            select(RoomModel.id).where(RoomModel.id == room.room_id).with_for_update()
        )
        async with asyncio.timeout(2):
            with pytest.raises(RoomNotFound):
                await room.container.get(CancelRoom).execute(outsider.id, room.room_id)
            with pytest.raises(RoomNotFound):
                await room.container.get(UpdateMyWishlist).execute(outsider.id, room.room_id, None)


@pytest.mark.asyncio
async def test_concurrent_retries_join_once_and_concurrent_admin_departures_keep_an_admin(
    room: RoomFixture,
) -> None:
    first, second, third = room.users
    joined = await asyncio.gather(
        *(room.container.get(JoinRoom).execute(second.id, room.invitation_code) for _ in range(8))
    )
    second_member = joined[0].require_member(second.id)
    assert {result.require_member(second.id).id for result in joined} == {second_member.id}
    await room.container.get(JoinRoom).execute(third.id, room.invitation_code)
    await room.container.get(PromoteMember).execute(first.id, room.room_id, second_member.id)
    results = await asyncio.gather(
        *(room.container.get(LeaveRoom).execute(user.id, room.room_id) for user in (first, second)),
        return_exceptions=True,
    )
    assert results.count(None) == 1
    (failure,) = (result for result in results if isinstance(result, RoomConflict))
    assert failure.code == "last_admin"

    async with room.engine.connect() as conn:
        active_admins = await conn.scalar(
            select(func.count())
            .select_from(MembershipModel)
            .where(
                MembershipModel.room_id == room.room_id,
                MembershipModel.status == MembershipStatus.ACTIVE,
                MembershipModel.role == Role.ADMIN,
            )
        )
        changes = await conn.scalars(
            select(RoomAuditModel.action).where(RoomAuditModel.room_id == room.room_id)
        )
        assert active_admins == 1
        assert set(changes) == {"admin_promoted", "member_left"}


@pytest.mark.asyncio
async def test_expired_code_and_concurrent_rotation_leave_a_single_current_code(
    room: RoomFixture,
) -> None:
    first, second, _ = room.users
    async with room.engine.begin() as conn:
        await conn.execute(
            update(InvitationModel)
            .where(InvitationModel.room_id == room.room_id)
            .values(expires_at=datetime.now(UTC) - timedelta(seconds=1))
        )
    with pytest.raises(InvitationNotFound):
        await room.container.get(PreviewInvitation).execute(second.id, room.invitation_code)

    rotated = await asyncio.gather(
        *(room.container.get(RotateInvitation).execute(first.id, room.room_id) for _ in range(2))
    )
    assert rotated[0].code != rotated[1].code
    assert all(invitation.expires_at is None for invitation in rotated)
    current = await room.container.get(GetInvitation).execute(first.id, room.room_id)
    (replaced,) = [invitation for invitation in rotated if invitation.code != current.code]
    with pytest.raises(InvitationNotFound):
        await room.container.get(JoinRoom).execute(second.id, replaced.code)
    preview = await room.container.get(PreviewInvitation).execute(second.id, current.code)
    assert preview.can_join


@pytest.mark.asyncio
async def test_active_room_rejects_join_cancel_and_departure(
    room: RoomFixture,
) -> None:
    first, second, third = room.users
    joined = await room.container.get(JoinRoom).execute(second.id, room.invitation_code)
    member = joined.require_member(second.id)
    # B4 will own the transition into active status. Seed it to verify the B2 transitions out.
    async with room.engine.begin() as conn:
        await conn.execute(
            update(RoomModel)
            .where(RoomModel.id == room.room_id)
            .values(status=RoomStatus.ACTIVE, started_at=datetime.now(UTC))
        )
    with pytest.raises(RoomConflict, match="registration is closed"):
        await room.container.get(JoinRoom).execute(third.id, room.invitation_code)
    with pytest.raises(RoomConflict):
        await room.container.get(CancelRoom).execute(first.id, room.room_id)

    with pytest.raises(RoomConflict, match="registration is closed"):
        await room.container.get(LeaveRoom).execute(second.id, room.room_id)
    async with room.engine.connect() as conn:
        record = (
            await conn.execute(
                select(MembershipModel.status, MembershipModel.left_at).where(
                    MembershipModel.id == member.id
                )
            )
        ).one()
        assert record.status == MembershipStatus.ACTIVE
        assert record.left_at is None
    completed = await room.container.get(CompleteRoom).execute(first.id, room.room_id)
    assert completed.status is RoomStatus.COMPLETED


@pytest.mark.asyncio
async def test_draw_rolls_back_without_outbox_and_concurrent_retry_creates_one_draw(
    room: RoomFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first, second, third = room.users
    for participant in (second, third):
        await room.container.get(JoinRoom).execute(participant.id, room.invitation_code)

    with monkeypatch.context() as overrides:

        async def broken_enqueue(self: object, *args: object) -> None:
            raise RuntimeError("queue failure")

        overrides.setattr(SqlAlchemyJobWriter, "enqueue", broken_enqueue)
        with pytest.raises(RuntimeError, match="queue failure"):
            await room.container.get(StartDraw).execute(first.id, room.room_id)
    async with room.engine.connect() as conn:
        assert (
            await conn.scalar(select(RoomModel.status).where(RoomModel.id == room.room_id))
            == RoomStatus.REGISTRATION
        )
        assert not await conn.scalar(
            select(AssignmentModel.id).where(AssignmentModel.room_id == room.room_id).limit(1)
        )

    draws = await asyncio.gather(
        *(room.container.get(StartDraw).execute(first.id, room.room_id) for _ in range(2)),
        return_exceptions=True,
    )
    assert sum(isinstance(result, RoomConflict) for result in draws) == 1
    async with room.engine.connect() as conn:
        pairs = (
            await conn.execute(
                select(
                    AssignmentModel.giver_membership_id, AssignmentModel.recipient_membership_id
                ).where(AssignmentModel.room_id == room.room_id)
            )
        ).all()
        assert len(pairs) == 3
        assert {giver for giver, _ in pairs} == {recipient for _, recipient in pairs}
        assert all(giver != recipient for giver, recipient in pairs)
        events = (
            await conn.scalars(
                select(NotificationJobModel.event).where(
                    NotificationJobModel.room_id == room.room_id
                )
            )
        ).all()
        assert events == [Event.DRAW_STARTED] * 3


@pytest.mark.asyncio
async def test_expired_jobs_are_reclaimed_and_429_delays_every_worker(room: RoomFixture) -> None:
    user = room.users[0]
    async with room.engine.begin() as conn:
        previous = (await conn.execute(select(TelegramDispatchModel.next_send_at))).scalar_one()
        await conn.execute(
            insert(UserIdentityModel).values(
                id=uuid4(),
                user_id=user.id,
                provider="telegram",
                provider_subject=str(user.id.int % (2**51) + 2**51),
                profile_data={},
            )
        )
    now = max(datetime(2000, 1, 1, tzinfo=UTC), previous + timedelta(seconds=1))
    writer = room.container.get(RoomsUnitOfWork)  # type: ignore[type-abstract]
    async with writer:
        await writer.jobs.enqueue(room.room_id, (user.id,), Event.REMINDER, now)
        await writer.commit()

    first = room.container.get(JobsUnitOfWork)  # type: ignore[type-abstract]
    second = room.container.get(JobsUnitOfWork)  # type: ignore[type-abstract]
    async with first:
        original = await first.queue.claim(now)
        await first.commit()
    assert original is not None
    assert original.room_id == room.room_id
    assert original.room_name == "Room fixture"
    async with second:
        assert await second.queue.claim(now + timedelta(seconds=2)) is None
        reclaimed = await second.queue.claim(now + timedelta(seconds=61))
        await second.commit()
    assert reclaimed is not None and reclaimed.id == original.id and reclaimed.attempts == 2
    assert reclaimed.lease_token != original.lease_token
    async with first:
        assert not await first.queue.finish(original, Delivery(), now + timedelta(seconds=62))
        await first.commit()
    async with second:
        assert await second.queue.finish(
            reclaimed,
            Delivery("telegram_rate_limited", retryable=True, retry_after=73),
            now + timedelta(seconds=62),
        )
        await second.commit()
    async with first:
        assert await first.queue.claim(now + timedelta(seconds=134)) is None
        final = await first.queue.claim(now + timedelta(seconds=136))
        await first.commit()
    assert final is not None and final.attempts == 3
    async with second:
        assert await second.queue.finish(final, Delivery(), now + timedelta(seconds=137))
        await second.commit()
    async with room.engine.connect() as conn:
        assert (
            await conn.scalar(
                select(NotificationJobModel.status).where(NotificationJobModel.id == final.id)
            )
            == JobStatus.SENT
        )
