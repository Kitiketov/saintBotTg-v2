from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.publication_view_kind import PublicationViewKind

if TYPE_CHECKING:
    from ..models.publication_content import PublicationContent


T = TypeVar("T", bound="PublicationView")


@_attrs_define
class PublicationView:
    """
    Attributes:
        id (UUID):
        revision (int):
        kind (PublicationViewKind):
        content (PublicationContent):
        room_id (None | UUID):
        inline_query (None | str):
        bot_chat_url (None | str):
    """

    id: UUID
    revision: int
    kind: PublicationViewKind
    content: PublicationContent
    room_id: None | UUID
    inline_query: None | str
    bot_chat_url: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        revision = self.revision

        kind = self.kind.value

        content = self.content.to_dict()

        room_id: None | str
        if isinstance(self.room_id, UUID):
            room_id = str(self.room_id)
        else:
            room_id = self.room_id

        inline_query: None | str
        inline_query = self.inline_query

        bot_chat_url: None | str
        bot_chat_url = self.bot_chat_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "revision": revision,
                "kind": kind,
                "content": content,
                "room_id": room_id,
                "inline_query": inline_query,
                "bot_chat_url": bot_chat_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.publication_content import PublicationContent

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        revision = d.pop("revision")

        kind = PublicationViewKind(d.pop("kind"))

        content = PublicationContent.from_dict(d.pop("content"))

        def _parse_room_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                room_id_type_0 = UUID(data)

                return room_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        room_id = _parse_room_id(d.pop("room_id"))

        def _parse_inline_query(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        inline_query = _parse_inline_query(d.pop("inline_query"))

        def _parse_bot_chat_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        bot_chat_url = _parse_bot_chat_url(d.pop("bot_chat_url"))

        publication_view = cls(
            id=id,
            revision=revision,
            kind=kind,
            content=content,
            room_id=room_id,
            inline_query=inline_query,
            bot_chat_url=bot_chat_url,
        )

        publication_view.additional_properties = d
        return publication_view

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
