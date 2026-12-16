# xhs-cli

[![CI](https://github.com/itgpt/xhs-cli/actions/workflows/ci.yml/badge.svg)](https://github.com/itgpt/xhs-cli/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![Node.js](https://img.shields.io/badge/Node.js-20%2B-green)](https://nodejs.org/)
[![License](https://img.shields.io/badge/License-MIT-orange)](LICENSE)

**小红书（XHS / RedNote）命令行工具**：登录、采集、搜索、互动、发布、直播、私信、蒲公英/千帆数据，
面向人类和 AI Agent，支持人类可读、JSON、YAML、JSONL 和稳定信封输出。

> 本项目仅供学习交流使用，请遵守小红书平台规则。写操作会影响真实账号，执行前请确认目标。

## 目录

- [功能特性](#功能特性)
- [环境要求](#环境要求)
- [安装](#安装)
- [快速开始](#快速开始)
- [常用命令](#常用命令)
- [短索引与 Token 缓存](#短索引与-token-缓存)
- [兼容别名](#兼容别名)
- [输出与退出码](#输出与退出码)
- [登录与会话](#登录与会话)
- [风控与安全](#风控与安全)
- [安装到 dsh 智能体](#安装到-dsh-智能体)
- [项目结构](#项目结构)
- [开发与测试](#开发与测试)
- [常见问题](#常见问题)
- [致谢与许可](#致谢与许可)

## 功能特性

| 模块 | 能力 |
|---|---|
| 认证 | 二维码 / 手机验证码 / Cookie / 浏览器 Cookie 提取，统一 PC + Creator 会话 |
| 会话 | `status`、`whoami`、`logout`，会话文件 0600 |
| 阅读 | 笔记详情、评论、子评论、用户资料、用户发布/喜欢/收藏、媒体下载 |
| 搜索 | 搜索笔记、用户、话题；排序/类型/时间/范围/位置筛选；分页 |
| 发现 | 推荐流、频道列表、10 个分类热门 |
| 消息 | 未读、评论@、赞藏、新增关注、按类型通知 |
| 社交 | 点赞/取消、收藏/取消、评论、回复、删除评论、关注/取关 |
| 创作者 | 图文/视频发布、话题/地点、定时/私密、作品列表、删除笔记（实验性） |
| 直播 | 监听、房间信息、分类、广场、发评论 |
| 私信 | 发送、监听、会话、群聊、历史、关注列表 |
| KOL | 蒲公英博主数据/合作邀请；千帆分销商数据 |
| 输出 | 人类可读、`--json`、`--yaml`、`--jsonl`、`--envelope` |
| Agent 友好 | 稳定退出码、短索引、Token 缓存、结构化错误、`SKILL.md` |

## 环境要求

- Python 3.10+
- Node.js 20+（用于生成请求签名）
- `crypto-js` 4.2.0 已随包分发，**不需要** `npm install` 或配置 `NODE_PATH`

## 安装

### pipx（推荐）

隔离环境安装，避免污染系统 Python：

```bash
pipx install .
```

### pip

```bash
pip install .
# 或仅当前用户
pip install --user .
```

### 从 GitHub 克隆

```bash
git clone https://github.com/itgpt/xhs-cli.git
cd xhs-cli
pipx install .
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

# 检查会话
xhs-cli status
xhs-cli whoami
```

登录方式说明：

| 方式 | 命令 |
|---|---|
| 二维码 | `xhs-cli login` |
| 手机验证码 | `xhs-cli login --phone` |
| 浏览器 Cookie | `xhs-cli login --browser [chrome\|edge\|firefox\|safari\|...]` |
| 手动 Cookie 字符串 | `xhs-cli login --cookie '...'`，或 `--cookie -` 从 stdin 读取 |
| Cookie 文件 | `xhs-cli login --cookie-file cookie.txt` |

## 常用命令

### 阅读与下载

```bash
xhs-cli note get <链接或ID> --download -o downloads
xhs-cli note get <链接或ID> --download --media image
xhs-cli note comments <链接或ID> --limit 20
xhs-cli note comments <链接或ID> --all
xhs-cli note comments <链接或ID> --no-replies
xhs-cli note replies <链接或ID> <comment_id>

xhs-cli user info <用户ID或主页链接>
xhs-cli user notes [用户主页链接] --limit 20 --download
xhs-cli user likes [用户主页链接]
xhs-cli user collects [用户主页链接]
```

`user notes`、`user likes`、`user collects` 省略用户时默认当前账号。
列表类命令支持 `--limit N`、`--all`、`--cursor CURSOR`。

### 搜索与发现

```bash
xhs-cli search notes "榴莲" --limit 20 --sort latest --type video
xhs-cli search notes "榴莲" --page 2
xhs-cli search notes "榴莲" --time week --range followed --pos city --geo 31.23,121.47
xhs-cli search users "榴莲"
xhs-cli search topics "榴莲"

xhs-cli feed channels
xhs-cli feed recommend --category <频道ID> --limit 20
xhs-cli feed hot -c food
```

`feed hot` 支持分类：`fashion`、`food`、`cosmetics`、`movie`、`career`、
`love`、`home`、`gaming`、`travel`、`fitness`。

### 消息通知

```bash
xhs-cli messages unread
xhs-cli messages mentions --limit 20
xhs-cli messages likes --limit 20
xhs-cli messages follows --limit 20
xhs-cli messages notifications --type mentions
```

### 互动（写操作，执行前确认）

```bash
xhs-cli note like <链接或ID> [--undo]
xhs-cli note favorite <链接或ID> [--undo]
xhs-cli note comment <链接或ID> -c "内容"
xhs-cli note reply <链接或ID> --comment-id ID -c "内容"
xhs-cli note delete-comment <note_id> <comment_id> --dry-run
xhs-cli note delete-comment <note_id> <comment_id> -y
xhs-cli user follow <user_id>
xhs-cli user unfollow <user_id>
```

> 删除评论、删除笔记等不可逆操作请先 `--dry-run`；批量或自动化场景建议使用测试账号。

### 创作者

```bash
xhs-cli creator posts --all
xhs-cli creator posts --page 1

xhs-cli creator publish --title "标题" --desc "正文" \
  --images a.jpg b.jpg --topics 美食,旅行 --location "上海"
xhs-cli creator publish --video video.mp4 --title "标题"
xhs-cli creator publish --title "定时笔记" --images a.jpg \
  --schedule "2026-12-20 10:00" --private

xhs-cli creator topics "关键词"
xhs-cli creator locations "地点"

xhs-cli creator delete <note_id> --dry-run
xhs-cli creator delete <note_id> -y
```

发布参数支持 `--title`、`--desc`/`--body`、`--images` 或 `--video`、`--topics`、
`--location`、`--schedule`、`--private`、`--type`。

### 直播与私信

```bash
xhs-cli live listen <room_id>
xhs-cli live info <room_id>
xhs-cli live categories
xhs-cli live square --limit 10
xhs-cli live comment <room_id> "评论内容"

xhs-cli im send <user_id> "你好"
xhs-cli im listen
xhs-cli im chats --limit 20
xhs-cli im groups --limit 20
xhs-cli im history <user_id> --limit 20
xhs-cli im following --page 1 --size 20
```

### 蒲公英 / 千帆

```bash
# 蒲公英
xhs-cli pgy login --cookie-file pgy.txt
xhs-cli pgy me
xhs-cli pgy categories
xhs-cli pgy users --choice '1(1,3)-2' --num 20
xhs-cli pgy user <user_id>
xhs-cli pgy notes <user_id>
xhs-cli pgy fans <user_id>
xhs-cli pgy fans-history <user_id>
xhs-cli pgy invite <user_id> --product P --start S --end E \
  --content C --contact X --dry-run

# 千帆
xhs-cli qianfan login --cookie-file qianfan.txt
xhs-cli qianfan categories
xhs-cli qianfan users --choice '1-2' --num 20
xhs-cli qianfan user <user_id>
xhs-cli qianfan cooperation <user_id>
xhs-cli qianfan shop <user_id>
xhs-cli qianfan item <user_id>
xhs-cli qianfan fans <user_id>
```

## 短索引与 Token 缓存

列表命令会保存最近一次结果，后续命令可以直接用序号：

```bash
xhs-cli search notes "榴莲"
xhs-cli read 1          # 等价于 xhs-cli note get 1
xhs-cli comments 1      # 等价于 xhs-cli note comments 1
xhs-cli like 1          # 等价于 xhs-cli note like 1
xhs-cli delete 1 --dry-run
```

命令会自动缓存笔记的 `xsec_token`，减少重复输入完整链接的需要。

## 兼容别名

以下扁平命令会映射到分组子命令：

`read`、`comments`、`sub-comments`、`like`、`favorite`、`unfavorite`、`comment`、`reply`、
`delete-comment`、`search-user`、`user-posts`、`favorites`、`likes`、`follow`、`unfollow`、
`hot`、`topics`、`my-notes`、`post`、`delete`、`unread`、`notifications`。

例如：

```bash
xhs-cli read <链接或ID>             # xhs-cli note get
xhs-cli user-posts <主页>           # xhs-cli user notes
xhs-cli my-notes --all              # xhs-cli creator posts --all
xhs-cli post --title ... --images ...   # xhs-cli creator publish
```

## 输出与退出码

### 输出格式

- 默认：人类可读表格/文本
- `--json`：JSON
- `--yaml`：YAML
- `--jsonl`：直播/私信事件流；其他命令等价于 `--json`
- `--envelope`：稳定信封 `{ok, schema_version, data, error}`，错误带结构码

```bash
xhs-cli --json whoami
xhs-cli --yaml status
xhs-cli --envelope --json user info <user_id>
xhs-cli --delay 2 user likes --limit 5
```

`--json`、`--yaml`、`--jsonl` 互斥。

### 退出码

| 退出码 | 含义 |
|---|---|
| `0` | 成功 |
| `1` | API/运行时错误 |
| `2` | 参数错误 |
| `3` | 未登录或会话失效 |
| `130` | 用户中断 |

### 请求控制

- `--delay SECONDS`：请求前高斯抖动，默认 `0.8` 秒；`0` 关闭
- `XHS_REQUEST_DELAY`：环境变量形式的默认延迟
- `--proxy URL` / `XHS_PROXY`：作用于登录与业务 API
- 媒体下载、直播/私信 WebSocket 当前不走代理

## 登录与会话

会话默认保存在 `~/.config/xhs/session.json`（目录 0700、文件 0600）。
支持 `--session-file`、`XHS_SESSION_FILE`、`XHS_CONFIG_DIR`、`XDG_CONFIG_HOME`。
没有会话文件时，会回退读取环境变量或 `.env` 中的 `COOKIES`。

```bash
xhs-cli status          # 查看本地会话状态
xhs-cli session         # 同上
xhs-cli whoami          # 调用 API 确认当前账号
xhs-cli logout          # 退出主账号
xhs-cli logout --all    # 同时清除蒲公英/千帆凭据
```

会话文件和 Cookie 属于机密信息，请勿提交到仓库或发送到聊天中。

## 风控与安全

- **不要并发请求**；批量任务使用 `--delay 1.5` 或更高延迟。
- 写操作（点赞/评论/关注/发布/删除）执行前确认目标；删除类命令先 `--dry-run`。
- 如果平台提示 **“账号存在风险 / 账号异常”**：
  1. 立即停止所有 CLI 命令；
  2. 打开小红书官方 App 完成验证；
  3. 冷却 24–72 小时，不要反复登录或频繁切换代理/IP；
  4. 恢复后先用低频只读命令验证。
- 发布、删除、直播评论、私信发送、蒲公英合作邀请等写操作建议先在测试账号验证。
- 本项目不会自动绕过验证码、人机验证或平台风控。
- 请遵守平台规则与当地法律法规，不要用于批量营销、骚扰或数据滥用。

## 安装到 dsh 智能体

```bash
./scripts/install-dsh-skill.sh
```

脚本会安装到 `~/.dsh/skills/xhs-cli/`：

- `SKILL.md`：告诉 dsh 智能体何时、如何调用 `xhs-cli`
- `scripts/xhs-cli`：优先使用 PATH 中的 `xhs-cli`，找不到时回退到 `~/.local/bin/xhs-cli`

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
├── examples/                 # 示例脚本与 Agent 提示词
├── scripts/                  # dsh skill 安装、crypto-js 更新脚本
├── .github/workflows/        # CI（测试、Lint、构建与 wheel 资源检查）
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

## 开发与测试

```bash
make install       # 安装开发依赖
make test          # pytest
make lint          # ruff
make build         # 构建 wheel
```

或手动：

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
pytest
ruff check src tests
python -m build
```

CI 会在 Python 3.10–3.13 上运行测试，并检查构建出的 wheel 是否包含签名 JS 和随包
`crypto-js`。

## 常见问题

**`xhs-cli: command not found`**

确认 `~/.local/bin` 在 `PATH` 中；pipx 用户可执行 `pipx ensurepath` 后重开终端。

**返回退出码 3 / 提示未登录**

重新运行 `xhs-cli login`（推荐二维码或浏览器 Cookie）；可用 `xhs-cli status` 查看会话文件。

**浏览器 Cookie 提取失败**

不同浏览器/桌面环境的 Cookie 存储方式不同；可改用二维码登录，或导出 Cookie 后使用
`xhs-cli login --cookie-file`。

**登录或签名相关报错**

确认已安装 Node.js 20+ 且 `node` 在 `PATH` 中；`crypto-js` 已随包分发，无需额外安装。
如使用二维码登录并出现 SSK 解密警告，CLI 会自动回退到宽松解密路径。

**为什么代理没有作用于下载或直播/私信？**

当前 `--proxy` 只覆盖登录与业务 HTTP API；媒体下载与 WebSocket 连接不走代理。

**账号提示存在风险怎么办？**

参见[风控与安全](#风控与安全)：停止命令、官方 App 验证、冷却 24–72 小时，再低频只读恢复。

更多细节见 [docs/commands.md](docs/commands.md)、[docs/authentication.md](docs/authentication.md)、
[docs/scripting.md](docs/scripting.md) 和 [docs/risk-control.md](docs/risk-control.md)。

## 致谢与许可

- 底层采集与签名能力来自 [Spider_XHS](https://github.com/cv-cat/Spider_XHS)（MIT）。
- CLI 功能设计参考 [xiaohongshu-cli](https://github.com/jackwener/xiaohongshu-cli)（Apache-2.0）。
- 随包 `crypto-js` 4.2.0（MIT），许可证见
  `src/xhs_utils/node_modules/crypto-js/LICENSE`。

本项目采用 [MIT](LICENSE) 许可证，详见 [NOTICE](NOTICE)。
