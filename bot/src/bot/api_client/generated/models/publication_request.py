from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.publication_request_kind import PublicationRequestKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.publication_content import PublicationContent


T = TypeVar("T", bound="PublicationRequest")


@_attrs_define
class PublicationRequest:
    """
    Attributes:
        kind (PublicationRequestKind):
        revision (int):
        content (PublicationContent):
        room_id (None | Unset | UUID):
    """

    kind: PublicationRequestKind
    revision: int
    content: PublicationContent
    room_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        revision = self.revision

        content = self.content.to_dict()

        room_id: None | str | Unset
        if isinstance(self.room_id, Unset):
            room_id = UNSET
        elif isinstance(self.room_id, UUID):
            room_id = str(self.room_id)
        else:
            room_id = self.room_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "revision": revision,
                "content": content,
            }
        )
        if room_id is not UNSET:
            field_dict["room_id"] = room_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.publication_content import PublicationContent

        d = dict(src_dict)
        kind = PublicationRequestKind(d.pop("kind"))

        revision = d.pop("revision")

        content = PublicationContent.from_dict(d.pop("content"))

        def _parse_room_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                room_id_type_0 = UUID(data)

                return room_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        room_id = _parse_room_id(d.pop("room_id", UNSET))

        publication_request = cls(
            kind=kind,
            revision=revision,
            content=content,
            room_id=room_id,
        )

        publication_request.additional_properties = d
        return publication_request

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
