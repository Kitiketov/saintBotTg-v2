from app.modules.users.domain.entities.user import User
from app.modules.users.infrastructure.persistence.models import UserModel


def to_user(model: UserModel) -> User:
    return User(id=model.id, display_name=model.display_name)
