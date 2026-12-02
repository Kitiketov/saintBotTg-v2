from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="Capabilities")


@_attrs_define
class Capabilities:
    """
    Attributes:
        start_draw (bool):
        edit_settings (bool):
        manage_members (bool):
        manage_admins (bool):
        edit_wishlist (bool):
        reveal_recipient (bool):
        mark_gift_ready (bool):
        leave_room (bool):
        rotate_invitation (bool):
        complete_room (bool):
        send_reminder (bool):
        cancel_room (bool | Unset):  Default: False.
        set_participation (bool | Unset):  Default: False.
        revoke_invitation (bool | Unset):  Default: False.
    """

    start_draw: bool
    edit_settings: bool
    manage_members: bool
    manage_admins: bool
    edit_wishlist: bool
    reveal_recipient: bool
    mark_gift_ready: bool
    leave_room: bool
    rotate_invitation: bool
    complete_room: bool
    send_reminder: bool
    cancel_room: bool | Unset = False
    set_participation: bool | Unset = False
    revoke_invitation: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        start_draw = self.start_draw

        edit_settings = self.edit_settings

        manage_members = self.manage_members

        manage_admins = self.manage_admins

        edit_wishlist = self.edit_wishlist

        reveal_recipient = self.reveal_recipient

        mark_gift_ready = self.mark_gift_ready

        leave_room = self.leave_room

        rotate_invitation = self.rotate_invitation

        complete_room = self.complete_room

        send_reminder = self.send_reminder

        cancel_room = self.cancel_room

        set_participation = self.set_participation

        revoke_invitation = self.revoke_invitation

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "start_draw": start_draw,
                "edit_settings": edit_settings,
                "manage_members": manage_members,
                "manage_admins": manage_admins,
                "edit_wishlist": edit_wishlist,
                "reveal_recipient": reveal_recipient,
                "mark_gift_ready": mark_gift_ready,
                "leave_room": leave_room,
                "rotate_invitation": rotate_invitation,
                "complete_room": complete_room,
                "send_reminder": send_reminder,
            }
        )
        if cancel_room is not UNSET:
            field_dict["cancel_room"] = cancel_room
        if set_participation is not UNSET:
            field_dict["set_participation"] = set_participation
        if revoke_invitation is not UNSET:
            field_dict["revoke_invitation"] = revoke_invitation

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        start_draw = d.pop("start_draw")

        edit_settings = d.pop("edit_settings")

        manage_members = d.pop("manage_members")

        manage_admins = d.pop("manage_admins")

        edit_wishlist = d.pop("edit_wishlist")

        reveal_recipient = d.pop("reveal_recipient")

        mark_gift_ready = d.pop("mark_gift_ready")

        leave_room = d.pop("leave_room")

        rotate_invitation = d.pop("rotate_invitation")

        complete_room = d.pop("complete_room")

        send_reminder = d.pop("send_reminder")

        cancel_room = d.pop("cancel_room", UNSET)

        set_participation = d.pop("set_participation", UNSET)

        revoke_invitation = d.pop("revoke_invitation", UNSET)

        capabilities = cls(
            start_draw=start_draw,
            edit_settings=edit_settings,
            manage_members=manage_members,
            manage_admins=manage_admins,
            edit_wishlist=edit_wishlist,
            reveal_recipient=reveal_recipient,
            mark_gift_ready=mark_gift_ready,
            leave_room=leave_room,
            rotate_invitation=rotate_invitation,
            complete_room=complete_room,
            send_reminder=send_reminder,
            cancel_room=cancel_room,
            set_participation=set_participation,
            revoke_invitation=revoke_invitation,
        )

        capabilities.additional_properties = d
        return capabilities

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
