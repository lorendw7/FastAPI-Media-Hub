# 导入FastAPI相关模块：FastAPI应用、HTTP异常处理、文件上传相关类、表单数据依赖注入
from fastapi import FastAPI, HTTPException, File, UploadFile, Form, Depends
# 导入用户相关的Pydantic模型：用户读取、创建、更新数据结构
from app.schemas import UserRead, UserCreate, UserUpdate
# 导入数据库模型和操作函数：Post模型、创建数据库表、获取异步会话、User模型
from app.db import Post, create_db_and_tables, get_async_session, User
# 导入SQLAlchemy异步会话类
from sqlalchemy.ext.asyncio import AsyncSession
# 导入异步上下文管理器装饰器，用于管理应用生命周期
from contextlib import asynccontextmanager
# 导入SQLAlchemy的select查询构造器
from sqlalchemy import select
# 导入ImageKit服务实例，用于文件上传到云存储
from app.images import imagekit
# 导入文件操作工具：复制文件对象
import shutil
# 导入操作系统相关功能：文件路径、环境变量等
import os
# 导入UUID模块，用于生成唯一标识符
import uuid
# 导入临时文件模块，用于创建和管理临时文件
import tempfile
# 导入FastAPI-Users认证相关组件：认证后端、当前活跃用户依赖、FastAPI用户实例
from app.users import auth_backend, current_active_user, fastapi_users
# 导入路径处理类，用于处理文件路径
from pathlib import Path

# 定义应用生命周期管理器：在应用启动和关闭时执行特定操作
@asynccontextmanager
async def lifespan(app: FastAPI):
    # 应用启动时：创建数据库和表结构
    await create_db_and_tables()
    # 暂停执行，将控制权交给应用运行
    yield
    # 应用关闭时：可在此添加清理资源的代码（当前无操作）

# 创建FastAPI应用实例，并指定生命周期管理器
app = FastAPI(lifespan=lifespan)

# 包含FastAPI-Users的认证路由：JWT登录/注销，前缀为/auth/jwt，标签为auth
app.include_router(fastapi_users.get_auth_router(auth_backend), prefix='/auth/jwt', tags=["auth"])
# 包含用户注册路由：前缀为/auth，标签为auth
app.include_router(fastapi_users.get_register_router(UserRead, UserCreate), prefix="/auth", tags=["auth"])
# 包含密码重置路由：前缀为/auth，标签为auth
app.include_router(fastapi_users.get_reset_password_router(), prefix="/auth", tags=["auth"])
# 包含用户验证路由：前缀为/auth，标签为auth
app.include_router(fastapi_users.get_verify_router(UserRead), prefix="/auth", tags=["auth"])
# 包含用户管理路由：获取/更新用户信息，前缀为/users，标签为users
app.include_router(fastapi_users.get_users_router(UserRead, UserUpdate), prefix="/users", tags=["users"])

# 定义文件上传接口：POST方法，路径为/upload
@app.post("/upload")
async def upload_file(
        # 接收上传的文件：必填参数
        file: UploadFile = File(...),
        # 接收文件描述：可选参数，默认为空字符串
        caption: str = Form(""),
        # 获取当前活跃用户：依赖注入，确保用户已登录
        user: User = Depends(current_active_user),
        # 获取数据库异步会话：依赖注入，用于数据库操作
        session: AsyncSession = Depends(get_async_session)
):
    # 初始化临时文件路径变量，用于在finally块中清理
    temp_file_path = None

    try:
        # 创建临时文件：不自动删除，保留原文件扩展名
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as temp_file:
            # 记录临时文件路径
            temp_file_path = temp_file.name
            # 将上传的文件内容复制到临时文件
            shutil.copyfileobj(file.file, temp_file)

        # 调用ImageKit服务上传文件：传入临时文件路径、文件名和标签
        upload_result = imagekit.files.upload(
            file=Path(temp_file_path),
            file_name=file.filename,
            tags=["backend-upload"]
        )

        # 创建Post数据库记录：关联用户ID、描述、文件URL、类型和名称
        post = Post(
            user_id=user.id,
            caption=caption,
            url=upload_result.url,
            # 根据文件MIME类型判断是视频还是图片
            file_type="video" if file.content_type.startswith("video/") else "image",
            file_name=upload_result.name
        )
        # 将新记录添加到数据库会话
        session.add(post)
        # 提交事务，保存到数据库
        await session.commit()
        # 刷新记录，获取数据库生成的字段（如ID、创建时间）
        await session.refresh(post)
        # 返回创建的Post记录
        return post

    # 捕获所有异常
    except Exception as e:
        # 抛出HTTP 500异常，返回错误信息
        raise HTTPException(status_code=500, detail=str(e))
    # 无论是否发生异常，都会执行的清理操作
    finally:
        # 如果临时文件存在，则删除它
        if temp_file_path and os.path.exists(temp_file_path):
            os.unlink(temp_file_path)
        # 关闭上传的文件对象
        file.file.close()

