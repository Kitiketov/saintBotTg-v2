from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field
from dateutil.parser import isoparse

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
    """

    recipient: User
    wishlist: Wishlist
    gift_ready: bool
    revealed_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        recipient = self.recipient.to_dict()

        wishlist = self.wishlist.to_dict()

        gift_ready = self.gift_ready

        revealed_at = self.revealed_at.isoformat()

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

        revealed_assignment = cls(
            recipient=recipient,
            wishlist=wishlist,
            gift_ready=gift_ready,
            revealed_at=revealed_at,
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
