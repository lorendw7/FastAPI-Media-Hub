# 导入异步生成器类型注解，用于标注异步函数的返回类型
from collections.abc import AsyncGenerator
# 导入UUID模块，用于生成唯一标识符
import uuid

# 从SQLAlchemy导入核心组件：列定义、数据类型、外键、日期时间类型
from sqlalchemy import Column, String, Text, DateTime, ForeignKey
# 导入PostgreSQL专用的UUID类型（兼容SQLite也可使用）
from sqlalchemy.dialects.postgresql import UUID
# 导入SQLAlchemy异步相关组件：异步会话、异步引擎创建、异步会话工厂
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
# 导入ORM基础类和关系映射
from sqlalchemy.orm import DeclarativeBase, relationship
# 导入日期时间处理模块
from datetime import datetime
# 导入FastAPI-Users的SQLAlchemy用户数据库适配类和基础用户表模型（UUID版本）
from fastapi_users.db import SQLAlchemyUserDatabase, SQLAlchemyBaseUserTableUUID
# 导入FastAPI的依赖注入组件
from fastapi import Depends

# 数据库连接URL：使用SQLite异步驱动，数据库文件为当前目录下的test.db
# 注意：虽然使用了postgresql的UUID类型，但SQLite也能兼容此配置
DATABASE_URL = "sqlite+aiosqlite:///./test.db"


# 定义所有ORM模型的基类，继承自SQLAlchemy的DeclarativeBase
# 所有数据表模型都需要继承此类
class Base(DeclarativeBase):
    pass


# 定义用户模型：继承FastAPI-Users提供的UUID版本用户表基类 + 自定义Base基类
# SQLAlchemyBaseUserTableUUID已内置id(UUID)、email、hashed_password、is_active等核心字段
class User(SQLAlchemyBaseUserTableUUID, Base):
    # 定义与Post模型的一对多关系：一个用户可以有多个帖子
    # back_populates指定反向关联（Post模型中的user字段）
    posts = relationship("Post", back_populates="user")


# 定义帖子模型：存储用户上传的图片/视频帖子信息
class Post(Base):
    # 数据库表名
    __tablename__ = "posts"

    # 主键：UUID类型，自动生成唯一值
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    # 外键：关联用户表的id字段，不能为空（每个帖子必须归属一个用户）
    user_id = Column(UUID(as_uuid=True), ForeignKey("user.id"), nullable=False)
    # 帖子描述：文本类型（可存储长文本）
    caption = Column(Text)
    # 文件URL：存储图片/视频的访问链接，不能为空
    url = Column(String, nullable=False)
    # 文件类型：区分图片/视频，不能为空
    file_type = Column(String, nullable=False)
    # 文件名：存储上传文件的原始名称，不能为空
    file_name = Column(String, nullable=False)
    # 创建时间：默认值为当前日期时间（仅日期部分）
    created_at = Column(DateTime, default=datetime.date(datetime.now()))

    # 定义与User模型的多对一反向关系：多个帖子属于一个用户
    # back_populates指定正向关联（User模型中的posts字段）
    user = relationship("User", back_populates="posts")


# 创建异步数据库引擎：负责管理数据库连接池和执行SQL操作
engine = create_async_engine(DATABASE_URL)
# 创建异步会话工厂：用于生成数据库会话实例
# expire_on_commit=False：提交后不自动过期对象，避免重复查询
async_session_maker = async_sessionmaker(engine, expire_on_commit=False)


# 异步创建数据库和所有数据表
async def create_db_and_tables():
    # 开启引擎的事务连接
    async with engine.begin() as conn:
        # 同步执行Base基类下所有模型的表创建操作
        await conn.run_sync(Base.metadata.create_all)


# 获取异步数据库会话的依赖函数
# 返回AsyncGenerator类型：支持异步生成器，用于FastAPI的依赖注入
async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    # 创建会话实例（自动管理会话生命周期）
    async with async_session_maker() as session:
        # 生成会话对象，供接口使用
        yield session


# 获取FastAPI-Users的用户数据库操作实例
# 依赖get_async_session获取数据库会话
async def get_user_db(session: AsyncSession = Depends(get_async_session)):
    # 生成SQLAlchemyUserDatabase实例，封装用户相关的数据库操作
    # 适配FastAPI-Users的用户认证逻辑
    yield SQLAlchemyUserDatabase(session, User)