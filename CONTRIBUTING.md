# Contributing

感谢参与 `xhs-cli`。

## 开发环境

```bash
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
.venv/bin/python -m pytest
```

Node.js 20+ 用于签名运行时；`crypto-js` 已随包，不需要 `npm install`。

## 提交前

```bash
make lint
make test
make build
```

## 代码约定

- Python 3.10+，类型标注尽量完整。
- CLI 命令只做参数编排和展示；签名/HTTP 逻辑放在 `apis/`、`xhs_utils/`。
- 新增命令必须有单元测试；测试不得依赖真实账号或网络。
- 写操作命令必须有确认层；删除类命令支持 `--dry-run`。
- 不要提交 `.env`、Cookie、session 文件、下载内容或真实账号数据。

## 提交信息

使用 `feat:`、`fix:`、`docs:`、`test:`、`chore:` 前缀，说明用户可见的变化。

## 安全问题

不要公开提交漏洞细节，见 [SECURITY.md](SECURITY.md)。
