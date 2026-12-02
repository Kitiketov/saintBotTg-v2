from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.room_status import RoomStatus

if TYPE_CHECKING:
    from ..models.membership import Membership
    from ..models.room_settings import RoomSettings


T = TypeVar("T", bound="RoomSummary")


@_attrs_define
class RoomSummary:
    """
    Attributes:
        id (UUID):
        name (str):
        status (RoomStatus):
        my_membership (Membership):
        settings (RoomSettings):
    """

    id: UUID
    name: str
    status: RoomStatus
    my_membership: Membership
    settings: RoomSettings
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        status = self.status.value

        my_membership = self.my_membership.to_dict()

        settings = self.settings.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "status": status,
                "my_membership": my_membership,
                "settings": settings,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.membership import Membership
        from ..models.room_settings import RoomSettings

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        status = RoomStatus(d.pop("status"))

        my_membership = Membership.from_dict(d.pop("my_membership"))

        settings = RoomSettings.from_dict(d.pop("settings"))

        room_summary = cls(
            id=id,
            name=name,
            status=status,
            my_membership=my_membership,
            settings=settings,
        )

        room_summary.additional_properties = d
        return room_summary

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
