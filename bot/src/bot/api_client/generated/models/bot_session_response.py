from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.bot_session_response_token_type import BotSessionResponseTokenType

if TYPE_CHECKING:
    from ..models.user import User


T = TypeVar("T", bound="BotSessionResponse")


@_attrs_define
class BotSessionResponse:
    """
    Attributes:
        access_token (str):
        token_type (BotSessionResponseTokenType):
        expires_in (int):
        user (User):
    """

    access_token: str
    token_type: BotSessionResponseTokenType
    expires_in: int
    user: User
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        access_token = self.access_token

        token_type = self.token_type.value

        expires_in = self.expires_in

        user = self.user.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "access_token": access_token,
                "token_type": token_type,
                "expires_in": expires_in,
                "user": user,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.user import User

        d = dict(src_dict)
        access_token = d.pop("access_token")

        token_type = BotSessionResponseTokenType(d.pop("token_type"))

        expires_in = d.pop("expires_in")

        user = User.from_dict(d.pop("user"))

        bot_session_response = cls(
            access_token=access_token,
            token_type=token_type,
            expires_in=expires_in,
            user=user,
        )

        bot_session_response.additional_properties = d
        return bot_session_response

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
