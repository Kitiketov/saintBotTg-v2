from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.membership_status import MembershipStatus
from ..models.role import Role
from ..types import UNSET, Unset

T = TypeVar("T", bound="Membership")


@_attrs_define
class Membership:
    """
    Attributes:
        id (UUID):
        user_id (UUID):
        display_name (str):
        role (Role):
        participates (bool):
        status (MembershipStatus):
        wishlist_filled (bool):
        telegram_username (None | str | Unset):
    """

    id: UUID
    user_id: UUID
    display_name: str
    role: Role
    participates: bool
    status: MembershipStatus
    wishlist_filled: bool
    telegram_username: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        user_id = str(self.user_id)

        display_name = self.display_name

        role = self.role.value

        participates = self.participates

        status = self.status.value

        wishlist_filled = self.wishlist_filled

        telegram_username: None | str | Unset
        if isinstance(self.telegram_username, Unset):
            telegram_username = UNSET
        else:
            telegram_username = self.telegram_username

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "user_id": user_id,
                "display_name": display_name,
                "role": role,
                "participates": participates,
                "status": status,
                "wishlist_filled": wishlist_filled,
            }
        )
        if telegram_username is not UNSET:
            field_dict["telegram_username"] = telegram_username

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        user_id = UUID(d.pop("user_id"))

        display_name = d.pop("display_name")

        role = Role(d.pop("role"))

        participates = d.pop("participates")

        status = MembershipStatus(d.pop("status"))

        wishlist_filled = d.pop("wishlist_filled")

        def _parse_telegram_username(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        telegram_username = _parse_telegram_username(d.pop("telegram_username", UNSET))

        membership = cls(
            id=id,
            user_id=user_id,
            display_name=display_name,
            role=role,
            participates=participates,
            status=status,
            wishlist_filled=wishlist_filled,
            telegram_username=telegram_username,
        )

        membership.additional_properties = d
        return membership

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
