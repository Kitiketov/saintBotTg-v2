import re
from base64 import b32encode
from datetime import datetime
from secrets import token_bytes
from uuid import UUID, uuid4

from sqlalchemy import func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.domain.entities.telegram_identity import public_telegram_username
from app.modules.auth.infrastructure.persistence.models import UserIdentityModel
from app.modules.auth.infrastructure.persistence.telegram_profile import telegram_username_for_user
from app.modules.rooms.application.ports.repository import RoomsRepository
from app.modules.rooms.domain.entities.assignment import AssignmentState
from app.modules.rooms.domain.entities.invitation import Invitation
from app.modules.rooms.domain.entities.membership import Membership, MembershipStatus, Role
from app.modules.rooms.domain.entities.room import (
    CLOSED_STATUSES,
    OPEN_STATUSES,
    Room,
    RoomScope,
    RoomStatus,
    RoomSummary,
)
from app.modules.rooms.domain.entities.system_stats import SystemStats
from app.modules.rooms.domain.errors import InvitationNotFound, RoomForbidden, RoomNotFound
from app.modules.rooms.infrastructure.persistence.assignment import AssignmentModel
from app.modules.rooms.infrastructure.persistence.mappers import (
    to_invitation,
    to_member,
    to_room,
    to_settings,
)
from app.modules.rooms.infrastructure.persistence.models import (
    InvitationModel,
    MembershipModel,
    RoomAuditModel,
    RoomModel,
)
from app.modules.rooms.infrastructure.persistence.queries import has_active_member
from app.modules.users.infrastructure.persistence.models import UserModel
from app.modules.wishlists.infrastructure.persistence.repository import wishlist_filled

INVITATION_CODE_PATTERN = r"[A-Z2-7]{8}"


