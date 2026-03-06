# 导入UUID模块，用于生成/处理用户唯一标识
import uuid
# 导入可选类型注解，用于标注可选参数
from typing import Optional
# 导入FastAPI核心组件：依赖注入、请求对象
from fastapi import Depends, Request
# 导入FastAPI-Users核心组件：用户管理器基类、FastAPIUsers主类、UUIDIDMixin(UUID类型ID支持)、模型类型
from fastapi_users import BaseUserManager, FastAPIUsers, UUIDIDMixin, models
# 导入FastAPI-Users认证相关组件：认证后端、Bearer传输方式、JWT策略
from fastapi_users.authentication import (
    AuthenticationBackend,
    BearerTransport,
    JWTStrategy
)
# 导入FastAPI-Users的SQLAlchemy用户数据库适配类
from fastapi_users.db import SQLAlchemyUserDatabase
# 从本地db模块导入用户模型和获取用户数据库的依赖函数
from app.db import User, get_user_db

# JWT令牌加密密钥（生产环境需替换为安全的随机字符串，建议使用环境变量管理）
SECRET = "jcnuaioehfaw109810"


# 自定义用户管理器：继承UUIDIDMixin(支持UUID类型用户ID)和BaseUserManager(基础用户管理逻辑)
# 泛型参数：User(用户模型)、uuid.UUID(用户ID类型)
class UserManager(UUIDIDMixin, BaseUserManager[User, uuid.UUID]):
    # 重置密码令牌的加密密钥
    reset_password_token_secret = SECRET
    # 邮箱验证令牌的加密密钥
    verification_token_secret = SECRET

    # 用户注册后的钩子函数：注册成功后执行的自定义逻辑
    async def on_after_register(self, user: User, request: Optional[Request] = None):
        # 打印注册日志（生产环境可替换为日志记录、发送欢迎邮件等）
        print(f"User {user.id} has registered.")

    # 用户忘记密码后的钩子函数：申请重置密码后执行的自定义逻辑
    async def on_after_forgot_password(self, user: User, token: str, request: Optional[Request] = None):
        # 打印重置密码令牌（生产环境可发送到用户邮箱/手机）
        print(f"User {user.id} has forgot their password. Reset token: {token}")

    # 用户申请邮箱验证后的钩子函数：申请验证后执行的自定义逻辑
    async def on_after_request_verify(self, user: User, token: str, request: Optional[Request] = None):
        # 打印验证令牌（生产环境可发送到用户邮箱）
        print(f"Verification requested for user {user.id}. Verification token: {token}")


# 获取用户管理器实例的依赖函数：供FastAPI-Users调用
async def get_user_manager(user_db: SQLAlchemyUserDatabase = Depends(get_user_db)):
    # 生成UserManager实例，注入用户数据库操作对象
    yield UserManager(user_db)


# 定义Bearer传输方式：指定JWT令牌的获取端点（前端登录时请求此URL获取token）
# tokenUrl="auth/jwt/login" 对应FastAPI-Users自动生成的登录接口路径
bearer_transport = BearerTransport(tokenUrl="auth/jwt/login")

# 定义JWT策略函数：配置JWT的加密密钥和有效期
def get_jwt_strategy():
    # 返回JWT策略实例：
    # secret：加密密钥
    # lifetime_seconds：令牌有效期（3600秒=1小时）
    return JWTStrategy(secret=SECRET, lifetime_seconds=3600)

# 构建认证后端：整合传输方式和JWT策略
auth_backend = AuthenticationBackend(
    name="jwt",          # 认证后端名称（自定义，标识JWT认证）
    transport=bearer_transport,  # 令牌传输方式（Bearer）
    get_strategy=get_jwt_strategy,  # 获取JWT策略的函数
)

# 创建FastAPIUsers核心实例：整合用户管理器和认证后端
# 泛型参数：User(用户模型)、uuid.UUID(用户ID类型)
fastapi_users = FastAPIUsers[User, uuid.UUID](get_user_manager, [auth_backend])

# 定义当前活跃用户的依赖函数：用于接口中获取当前已登录且激活的用户
# current_user(active=True) 要求用户必须是激活状态（is_active=True）
current_active_user = fastapi_users.current_user(active=True)