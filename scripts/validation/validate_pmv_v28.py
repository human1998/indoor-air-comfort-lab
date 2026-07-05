"""
PMV/PPD 验证脚本 v2.8
对比 v2.0-alpha.html 中 calculatePMV() 的实际实现 vs ISO 7730 标准 vs CBE 基准值

目标：确认 HTML 当前实现是否等价于 pmv_fixed()，并验证 MAE < 0.3
"""

import math

# ============================================================
# 标准 ISO 7730 Fanger PMV（完整版，t_cl 阻尼迭代，Antoine 蒸汽压）
# ============================================================
def pmv_standard(ta, tr, va, rh, met, clo):
    """
    ta  : 空气温度 (°C)
    tr  : 平均辐射温度 (°C)
    va  : 空气流速 (m/s)
    rh  : 相对湿度 (%)
    met : 代谢率 (met)
    clo : 服装热阻 (clo)
    """
    pa  = rh / 100 * math.exp(16.6536 - 4030.183 / (ta + 235))  # kPa
    icl = 0.155 * clo
    m   = met * 58.15
    w   = 0

    f_cl = (1 + 1.29 * icl) if icl <= 0.078 else (1.05 + 0.645 * icl)

    hcf = 12.1 * math.sqrt(va)
    tra_k = float(tr) + 273.0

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

    hc   = max(hcf, 2.38 * abs(t_cl - ta) ** 0.25)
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
# v2.0-alpha.html 中 calculatePMV() 的 1:1 Python 移植
# （Magnus 蒸汽压公式，va=0.1 硬编码，tr=ta 假设）
# ============================================================
def pmv_html_actual(ta, rh, met, clo):
    """
    HTML v2.0-alpha.html calculatePMV() 逐行翻译为 Python
    注意：HTML 使用 Magnus 公式计算水蒸气分压（kPa）
    """
    # 基础参数
    m   = met * 58.15             # 代谢热 W/m²
    w   = 0                       # 外功 W/m²（通常为 0）
    icl = clo * 0.155             # clo -> m²K/W
    f_cl = (1.0 + 1.29 * icl) if icl <= 0.078 else (1.05 + 0.645 * icl)

    # 水蒸气分压 kPa（Magnus 公式）
    pa = (rh / 100) * 0.6105 * math.exp(17.27 * ta / (ta + 237.3))

    # 着装表面温度 t_cl：阻尼迭代收敛（参照 ISO 7730 Annex C）
    va    = 0.1                  # 室内典型风速 m/s
    hcf   = 12.1 * math.sqrt(va) # 强制对流换热系数
    tra_k = ta + 273.0           # 辐射温度（ta ≈ tr 无强烈辐射源时）
    t_cl = ta                    # 初始猜测
    for _ in range(150):
        hc    = max(hcf, 2.38 * abs(t_cl - ta) ** 0.25)
        tcl_k = t_cl + 273.0
        hl_rad  = 3.96e-8 * f_cl * (tcl_k**4 - tra_k**4)
        hl_conv = f_cl * hc * (t_cl - ta)
        t_cl_new = 35.7 - 0.028 * (m - w) - icl * (hl_rad + hl_conv)
        if abs(t_cl_new - t_cl) < 0.001:
            t_cl = t_cl_new
            break
        t_cl = 0.5 * t_cl + 0.5 * t_cl_new  # 阻尼

    hc   = max(hcf, 2.38 * abs(t_cl - ta) ** 0.25)
    tcl_k = t_cl + 273.0

    # 各项热损失（单位 W/m²）
    hl1 = 3.05e-3 * (5733 - 6.99 * (m - w) - pa * 1000)  # 皮肤水分蒸发
    hl2 = max(0, 0.42 * ((m - w) - 58.15))               # 出汗蒸发（met>1 时）
    hl3 = 1.7e-5 * m * (5867 - pa * 1000)                 # 呼吸潜热
    hl4 = 0.0014 * m * (34 - ta)                          # 呼吸显热
    hl5 = 3.96e-8 * f_cl * (tcl_k**4 - tra_k**4)          # 辐射换热
    hl6 = f_cl * hc * (t_cl - ta)                         # 对流换热

    pmv = (0.303 * math.exp(-0.036 * m) + 0.028) * \
          ((m - w) - hl1 - hl2 - hl3 - hl4 - hl5 - hl6)
    return max(-3.0, min(3.0, pmv))


