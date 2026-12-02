from sqlalchemy import select
from sqlalchemy.sql.selectable import ScalarSelect

from app.modules.auth.infrastructure.persistence.models import UserIdentityModel
from app.modules.users.infrastructure.persistence.models import UserModel


def telegram_username_for_user() -> ScalarSelect[str]:
    return (
        select(UserIdentityModel.profile_data["username"].as_string())
        .where(
            UserIdentityModel.user_id == UserModel.id,
            UserIdentityModel.provider == "telegram",
        )
        .order_by(UserIdentityModel.id)
        .limit(1)
        .correlate(UserModel)
        .scalar_subquery()
    )
