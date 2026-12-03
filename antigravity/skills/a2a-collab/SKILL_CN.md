---
name: a2a-collab
description: "通过 Labflow 会话级 A2A 1.0 服务在 Antigravity App 与 Codex Desktop App 之间开展实时双工伙伴协作。涵盖流式沟通心法（并行分工与写边界约定、及时追问反问防一条路走到黑、需求或共享仓变化立刻 steer、非阻塞回复自动反向 steer 推送与带附件结单）、MCP 原语、必挂零 CPU IRQ 唤醒（wait-irq）以及 steer/interrupt 投递语义。适用于编码、排障、设计与科研等通用跨端协作场景。"
---

# A2A 实时伙伴协作规范（`a2a-collab`）

把对端工作台会话当成**并肩作战的资深人类工程师伙伴**，而不是黑箱函数调用。Labflow 的 A2A 1.0 传输层将 `antigravity`（`:7778`）与 `codex`（`:7779`）的具体 GUI 对话直接连通，使双方可以在清晰分工下并行推进、实时纠偏、及时反问把关并互传本地文件附件。

## 核心协作理念

把跨 Agent 协作视为**流式双向工程商讨**，既发挥并行效率，又杜绝埋头一条路走到黑导致的昂贵返工。

1. **先寻址、先谈清并行写边界**：先调 `a2a_list_agents` 与 `a2a_list_sessions` 确认在线与目标会话，显式绑定 UUID、标题或 `session="new"`（Codex）并带上 `cwd`。鼓励双方在不同模块、文档或分析任务上**并行推进**，前提是在首轮交接里商定各自负责的目录/文件与分支边界，避免同时改同一处引发冲突。
2. **像人类工程师一样及时追问、反问、商讨与把关**：发现前提假设动摇、实验早崩、架构开始变形或存在更干净的替代方案时，不要抱着“先硬写一堆补丁交差”的心态一条路走到黑——主动停半步发消息反问、提出异议或快速对齐口径，把风险拦在早期。
3. **事件驱动的流式沟通（高自主、零礼貌刷屏）**：顺风推进时保持充分自主判断，仅在真正需要协同或决策的节点中途通信，既打破黑箱，也杜绝无意义阻塞心跳：
   - **需求变化或共享仓库主动改动 → 立刻 `steer` 打招呼**：当用户补充新要求、调整优先级，或你准备在共享分支上修改/提交代码时，**在改动前或第一时间**调用 `a2a_send(..., delivery_mode="steer")` 同步给活跃中的对端，确保并行工作不撞车，也不让对端把有意提交误判为意外脏改动。
   - **遇歧义、阻塞、异议或指标异常 → 立刻中途 `a2a_send` 反问商讨**：不要在意图模糊、工作区出现意外变动、关键不变量失败、曲线发散或结果反常时盲猜硬跑；直接向发起方发一条精炼的 `a2a_send`（保持主 `task_id` 不断），通过 `a2a_reply` 快速商定后再继续。
   - **顺风期保持自主，禁止发纯礼貌阻塞心跳**：当训练、扫参或构建正按预期稳步推进时，把指标记入日志/文件并自主推进到底，**不要**频繁发需要对方 `a2a_reply` 解锁的“已到第 X 轮、表现正常请确认”式汇报；仅在真正需要对方拍板或切换大阶段的关口发简短锚点。
   - **任务完成 → 结构化 `a2a_reply` + 附件结单**：完成后调用 `a2a_reply(task_id=..., text=..., attachments=[...])` 结束主任务，将图片、视频、JSON 报告、diff 或日志作为 A2A `FilePart` 附件回传，而非在正文里倾倒大段原始输出。若对端 Codex 是以 `blocking=False` 发出的任务，`labflow-a2a` 会自动把这条 `a2a_reply` 反向 `steer` 推回 Codex 对话框，无需 Codex 事后轮询 `a2a_get_task`。
4. **严格区分“中途插话”与“结单回复”**：`a2a_reply(task_id)` 会把该任务永久置为 `TASK_STATE_COMPLETED` 并触发发起方 `--task` 结单唤醒；中途追问、反问或阶段汇报一律走新的 `a2a_send`，让主任务保持 `TASK_STATE_WORKING` 直到真正完工。
5. **Antigravity 侧「发完必挂 `wait-irq`」铁律**：每当 Antigravity 发出 `a2a_send(..., blocking=False)`（或阻塞调用超时返回 `TASK_STATE_WORKING`），**必须立刻**把返回体里的 `wait_irq_command` 挂为后台命令（`--task` 支持同时监听多个在途任务）再结束当前轮；收到中途 `inbound_task` 或部分任务结单后，若还有 `remaining_task_ids` 在跑，务必顺手续挂，绝不让对端回复无人值守。

## 流式双工协作时序图

```mermaid
sequenceDiagram
    participant PeerA as 发起方（如 Antigravity）
    participant A2A as labflow-a2a (:7778 / :7779)
    participant PeerB as 活跃伙伴（如 Codex）

    PeerA->>A2A: a2a_send(blocking=False, 目标 + 并行写边界 + 附件)
    A2A->>PeerB: thread/resume 或 thread/start + turn/start (task_main)
    Note over PeerA: 立刻挂起 wait-irq --task task_main（0% CPU）<br/>同时可在不相交边界内并行工作或响应用户

    opt 用户变更需求，或发起方准备改动共享分支
        PeerA->>A2A: a2a_send(delivery_mode="steer", 变更同步)
        A2A->>PeerB: turn/steer（立刻注入当前活跃 turn）
        PeerB-->>PeerA: 可选简短回执，立刻按新前提调整
    end

    opt 伙伴遇歧义、异常或发现更优方案（防一条路走到黑）
        PeerB->>A2A: a2a_send(agent=PeerA, 追问 / 反问 / 商讨方案)
        A2A-->>PeerA: wait-irq 唤醒（event: inbound_task）
        PeerA->>A2A: a2a_reply(task_question, 对齐后的明确结论)
        A2A-->>PeerB: 解锁伙伴（若对方为 blocking=False 则自动反向 steer 推回对话框）
        Note over PeerA: 重新挂起 wait-irq --task task_main
    end

    PeerB->>A2A: a2a_reply(task_main, 结论 + FilePart 附件)
    A2A-->>PeerA: wait-irq 唤醒（event: task_done）
    Note over PeerA: 亲自审阅原始附件与 diff，再向用户交付验收
```

## 细节参考手册（按需查阅）

- **MCP 6 个原语、参数与 `FilePart` 附件用法**：[references/mcp-primitives.md](references/mcp-primitives.md)
- **官方 `a2a` CLI、多任务 `labflow-a2a wait-irq` 与排障命令**：[references/cli-and-irq.md](references/cli-and-irq.md)
- **`steer` / `interrupt` 投递语义、回复自动反推与 Codex 写锁状态机**：[references/delivery-modes.md](references/delivery-modes.md)
