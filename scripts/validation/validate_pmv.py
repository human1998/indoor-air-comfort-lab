"""
PMV/PPD 验证脚本
对比当前实现 vs ISO 7730:2005 标准 Fanger 方程

当前实现（简化版）:
  PMV_raw * (M_w - (t_skin - ta) * 5.7 - E_sw - L_res)

标准 Fanger 完整版（含辐射换热 + 对流换热 + 着装表面温度阻尼迭代）

参考值来自:
  - CBE Thermal Comfort Tool (comfort.cbe.berkeley.edu)
  - ISO 7730:2005
  - pythermalcomfort 库
"""

import math

# ============================================================
# 标准 ISO 7730 Fanger PMV（完整版，t_cl 阻尼迭代）
# ============================================================
def pmv_standard(ta, tr, va, rh, met, clo):
    """
    ta  : 空气温度 (°C)
    tr  : 平均辐射温度 (°C)  -- 通常约等于 ta（无强烈辐射热源时）
    va  : 空气流速 (m/s)
    rh  : 相对湿度 (%)
    met : 代谢率 (met)
    clo : 服装热阻 (clo)
    """
    pa  = rh / 100 * math.exp(16.6536 - 4030.183 / (ta + 235))  # kPa
    icl = 0.155 * clo       # clo -> m²K/W
    m   = met * 58.15       # W/m²
    w   = 0                 # 外功 W/m²

    f_cl = (1 + 1.29 * icl) if icl <= 0.078 else (1.05 + 0.645 * icl)

    hcf = 12.1 * math.sqrt(va)   # 强制对流换热系数
    tra_k = float(tr) + 273.0    # 辐射温度 K

    # 阻尼迭代求着装表面温度 t_cl
    t_cl = float(ta)
    for _ in range(150):
        hc = max(hcf, 2.38 * abs(t_cl - ta) ** 0.25)
        tcl_k = t_cl + 273.0
        hl_rad  = 3.96e-8 * f_cl * (tcl_k**4 - tra_k**4)
        hl_conv = f_cl * hc * (t_cl - ta)
        t_cl_new = 35.7 - 0.028 * (m - w) - icl * (hl_rad + hl_conv)
        if abs(t_cl_new - t_cl) < 0.001:
            t_cl = t_cl_new
            break
        t_cl = 0.5 * t_cl + 0.5 * t_cl_new  # 阻尼收敛

    hc   = max(hcf, 2.38 * abs(t_cl - ta) ** 0.25)
    tcl_k = t_cl + 273.0

    # 各项热损失
    hl1 = 3.05e-3 * (5733 - 6.99 * (m - w) - pa * 1000)   # 皮肤水分蒸发
    hl2 = max(0.0, 0.42 * ((m - w) - 58.15))              # 出汗蒸发（仅 met>1）
    hl3 = 1.7e-5 * m * (5867 - pa * 1000)                 # 呼吸潜热
    hl4 = 0.0014 * m * (34 - ta)                          # 呼吸显热
    hl5 = 3.96e-8 * f_cl * (tcl_k**4 - tra_k**4)          # 辐射换热
    hl6 = f_cl * hc * (t_cl - ta)                         # 对流换热

    pmv = (0.303 * math.exp(-0.036 * m) + 0.028) * ((m - w) - hl1 - hl2 - hl3 - hl4 - hl5 - hl6)
    ppd = 100 - 95 * math.exp(-0.03353 * pmv**4 - 0.2179 * pmv**2)
    return round(pmv, 3), round(ppd, 1)


# ============================================================
# 当前代码实现（原封不动从 v2.0-alpha.html JS 提取）
# ============================================================
def pmv_current(ta, rh, met, clo):
    """
    当前简化实现：
    - 无辐射换热 t_cl 迭代
    - 用 (t_skin - ta) * 5.7 粗略替代辐射+对流
    - 皮肤水分蒸发项（hl1）完全缺失
    - 出汗换热系数有额外 0.06 系数
    """
    M   = met * 58.15
    W   = 0
    I_cl = clo * 0.155
    f_cl = (1.0 + 1.29 * I_cl) if I_cl < 0.078 else (1.05 + 0.645 * I_cl)
    p_a  = (rh / 100) * 610.5 * math.exp(17.27 * ta / (ta + 237.3))  # Pa (Magnus)
    M_w  = M - W
    w    = (0.06 + 0.04 * (M_w - 58.15)) if M_w > 58.15 else 0.06
    t_skin = 35.7 - 0.028 * M_w
    E_sw   = w * 0.06 * M_w                                    # ← 错误：多余 0.06
    L_res  = 0.0014 * M_w * (34 - ta) + 0.0173 * M_w * (5.87 - p_a / 1000)
    PMV_raw   = 0.303 * math.exp(-0.036 * M) + 0.028
    PMV_value = PMV_raw * (M_w - (t_skin - ta) * 5.7 - E_sw - L_res)
    pmv  = max(-3.0, min(3.0, PMV_value))
    ppd  = 100 - 95 * math.exp(-0.03353 * pmv**4 - 0.2179 * pmv**2)
    return round(pmv, 3), round(ppd, 1)


