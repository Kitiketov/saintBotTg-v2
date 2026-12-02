from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="RoomStats")


@_attrs_define
class RoomStats:
    """
    Attributes:
        participants (int):
        wishlists_filled (int):
        gifts_ready (int):
    """

    participants: int
    wishlists_filled: int
    gifts_ready: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        participants = self.participants

        wishlists_filled = self.wishlists_filled

        gifts_ready = self.gifts_ready

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "participants": participants,
                "wishlists_filled": wishlists_filled,
                "gifts_ready": gifts_ready,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        participants = d.pop("participants")

        wishlists_filled = d.pop("wishlists_filled")

        gifts_ready = d.pop("gifts_ready")

        room_stats = cls(
            participants=participants,
            wishlists_filled=wishlists_filled,
            gifts_ready=gifts_ready,
        )

        room_stats.additional_properties = d
        return room_stats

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
