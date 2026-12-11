# 命令参考

全局选项：

```text
xhs-cli [--json | --jsonl | --yaml] [--envelope] [--proxy URL] [--delay SECONDS]
        [--session-file PATH] [-v] [-q] [--version] <command> ...
```

- `--json` / `--yaml`：结构化输出。
- `--jsonl`：直播/私信事件流；其他命令等价于 `--json`。
- `--envelope`：输出 `{ok, schema_version, data, error}`。
- `--delay`：请求前高斯抖动，默认 0.8 秒；`0` 关闭。
- `--proxy`：只作用于登录与业务 API。

## 认证

| 命令 | 说明 |
|---|---|
| `xhs-cli login` | 二维码登录 |
| `xhs-cli login --phone` | 手机验证码 |
| `xhs-cli login --browser [chrome\|edge\|firefox\|safari\|...]` | 从浏览器提取 Cookie |
| `xhs-cli login --cookie VALUE` / `--cookie-file PATH` / `--cookie -` | 导入 Cookie |
| `xhs-cli status` / `xhs-cli session` | 查看会话状态 |
| `xhs-cli whoami` | 当前账号 |
| `xhs-cli logout [--all]` | 退出；`--all` 同时清除平台凭据 |

## 笔记

| 命令 | 说明 |
|---|---|
| `xhs-cli note get <id\|url\|index>...` | 详情；`--download [-o DIR] [--media all\|image\|video]` |
| `xhs-cli note comments <id\|url\|index>` | 评论；`--limit N` / `--all` / `--replies` / `--no-replies` |
| `xhs-cli note replies <note> <comment_id>` | 子评论 |
| `xhs-cli note like <id\|url\|index> [--undo]` | 点赞/取消 |
| `xhs-cli note favorite <id\|url\|index> [--undo]` | 收藏/取消 |
| `xhs-cli note comment <note> -c TEXT` | 发评论 |
| `xhs-cli note reply <note> --comment-id ID -c TEXT` | 回复评论 |
| `xhs-cli note delete-comment <note> <comment_id> [--dry-run] [-y]` | 删除自己的评论 |

## 用户

| 命令 | 说明 |
|---|---|
| `xhs-cli user info <user_id\|url>` | 用户资料 |
| `xhs-cli user notes [user]` | 发布列表；`--limit N` / `--all` / `--cursor C` / `--download` |
| `xhs-cli user likes [user]` | 喜欢列表；省略用户默认自己 |
| `xhs-cli user collects [user]` | 收藏列表；省略用户默认自己 |
| `xhs-cli user follow/unfollow <user_id>` | 关注/取关 |

## 搜索与发现

| 命令 | 说明 |
|---|---|
| `xhs-cli search notes <kw>` | `--sort general\|latest\|likes\|comments\|collects`、`--type`、`--time`、`--range`、`--pos`、`--geo`、`--limit`、`--page` |
| `xhs-cli search users <kw>` | 搜索用户 |
| `xhs-cli search topics <kw>` | 搜索话题 |
| `xhs-cli feed recommend` | 推荐流；`--category ID`、`--limit N` |
| `xhs-cli feed hot -c food` | 分类热门 |
| `xhs-cli feed channels` | 频道列表 |

## 消息

| 命令 | 说明 |
|---|---|
| `xhs-cli messages unread` | 未读计数 |
| `xhs-cli messages mentions` | 评论/@ |
| `xhs-cli messages likes` | 赞和收藏 |
| `xhs-cli messages follows` | 新增关注 |
| `xhs-cli messages notifications --type mentions\|likes\|connections` | 通知类型别名 |

## 创作者

| 命令 | 说明 |
|---|---|
| `xhs-cli creator posts [--page N\|--all] [--tab N]` | 已发布作品 |
| `xhs-cli creator publish ...` | 图文/视频发布 |
| `xhs-cli creator delete <note_id> [--dry-run] [-y]` | 删除笔记（实验性） |
| `xhs-cli creator topics <kw>` | 话题查询 |
| `xhs-cli creator locations <kw>` | 地点查询 |

发布参数：

```text
--title TEXT --desc/--body TEXT
(--images PATH [PATH ...] | --video PATH)
--topics a,b --location NAME --schedule "YYYY-MM-DD HH:MM"
--private | --type INT
```

## 直播与私信

| 命令 | 说明 |
|---|---|
| `xhs-cli live listen <room_id>` | 事件监听 |
| `xhs-cli live info <room_id>` | 房间信息 |
| `xhs-cli live categories` | 直播分类 |
| `xhs-cli live square [--category ID] [--limit N]` | 直播广场 |
| `xhs-cli live comment <room_id> TEXT [--host-id ID]` | 发直播评论 |
| `xhs-cli im send <user_id> TEXT` | 发私信 |
| `xhs-cli im listen` | 私信监听 |
| `xhs-cli im chats/groups [--limit N] [--page N]` | 会话/群聊 |
| `xhs-cli im history <user_id> [--limit N]` | 历史消息 |
| `xhs-cli im following [--page N] [--size N]` | 关注列表 |

## 蒲公英 / 千帆

```bash
xhs-cli pgy login --cookie-file pgy.txt
xhs-cli pgy me
xhs-cli pgy categories
xhs-cli pgy users --choice '1(1,3)-2' --num 20
xhs-cli pgy user|notes|fans|fans-history <user_id>
xhs-cli pgy invite <user_id> --product P --start S --end E --content C --contact X [--dry-run]

xhs-cli qianfan login --cookie-file qianfan.txt
xhs-cli qianfan categories
xhs-cli qianfan users --choice '1-2' --num 20
xhs-cli qianfan user|cooperation|shop|item|fans <user_id>
```

## 短索引与别名

列表命令后可用 `read 1`、`comments 1`、`like 1`、`favorite 1`。
兼容别名：`read`、`comments`、`sub-comments`、`like`、`favorite`、`unfavorite`、
`comment`、`reply`、`delete-comment`、`search-user`、`user-posts`、`favorites`、
`likes`、`follow`、`unfollow`、`hot`、`topics`、`my-notes`、`post`、`delete`、
`unread`、`notifications`、`status`。
