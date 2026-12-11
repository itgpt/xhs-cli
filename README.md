# xhs-cli

[![CI](https://github.com/cv-cat/Spider_XHS/actions/workflows/ci.yml/badge.svg)](https://github.com/cv-cat/Spider_XHS/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![Node.js](https://img.shields.io/badge/nodejs-20%2B-green)](https://nodejs.org/)
[![License](https://img.shields.io/badge/license-MIT-orange)](LICENSE)

**小红书（XHS / RedNote）命令行工具**：登录、采集、搜索、互动、发布、直播、私信、蒲公英/千帆数据，
面向人类和 AI Agent，支持 JSON / YAML / 流式输出。

> 本项目仅供学习交流使用，请遵守小红书平台规则。写操作会影响真实账号，执行前请确认目标。

## 功能

| 模块 | 能力 |
|---|---|
| 认证 | 二维码 / 手机验证码 / Cookie / 浏览器 Cookie 提取，统一 PC + Creator 会话 |
| 会话 | `status`、`whoami`、`logout`，会话文件 0600 |
| 阅读 | 笔记详情、评论、子评论、用户资料、用户发布/喜欢/收藏 |
| 搜索 | 搜索笔记、用户、话题；排序/类型/时间/范围/位置筛选；分页 |
| 发现 | 推荐流、频道列表、10 个分类热门 |
| 社交 | 点赞/取消、收藏/取消、评论、回复、删除评论、关注/取关 |
| 创作者 | 图文/视频发布、话题/地点、定时/私密、作品列表、删除笔记（实验性） |
| 通知 | 未读、评论@、赞藏、新增关注 |
| 直播 | 监听、房间信息、分类、广场、发评论 |
| 私信 | 发送、监听、会话、群聊、历史、关注列表 |
| KOL | 蒲公英博主数据/合作邀请；千帆分销商数据 |
| 下载 | 笔记图片/视频下载 |
| 输出 | 人类可读、`--json`、`--yaml`、`--jsonl`、`--envelope` |
| 短索引 | 列表后用 `xhs-cli read 1` / `comments 1` / `like 1` |
| Token 缓存 | 自动复用 `xsec_token`，减少重复 URL 依赖 |
| 兼容别名 | `read`、`comments`、`like`、`favorite`、`search-user`、`my-notes`、`post`、`delete` 等 |

## 安装

运行要求：**Python 3.10+**、**Node.js 20+**。`crypto-js` 已随包分发，不需要 `npm install`。

```bash
# 推荐：隔离环境 + 全局命令
pipx install .

# 或
pip install .
pip install --user .
```

安装后提供两个命令：`xhs-cli`（主命令）和 `xhs`（兼容别名）。

```bash
xhs-cli --version
xhs-cli --help
```

开发安装：

```bash
pip install -e '.[dev]'
```

## 快速开始

```bash
# 登录（任选一种）
xhs-cli login                     # 终端二维码
xhs-cli login --phone             # 手机验证码
xhs-cli login --browser chrome    # 从已登录浏览器提取 Cookie
xhs-cli login --cookie-file cookie.txt

xhs-cli status
xhs-cli whoami
```

## 常用命令

```bash
# 阅读
xhs-cli note get <链接或ID> --download -o downloads
xhs-cli note comments <链接或ID> --limit 20
xhs-cli note replies <链接或ID> <comment_id>
xhs-cli user info <用户ID或主页链接>
xhs-cli user notes <用户主页链接> --limit 20 --download
xhs-cli user likes/collects [用户主页链接]   # 省略用户时默认自己

# 搜索与发现
xhs-cli search notes "榴莲" --limit 20 --sort latest --type video
xhs-cli search notes "榴莲" --page 2
xhs-cli search users "榴莲"
xhs-cli search topics "榴莲"
xhs-cli feed channels
xhs-cli feed recommend --category <频道ID> --limit 20
xhs-cli feed hot -c food
xhs-cli messages unread
xhs-cli messages mentions/likes/follows --limit 20

# 互动（写操作，执行前确认）
xhs-cli note like <链接或ID> [--undo]
xhs-cli note favorite <链接或ID> [--undo]
xhs-cli note comment <链接或ID> -c "内容"
xhs-cli note reply <链接或ID> --comment-id ID -c "内容"
xhs-cli note delete-comment <note_id> <comment_id> [--dry-run] [-y]
xhs-cli user follow/unfollow <user_id>

# 创作者
xhs-cli creator posts --all
xhs-cli creator publish --title "标题" --desc "正文" --images a.jpg b.jpg --topics 美食,旅行
xhs-cli creator publish --video video.mp4 --title "标题"
xhs-cli creator delete <note_id> --dry-run
xhs-cli creator topics "关键词"
xhs-cli creator locations "地点"

# 直播 / 私信
xhs-cli live listen <room_id>
xhs-cli live square --limit 10
xhs-cli im send <user_id> "你好"
xhs-cli im listen
```

### 短索引

列表命令会保存最近结果：

```bash
xhs-cli search notes "榴莲"
xhs-cli read 1        # xhs-cli note get 1
xhs-cli comments 1    # xhs-cli note comments 1
xhs-cli like 1
```

### 兼容别名

`read`、`comments`、`sub-comments`、`like`、`favorite`、`unfavorite`、`comment`、`reply`、
`delete-comment`、`search-user`、`user-posts`、`favorites`、`likes`、`follow`、`unfollow`、
`hot`、`topics`、`my-notes`、`post`、`delete`、`unread`、`notifications`、`status` 都可以直接使用。

## 输出

- 默认人类可读输出。
- `--json`：JSON；`--yaml`：YAML；`--jsonl`：直播/私信事件流。
- `--envelope`：稳定信封 `{ok, schema_version, data, error}`，错误带结构码。
- 退出码：`0` 成功、`1` 业务/运行时错误、`2` 参数错误、`3` 未登录/会话失效、`130` 中断。
- `--delay SECONDS` 或 `XHS_REQUEST_DELAY`：请求前高斯抖动，默认 0.8 秒。
- `--proxy`：作用于登录与业务 API；媒体下载、直播/私信 WebSocket 当前不走代理。

示例：

```bash
xhs-cli --json whoami
xhs-cli --yaml status
xhs-cli --envelope --json user info <user_id>
xhs-cli --delay 2 user likes --limit 5
```

## 登录与会话

会话默认保存在 `~/.config/xhs/session.json`（目录 0700、文件 0600）。
支持 `--session-file`、`XHS_SESSION_FILE`、`XHS_CONFIG_DIR`、`XDG_CONFIG_HOME`。
无会话时会回退读取环境变量或 `.env` 中的 `COOKIES`。

登录方式：

- 二维码：`xhs-cli login`
- 手机验证码：`xhs-cli login --phone`
- 浏览器 Cookie：`xhs-cli login --browser [chrome|edge|firefox|safari|...]`
- 手动 Cookie：`xhs-cli login --cookie '...'` / `--cookie-file cookie.txt`

## 风控与安全

- 不要并发请求；批量任务请使用 `--delay 1.5` 或更高。
- 写操作（点赞/评论/关注/发布/删除）请先确认目标；删除类命令支持 `--dry-run`。
- 如果平台提示 **“账号存在风险 / 账号异常”**：立即停止所有命令，到官方 App 完成验证，
  冷却 24–72 小时，不要反复登录或切换代理/IP。恢复后先用低频只读命令。
- 会话文件和 Cookie 是机密；不要提交到仓库或发到聊天里。
- 本项目不会自动绕过验证码或人机验证。

## 安装到 dsh 智能体（skill + CLI）

```bash
./scripts/install-dsh-skill.sh
```

安装位置：`~/.dsh/skills/xhs-cli/`

- `SKILL.md`：告诉 dsh 智能体何时、如何调用 `xhs-cli`
- `scripts/xhs-cli`：优先使用 PATH，找不到时回退到 `~/.local/bin/xhs-cli`

刷新 dsh 技能列表或重启 profile 后，在对话里说“用 xhs-cli 查一下最新私信”即可。

## 项目结构

```text
xhs-cli/
├── src/
│   ├── xhs_cli/              # CLI：参数、命令、输出、会话、客户端门面
│   ├── apis/                 # 小红书 PC / Creator / 直播 / 蒲公英 / 千帆 API
│   └── xhs_utils/            # 签名、指纹、Cookie、Node 运行时与随包 crypto-js
├── tests/                    # pytest 单元测试
├── docs/                     # 命令、认证、架构、脚本化、风控文档
├── examples/                 # 示例
├── scripts/                  # 安装/维护脚本（含 dsh skill 安装）
├── .github/workflows/        # CI
├── pyproject.toml
├── MANIFEST.in
├── requirements.txt
├── SKILL.md
├── LICENSE
├── NOTICE
├── CHANGELOG.md
├── CONTRIBUTING.md
├── SECURITY.md
└── Makefile
```

## 开发

```bash
make install       # 安装开发依赖
make test          # pytest
make lint          # ruff
make build         # 构建 wheel
```

或手动：

```bash
python -m venv .venv
.venv/bin/pip install -e '.[dev]'
.venv/bin/python -m pytest
```

## 致谢

- 底层采集与签名能力来自 [Spider_XHS](https://github.com/cv-cat/Spider_XHS)（MIT）。
- CLI 功能设计参考 [xiaohongshu-cli](https://github.com/jackwener/xiaohongshu-cli)（Apache-2.0）。
- 随包 `crypto-js` 4.2.0（MIT），许可证见 `src/xhs_utils/node_modules/crypto-js/LICENSE`。

## License

[MIT](LICENSE)。详见 [NOTICE](NOTICE)。
