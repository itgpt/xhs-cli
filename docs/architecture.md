# 架构说明

```text
xhs_cli/        命令行层：argparse、命令路由、输出、会话、短索引、缓存
   │
   ├── apis/   业务 API：PC 采集、Creator 发布、直播/私信、蒲公英、千帆
   │
   └── xhs_utils/
        ├── xhs_core/      PC/Creator 共用签名算法与 Node 运行时
        ├── xhs_pc/        PC 鉴权、指纹、Cookie、请求装配
        ├── xhs_creator/   Creator 鉴权、签名、上传
        └── node_modules/  随包 crypto-js 4.2.0
```

## 请求链路

1. `XHSClient` 从会话文件恢复 `XHSPcAuth`（有 `user_id` 时跳过额外 bootstrap）。
2. 业务 API 通过 `_request_params()` 组合 `x-s` / `x-t` / `x-s-common`、
   b1、MNS、trace id、RAP 等参数。
3. `curl_cffi` 以 Chrome 指纹发送 HTTP/2 请求；Node 只执行本地签名算法，
   不启动或连接浏览器。

## 随包 crypto-js

`profile.js` 等签名脚本依赖 `crypto-js`。项目把它放在
`src/xhs_utils/node_modules/crypto-js`，Node 从脚本目录向上查找 `node_modules`
即可命中，因此 editable / 非 editable 安装都不需要 `npm install` 或 `NODE_PATH`。

## 会话

`XHSPcAuth.from_cookie()` 支持 `bootstrap=False`：CLI 恢复已保存的 `user_id` 时
不再每条命令多发一次 `user/me`，减少风控信号。

## 短索引与 token 缓存

- `~/.config/xhs/index_cache.json`：最近一次列表的笔记顺序。
- `~/.config/xhs/note_context.json`：note_id → `xsec_token`/`xsec_source`。

两者都由 `xhs_cli.refs` 管理，权限 0600。
