# AeroNetB Aerospace 数据库应用

这是一款基于 FastAPI + SQLAlchemy + SQLite 的桌面后端应用，提供核心业务、生产订单、以及两者之间的关联管理，并带有简单的管理后台页面和令牌登录。

## 功能概览
- 用户登录（默认管理员：`admin` / `admin123`）
- 核心业务（CoreBusiness）增删查
- 生产订单（ProductionOrder）增删查
- 业务-订单关联（BusinessOrderRelation）增删查
- 简单仪表盘页面：`/dashboard`
- REST API，可配合 `test_main.http` 或其他客户端使用

## 运行环境
- Windows（建议使用 Windows PowerShell）
- Python 3.10+（建议使用虚拟环境）

## 快速开始（源码运行）
1. 安装依赖（建议在项目根目录执行）：
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. 启动服务：
   ```powershell
   python main.py
   ```
3. 访问：
   - 接口根：`http://127.0.0.1:8000/`
   - 仪表盘：`http://127.0.0.1:8000/dashboard`

首次启动会自动在同目录初始化数据库文件 `app.db`，并创建一个管理员账号：
- 用户名：`admin`
- 密码：`admin123`

## API 使用简述
- 登录获取令牌：`POST /auth/login`（表单字段：`username`、`password`），返回 `access_token`
- 携带令牌访问需要鉴权的接口：请求头 `Authorization: Bearer <token>`
- 示例请求可参考 `test_main.http`

## 打包为单文件 EXE
项目内提供 `build_exe.py` 使用 PyInstaller 打包，已处理静态资源与 passlib 依赖：
1. 安装打包工具：
   ```powershell
   pip install pyinstaller
   ```
2. 执行打包脚本：
   ```powershell
   python build_exe.py
   ```
3. 生成结果：
   - `dist/main.exe` 为可执行文件
   - 同时会将 `static/` 与 `templates/` 拷贝到 `dist/` 目录，以确保页面与静态资源正常工作

## 运行 EXE
在命令行或通过文件管理器双击运行：
```powershell
.\dist\main.exe
```
默认在 `127.0.0.1:8000` 启动服务，首次运行如无 `app.db` 会自动创建。

## 常见问题与排查
- 模板或静态文件报错：确认 `dist` 目录下有 `static/` 与 `templates/`（打包脚本会自动复制）。
- 登录失败：确保使用默认管理员账号（除非你已改动或初始化了其它用户）。
- 端口占用：如 `8000` 端口被占用，可修改 `main.py` 中 `uvicorn.run` 的端口，或暂时关闭占用该端口的程序。
- 提示密钥不安全：请修改 `main.py` 中的 `SECRET_KEY`，避免默认值用于生产环境。

## 开发提示
- 数据库为本地 `SQLite` 文件 `app.db`，在项目根目录生成。
- 加密算法使用 `passlib` 的 `pbkdf2_sha256`，打包时已通过 `--hidden-import=passlib.handlers.pbkdf2` 处理。
- 如需更安全的密钥或不同端口，编辑 `main.py` 末尾的 `uvicorn.run(app, host="127.0.0.1", port=8000)` 以及顶部的 `SECRET_KEY`。

## 版权与许可证
- 本项目示例用途，未设置特定开源许可证。如需对外分发，请自行补充许可证并遵循相关依赖的许可证要求。
