from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import Select, delete, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.application.ports.repository import AuthRepository
from app.modules.auth.domain.entities.session import AuthenticatedSession, SessionKind
from app.modules.auth.domain.entities.telegram_identity import TelegramIdentity
from app.modules.auth.infrastructure.persistence.models import SessionModel, UserIdentityModel
from app.modules.users.domain.entities.user import User
from app.modules.users.infrastructure.persistence.mappers import to_user
from app.modules.users.infrastructure.persistence.models import UserModel


class SqlAlchemyAuthRepository(AuthRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def resolve_user(self, identity: TelegramIdentity, now: datetime) -> User:
        existing = await self._session.execute(self._telegram_user(identity.subject))
        account = existing.one_or_none()
        if account is None:
            candidate = UserModel(
                id=uuid4(),
                display_name=identity.display_name or "Участник",
                created_at=now,
                updated_at=now,
            )
            self._session.add(candidate)
            await self._session.flush()
            inserted = await self._session.scalar(
                insert(UserIdentityModel)
                .values(
                    id=uuid4(),
                    user_id=candidate.id,
                    provider="telegram",
                    provider_subject=identity.subject,
                    profile_data=identity.profile_data or {},
                )
                .on_conflict_do_nothing(constraint="uq_user_identities_provider_subject")
                .returning(UserIdentityModel.id)
            )
            if inserted is not None:
                return to_user(candidate)

            # The competing login committed the winning identity. PostgreSQL READ COMMITTED
            # makes it visible to this next statement after the unique conflict.
            await self._session.delete(candidate)
            account = (await self._session.execute(self._telegram_user(identity.subject))).one()

        model, identity_model = account
        if identity.display_name and identity.display_name != model.display_name:
            model.display_name = identity.display_name
            model.updated_at = now
        if identity.profile_data is not None:
            identity_model.profile_data = {**identity_model.profile_data, **identity.profile_data}
        return to_user(model)

    @staticmethod
    def _telegram_user(subject: str) -> Select[UserModel, UserIdentityModel]:
        return (
            select(UserModel, UserIdentityModel)
            .join(UserIdentityModel, UserIdentityModel.user_id == UserModel.id)
            .where(
                UserIdentityModel.provider == "telegram",
                UserIdentityModel.provider_subject == subject,
            )
        )

    async def add_session(
        self, user_id: UUID, kind: SessionKind, token_hash: str, expires_at: datetime
    ) -> None:
        self._session.add(
            SessionModel(
                id=uuid4(),
                user_id=user_id,
                kind=kind.value,
                token_hash=token_hash,
                expires_at=expires_at,
            )
        )

    async def find_session(
        self,
        token_hash: str,
        kind: SessionKind,
        now: datetime,
        *,
        telegram_subject: str | None = None,
    ) -> AuthenticatedSession | None:
        query = (
            select(SessionModel.id, UserModel)
            .join(UserModel, UserModel.id == SessionModel.user_id)
            .where(
                SessionModel.token_hash == token_hash,
                SessionModel.kind == kind.value,
                SessionModel.expires_at > now,
                SessionModel.revoked_at.is_(None),
            )
        )
        if telegram_subject is not None:
            query = query.where(
                select(UserIdentityModel.id)
                .where(
                    UserIdentityModel.user_id == UserModel.id,
                    UserIdentityModel.provider == "telegram",
                    UserIdentityModel.provider_subject == telegram_subject,
                )
                .exists()
            )
        result = await self._session.execute(query)
        row = result.one_or_none()
        if row is None:
            return None
        session_id, user = row
        return AuthenticatedSession(id=session_id, user=to_user(user), kind=kind)

    async def revoke_session(self, session_id: UUID, now: datetime) -> None:
        await self._session.execute(
            update(SessionModel)
            .where(SessionModel.id == session_id, SessionModel.revoked_at.is_(None))
            .values(revoked_at=now)
        )

    async def remove_inactive_sessions(self, now: datetime, limit: int) -> int:
        inactive = (
            select(SessionModel.id)
            .where(or_(SessionModel.expires_at <= now, SessionModel.revoked_at.is_not(None)))
            .limit(limit)
            .with_for_update(skip_locked=True)
            .cte()
        )
        removed = await self._session.scalars(
            delete(SessionModel)
            .where(SessionModel.id.in_(select(inactive.c.id)))
            .returning(SessionModel.id)
        )
        return len(removed.all())