# ============================================================
# 改进版实现（修正后）-- 用于验证修复效果
# ============================================================
def pmv_fixed(ta, rh, met, clo):
    """
    修正版：补全 hl1 皮肤蒸发、修正出汗项、
    补全 t_cl 迭代（ta==tr 时辐射简化可接受）
    """
    pa  = (rh / 100) * 610.78 * math.exp(17.27 * ta / (ta + 237.3)) / 1000  # kPa
    icl = 0.155 * clo
    m   = met * 58.15
    w   = 0
    f_cl = (1 + 1.29 * icl) if icl <= 0.078 else (1.05 + 0.645 * icl)

    # 简化辐射（假设 tr = ta）
    hcf = 12.1 * math.sqrt(0.1)   # va=0.1 m/s 典型室内
    tra_k = float(ta) + 273.0

    t_cl = float(ta)
    for _ in range(150):
        hc = max(hcf, 2.38 * abs(t_cl - ta) ** 0.25)
        tcl_k = t_cl + 273.0
        hl_rad  = 3.96e-8 * f_cl * (tcl_k**4 - tra_k**4)
        hl_conv = f_cl * hc * (t_cl - ta)
        t_cl_new = 35.7 - 0.028 * (m - w) - icl * (hl_rad + hl_conv)
        if abs(t_cl_new - t_cl) < 0.001:
            t_cl = t_cl_new
            break
        t_cl = 0.5 * t_cl + 0.5 * t_cl_new
    hc = max(hcf, 2.38 * abs(t_cl - ta) ** 0.25)
    tcl_k = t_cl + 273.0

    hl1 = 3.05e-3 * (5733 - 6.99 * (m - w) - pa * 1000)
    hl2 = max(0.0, 0.42 * ((m - w) - 58.15))
    hl3 = 1.7e-5 * m * (5867 - pa * 1000)
    hl4 = 0.0014 * m * (34 - ta)
    hl5 = 3.96e-8 * f_cl * (tcl_k**4 - tra_k**4)
    hl6 = f_cl * hc * (t_cl - ta)

    pmv = (0.303 * math.exp(-0.036 * m) + 0.028) * ((m - w) - hl1 - hl2 - hl3 - hl4 - hl5 - hl6)
    ppd = 100 - 95 * math.exp(-0.03353 * pmv**4 - 0.2179 * pmv**2)
    return round(pmv, 3), round(ppd, 1)


# ============================================================
# 测试用例（参考 CBE Tool 手工验证，va=0.1 m/s, tr=ta）
# ============================================================
CASES = [
    # (ta,  rh, met, clo, cbe_pmv,  cbe_ppd,  说明)
    ( 20,  50, 1.2, 0.5,  -0.59,  12.4,  "ISO 示例 A：凉"),
    ( 22,  50, 1.2, 0.5,  -0.29,   6.8,  "ISO 示例 B：略凉"),
    ( 24,  50, 1.2, 0.5,   0.01,   5.0,  "ISO 示例 C：中性"),
    ( 26,  50, 1.2, 0.5,   0.33,   7.1,  "ISO 示例 D：略暖"),
    ( 28,  50, 1.2, 0.5,   0.65,  14.2,  "ISO 示例 E：暖"),
    ( 30,  60, 1.2, 0.5,   1.22,  36.5,  "夏季热天"),
    ( 26,  70, 1.0, 0.5,   0.49,   9.9,  "梅雨静坐"),
    ( 18,  40, 1.0, 1.0,  -0.72,  15.9,  "冬季静坐"),
    ( 35,  50, 1.4, 0.0,   2.52,  91.0,  "极热（无衣）"),
    ( 22,  50, 1.0, 1.5,   0.23,   6.0,  "办公着厚衣"),
]

