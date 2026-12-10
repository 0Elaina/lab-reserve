class UsernameRule:
    MIN_LENGTH = 3
    MAX_LENGTH = 32
    PATTERN = r"^[A-Za-z0-9_.-]+$"


class PasswordRule:
    MIN_LENGTH = 8
    MAX_LENGTH = 64
    PATTERN = r"^[\x21-\x7e]+$"
