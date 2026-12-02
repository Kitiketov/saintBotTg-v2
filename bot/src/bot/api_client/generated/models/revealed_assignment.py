from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field
from dateutil.parser import isoparse

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.user import User
    from ..models.wishlist import Wishlist


T = TypeVar("T", bound="RevealedAssignment")


@_attrs_define
class RevealedAssignment:
    """
    Attributes:
        recipient (User):
        wishlist (Wishlist):
        gift_ready (bool):
        revealed_at (datetime.datetime):
        recipient_telegram_username (None | str | Unset):
    """

    recipient: User
    wishlist: Wishlist
    gift_ready: bool
    revealed_at: datetime.datetime
    recipient_telegram_username: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        recipient = self.recipient.to_dict()

        wishlist = self.wishlist.to_dict()

        gift_ready = self.gift_ready

        revealed_at = self.revealed_at.isoformat()

        recipient_telegram_username: None | str | Unset
        if isinstance(self.recipient_telegram_username, Unset):
            recipient_telegram_username = UNSET
        else:
            recipient_telegram_username = self.recipient_telegram_username

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "recipient": recipient,
                "wishlist": wishlist,
                "gift_ready": gift_ready,
                "revealed_at": revealed_at,
            }
        )
        if recipient_telegram_username is not UNSET:
            field_dict["recipient_telegram_username"] = recipient_telegram_username

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.user import User
        from ..models.wishlist import Wishlist

        d = dict(src_dict)
        recipient = User.from_dict(d.pop("recipient"))

        wishlist = Wishlist.from_dict(d.pop("wishlist"))

        gift_ready = d.pop("gift_ready")

        revealed_at = isoparse(d.pop("revealed_at"))

        def _parse_recipient_telegram_username(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        recipient_telegram_username = _parse_recipient_telegram_username(
            d.pop("recipient_telegram_username", UNSET)
        )

        revealed_assignment = cls(
            recipient=recipient,
            wishlist=wishlist,
            gift_ready=gift_ready,
            revealed_at=revealed_at,
            recipient_telegram_username=recipient_telegram_username,
        )

        revealed_assignment.additional_properties = d
        return revealed_assignment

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
