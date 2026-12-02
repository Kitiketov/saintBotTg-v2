from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.room_status import RoomStatus

if TYPE_CHECKING:
    from ..models.assignment_state import AssignmentState
    from ..models.capabilities import Capabilities
    from ..models.membership import Membership
    from ..models.room_settings import RoomSettings
    from ..models.room_stats import RoomStats


T = TypeVar("T", bound="RoomDetail")


@_attrs_define
class RoomDetail:
    """
    Attributes:
        id (UUID):
        name (str):
        status (RoomStatus):
        my_membership (Membership):
        settings (RoomSettings):
        stats (RoomStats):
        assignment (AssignmentState | None):
        capabilities (Capabilities):
    """

    id: UUID
    name: str
    status: RoomStatus
    my_membership: Membership
    settings: RoomSettings
    stats: RoomStats
    assignment: AssignmentState | None
    capabilities: Capabilities
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.assignment_state import AssignmentState

        id = str(self.id)

        name = self.name

        status = self.status.value

        my_membership = self.my_membership.to_dict()

        settings = self.settings.to_dict()

        stats = self.stats.to_dict()

        assignment: dict[str, Any] | None
        if isinstance(self.assignment, AssignmentState):
            assignment = self.assignment.to_dict()
        else:
            assignment = self.assignment

        capabilities = self.capabilities.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "status": status,
                "my_membership": my_membership,
                "settings": settings,
                "stats": stats,
                "assignment": assignment,
                "capabilities": capabilities,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.assignment_state import AssignmentState
        from ..models.capabilities import Capabilities
        from ..models.membership import Membership
        from ..models.room_settings import RoomSettings
        from ..models.room_stats import RoomStats

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        status = RoomStatus(d.pop("status"))

        my_membership = Membership.from_dict(d.pop("my_membership"))

        settings = RoomSettings.from_dict(d.pop("settings"))

        stats = RoomStats.from_dict(d.pop("stats"))

        def _parse_assignment(data: object) -> AssignmentState | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                assignment_type_0 = AssignmentState.from_dict(data)

                return assignment_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AssignmentState | None, data)

        assignment = _parse_assignment(d.pop("assignment"))

        capabilities = Capabilities.from_dict(d.pop("capabilities"))

        room_detail = cls(
            id=id,
            name=name,
            status=status,
            my_membership=my_membership,
            settings=settings,
            stats=stats,
            assignment=assignment,
            capabilities=capabilities,
        )

        room_detail.additional_properties = d
        return room_detail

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
