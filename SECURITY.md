# Security Policy

## 报告漏洞

请通过仓库 Issue 或维护者联系方式私下报告，不要在公开 Issue 中粘贴：

- Cookie、`web_session`、`a1`、RWP token
- 完整 session 文件
- 可复现的账号凭证
- 平台风控绕过细节

## 敏感数据

- 会话文件默认 `~/.config/xhs/session.json`，权限 0600。
- CLI 的 `status` / `session` 不输出 Cookie。
- 日志不应包含 Cookie/token；排查时请脱敏。
- 不要把 `.env`、session 文件、下载内容提交到仓库。

## 账号安全

本项目不会自动绕过验证码、人机验证或平台风控。遇到“账号存在风险”时，
请停止自动化并到官方 App 完成验证。