class SqlAlchemyRoomsRepository(RoomsRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def system_stats(self, actor_id: UUID, admin_ids: tuple[str, ...]) -> SystemStats:
        if not admin_ids:
            raise RoomForbidden
        admin = (
            select(UserIdentityModel.id)
            .where(
                UserIdentityModel.user_id == actor_id,
                UserIdentityModel.provider == "telegram",
                UserIdentityModel.provider_subject.in_(admin_ids),
            )
            .exists()
        )
        participants = (
            select(func.count(MembershipModel.id))
            .join(RoomModel, RoomModel.id == MembershipModel.room_id)
            .where(
                RoomModel.status.in_(OPEN_STATUSES),
                MembershipModel.status == MembershipStatus.ACTIVE,
                MembershipModel.participates.is_(True),
            )
            .scalar_subquery()
        )
        result = await self._session.execute(
            select(
                select(func.count(UserModel.id)).scalar_subquery(),
                participants,
                select(func.count(RoomModel.id)).scalar_subquery(),
                select(func.count(RoomModel.id))
                .where(RoomModel.started_at.is_not(None))
                .scalar_subquery(),
            ).where(admin)
        )
        row = result.one_or_none()
        if row is None:
            raise RoomForbidden
        return SystemStats(*row)

    async def get(
        self, room_id: UUID, *, lock: bool = False, member_user_id: UUID | None = None
    ) -> Room:
        query = select(RoomModel).where(RoomModel.id == room_id)
        if member_user_id is not None:
            query = query.where(has_active_member(member_user_id))
        if lock:
            query = query.with_for_update()
        model = await self._session.scalar(query)
        if model is None:
            raise RoomNotFound
        memberships = await self._session.execute(
            select(
                MembershipModel,
                UserModel.display_name,
                wishlist_filled(),
                AssignmentModel.id,
                AssignmentModel.revealed_at.is_not(None),
                AssignmentModel.gift_ready_at.is_not(None),
                telegram_username_for_user(),
            )
            .join(UserModel, MembershipModel.user_id == UserModel.id)
            .outerjoin(AssignmentModel, AssignmentModel.giver_membership_id == MembershipModel.id)
            .where(MembershipModel.room_id == room_id)
            .order_by(MembershipModel.joined_at, MembershipModel.id)
        )
        return to_room(
            model,
            tuple(
                to_member(
                    member,
                    name,
                    filled,
                    AssignmentState(revealed, ready) if aid else None,
                    public_telegram_username(username),
                )
                for member, name, filled, aid, revealed, ready, username in memberships
            ),
        )

    async def list_for_user(
        self, actor_id: UUID, scope: RoomScope | None, limit: int, offset: int
    ) -> list[RoomSummary]:
        if offset >= 2**63:
            return []
        query = (
            select(RoomModel, MembershipModel, UserModel.display_name, wishlist_filled())
            .join(MembershipModel, RoomModel.id == MembershipModel.room_id)
            .join(UserModel, MembershipModel.user_id == UserModel.id)
            .where(
                MembershipModel.user_id == actor_id,
                MembershipModel.status == MembershipStatus.ACTIVE,
            )
            .order_by(RoomModel.created_at.desc(), RoomModel.id.desc())
            .limit(limit)
            .offset(offset)
        )
        if scope is not None:
            statuses = OPEN_STATUSES if scope is RoomScope.ACTIVE else CLOSED_STATUSES
            query = query.where(RoomModel.status.in_(statuses))
        rooms = await self._session.execute(query)
        return [
            RoomSummary(
                room.id,
                room.name,
                RoomStatus(room.status),
                to_settings(room),
                to_member(member, name, filled),
            )
            for room, member, name, filled in rooms
        ]

    async def lock_creator_and_count_open_rooms(self, user_id: UUID) -> int:
        creator = await self._session.scalar(
            select(UserModel.id).where(UserModel.id == user_id).with_for_update(key_share=True)
        )
        if creator is None:
            raise RoomNotFound
        return (
            await self._session.scalar(
                select(func.count(RoomModel.id)).where(
                    RoomModel.created_by == creator, RoomModel.status.in_(OPEN_STATUSES)
                )
            )
            or 0
        )

    async def create(self, room: Room, actor_id: UUID, now: datetime) -> None:
        member = room.require_member(actor_id)
        settings = room.settings
        self._session.add(
            RoomModel(
                id=room.id,
                created_by=actor_id,
                name=room.name,
                status=room.status,
                created_at=now,
                budget_min=settings.budget_min,
                budget_max=settings.budget_max,
                currency=settings.currency,
                exchange_date=settings.exchange_date,
                exchange_type=settings.exchange_type,
            )
        )
        await self._session.flush()
        self._session.add(
            MembershipModel(
                id=member.id,
                room_id=room.id,
                user_id=member.user_id,
                role=member.role,
                participates=member.participates,
                status=member.status,
                joined_at=member.joined_at,
            )
        )

    async def update_settings(self, room: Room) -> None:
        settings = room.settings
        await self._session.execute(
            update(RoomModel)
            .where(RoomModel.id == room.id)
            .values(
                name=room.name,
                budget_min=settings.budget_min,
                budget_max=settings.budget_max,
                currency=settings.currency,
                exchange_date=settings.exchange_date,
                exchange_type=settings.exchange_type,
            )
        )

    async def close(self, room_id: UUID, status: RoomStatus, now: datetime) -> None:
        await self._session.execute(
            update(RoomModel).where(RoomModel.id == room_id).values(status=status, completed_at=now)
        )

    async def activate(self, room_id: UUID, now: datetime) -> None:
        await self._session.execute(
            update(RoomModel)
            .where(RoomModel.id == room_id)
            .values(status=RoomStatus.ACTIVE, started_at=now)
        )

    async def add_member(self, room_id: UUID, user_id: UUID, now: datetime) -> None:
        self._session.add(
            MembershipModel(
                id=uuid4(),
                room_id=room_id,
                user_id=user_id,
                role=Role.MEMBER,
                participates=True,
                status=MembershipStatus.ACTIVE,
                joined_at=now,
            )
        )

    async def update_member(self, member: Membership) -> None:
        await self._session.execute(
            update(MembershipModel)
            .where(MembershipModel.id == member.id)
            .values(
                role=member.role,
                participates=member.participates,
                status=member.status,
                joined_at=member.joined_at,
                left_at=member.left_at,
            )
        )

    async def invitation_for_code(self, code: str, now: datetime) -> Invitation:
        normalized = code.strip().upper()
        if not re.fullmatch(INVITATION_CODE_PATTERN, normalized):
            raise InvitationNotFound
        invitation = await self._session.scalar(
            select(InvitationModel).where(
                InvitationModel.code == normalized,
                InvitationModel.revoked_at.is_(None),
                or_(InvitationModel.expires_at.is_(None), InvitationModel.expires_at > now),
            )
        )
        if invitation is None:
            raise InvitationNotFound
        return to_invitation(invitation)

    async def invitation_for_room(self, room_id: UUID, now: datetime) -> Invitation:
        invitation = await self._session.scalar(
            select(InvitationModel).where(
                InvitationModel.room_id == room_id,
                InvitationModel.code.regexp_match(f"^{INVITATION_CODE_PATTERN}$"),
                InvitationModel.revoked_at.is_(None),
                or_(InvitationModel.expires_at.is_(None), InvitationModel.expires_at > now),
            )
        )
        if invitation is None:
            raise InvitationNotFound
        return to_invitation(invitation)

    async def issue_invitation(self, room_id: UUID, now: datetime) -> Invitation:
        for _ in range(5):
            code = b32encode(token_bytes(5)).decode("ascii")
            issued = await self._session.scalar(
                insert(InvitationModel)
                .values(id=uuid4(), room_id=room_id, code=code, created_at=now)
                .on_conflict_do_nothing(constraint="uq_room_invitations_code")
                .returning(InvitationModel.id)
            )
            if issued is not None:
                return Invitation(room_id, code, None)
        raise RuntimeError("Unable to issue a unique room invitation")

    async def revoke_invitation(self, room_id: UUID, now: datetime) -> bool:
        revoked = await self._session.scalar(
            update(InvitationModel)
            .where(InvitationModel.room_id == room_id, InvitationModel.revoked_at.is_(None))
            .values(revoked_at=now)
            .returning(InvitationModel.id)
        )
        return revoked is not None

    async def audit(
        self,
        room_id: UUID,
        actor_id: UUID,
        action: str,
        now: datetime,
        *,
        member_id: UUID | None = None,
    ) -> None:
        self._session.add(
            RoomAuditModel(
                id=uuid4(),
                room_id=room_id,
                actor_id=actor_id,
                action=action,
                created_at=now,
                safe_metadata={"member_id": str(member_id)} if member_id is not None else {},
            )
        )
