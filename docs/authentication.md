# 认证与会话

## 登录方式

```bash
xhs-cli login                              # 终端二维码
xhs-cli login --phone                      # 手机验证码
xhs-cli login --browser chrome             # 浏览器 Cookie
xhs-cli login --browser                    # 自动尝试已安装浏览器
xhs-cli login --cookie 'a1=...; web_session=...'
xhs-cli login --cookie-file cookie.txt
xhs-cli login --cookie -                   # 从 stdin 读取
```

浏览器提取依赖 `browser-cookie3`，支持 Chrome、Chromium、Edge、Brave、Firefox、
Safari、Opera、Vivaldi 等。找不到有效 Cookie 时会提示先在浏览器登录。

## 会话文件

默认路径：`~/.config/xhs/session.json`

- 目录 0700，文件 0600。
- 保存 Cookie、host-scoped Cookie、localStorage/sessionStorage、user_id 等。
- 支持 `--session-file PATH`、`XHS_SESSION_FILE`、`XHS_CONFIG_DIR`、`XDG_CONFIG_HOME`。
- `xhs-cli status` 不打印任何 Cookie/token。
- 无会话文件时，回退读取环境变量或 `.env` 中的 `COOKIES`。

## 统一 PC + Creator 会话

一次登录同时覆盖 PC（采集/直播/私信）和 Creator（发布）。Creator 视图由
`XHSUnifiedAuth.creator` 从 PC 会话懒桥接，不需要二次扫码。

## 会话过期

命令返回退出码 `3` 且提示 `xhs-cli login` 时，重新登录即可。
如果平台提示“账号存在风险”，先按 [风控与账号安全](risk-control.md) 处理，
不要反复重试登录。
