# 导入Streamlit库，用于快速构建Web应用界面
import streamlit as st
# 导入requests库，用于发送HTTP请求调用后端API
import requests
# 导入base64库，用于文本的Base64编码（图片水印文本处理）
import base64
# 导入urllib.parse，用于URL编码（处理水印文本）
import urllib.parse

# 配置Streamlit页面：设置页面标题和布局为宽屏模式
st.set_page_config(page_title="Simple Social", layout="wide")

# 初始化Streamlit会话状态（Session State）：存储用户登录令牌和用户信息
# 会话状态用于在不同页面/交互间保持数据
if 'token' not in st.session_state:
    st.session_state.token = None  # JWT令牌，初始为None（未登录）
if 'user' not in st.session_state:
    st.session_state.user = None   # 用户信息，初始为None（未登录）

# 定义获取请求头的函数：为需要认证的API请求添加JWT令牌
def get_headers():
    """生成包含认证令牌的请求头（Bearer Token格式）"""
    if st.session_state.token:
        # 已登录：返回包含Authorization的请求头
        return {"Authorization": f"Bearer {st.session_state.token}"}
    # 未登录：返回空请求头
    return {}

# 定义登录/注册页面函数
def login_page():
    # 设置页面标题
    st.title("🚀 Welcome to Simple Social")

    # 创建文本输入框：收集用户邮箱和密码
    email = st.text_input("Email:")
    password = st.text_input("Password:", type="password")  # type="password" 隐藏输入内容

    # 当邮箱和密码都填写后，显示登录/注册按钮
    if email and password:
        # 创建两列布局，分别放置登录和注册按钮
        col1, col2 = st.columns(2)

        with col1:
            # 登录按钮：primary样式（主色调），宽度自适应容器
            if st.button("Login", type="primary", use_container_width=True):
                # 构造登录请求数据（FastAPI-Users的JWT登录接口要求username/password）
                login_data = {"username": email, "password": password}
                # 发送POST请求到后端登录接口
                response = requests.post("http://localhost:8000/auth/jwt/login", data=login_data)

                # 登录成功（状态码200）
                if response.status_code == 200:
                    token_data = response.json()
                    # 保存JWT访问令牌到会话状态
                    st.session_state.token = token_data["access_token"]

                    # 获取当前登录用户信息（调用/users/me接口）
                    user_response = requests.get("http://localhost:8000/users/me", headers=get_headers())
                    if user_response.status_code == 200:
                        # 保存用户信息到会话状态
                        st.session_state.user = user_response.json()
                        # 重新运行应用，刷新页面（跳转到主界面）
                        st.rerun()
                    else:
                        st.error("Failed to get user info")  # 获取用户信息失败
                else:
                    st.error("Invalid email or password!")  # 邮箱/密码错误

        with col2:
            # 注册按钮：secondary样式（次要色调），宽度自适应容器
            if st.button("Sign Up", type="secondary", use_container_width=True):
                # 构造注册请求数据（FastAPI-Users的注册接口要求email/password）
                signup_data = {"email": email, "password": password}
                # 发送POST请求到后端注册接口（JSON格式）
                response = requests.post("http://localhost:8000/auth/register", json=signup_data)

                # 注册成功（状态码201）
                if response.status_code == 201:
                    st.success("Account created! Click Login now.")  # 提示注册成功
                else:
                    # 注册失败：提取错误详情
                    error_detail = response.json().get("detail", "Registration failed")
                    st.error(f"Registration failed: {error_detail}")  # 显示错误信息
    else:
        # 未填写邮箱/密码时的提示
        st.info("Enter your email and password above")

# 定义文件上传页面函数
def upload_page():
    # 设置页面标题
    st.title("📸 Share Something")

    # 创建文件上传组件：支持图片和视频格式
    uploaded_file = st.file_uploader(
        "Choose media",  # 提示文本
        type=['png', 'jpg', 'jpeg', 'mp4', 'avi', 'mov', 'mkv', 'webm']  # 支持的文件类型
    )
    # 创建文本区域：输入帖子描述（占位符提示）
    caption = st.text_area("Caption:", placeholder="What's on your mind?")

    # 当选择了文件且点击"Share"按钮时
    if uploaded_file and st.button("Share", type="primary"):
        # 显示加载中状态
        with st.spinner("Uploading..."):
            # 构造文件上传的表单数据：包含文件二进制数据、文件名、文件类型
            files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
            # 构造表单中的描述数据
            data = {"caption": caption}
            # 发送POST请求到后端上传接口（包含认证头、文件、描述）
            response = requests.post(
                "http://localhost:8000/upload",
                files=files,
                data=data,
                headers=get_headers()
            )

            # 上传成功
            if response.status_code == 200:
                st.success("Posted!")  # 提示上传成功
                st.rerun()  # 刷新页面
            else:
                st.error("Upload failed!")  # 上传失败提示

