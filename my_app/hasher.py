import bcrypt


def hash_password(plain_password: str) -> bytes:
    return bcrypt.hashpw(
        bytes(plain_password, encoding="utf-8"),
        bcrypt.gensalt(),
    )

def verify_password(plain_password:str, hashed_password: bytes) -> bool:
    return bcrypt.checkpw(
        plain_password.encode('utf-8'),
        bytes(hashed_password),
    )