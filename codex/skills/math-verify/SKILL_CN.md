---
name: math-verify
description: "在科研与 RSI 迭代中需要数学推导、算法理论分析、最优性/凸优化校验、概率与信息论上下界、轻量级合成 Toy 证伪或形式化定理自证时使用。统筹本机 ~/math-lab 四引擎工具链：SymPy/SciPy/CVXPY、Wolfram Engine / WLJS Notebook、轻量级 CPU 合成验证与 Lean 4 + Mathlib。"
---

# 数学工程化推演与形式化自证规范（`math-verify`）

当研究假说、算法更新规则、泛化上下界或论文理论论述需要机械化演算、快速反例排查或可信内核证明时，使用本技能。核心取向为**工程实用优先、方法开放不设教条**：简洁优雅的实用算法固然理想，而算法实用但背后理论论证存在多层分支与门槛的路线同样欢迎。数学工程化的价值在于降低模型推理的失误性幻觉、提前暴露边界陷阱，并产出可直接支撑学位与顶会论文的可审计理论材料。

## 共享本地工作区（`~/math-lab`）

将体量较大的 Mathlib 编译缓存（`.lake/`）与独立理论实验统一沉淀在 `/home/riemac/math-lab`，保持下游业务或实验主仓库纯粹轻量：

- `MathLab/`：Lean 4（`v4.36.0`）+ Mathlib（`v4.36.0`）形式化定理库（`export PATH="$HOME/.elan/bin:$PATH" && cd /home/riemac/math-lab && lake build <Module>`）。
- `symbolic/`：Python 符号代数与凸优化脚本（`/home/riemac/math-lab/.venv/bin/python`，含 `sympy`、`scipy`、`cvxpy` + `clarabel`/`scs`、`numpy`、`matplotlib`、`torch` CPU）。
- `toy/`：轻量级合成证伪脚本（PyTorch CPU / NumPy）与诊断相图。
- `notebooks/`：WolframScript（`.wls`，命令行执行 `wolframscript -file ...`）与交互式 WLJS Notebook（`.wln`，由 `wljs-notebook` 图形前端打开），共享本地 Wolfram Engine（`15.0`）。

## 四引擎按需路由

优先选用足以严谨回答当前问题的最轻量工具，在发现边界陷阱或需要更强解析力与确定性逻辑保证时，沿非线性闭环逐级升级或折返修正：

```mermaid
flowchart TD
    Hyp["研究猜想 / 机制设计 / 理论上下界"] --> Sym["SymPy + SciPy + CVXPY（符号推演、优化检验、快速反例）"]
    Sym -->|"复杂闭式积分 / 交互式可视化"| Wol["Wolfram Engine + WLJS Notebook"]
    Wol -->|"交叉数值核验"| Sym
    Sym -->|"通过代数门禁"| Toy["轻量 Toy 证伪（可控压力工况与边界测试）"]
    Wol -->|"渐近极限 / 直观检查"| Toy
    Toy -->|"证伪 / 暴露边界陷阱"| Hyp
    Toy -->|"实用经验机制已就绪"| Sim["进入下游编码与受控消融"]
    Toy -->|"需零幻觉定理与论文背书"| Lean["Lean 4 + Mathlib 内核（零 sorry + 前提审计）"]
    Lean -->|"暴露缺失假设 / 理论缝隙"| Hyp
    Lean -->|"内核编译自证通过"| Sim
```

| 任务需求 | 首选引擎 | 适用边界 |
| --- | --- | --- |
| 符号代数、微积分/线性代数、最优性检验与小规模凸规划 | **SymPy + SciPy + CVXPY**（`~/math-lab/.venv`） | 第一站：快速校验推导、矩阵恒等式、优化条件（如 KKT/QP）与随机数值反例。 |
| 复杂闭式积分、渐近极限展开、交互式公式与参数可视化 | **Wolfram Engine (`wolframscript`) + WLJS Notebook** | 当 SymPy 卡在复杂积分/化简，或需要给用户展示可拖动滑块的 Mathematica 级排版与交互绘图时使用。 |
| 低成本动态稳定性、失效边界与相图实证证伪 | **轻量级 Toy 测试场**（`~/math-lab/toy/`） | 在投入重型算力前，用低成本可控合成问题（如噪声、分布/尺度偏移、病态条件或极端边界案例）在秒级至分钟级跑出实证相图。 |
| 确定性零幻觉定理自证与前提假设审计 | **Lean 4 + Mathlib**（`~/math-lab/MathLab/`） | 当命题已过符号与反例筛查、且关乎核心不变式、收敛/误差界或论文定理时，以 `lake build` 零 `sorry` 内核过检。 |

## 防坑护栏

1. **先找反例，再进形式化**：绝不在想法尚不成熟时直接陷入 Mathlib API 细节空转；先用符号/数值脚本或轻量 Toy 测试探查常见失效边界（例如退化/奇异极限、符号翻转、高方差估计、病态条件或极端离群样本）。
2. **审定理前提，不只审证明通过**：Lean 4 零 `sorry` 保证的是“在所列公理与假设下逻辑必然成立”。交付时必须显式列出全部前提假设（如凸性、光滑性、支撑覆盖、近似误差界、可测性等），并诚实标出假设与真实系统或目标场景之间的缝隙。
3. **零 `sorry` 与标准公理约束**：仅当 `lake build` 退出码为 `0`、无 `sorry` 警告且 `#print axioms <theorem>` 仅依赖标准公理（`propext`、`Classical.choice`、`Quot.sound`）时，才记为已通过内核验证。
4. **解析式必须配数值交叉核验**：凡在 SymPy 或 Wolfram 中导出闭式解析式，均应在具体测试点上与数值积分或蒙特卡洛采样做精度核对，再继续下游推导。
5. **善用 Mathlib 既有模块**：先检索 `/home/riemac/math-lab/.lake/packages/mathlib/Mathlib/` 下已预编译模块（如 `Analysis`、`LinearAlgebra`、`Probability`、`InformationTheory`、`Topology`），避免重复造基础引理。

## 面向人类与论文证据的交付

向用户汇报经过验证的理论产物时：

- 在聊天讨论中对新引入的数学符号随手用大白话和具体数值例子标清含义，降低阅读门槛。
- 如实标注验证层级：`符号核验`（SymPy/Wolfram）、`Toy 证伪/支持`（轻量合成测试场，附种子与工况）或 `Lean 4 内核自证`（文件路径、定理名、`lake build` 状态与前提清单）。
- 视觉直观有帮助时（如敏感性曲线、Pareto 权衡、相图或误差界），顺手导出可打开的 WLJS `.wls`/`.wln` 笔记本或清晰的诊断 PNG。
