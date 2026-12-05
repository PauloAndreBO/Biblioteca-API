from sqlalchemy.orm import Session

from app.models.user import User
from app.security import hash_password, verify_password
from app.services.user_service import get_user_by_email

# Hash de mentira, usado quando o e-mail não existe. Faz o tempo de resposta
# ser parecido com o de uma senha errada, sem revelar quais e-mails existem.
_DUMMY_HASH = hash_password("senha-fantasma-para-igualar-o-tempo")


def authenticate_user(db: Session, email: str, password: str) -> User | None:
    user = get_user_by_email(db, email)
    hashed_password = user.hashed_password if user else _DUMMY_HASH
    password_ok = verify_password(password, hashed_password)
    if user is None or not password_ok:
        return None
    return user