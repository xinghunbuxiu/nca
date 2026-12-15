# 原型117-K：尺度不变的独立 KKT 残差审计

## 目标与范围

117-J 已发现当前求解器在正比例缩放约束行及对应 bound 后，可能以 `solved` 返回，但原始单位精度不再满足用户指定容差。本阶段先定义独立审计器，不改求解器，不自动预处理约束，也不把本审计器当作误差界或不可行证书。

## 问题约定

最小化 `0.5*x^T*H*x`，约束 `A*x >= b`，乘子 `lambda >= 0`。KKT 条件：
- primal feasibility：`A*x-b >= 0`
- dual feasibility：`lambda >= 0`
- stationarity：`H*x-A^T*lambda = 0`
- complementarity：`lambda_i*(A_i*x-b_i)=0`

正比例行缩放 `A_i'=s_i*A_i`、`b_i'=s_i*b_i`，其中 `s_i>0)，保持可行域不变，乘子映射 `lambda_i'=lambda_i/s_i`。因此 slack 随 `s_i` 缩放，乘子反向缩放，乘子与 slack 的乘积保持不变。

## 归一化残差定义

令 `x_scale=max(1,||x||_inf)`，`r_i=||A_i||_2*x_scale+|b_i|`。

1. 每行 primal violation：
   `p_i=max(0,b_i-A_i*x)/r_i`。
   当该行与 bound 同时乘正数时，分子和分母同倍率变化，故指标不变。

2. stationarity：
   `s=||H*x-A^T*lambda||_inf / max(1,||H*x||_inf,||A^T*lambda||_inf)`。
   正比例行缩放与反向乘子映射使 `A^T*lambda` 不变。

3. 每行 complementarity：
   `c_i=|lambda_i*(A_i*x-b_i)| / max(1, |lambda_i|*r_i)`。
   分子与第二个分母项在正比例行缩放下均不变。

4. dual feasibility：
   `d=max_i(max(0,-lambda_i)*||A_i||_2) / max(1,||H*x||_inf,||A^T*lambda||_inf)`。
   分子在反向乘子映射下不变。

审计最大值为 `max(max_i p_i,d,s,max_i c_i)`。各指标均为无量纲数值诊断，正比例行缩放不变。对零行约束单独处理；求解器已有零行特殊逻辑，本阶段不扩展一般可行性分析。

## 局限

- 归一化残差是诊断量，不是变量前向误差界；问题条件数仍会影响解误差。
- 它不保证浮点运算中的完全等变性，极端尺度仍可能遭遇上溢、下溢或消减误差。
- 它不证明严格凸性，不提供一般不可行证书，也不处理非线性约束。
- 不包含对偶坐标增量停止条件；本阶段先验证 KKT 四项的行缩放不变性。后续需判断是否可以仅凭 KKT 残差作为终止条件，以及如何处理数值停滞。
- 不改 `nca/convex_qp.py`，不接入原型116或触觉生产链路。


## 首轮 CI 失败记录

首轮 CI #2393 中，维度错误的约束行未被审计器拒绝。原因是输入转换后没有逐行检查约束宽度。已定位为实现校验遗漏；修正后重新运行完整测试。该失败记录保留，不修改数学定义以迁就测试。