# 定义动态内容流接口：GET方法，路径为/feed
@app.get("/feed")
async def get_feed(
        # 获取数据库异步会话
        session: AsyncSession = Depends(get_async_session),
        # 获取当前活跃用户
        user: User = Depends(current_active_user),
):
    # 查询所有Post记录，按创建时间降序排列
    result = await session.execute(select(Post).order_by(Post.created_at.desc()))
    # 提取查询结果中的Post对象列表
    posts = [row[0] for row in result.all()]

    # 查询所有User记录
    result = await session.execute(select(User))
    # 提取查询结果中的User对象列表
    users = [row[0] for row in result.all()]
    # 创建用户ID到邮箱的映射字典，用于快速查找
    user_dict = {u.id: u.email for u in users}

    # 初始化帖子数据列表
    posts_data = []
    # 遍历所有Post记录
    for post in posts:
        # 构造前端需要的数据结构
        posts_data.append(
            {
                "id": str(post.id),  # 转换为字符串ID
                "user_id": str(post.user_id),  # 转换为字符串用户ID
                "caption": post.caption,  # 帖子描述
                "url": post.url,  # 文件URL
                "file_type": post.file_type,  # 文件类型（视频/图片）
                "file_name": post.file_name,  # 文件名
                "created_at": post.created_at.isoformat(),  # ISO格式的创建时间
                "is_owner": post.user_id == user.id,  # 判断当前用户是否为帖子所有者
                "email": user_dict.get(post.user_id, "Unknown")  # 从用户字典中获取邮箱
            }
        )

    # 返回包含所有帖子数据的字典
    return {"posts": posts_data}

# 定义删除帖子接口：DELETE方法，路径为/posts/{post_id}
@app.delete("/posts/{post_id}")
async def delete_post(
        post_id: str,  # 路径参数：要删除的帖子ID
        session: AsyncSession = Depends(get_async_session),  # 数据库会话
        user: User = Depends(current_active_user),  # 当前活跃用户
):
    try:
        # 将字符串ID转换为UUID对象
        post_uuid = uuid.UUID(post_id)

        # 查询指定ID的Post记录
        result = await session.execute(select(Post).where(Post.id == post_uuid))
        # 提取查询结果中的第一个Post对象
        post = result.scalars().first()

        # 如果帖子不存在，抛出404异常
        if not post:
            raise HTTPException(status_code=404, detail="Post not found")

        # 如果当前用户不是帖子所有者，抛出403权限异常
        if post.user_id != user.id:
            raise HTTPException(status_code=403, detail="You don't have permission to delete this post")

        # 从数据库会话中删除帖子记录
        await session.delete(post)
        # 提交事务，确认删除
        await session.commit()

        # 返回成功信息
        return {"success": True, "message": "Post deleted successfully"}
    # 捕获所有异常
    except Exception as e:
        # 抛出HTTP 500异常，返回错误信息
        raise HTTPException(status_code=500, detail=str(e))