import asyncio

from alembic import context
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import Settings
from app.infrastructure.db.base import Base
from app.infrastructure.db.idempotency import CreationRequestModel
from app.modules.auth.infrastructure.persistence.models import SessionModel, UserIdentityModel
from app.modules.media.infrastructure.persistence.models import MediaFileModel
from app.modules.notifications.infrastructure.persistence.models import (
    NotificationJobModel,
    PublicationModel,
    TelegramChannelModel,
    TelegramDispatchModel,
)
from app.modules.rooms.infrastructure.persistence.assignment import AssignmentModel
from app.modules.rooms.infrastructure.persistence.models import (
    InvitationModel,
    MembershipModel,
    RoomAuditModel,
    RoomModel,
)
from app.modules.users.infrastructure.persistence.models import UserModel
from app.modules.wishlists.infrastructure.persistence.models import (
    WishlistItemMediaModel,
    WishlistItemModel,
    WishlistModel,
)

target_metadata = Base.metadata
assert all(
    model.metadata is target_metadata
    for model in (
        CreationRequestModel,
        SessionModel,
        UserIdentityModel,
        UserModel,
        RoomModel,
        MembershipModel,
        InvitationModel,
        RoomAuditModel,
        MediaFileModel,
        WishlistModel,
        WishlistItemModel,
        WishlistItemMediaModel,
        AssignmentModel,
        NotificationJobModel,
        PublicationModel,
        TelegramChannelModel,
        TelegramDispatchModel,
    )
)


def run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_online(url: str) -> None:
    engine = create_async_engine(url, poolclass=NullPool, hide_parameters=True)
    try:
        async with engine.connect() as connection:
            await connection.run_sync(run_migrations)
    finally:
        await engine.dispose()


def main() -> None:
    url = Settings().database_url.get_secret_value()
    if context.is_offline_mode():
        context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
        with context.begin_transaction():
            context.run_migrations()
    else:
        asyncio.run(run_online(url))


main()