# 定义文本编码函数：为ImageKit水印文本做Base64+URL编码
def encode_text_for_overlay(text):
    """将文本编码为ImageKit水印支持的格式：先Base64编码，再URL编码"""
    if not text:
        return ""

    # 1. 将文本UTF-8编码后做Base64编码
    base64_text = base64.b64encode(text.encode('utf-8')).decode('utf-8')
    # 2. 对Base64结果做URL编码（避免特殊字符影响URL）
    return urllib.parse.quote(base64_text)

# 定义URL转换函数：为ImageKit URL添加图片/视频处理参数（水印、尺寸调整）
def create_transformed_url(original_url, transformation_params, caption=None):
    # 如果有描述文本，添加文本水印参数
    if caption:
        encoded_caption = encode_text_for_overlay(caption)
        # ImageKit文本水印参数：位置、字体、颜色、背景等
        text_overlay = f"l-text,ie-{encoded_caption},ly-N20,lx-20,fs-100,co-white,bg-000000A0,l-end"
        transformation_params = text_overlay

    # 无转换参数：直接返回原URL
    if not transformation_params:
        return original_url

    # 拆分URL，插入ImageKit转换参数
    parts = original_url.split("/")
    imagekit_id = parts[3]          # ImageKit的资源ID
    file_path = "/".join(parts[4:]) # 文件路径
    base_url = "/".join(parts[:4])  # 基础URL
    # 拼接带转换参数的新URL
    return f"{base_url}/tr:{transformation_params}/{file_path}"

# 定义动态流（Feed）页面函数：展示所有用户的帖子
def feed_page():
    # 设置页面标题
    st.title("🏠 Feed")

    # 调用后端feed接口，获取所有帖子
    response = requests.get("http://localhost:8000/feed", headers=get_headers())
    if response.status_code == 200:
        posts = response.json()["posts"]  # 提取帖子列表

        # 无帖子时的提示
        if not posts:
            st.info("No posts yet! Be the first to share something.")
            return

        # 遍历所有帖子，逐个展示
        for post in posts:
            st.markdown("---")  # 分隔线

            # 帖子头部：用户邮箱、创建时间、删除按钮（仅帖子所有者可见）
            col1, col2 = st.columns([4, 1])
            with col1:
                # 显示发帖用户邮箱和日期（只取日期部分）
                st.markdown(f"**{post['email']}** • {post['created_at'][:10]}")
            with col2:
                # 判断是否为当前用户的帖子
                if post.get('is_owner', False):
                    # 删除按钮：唯一key避免冲突，hover提示
                    if st.button("🗑️", key=f"delete_{post['id']}", help="Delete post"):
                        # 发送DELETE请求删除帖子
                        response = requests.delete(
                            f"http://localhost:8000/posts/{post['id']}",
                            headers=get_headers()
                        )
                        if response.status_code == 200:
                            st.success("Post deleted!")  # 删除成功
                            st.rerun()  # 刷新页面
                        else:
                            st.error("Failed to delete post!")  # 删除失败

            # 统一展示媒体内容（图片/视频）+ 描述水印
            caption = post.get('caption', '')
            if post['file_type'] == 'image':
                # 图片：添加文本水印，宽度固定300
                uniform_url = create_transformed_url(post['url'], "", caption)
                st.image(uniform_url, width=300)
            else:
                # 视频：调整尺寸+添加水印，宽度固定300
                uniform_video_url = create_transformed_url(
                    post['url'],
                    "w-400,h-200,cm-pad_resize,bg-blurred",  # 视频尺寸调整参数
                    caption
                )
                st.video(uniform_video_url, width=300)
                st.caption(caption)  # 视频下方显示描述

            st.markdown("")  # 帖子间的空白间隔
    else:
        st.error("Failed to load feed")  # 加载帖子失败

# 应用主逻辑：根据登录状态切换页面
if st.session_state.user is None:
    # 未登录：显示登录/注册页面
    login_page()
else:
    # 已登录：显示侧边栏导航
    st.sidebar.title(f"👋 Hi {st.session_state.user['email']}!")  # 侧边栏显示用户邮箱

    # 侧边栏登出按钮
    if st.sidebar.button("Logout"):
        # 清空会话状态的用户和令牌
        st.session_state.user = None
        st.session_state.token = None
        st.rerun()  # 刷新页面，回到登录页

    st.sidebar.markdown("---")  # 侧边栏分隔线
    # 侧边栏页面切换单选框
    page = st.sidebar.radio("Navigate:", ["🏠 Feed", "📸 Upload"])

    # 根据选择切换页面
    if page == "🏠 Feed":
        feed_page()
    else:
        upload_page()