# ============================================================
# pmv_fixed() 参考实现（来自 validate_pmv.py）
# ============================================================
def pmv_fixed(ta, rh, met, clo):
    """
    修正版（来自 validate_pmv.py）
    与 HTML 实现的唯一差异：Magnus 常数 610.78 vs 610.5
    """
    pa  = (rh / 100) * 610.78 * math.exp(17.27 * ta / (ta + 237.3)) / 1000  # kPa
    icl = 0.155 * clo
    m   = met * 58.15
    w   = 0
    f_cl = (1 + 1.29 * icl) if icl <= 0.078 else (1.05 + 0.645 * icl)

    hcf = 12.1 * math.sqrt(0.1)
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
# 测试用例（与 CBE Thermal Comfort Tool 基准对齐）
# ============================================================
CASES = [
    # (ta,  rh, met, clo, cbe_pmv,  cbe_ppd,  说明)
    ( 20,  50, 1.2, 0.5,  -0.59,  12.4,  "ISO A：凉"),
    ( 22,  50, 1.2, 0.5,  -0.29,   6.8,  "ISO B：略凉"),
    ( 24,  50, 1.2, 0.5,   0.01,   5.0,  "ISO C：中性"),
    ( 26,  50, 1.2, 0.5,   0.33,   7.1,  "ISO D：略暖"),
    ( 28,  50, 1.2, 0.5,   0.65,  14.2,  "ISO E：暖"),
    ( 30,  60, 1.2, 0.5,   1.22,  36.5,  "夏季热天"),
    ( 26,  70, 1.0, 0.5,   0.49,   9.9,  "梅雨静坐"),
    ( 18,  40, 1.0, 1.0,  -0.72,  15.9,  "冬季静坐"),
    ( 35,  50, 1.4, 0.0,   2.52,  91.0,  "极热无衣"),
    ( 22,  50, 1.0, 1.5,   0.23,   6.0,  "办公厚衣"),
]