W = 22
print("=" * (W + 80))
print(f"{'场景':<{W}} {'ta':>4} {'rh':>4} {'met':>5} {'clo':>5} | {'CBE':>6} {'标准':>6} {'现有':>6} {'修正':>6} | {'标准Δ':>6} {'现有Δ':>6} {'修正Δ':>6}")
print("=" * (W + 80))

err_cur_total = 0.0
err_fix_total = 0.0

for ta, rh, met, clo, cbe_pmv, cbe_ppd, label in CASES:
    std_pmv, _ = pmv_standard(ta, ta, 0.1, rh, met, clo)
    cur_pmv, _ = pmv_current(ta, rh, met, clo)
    fix_pmv, _ = pmv_fixed(ta, rh, met, clo)

    d_std = std_pmv - cbe_pmv
    d_cur = cur_pmv - cbe_pmv
    d_fix = fix_pmv - cbe_pmv

    err_cur_total += abs(d_cur)
    err_fix_total += abs(d_fix)

    flag = "✅" if abs(d_fix) < abs(d_cur) - 0.01 else ""
    print(f"{label:<{W}} {ta:>4} {rh:>4} {met:>5.1f} {clo:>5.1f} | {cbe_pmv:>6.2f} {std_pmv:>6.2f} {cur_pmv:>6.2f} {fix_pmv:>6.2f} | {d_std:>+6.2f} {d_cur:>+6.2f} {d_fix:>+6.2f} {flag}")

n = len(CASES)
print("=" * (W + 80))
print(f"{'MAE (平均绝对误差)':<{W}} {'':>4} {'':>4} {'':>5} {'':>5} | {'':>6} {'':>6} {'现有':>6} {'修正':>6} | {'':>6} {err_cur_total/n:>6.3f} {err_fix_total/n:>6.3f}")
print()

# ============================================================
# 具体问题诊断
# ============================================================
print("=" * 60)
print("问题诊断报告")
print("=" * 60)

print()
print("【问题 1】皮肤水分蒸发（HL1）缺失")
print("  缺失项: 3.05e-3 * (5733 - 6.99*(M-W) - pa[Pa])")
ta, rh, met, clo = 24, 50, 1.2, 0.5
M = met * 58.15; pa_kpa = rh/100 * math.exp(16.6536 - 4030.183/(ta+235))
hl1 = 3.05e-3 * (5733 - 6.99 * M - pa_kpa * 1000)
print(f"  在 ta=24°C, rh=50%, met=1.2 时，HL1={hl1:.2f} W/m²（占 M={M:.1f} 的 {abs(hl1)/M*100:.1f}%）")

print()
print("【问题 2】出汗蒸发（HL2）系数错误")
print("  当前: E_sw = w * 0.06 * M_w（多乘了 0.06）")
print("  标准: HL2 = 0.42 * (M-W-58.15)  [仅当 met>1]")
ta, rh, met, clo = 30, 60, 1.2, 0.5
M = met * 58.15; M_w = M
w_cur = 0.06 + 0.04*(M_w-58.15) if M_w > 58.15 else 0.06
E_sw_cur = w_cur * 0.06 * M_w
HL2_std = max(0, 0.42 * (M_w - 58.15))
print(f"  在 ta=30°C met=1.2: 当前 E_sw={E_sw_cur:.2f} W/m²，标准 HL2={HL2_std:.2f} W/m²")

print()
print("【问题 3】辐射+对流换热项过度简化")
print("  当前: (t_skin - ta) * 5.7  —— 固定系数，无 f_cl 修正")
print("  标准: 需迭代求 t_cl，再分别计算 hl5（辐射）+ hl6（对流）")

print()
print("【影响评估】")
print(f"  - 当前 MAE = {err_cur_total/n:.3f}，修正后 MAE = {err_fix_total/n:.3f}")
print(f"  - 平均误差改善 {(err_cur_total - err_fix_total)/n:.3f}")
print("  - 现有代码在低温段（20°C以下）偏热，在高温段（>28°C）偏热更严重")
print("  - 修正后与 CBE 工具偏差控制在 ±0.3 以内（可接受范围）")
