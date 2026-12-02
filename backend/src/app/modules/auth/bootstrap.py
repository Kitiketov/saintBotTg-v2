from app.core.config import Settings
from app.di import AppContainer
from app.modules.auth.application.ports.telegram_verifier import TelegramVerifier
from app.modules.auth.application.ports.unit_of_work import AuthUnitOfWork
from app.modules.auth.application.session_policy import SessionPolicy
from app.modules.auth.application.use_cases.authenticate_session import AuthenticateSession
from app.modules.auth.application.use_cases.issue_session import IssueSession
from app.modules.auth.application.use_cases.login_telegram import LoginTelegram
from app.modules.auth.application.use_cases.revoke_session import RevokeSession
from app.modules.auth.infrastructure.persistence.unit_of_work import SqlAlchemyAuthUnitOfWork
from app.modules.auth.infrastructure.rate_limit import AuthRateLimiter
from app.modules.auth.infrastructure.telegram_verifier import TelegramInitDataVerifier

USE_CASES = (IssueSession, LoginTelegram, AuthenticateSession, RevokeSession)


def attach_auth(container: AppContainer, settings: Settings) -> None:
    token = settings.telegram_bot_token
    container.share(
        TelegramVerifier,  # type: ignore[type-abstract]
        TelegramInitDataVerifier(
            token.get_secret_value() if token is not None else None,
            settings.telegram_init_data_max_age_seconds,
        ),
    )
    container.share(
        SessionPolicy,
        SessionPolicy(settings.web_session_ttl_seconds, settings.bot_session_ttl_seconds),
    )
    container.share(AuthRateLimiter, AuthRateLimiter(settings.auth_requests_per_minute))
    container.register(AuthUnitOfWork, SqlAlchemyAuthUnitOfWork)
    for use_case in USE_CASES:
        container.register(use_case)
