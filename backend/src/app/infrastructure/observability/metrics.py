from time import perf_counter
from typing import Any, cast

from prometheus_client import (
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    PlatformCollector,
    ProcessCollector,
)
from sqlalchemy import event
from sqlalchemy.engine import Connection, ExceptionContext, ExecutionContext
from sqlalchemy.ext.asyncio import AsyncEngine
from sqlalchemy.sql import Delete, Insert, Select, Update


class Metrics:
    def __init__(self) -> None:
        self.registry = CollectorRegistry()
        ProcessCollector(registry=self.registry)
        PlatformCollector(registry=self.registry)
        self.http_requests = Counter(
            "santa_http_requests_total",
            "HTTP requests",
            ("method", "route_template", "status_class"),
            registry=self.registry,
        )
        self.http_duration = Histogram(
            "santa_http_request_duration_seconds",
            "HTTP request duration",
            ("method", "route_template"),
            registry=self.registry,
        )
        self.db_duration = Histogram(
            "santa_db_query_duration_seconds",
            "Database statement duration",
            ("operation",),
            registry=self.registry,
        )
        self.db_pool_checked_out = Gauge(
            "santa_db_pool_checked_out",
            "Connections checked out from the database pool",
            ("service",),
            registry=self.registry,
        )
        self.media_operations = Counter(
            "santa_media_operations_total",
            "Media storage operations",
            ("operation", "outcome"),
            registry=self.registry,
        )
        self.media_duration = Histogram(
            "santa_media_operation_duration_seconds",
            "Media storage operation duration",
            ("operation",),
            registry=self.registry,
        )
        self.draws = Counter(
            "santa_draws_total", "Room draws", ("outcome",), registry=self.registry
        )
        self.draw_duration = Histogram(
            "santa_draw_duration_seconds", "Room draw duration", registry=self.registry
        )
        self.notification_attempts = Counter(
            "santa_notification_attempts_total",
            "Notification delivery attempts",
            ("channel", "outcome"),
            registry=self.registry,
        )
        self.notification_jobs = Gauge(
            "santa_notification_jobs",
            "Notification jobs by status",
            ("status",),
            registry=self.registry,
        )
        self.notification_oldest_pending_age = Gauge(
            "santa_notification_oldest_pending_age_seconds",
            "Age of oldest pending notification",
            registry=self.registry,
        )
        self.telegram_requests = Counter(
            "santa_telegram_requests_total",
            "Telegram requests",
            ("method", "outcome"),
            registry=self.registry,
        )
        self.telegram_retry_after = Counter(
            "santa_telegram_retry_after_total",
            "Telegram rate limit responses",
            registry=self.registry,
        )
        self.rooms = Gauge("santa_rooms", "Rooms by status", ("status",), registry=self.registry)
        self.active_participants = Gauge(
            "santa_active_participants",
            "Participating memberships in open rooms",
            registry=self.registry,
        )
        self.wishlists_filled = Gauge(
            "santa_wishlists_filled", "Filled wishlists in open rooms", registry=self.registry
        )
        self.gifts_ready = Gauge(
            "santa_gifts_ready", "Gifts marked ready in open rooms", registry=self.registry
        )

    def instrument_database(self, engine: AsyncEngine) -> None:
        @event.listens_for(engine.sync_engine, "before_cursor_execute")
        def before_execute(
            conn: Connection,
            cursor: Any,
            statement: str,
            parameters: Any,
            context: ExecutionContext,
            executemany: bool,
        ) -> None:
            context.__dict__["santa_query_started"] = perf_counter()

        @event.listens_for(engine.sync_engine, "after_cursor_execute")
        def after_execute(
            conn: Connection,
            cursor: Any,
            statement: str,
            parameters: Any,
            context: ExecutionContext,
            executemany: bool,
        ) -> None:
            self._record_statement(context)

        @event.listens_for(engine.sync_engine, "handle_error")
        def handle_error(context: ExceptionContext) -> None:
            if context.execution_context is not None:
                self._record_statement(context.execution_context)

    def _record_statement(self, context: ExecutionContext) -> None:
        started = cast(float | None, context.__dict__.pop("santa_query_started", None))
        if started is None:
            return
        statement = context.compiled.statement if context.compiled else None
        operation = "other"
        for statement_type, label in (
            (Select, "select"),
            (Insert, "insert"),
            (Update, "update"),
            (Delete, "delete"),
        ):
            if isinstance(statement, statement_type):
                operation = label
                break
        self.db_duration.labels(operation=operation).observe(perf_counter() - started)
