from app.core.config import Settings
from app.di import AppContainer
from app.modules.rooms.application.invitation_settings import InvitationSettings
from app.modules.rooms.application.ports.unit_of_work import RoomsUnitOfWork
from app.modules.rooms.application.use_cases.cancel_room import CancelRoom
from app.modules.rooms.application.use_cases.complete_room import CompleteRoom
from app.modules.rooms.application.use_cases.create_room import CreateRoom
from app.modules.rooms.application.use_cases.demote_admin import DemoteAdmin
from app.modules.rooms.application.use_cases.get_invitation import GetInvitation
from app.modules.rooms.application.use_cases.get_room import GetRoom
from app.modules.rooms.application.use_cases.join_room import JoinRoom
from app.modules.rooms.application.use_cases.leave_room import LeaveRoom
from app.modules.rooms.application.use_cases.list_members import ListMembers
from app.modules.rooms.application.use_cases.list_rooms import ListRooms
from app.modules.rooms.application.use_cases.preview_invitation import PreviewInvitation
from app.modules.rooms.application.use_cases.promote_member import PromoteMember
from app.modules.rooms.application.use_cases.remove_member import RemoveMember
from app.modules.rooms.application.use_cases.revoke_invitation import RevokeInvitation
from app.modules.rooms.application.use_cases.rotate_invitation import RotateInvitation
from app.modules.rooms.application.use_cases.set_participation import SetParticipation
from app.modules.rooms.application.use_cases.update_room import UpdateRoom
from app.modules.rooms.infrastructure.persistence.unit_of_work import SqlAlchemyRoomsUnitOfWork

USE_CASES = (
    CancelRoom,
    CompleteRoom,
    CreateRoom,
    DemoteAdmin,
    GetInvitation,
    GetRoom,
    JoinRoom,
    LeaveRoom,
    ListMembers,
    ListRooms,
    PreviewInvitation,
    PromoteMember,
    RemoveMember,
    RevokeInvitation,
    RotateInvitation,
    SetParticipation,
    UpdateRoom,
)


def attach_rooms(container: AppContainer, settings: Settings) -> None:
    container.share(
        InvitationSettings,
        InvitationSettings(settings.telegram_bot_username, settings.invitation_ttl_seconds),
    )
    container.register(RoomsUnitOfWork, SqlAlchemyRoomsUnitOfWork)
    for use_case in USE_CASES:
        container.register(use_case)