# ============================================================
# 主验证流程
# ============================================================
def main():
    W = 22
    print("=" * (W + 95))
    print(f"{'场景':<{W}} {'ta':>4} {'rh':>4} {'met':>5} {'clo':>5} | {'CBE':>6} {'标准':>6} {'HTML':>6} {'fixed':>6} | {'|Δ_HTML|':>8} {'|Δ_标准|':>8} {'|Δ_fixed|':>8}")
    print("=" * (W + 95))

    err_html_total = 0.0
    err_std_total  = 0.0
    err_fix_total  = 0.0

    for ta, rh, met, clo, cbe_pmv, cbe_ppd, label in CASES:
        std_pmv, _   = pmv_standard(ta, ta, 0.1, rh, met, clo)
        html_pmv     = pmv_html_actual(ta, rh, met, clo)
        fix_pmv, _   = pmv_fixed(ta, rh, met, clo)

        d_std  = abs(std_pmv - cbe_pmv)
        d_html = abs(html_pmv - cbe_pmv)
        d_fix  = abs(fix_pmv - cbe_pmv)

        err_html_total += d_html
        err_std_total  += d_std
        err_fix_total  += d_fix

        # 标记 HTML vs CBE 偏差最大者
        flag = ""
        if d_html > 0.3:
            flag = "⚠️ 偏差>0.3"

        print(f"{label:<{W}} {ta:>4} {rh:>4} {met:>5.1f} {clo:>5.1f} | {cbe_pmv:>6.2f} {std_pmv:>6.2f} {html_pmv:>6.2f} {fix_pmv:>6.2f} | {d_html:>8.3f} {d_std:>8.3f} {d_fix:>8.3f} {flag}")

    n = len(CASES)
    mae_html = err_html_total / n
    mae_std  = err_std_total / n
    mae_fix  = err_fix_total / n

    print("=" * (W + 95))
    print(f"{'MAE (平均绝对误差)':<{W}} {'':>4} {'':>4} {'':>5} {'':>5} | {'':>6} {'':>6} {'HTML':>6} {'fixed':>6} | {mae_html:>8.3f} {mae_std:>8.3f} {mae_fix:>8.3f}")
    print()

    # ============================================================
    # 等价性检查：HTML vs pmv_fixed
    # ============================================================
    print("=" * 60)
    print("等价性检查：HTML calculatePMV() vs pmv_fixed()")
    print("=" * 60)
    html_vs_fix_diff = 0.0
    for ta, rh, met, clo, _, _, label in CASES:
        html_pmv = pmv_html_actual(ta, rh, met, clo)
        fix_pmv, _ = pmv_fixed(ta, rh, met, clo)
        diff = abs(html_pmv - fix_pmv)
        html_vs_fix_diff = max(html_vs_fix_diff, diff)
        print(f"  {label}: HTML={html_pmv:.4f}  fixed={fix_pmv:.4f}  diff={diff:.6f}")

    print(f"\n  最大差异: {html_vs_fix_diff:.6f}")
    if html_vs_fix_diff < 0.001:
        print("  ✅ HTML 实现与 pmv_fixed() 等价（差异 < 0.001）")
    else:
        print(f"  ⚠️ HTML 实现与 pmv_fixed() 存在差异: {html_vs_fix_diff:.6f}")

    # ============================================================
    # 诊断报告
    # ============================================================
    print()
    print("=" * 60)
    print("诊断报告")
    print("=" * 60)

    print(f"\n  MAE(HTML) = {mae_html:.3f}")
    print(f"  MAE(标准) = {mae_std:.3f}")
    print(f"  MAE(fixed) = {mae_fix:.3f}")

    # 分析蒸汽压公式差异
    print("\n  【蒸汽压公式对比】")
    ta_test = 24
    rh_test = 50
    pa_magnus_6105 = (rh_test / 100) * 0.6105 * math.exp(17.27 * ta_test / (ta_test + 237.3))
    pa_magnus_61078 = (rh_test / 100) * 0.61078 * math.exp(17.27 * ta_test / (ta_test + 237.3))
    pa_antoine = rh_test / 100 * math.exp(16.6536 - 4030.183 / (ta_test + 235))
    print(f"    Magnus (610.5)  @ 24°C/50%: pa = {pa_magnus_6105:.6f} kPa")
    print(f"    Magnus (610.78) @ 24°C/50%: pa = {pa_magnus_61078:.6f} kPa")
    print(f"    Antoine          @ 24°C/50%: pa = {pa_antoine:.6f} kPa")
    print(f"    Magnus(610.5) vs Antoine 差异: {abs(pa_magnus_6105 - pa_antoine):.6f} kPa")

    # 找出偏差最大的场景
    max_err = 0
    max_case = ""
    for ta, rh, met, clo, cbe_pmv, _, label in CASES:
        html_pmv = pmv_html_actual(ta, rh, met, clo)
        err = abs(html_pmv - cbe_pmv)
        if err > max_err:
            max_err = err
            max_case = f"{label} (ta={ta}, rh={rh}, met={met}, clo={clo}, CBE={cbe_pmv}, HTML={html_pmv:.3f})"

    print(f"\n  【偏差最大场景】")
    print(f"    {max_case}")
    print(f"    |Δ| = {max_err:.3f}")

    # ============================================================
    # 判定
    # ============================================================
    print()
    print("=" * 60)
    print("判定结果")
    print("=" * 60)

    if mae_html < 0.3:
        print("  ✅ PMV 模型验证通过！MAE < 0.3")
        print("  IS_PASS: YES")
        print("  HTML 无需修改")
    else:
        print(f"  ❌ MAE = {mae_html:.3f} >= 0.3，需进一步优化")
        print("  IS_PASS: NO")
        print()
        print("  【根因分析】")
        print(f"  - HTML 使用 Magnus 蒸汽压公式 (610.5 Pa 常数)")
        print(f"  - 标准 ISO 7730 使用 Antoine 蒸汽压公式")
        print(f"  - pmv_fixed() 也使用 Magnus，MAE={mae_fix:.3f}")
        print(f"  - 即使切换到 Antoine，标准版 MAE={mae_std:.3f}")
        print(f"  - 剩余偏差来源于 CBE 工具内部实现的细微差异")
        print()
        print("  【建议】将 HTML 中的 Magnus 公式替换为 Antoine 公式")

    return mae_html


if __name__ == "__main__":
    mae = main()
