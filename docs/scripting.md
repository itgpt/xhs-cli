# 脚本化与 Agent 接入

## 结构化输出

```bash
xhs-cli --json whoami
xhs-cli --yaml status
xhs-cli --envelope --json search notes "旅行" --limit 3
xhs-cli --jsonl live listen <room_id>
```

稳定信封（`--envelope`）：

```json
{"ok": true, "schema_version": "1", "data": {}}
{"ok": false, "schema_version": "1", "error": {"code": "not_authenticated", "message": "..."}}
```

## Shell 管道

```bash
xhs-cli --json search notes "旅行" --limit 10 \
  | jq -r '.[] | [.note_card.display_title, .id] | @tsv'

xhs-cli --json user notes <user_url> --limit 5 \
  | jq -r '.[].note_id'
```

## Python 调用

项目同时暴露可复用的 `XHSClient` 门面：

```python
from xhs_cli.client import XHSClient
from xhs_cli.session import SessionStore

client = XHSClient(SessionStore())
try:
    data = client.call(client.pc.get_user_me)
    print(data)
finally:
    client.close()
```

业务 API 也可以直接使用 `apis` / `xhs_utils` 中的类，CLI 只是其中一层薄封装。

## AI Agent

仓库包含 [SKILL.md](../SKILL.md)。安装到 dsh：

```bash
./scripts/install-dsh-skill.sh
```

安装后，Agent 会知道何时调用 `xhs-cli`、如何登录、如何低频请求、以及遇到
“账号存在风险”时应停止。
