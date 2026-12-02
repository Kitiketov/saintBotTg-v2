from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.publication_content_entities_item import (
        PublicationContentEntitiesItem,
    )
    from ..models.publication_content_link_preview_options_type_0 import (
        PublicationContentLinkPreviewOptionsType0,
    )


T = TypeVar("T", bound="PublicationContent")


@_attrs_define
class PublicationContent:
    """
    Attributes:
        text (str | Unset):  Default: ''.
        photo_id (None | str | Unset):
        entities (list[PublicationContentEntitiesItem] | Unset):
        link_preview_options (None | PublicationContentLinkPreviewOptionsType0 | Unset):
        show_caption_above_media (bool | Unset):  Default: False.
        has_media_spoiler (bool | Unset):  Default: False.
        button_text (None | str | Unset):
        button_url (None | str | Unset):
    """

    text: str | Unset = ""
    photo_id: None | str | Unset = UNSET
    entities: list[PublicationContentEntitiesItem] | Unset = UNSET
    link_preview_options: None | PublicationContentLinkPreviewOptionsType0 | Unset = (
        UNSET
    )
    show_caption_above_media: bool | Unset = False
    has_media_spoiler: bool | Unset = False
    button_text: None | str | Unset = UNSET
    button_url: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.publication_content_link_preview_options_type_0 import (
            PublicationContentLinkPreviewOptionsType0,
        )

        text = self.text

        photo_id: None | str | Unset
        if isinstance(self.photo_id, Unset):
            photo_id = UNSET
        else:
            photo_id = self.photo_id

        entities: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.entities, Unset):
            entities = []
            for entities_item_data in self.entities:
                entities_item = entities_item_data.to_dict()
                entities.append(entities_item)

        link_preview_options: dict[str, Any] | None | Unset
        if isinstance(self.link_preview_options, Unset):
            link_preview_options = UNSET
        elif isinstance(
            self.link_preview_options, PublicationContentLinkPreviewOptionsType0
        ):
            link_preview_options = self.link_preview_options.to_dict()
        else:
            link_preview_options = self.link_preview_options

        show_caption_above_media = self.show_caption_above_media

        has_media_spoiler = self.has_media_spoiler

        button_text: None | str | Unset
        if isinstance(self.button_text, Unset):
            button_text = UNSET
        else:
            button_text = self.button_text

        button_url: None | str | Unset
        if isinstance(self.button_url, Unset):
            button_url = UNSET
        else:
            button_url = self.button_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if text is not UNSET:
            field_dict["text"] = text
        if photo_id is not UNSET:
            field_dict["photo_id"] = photo_id
        if entities is not UNSET:
            field_dict["entities"] = entities
        if link_preview_options is not UNSET:
            field_dict["link_preview_options"] = link_preview_options
        if show_caption_above_media is not UNSET:
            field_dict["show_caption_above_media"] = show_caption_above_media
        if has_media_spoiler is not UNSET:
            field_dict["has_media_spoiler"] = has_media_spoiler
        if button_text is not UNSET:
            field_dict["button_text"] = button_text
        if button_url is not UNSET:
            field_dict["button_url"] = button_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.publication_content_entities_item import (
            PublicationContentEntitiesItem,
        )
        from ..models.publication_content_link_preview_options_type_0 import (
            PublicationContentLinkPreviewOptionsType0,
        )

        d = dict(src_dict)
        text = d.pop("text", UNSET)

        def _parse_photo_id(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        photo_id = _parse_photo_id(d.pop("photo_id", UNSET))

        _entities = d.pop("entities", UNSET)
        entities: list[PublicationContentEntitiesItem] | Unset = UNSET
        if _entities is not UNSET:
            entities = []
            for entities_item_data in _entities:
                entities_item = PublicationContentEntitiesItem.from_dict(
                    entities_item_data
                )

                entities.append(entities_item)

        def _parse_link_preview_options(
            data: object,
        ) -> None | PublicationContentLinkPreviewOptionsType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                link_preview_options_type_0 = (
                    PublicationContentLinkPreviewOptionsType0.from_dict(data)
                )

                return link_preview_options_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PublicationContentLinkPreviewOptionsType0 | Unset, data)

        link_preview_options = _parse_link_preview_options(
            d.pop("link_preview_options", UNSET)
        )

        show_caption_above_media = d.pop("show_caption_above_media", UNSET)

        has_media_spoiler = d.pop("has_media_spoiler", UNSET)

        def _parse_button_text(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        button_text = _parse_button_text(d.pop("button_text", UNSET))

        def _parse_button_url(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        button_url = _parse_button_url(d.pop("button_url", UNSET))

        publication_content = cls(
            text=text,
            photo_id=photo_id,
            entities=entities,
            link_preview_options=link_preview_options,
            show_caption_above_media=show_caption_above_media,
            has_media_spoiler=has_media_spoiler,
            button_text=button_text,
            button_url=button_url,
        )

        publication_content.additional_properties = d
        return publication_content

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
