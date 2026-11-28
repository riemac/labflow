# Algorithmic & Modeling Annotation Guide (`research-latex`)

Use this reference when annotating **algorithmic, mathematical, physical, geometric, statistical, or ML/RL modeling code** where LaTeX equations, tensor shapes, coordinate frames, units, and theoretical-vs-engineering deltas are the primary review lens.

## LaTeX Syntax Rules

- **Delimiters**: Use `$...$` for inline math and `$$...$$` for display equations. Never use Sphinx `:math:` or `.. math::`.
- **Raw docstrings**: Always prefix Python docstrings containing LaTeX with `r"""..."""` so `\mathbf`, `\tau`, `\nabla`, `\beta`, and `\text` remain intact without double-escaping.
- **Typography conventions**:
  - Scalars in italics: `$x$`, `$\theta$`, `$\Delta t$`.
  - Vectors and matrices in bold upright: `$\mathbf{x}$`, `$\mathbf{q}_{\text{tgt}}$`, `$\mathbf{W}$`, `$\boldsymbol{\omega}$`.
  - Operators and named functions in roman text: `$\mathrm{clip}$`, `$\mathrm{softmax}$`, `$\sin$`, `$\exp$`.
  - Spaces and losses in blackboard/calligraphic font: `$\mathbb{R}^{N \times 16}$`, `$\mathrm{SO}(3)$`, `$\mathcal{L}$`.
- **When NOT to write formulas**: Do not wrap plain integers, variable names, or file/path plumbing in LaTeX just for decoration. Reserve LaTeX for genuine mathematical relationships, domains, norms, transforms, and tensor dimensions.

## High-Signal Modeling Information Checklist

For algorithmic functions, classes, and configs, prioritize documenting:

1. **Exact mathematical specification**: Map the code directly to the governing equation (citing paper section, equation number, or upstream reference file when applicable).
2. **Theory vs engineering approximation**: Whenever code deviates from the ideal formula — clamping for numerical safety, `eps` denominators, finite-difference velocity instead of solver instantaneous velocity, framework scaling (`RewardManager` multiplying by `step_dt`) — explicitly write both the ideal form and the reason for the engineering adjustment.
3. **Tensor shapes, dtypes, coordinate frames, and units**: State shapes in bracket notation (`[N, 16]`, `[N, 5, 3]`), quaternion convention (`(x, y, z, w)` vs `(w, x, y, z)`), reference frame (`world`, `env`, `palm`, `object`), and physical units (`[m]`, `[rad]`, `[rad/s]`, `[N]`, `[N·m]`).
4. **Hyperparameter & physical anchors**: Document why critical magic numbers exist (for example, `scale = 1/24 rad` caps 20 Hz step velocity, `deadband = 0.03 N` filters solver contact jitter, `thumb_dip <= 0.45 rad` prevents thumb-knuckle elbowing).

## Positive vs Negative Inline Examples

```python
# BAD: mechanical translation + missing units/math/frame
d_k = query.size(-1)              # 获取 query 的最后一个维度
scores = (query @ key.T) / math.sqrt(d_k)  # 计算分数
return torch.clamp(proj, -0.5, 0.5)        # 把 proj 裁剪到 -0.5 到 0.5

# GOOD: concise shape, math term, physical/statistical motivation
d_k = query.size(-1)                                          # 键特征维 $d_k$，用于方差归一化
scores = (query @ key.transpose(-2, -1)) / math.sqrt(d_k)     # 缩放点积 $\mathbf{Q}\mathbf{K}^\top / \sqrt{d_k}$，形状 `[B, H, T_q, T_k]`
return torch.clamp(proj, min=clip_min, max=clip_max)          # $\mathrm{clip}(\boldsymbol{\omega}\cdot\mathbf{k},\,-0.5,\,0.5)$ [rad/s]，限速防甩飞
```

## Complete Reference Example (Algorithmic / Modeling Function)

```python
def axis_angular_velocity(
    env: ManagerBasedRLEnv,
    command_name: str = "rotation_axis",
    clip_min: float = -0.5,
    clip_max: float = 0.5,
) -> torch.Tensor:
    r"""计算物体绕目标旋转轴的限幅角速度奖励项。

    对齐 DexNDM Appendix A.1 轴向旋转激励项：

    $$
    r_{\text{rot}} = \mathrm{clip}\!\left(\boldsymbol{\omega}_t \cdot \mathbf{k},\;\omega_{\min},\;\omega_{\max}\right)
    $$

    其中 $\boldsymbol{\omega}_t \in \mathbb{R}^3$ 为 20 Hz 控制步的有限差分世界系角速度 [rad/s]，
    $\mathbf{k} \in \mathbb{S}^2$ 为目标单位旋转轴。将投影限幅在 $[-0.5,\,0.5]\ \mathrm{rad/s}$
    是为了激励平稳连续自转，避免策略通过瞬间暴力甩动刷高瞬时角速度而导致物体脱手。

    Args:
        env (ManagerBasedRLEnv): 当前并行强化学习环境实例。
        command_name (str): 提供目标轴与统一步间角速度缓存的 `CommandTerm` 名称。
        clip_min (float): 角速度投影下界 $\omega_{\min}$ [rad/s]，默认 `-0.5`。
        clip_max (float): 角速度投影上界 $\omega_{\max}$ [rad/s]，默认 `0.5`。

    Returns:
        torch.Tensor: 各环境的轴向限幅角速度，形状 `[N]`，单位 `[rad/s]`。

    Note:
        角速度读取自 `RotationAxisCommand.step_object_ang_vel_w()`，与偏轴惩罚项共享同一份
        20 Hz 步间差分快照，保证各奖励项在同一控制步内无副作用且数值一致。
    """
    cmd: RotationAxisCommand = env.command_manager.get_term(command_name)
    omega = cmd.step_object_ang_vel_w()                       # 世界系步间差分角速度 $\boldsymbol{\omega}_t$，形状 `[N, 3]` [rad/s]
    proj = (omega * cmd.rot_axis_w).sum(dim=-1)               # 目标轴投影 $\boldsymbol{\omega}_t \cdot \mathbf{k}$，形状 `[N]` [rad/s]
    return torch.clamp(proj, min=clip_min, max=clip_max)      # 限幅至 $[\omega_{\min}, \omega_{\max}]$，抑制暴力甩飞
```

## Complete Reference Example (Hyperparameter / Modeling Config)

```python
@dataclass
class AdamWConfig:
    r"""AdamW 优化器超参配置（解耦权重衰减，Loshchilov & Hutter, 2019）。

    权重衰减直接作用于参数 $\boldsymbol{\theta}_t$ 而非梯度 $\mathbf{g}_t$，使正则化强度与自适应学习率解耦：

    $$
    \boldsymbol{\theta}_{t} = (1 - \eta\lambda)\,\boldsymbol{\theta}_{t-1}
      - \eta\,\frac{\hat{\mathbf{m}}_t}{\sqrt{\hat{\mathbf{v}}_t} + \epsilon}
    $$

    Note:
        默认 $\beta_2 = 0.95$（低于标准 Adam 的 `0.999`）可缩短二阶矩衰减窗口，
        在梯度方差较大的训练阶段更快响应曲率变化。
    """

    lr: float = 3e-4                          # 学习率 $\eta$
    betas: tuple[float, float] = (0.9, 0.95)  # 一/二阶矩指数衰减系数 $(\beta_1, \beta_2)$
    eps: float = 1e-8                         # 分母数值稳定项 $\epsilon$
    weight_decay: float = 0.1                 # 解耦权重衰减系数 $\lambda$，仅作用于非偏置参数
```
