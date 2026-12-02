from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field
from dateutil.parser import isoparse

from ..models.exchange_type import ExchangeType

T = TypeVar("T", bound="RoomSettings")


@_attrs_define
class RoomSettings:
    """
    Attributes:
        budget_min (float | None):
        budget_max (float | None):
        currency (str):
        exchange_date (datetime.date | None):
        exchange_type (ExchangeType):
    """

    budget_min: float | None
    budget_max: float | None
    currency: str
    exchange_date: datetime.date | None
    exchange_type: ExchangeType
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        budget_min: float | None
        budget_min = self.budget_min

        budget_max: float | None
        budget_max = self.budget_max

        currency = self.currency

        exchange_date: None | str
        if isinstance(self.exchange_date, datetime.date):
            exchange_date = self.exchange_date.isoformat()
        else:
            exchange_date = self.exchange_date

        exchange_type = self.exchange_type.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "budget_min": budget_min,
                "budget_max": budget_max,
                "currency": currency,
                "exchange_date": exchange_date,
                "exchange_type": exchange_type,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_budget_min(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        budget_min = _parse_budget_min(d.pop("budget_min"))

        def _parse_budget_max(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        budget_max = _parse_budget_max(d.pop("budget_max"))

        currency = d.pop("currency")

        def _parse_exchange_date(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                exchange_date_type_0 = isoparse(data).date()

                return exchange_date_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        exchange_date = _parse_exchange_date(d.pop("exchange_date"))

        exchange_type = ExchangeType(d.pop("exchange_type"))

        room_settings = cls(
            budget_min=budget_min,
            budget_max=budget_max,
            currency=currency,
            exchange_date=exchange_date,
            exchange_type=exchange_type,
        )

        room_settings.additional_properties = d
        return room_settings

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
