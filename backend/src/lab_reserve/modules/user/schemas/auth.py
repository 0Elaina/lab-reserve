from typing import Self

from pydantic import BaseModel, Field, field_validator

from lab_reserve.modules.user.constants import AccountPattern


class RegisterRequest(BaseModel):
    username: str = Field(pattern=AccountPattern.USERNAME)
    password: str = Field(pattern=AccountPattern.PASSWORD)
    nickname: str | None = Field(default=None, max_length=64)

    @field_validator("nickname", mode="before")
    @classmethod
    def normalize_nickname(cls, value: object) -> object:
        # 空白昵称视作未填 由服务层回退为用户名
        if isinstance(value, str):
            stripped = value.strip()
            return stripped or None
        return value


class LoginRequest(BaseModel):
    # 登录仅要求非空 不施加历史不兼容的格式正则校验
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


class IssuedTokens(BaseModel):
    access_token: str
    refresh_token: str
    expires_in: int

    @classmethod
    def of(
        cls,
        *,
        access_token: str,
        refresh_token: str,
        expires_in: int,
    ) -> Self:
        # 封装成对签发的访问令牌、刷新令牌与访问令牌有效期
        return cls(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=expires_in,
        )


class LoginResponse(BaseModel):
    access_token: str
    expires_in: int

    @classmethod
    def of(cls, *, access_token: str, expires_in: int) -> Self:
        # 构造登录、注册与刷新统一返回的访问令牌响应体
        return cls(
            access_token=access_token,
            expires_in=expires_in,
        )
