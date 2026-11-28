# Software-Engineering & Orchestration Annotation Guide (`engineering-mermaid`)

Use this reference when annotating **framework configurations, environment assembly, execution pipelines, CLI entrypoints, state machines, event hooks, data loaders, and visualization/IO modules** where module topology, calling order, lifecycle transitions, and cross-component contracts matter more than equations.

## Mermaid Diagram Selection Matrix

Choose the diagram type that matches the actual engineering question the reader must answer:

| Engineering Question | Mermaid Diagram Type | Typical Target Modules |
| --- | --- | --- |
| How do modules, configs, or data stages connect end to end? | `flowchart LR` / `flowchart TD` | Pipelines, grasp harvesting, observation remapping, offline rendering, CLI runners |
| In what exact order do hooks/managers/substeps run over time? | `sequenceDiagram` | Control loops (`decimation`), reset-vs-metric ordering, IPC/A2A protocols |
| What lifecycle states and guarded transitions exist? | `stateDiagram-v2` | Session managers, dual-mode resets, training/recovery lifecycles |
| How do base configs, subclasses, and solver backends inherit or compose? | `classDiagram` | Isaac Lab `@configclass` hierarchies, plugin/adapter interfaces |

## Mermaid Syntax & Taste Guardrails

- **Placement**: Embed Mermaid **only inside `r"""..."""` docstrings** (module header, orchestrator class, or complex workflow function) using standard Markdown ```` ```mermaid ... ``` ```` fences. Never draw ASCII boxes or `#`-commented Mermaid blocks inside executable code bodies.
- **Compactness budget**: Keep diagrams between **5 and 12 nodes** (or 3–5 sequence participants). A diagram that tries to mirror every `if` statement becomes unreadable noise — abstract at the responsibility/contract level.
- **At most one diagram per file (or per major orchestrator)**: Do not draw Mermaid diagrams for trivial helpers, pure data containers, or thin `__init__.py` re-exports.
- **Label safety**: Keep node labels in concise plain Chinese/English text. Quote labels that contain parentheses, brackets, colons, or slashes (for example, `A["抓取缓存 (.npz)"]`), and avoid nesting LaTeX formulas inside Mermaid labels so LaTeX and Mermaid renderers never conflict.

## High-Signal Engineering Contracts to Document

Beyond diagrams, engineering modules must make four silent failure sources explicit:

1. **Cross-component state handoff**: Dynamic attributes attached to shared objects (such as `env._grasp_init_qpos`), mutable caches, and exact read/write ownership.
2. **Execution order invariants**: Ordering assumptions enforced by the host framework (for example, `EventManager(reset)` running before `ActionManager.reset()` and `CommandManager.reset()`, or startup DR running before first rollout).
3. **Side effects & external IO boundaries**: File formats, required array keys/shapes, subprocesses (`ffmpeg`), GPU memory allocations, and hardware-safety gates.
4. **Configuration overrides & post-init mutations**: Any field populated dynamically in `__post_init__`, CLI flags that override config defaults, and unit/scaling conversions (`weight = coef * INV_STEP_DT`).

## Complete Reference Example (Declarative Config Inheritance — `classDiagram`)

```python
r"""LEAP Hand 空中旋转任务的具体环境配置（PhysX 与 Newton MJWarp 双后端）。

本模块将抽象基类 `InHandRotationBaseEnvCfg` 实例化为固定手腕（掌心朝下）的右 LEAP Hand
5 cm 立方体旋转环境，统一封装场景资产、启动期域随机化与双物理求解器覆写。

配置继承与装配关系：

```mermaid
classDiagram
    class InHandRotationBaseEnvCfg {
        <<抽象基类>>
        +Commands / Actions / Observations
        +Rewards / Terminations / Curriculum
    }
    class LeapInAirPhysxEnvCfg {
        +sim.physics = OvPhysxCfg
    }
    class LeapInAirMJWarpEnvCfg {
        +sim.physics = NewtonCfg(MJWarpSolverCfg)
    }
    class EventsCfg {
        +reset_grasp
    }
    class LeapInAirCubeEventsRandomizedCfg {
        +object_mass
        +object_material
    }
    InHandRotationBaseEnvCfg <|-- LeapInAirPhysxEnvCfg
    InHandRotationBaseEnvCfg <|-- LeapInAirMJWarpEnvCfg
    EventsCfg <|-- LeapInAirCubeEventsRandomizedCfg
    LeapInAirPhysxEnvCfg --> LeapInAirCubeEventsRandomizedCfg : events
    LeapInAirMJWarpEnvCfg --> LeapInAirCubeEventsRandomizedCfg : events
```

运行时契约：
- **接触过滤顺序**：固定为 `[hand_palm_lower, hand_fingertip, hand_fingertip_2, hand_fingertip_3, hand_thumb_fingertip]`，
  由 `mdp.observations.read_named_contact_forces` 跨后端重排对齐。
- **域随机化时机**：`object_mass` 与 `object_material` 均为 `mode="startup"`，仅在环境初始化时采样一次并固化至各并行环境。
"""
```

## Complete Reference Example (Multi-Rate Control Ordering — `sequenceDiagram`)

```python
r"""20 Hz 策略步与 120 Hz 物理子步的动作保持时序。

```mermaid
sequenceDiagram
    participant Policy as 策略网络 (20 Hz)
    participant Action as IncrementalJointPositionAction
    participant Sim as 物理步进 (120 Hz x 6)

    Policy->>Action: process_actions(a_t)
    Note over Action: 单次累加并限位裁剪 q_tgt
    loop 6 个物理子步 (decimation = 6)
        Action->>Sim: apply_actions() 下发恒定 q_tgt
    end
```
"""
```

## Anti-Patterns to Avoid

- **Diagram spam**: Putting a 3-box `A -> B -> C` flowchart on a 12-line helper function.
- **Line-by-line narration**: Writing `# 调用 super().__post_init__()` above `super().__post_init__()`.
- **Stale migration commentary**: Leaving `# 之前用 foo 实现但有 bug，现已改为 bar` inside stable production code instead of directly stating the current invariant.
