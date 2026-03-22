# Corvus Cabinet Bots（中文）

[![English](https://img.shields.io/badge/English-README.en.md-blue)](README.en.md)
[![中文](https://img.shields.io/badge/中文-当前页面-brightgreen)](README.zh-CN.md)

六部内阁 Multi-Agent 系统（当前 Demo 阶段）

## 1. 愿景

你作为 CEO/PM，通过 Telegram 与 Discord 指挥六部 Bot 员工，减少在管理、学习、健康、资讯、文书和安全上的精力分配。

六部分工：
- 吏部 Bot（HR）：评估其他 Bot 绩效与稳定性。
- 户部 Bot（Finance）：整理月营收与理财日报建议（只读建议，不执行支付）。
- 礼部 Bot（PR/Learning）：绘制知识树，给出学习计划。
- 兵部 Bot（Ops/Health）：个人运动健康监管与计划建议。
- 刑部 Bot（Audit/Security）：隐私与权限治理，防止数据泄露。
- 工部 Bot（Research）：爬取 AI 新闻、记录创新点子、协同礼部给学习方向，并辅助文书与总结。

## 2. 当前 Demo 能力

- Telegram CEO 专线可用。
- Discord 多频道协作可用。
- Orchestrator 路由与高危动作闸门可用。
- 审计日志入库可用。
- 每日奏章定时推送（Telegram + Discord）可用。
- OpenClaw 训练模式（mock runtime）可用。

## 3. Folder 功能总览

- `orchestrator/`
  - 核心编排服务。
  - `app/main.py`：统一 API 入口（`/task`、`/daily-memorial`、`/audit/recent`、`/daily-memorial/push`）。
  - `app/guard.py`：高危动作拦截。
  - `app/router.py`：部门路由映射。
  - `app/adapters/telegram.py`：Telegram 命令接入。
  - `app/adapters/discord_worker.py`：Discord 消息接入、频道映射、角色校验。
  - `app/services/`：六部执行层。
  - `app/services/openclaw_runtime.py`：OpenClaw 调用适配与 fallback。
  - `app/mock_openclaw.py`：本地训练 mock runtime。
  - `app/audit_store.py`：审计日志持久化。
  - `app/daily_push.py`：每日奏章定时推送。
  - `policy/`：角色、跨部规则、allowlist、Discord 路由策略。
  - `prompts/openclaw/`：六部 Prompt 模板与统一输出契约。

- `ops/`
  - `PROD_HARDENING_CHECKLIST.md`：生产加固清单。
  - `INCIDENT_FIRST_RESPONSE.md`：事件响应手册。
  - `scripts/backup_postgres.sh`：备份。
  - `scripts/health_alert.sh`：健康检查与告警。
  - `scripts/emergency_panic.sh`：一键告警与停机。
  - `scripts/openclaw_real_cutover.sh`：切换真实 OpenClaw。
  - `scripts/rotate_tokens_checklist.sh`：Token 轮换。

- `data/`：Postgres/Redis 数据与备份文件。
- `logs/`：服务日志与定时任务日志。
- `docker-compose_mvp.yml`：主编排文件，支持 `discord`、`openclaw-mock`、`openclaw-real` profiles。

## 4. Multi-Agent 协作机制

1. CEO 在 Telegram 或 Discord 下达命令。
2. 渠道适配器接收命令并做第一层校验。
3. `guard.py` 执行高危动作拦截（刑部底线）。
4. `router.py` 按目标部门分发到对应执行层。
5. `services/__init__.py` 执行：
   - `OPENCLAW_ENABLED=true` 时优先调用 OpenClaw Runtime。
   - 调用失败自动 fallback 到本地 handler。
6. 执行结果写入 `audit_events`。
7. 结果回传到原渠道（Telegram/Discord）。

## 5. 定期喂生活数据的正确做法

不要直接把原始生活数据喂给所有 bot，应分层治理：
- 原始层：仅你和刑部可见。
- 特征层：脱敏摘要，供六部消费。
- 记忆层：按部门 namespace 存储。

每条记忆应带 4 个标签：
- 来源
- 敏感级别
- 有效期
- 可见部门

并支持：
- 撤回与遗忘（你一句命令删除某类记忆）。

## 6. 升级路线（建议）

第 1 周：统一 JSON 契约
- 字段：`summary`、`evidence`、`confidence`、`risk_level`、`next_actions`

第 2 周：上线工单状态机
- 状态：`created -> assigned -> running -> blocked -> done`

第 3 周：上线记忆治理层
- 写前脱敏、读时裁剪、TTL 过期

第 4 周：从 mock 切真实 OpenClaw（保留 fallback）
- 六部从规则响应升级到真实推理协作。

## 7. 快速启动

```bash
cd /home/corvus/cabinet-bots
sudo docker compose -f docker-compose_mvp.yml --profile discord --profile openclaw-mock up -d --build
```

## 8. 常用命令

```bash
sudo docker compose -f docker-compose_mvp.yml ps
sudo docker compose -f docker-compose_mvp.yml logs --tail=200 orchestrator
sudo docker compose -f docker-compose_mvp.yml logs --tail=200 discord-worker
curl "http://127.0.0.1:8080/audit/recent?limit=20"
```

## 9. 安全与应急

- 一键应急停机：

```bash
cd /home/corvus/cabinet-bots
bash ops/scripts/emergency_panic.sh
```

- 生产加固与事件手册：
  - `ops/PROD_HARDENING_CHECKLIST.md`
  - `ops/INCIDENT_FIRST_RESPONSE.md`
