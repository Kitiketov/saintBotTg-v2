import logging
from base64 import urlsafe_b64encode
from typing import Any
from urllib.parse import urlencode

from aiohttp import ClientError, ClientSession

from app.infrastructure.observability.metrics import Metrics
from app.modules.notifications.application.ports.jobs import NotificationSender
from app.modules.notifications.domain.job import Delivery, Event, Job

logger = logging.getLogger(__name__)

MESSAGES = {
    Event.DRAW_STARTED: "Жеребьёвка прошла! Откройте конверт в своей комнате.",
    Event.REMINDER: "Напоминание от организатора: загляните в комнату и проверьте пожелания.",
    Event.WISHLIST_CHANGED: "Вишлист вашего получателя изменился в Mini App.",
    Event.ADMIN_PROMOTED: "Теперь вы администратор комнаты Тайного Санты.",
    Event.ADMIN_DEMOTED: "Ваши полномочия администратора комнаты сняты.",
    Event.MEMBER_REMOVED: "Ваше участие в комнате Тайного Санты прекращено.",
    Event.MEMBER_LEFT: "Один участник вышел из вашей комнаты Тайного Санты.",
}
ROOM_ACTIONS = {
    Event.DRAW_STARTED: ("Открыть конверт в боте", "re"),
    Event.REMINDER: ("Открыть комнату в боте", "r"),
    Event.WISHLIST_CHANGED: ("Посмотреть пожелания в боте", "rec"),
    Event.ADMIN_PROMOTED: ("Открыть комнату в боте", "r"),
    Event.ADMIN_DEMOTED: ("Открыть комнату в боте", "r"),
    Event.MEMBER_LEFT: ("Открыть комнату в боте", "r"),
}


def classify(status: int, body: object) -> Delivery:
    data = body if isinstance(body, dict) else {}
    if status == 429 or data.get("error_code") == 429:
        parameters = data.get("parameters")
        wait = parameters.get("retry_after") if isinstance(parameters, dict) else None
        seconds = max(1, min(wait, 2**31 - 1)) if type(wait) is int else 30
        return Delivery("telegram_rate_limited", retryable=True, retry_after=seconds)
    if status == 200 and data.get("ok") is True:
        return Delivery()
    if status == 403 or (
        status == 400 and data.get("description") == "Bad Request: chat not found"
    ):
        return Delivery("chat_unavailable")
    if status == 401:
        return Delivery("telegram_credentials", retryable=True, retry_after=60)
    if status >= 500 or status == 200:
        return Delivery("telegram_upstream", retryable=True)
    return Delivery("telegram_rejected")


class TelegramSender(NotificationSender):
    def __init__(
        self, token: str, session: ClientSession, metrics: Metrics, web_origin: str | None = None
    ) -> None:
        self._endpoint = f"https://api.telegram.org/bot{token}"
        self._session = session
        self._metrics = metrics
        self._web_origin = web_origin

    async def send(self, job: Job) -> Delivery:
        method, payload = telegram_payload(job, self._web_origin)
        try:
            async with self._session.post(
                f"{self._endpoint}/{method}",
                json={"chat_id": job.chat_id, **payload},
                allow_redirects=False,
            ) as response:
                try:
                    body: object = await response.json(content_type=None)
                except ValueError:
                    body = None
                result = classify(response.status, body)
        except (ClientError, TimeoutError, OSError):
            result = Delivery("telegram_network", retryable=True)

        outcome = result.error or "sent"
        self._metrics.telegram_requests.labels(method, outcome).inc()
        self._metrics.notification_attempts.labels("telegram", outcome).inc()
        if result.error == "telegram_rate_limited":
            self._metrics.telegram_retry_after.inc()
        if result.error is not None:
            logger.warning("notification_delivery_failed outcome=%s", outcome)
        return result


def telegram_payload(job: Job, web_origin: str | None = None) -> tuple[str, dict[str, Any]]:
    if job.content is None:
        message = MESSAGES[job.event]
        if job.room_name:
            message = f"Комната «{job.room_name}»\n\n{message}"
        payload: dict[str, Any] = {"text": message}
        action = ROOM_ACTIONS.get(job.event)
        if action and job.room_id is not None:
            label, code = action
            compact_id = urlsafe_b64encode(job.room_id.bytes).decode("ascii").rstrip("=")
            # Use the chatbot's existing Click callbacks.
            rows: list[list[dict[str, Any]]] = [
                [{"text": label, "callback_data": f"s:{code}:{compact_id}:"}]
            ]
            if web_origin:
                url = f"{web_origin}/?{urlencode({'room_id': str(job.room_id)})}"
                rows.insert(0, [{"text": "Открыть Mini App", "web_app": {"url": url}}])
            payload["reply_markup"] = {"inline_keyboard": rows}
        return "sendMessage", payload
    content = job.content
    keyboard = {}
    if content.get("button_url"):
        keyboard["reply_markup"] = {
            "inline_keyboard": [[{"text": content["button_text"], "url": content["button_url"]}]]
        }
    if photo := content.get("photo_id"):
        return "sendPhoto", {
            "photo": photo,
            "caption": content.get("text") or None,
            "caption_entities": content.get("entities", []),
            "show_caption_above_media": content.get("show_caption_above_media", False),
            "has_spoiler": content.get("has_media_spoiler", False),
            **keyboard,
        }
    payload = {"text": content["text"], "entities": content.get("entities", []), **keyboard}
    if preview := content.get("link_preview_options"):
        payload["link_preview_options"] = preview
    return "sendMessage", payload
