# 导入Pydantic的基础模型类，用于定义数据验证和序列化模型
from pydantic import BaseModel
# 导入FastAPI-Users提供的用户相关Schema基类，简化用户模型定义
from fastapi_users import schemas
# 导入UUID模块，用于处理用户ID的类型定义
import uuid

# 定义帖子创建的请求模型（Schema）
# 用于验证客户端提交的创建帖子的请求数据
class PostCreate(BaseModel):
    # 帖子标题：字符串类型，必填项
    title: str
    # 帖子内容：字符串类型，必填项
    content: str

# 定义帖子响应的返回模型（Schema）
# 用于格式化返回给客户端的帖子数据（序列化）
class PostResponse(BaseModel):
    # 帖子标题：字符串类型
    title: str
    # 帖子内容：字符串类型
    content: str

# 定义用户信息读取的响应模型
# 继承FastAPI-Users的BaseUser[uuid.UUID]：内置id(UUID类型)、email、is_active、is_superuser、is_verified等字段
# 此处pass表示暂不扩展额外字段，直接使用基类的所有字段
class UserRead(schemas.BaseUser[uuid.UUID]):
    pass

# 定义用户创建的请求模型
# 继承FastAPI-Users的BaseUserCreate：内置email、password、is_active(可选)、is_superuser(可选)、is_verified(可选)字段
# 其中email和password为必填项，用于用户注册时的数据验证
class UserCreate(schemas.BaseUserCreate):
    pass

# 定义用户信息更新的请求模型
# 继承FastAPI-Users的BaseUserUpdate：内置password(可选)、email(可选)、is_active(可选)、is_superuser(可选)、is_verified(可选)字段
# 所有字段均为可选，用于用户更新个人信息时的数据验证
class UserUpdate(schemas.BaseUserUpdate):
    pass