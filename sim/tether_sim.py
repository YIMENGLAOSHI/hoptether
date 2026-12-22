#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HopTether 绳-跳跃耦合摆振仿真 v0.1（零依赖，确定性，约 5 秒）

模型（全部教科书经典力学，标【假设】处为待硬件校准参数）：
  - 跳跃体：二维质点 m，重力 g，起跳速度 v0、起跳角 alpha（0=垂直向上，90=水平）【假设】；
  - 系留绳：锚点 A=(0,0)（天窗口缘），原长 L0，超出原长后为线性弹簧-阻尼
    F = -k*(r-L0)*û - c*ṙ_r*û（û 为锚点指向质点的单位矢量，ṙ_r 为径向速度）；
    松弛段（r<=L0）不受力——绳只能受拉。
  - 积分：定步长 RK4，dt=0.001 s，总时长 T=4 s。
  - 摆振 θ(t) = atan2(x, -y)（绳偏离锚点正下方的角度）。
  - 测量澄清（v0.1 追加，判据更严不挪阈值）：θ 只在质点位于锚点平面以下（y<0）时计；
    若质点上穿锚点平面（y>=0），记 overshoot 事件并直接判 FAIL（对应"绳绕锚点"真实失效模式），
    防止 atan2 在平面上方翻转 180° 的坐标假象。

预注册判据（见 external/PREREGISTRATION.md，不许事后挪）：
  单次跳跃周期内 max|θ| < 15° 判 PASS。

负对照（模型有效性检查，必须出现）：
  c=0 且低刚度区应出现大摆振（>15°）——若所有参数都 PASS，说明模型/判据失真。

用法：
  python sim/tether_sim.py                 # 全扫描，输出 JSON
  python sim/tether_sim.py --selftest      # 内置检查
"""

from __future__ import annotations

import argparse
import json
import math
import sys

# ---- 物理常量与【假设】参数 ----
G = 9.81            # m/s^2
M = 1.0             # kg 【假设】跳跃体质量（0.5–2.0 kg 区间另做敏感性）
L0 = 2.0            # m  【假设】绳原长
X0 = 0.0            # m  起跳位置（锚点正下方）
INIT_OFFSET = 0.2   # m  起跳点相对原长的初始伸长（+ = 张紧，- = 松弛）【假设】
Y0 = -(L0 + INIT_OFFSET)
DT = 0.001          # s  RK4 步长
T_END = 4.0         # s  仿真时长

# ---- 预注册判据 ----
THETA_MAX_DEG = 15.0

# ---- 扫描网格（【假设】参数范围，硬件校准后收窄）----
K_GRID = [1.0, 5.0, 20.0, 100.0]                       # N/m
C_GRID = [0.0, 0.5, 2.0]                               # N·s/m
V0_GRID = [2.0, 4.0, 6.0]                              # m/s 总速度
# 起跳角（偏离垂直方向的角度）：0=纯垂直（名义工况），2/5=扰动，15=斜跳，90=纯横跳（最坏）
ALPHA_GRID = [0.0, 2.0, 5.0, 15.0, 90.0]


def deriv(state, k, c, l0):
    """state = (x, y, vx, vy) -> dstate/dt。弹簧-阻尼绳 + 重力。"""
    x, y, vx, vy = state
    r = math.hypot(x, y)
    ax, ay = 0.0, -G
    if r > l0:
        ux, uy = x / r, y / r            # 锚点指向质点
        v_radial = vx * ux + vy * uy
        f = -k * (r - l0) - c * v_radial  # 沿 û 的合力（负=拉向锚点）
        ax += f * ux / M
        ay += f * uy / M
    return (vx, vy, ax, ay)


def rk4_step(state, dt, k, c, l0):
    k1 = deriv(state, k, c, l0)
    s2 = tuple(s + 0.5 * dt * d for s, d in zip(state, k1))
    k2 = deriv(s2, k, c, l0)
    s3 = tuple(s + 0.5 * dt * d for s, d in zip(state, k2))
    k3 = deriv(s3, k, c, l0)
    s4 = tuple(s + dt * d for s, d in zip(state, k3))
    k4 = deriv(s4, k, c, l0)
    return tuple(s + dt / 6.0 * (a + 2 * b + 2 * cc + d)
                 for s, a, b, cc, d in zip(state, k1, k2, k3, k4))


def run_single(k, c, v0, alpha_deg=90.0, m=M, l0=L0, init_offset=INIT_OFFSET):
    """单次跳跃：v0=总速度，alpha_deg=起跳角（0=垂直向上，90=水平），
    init_offset=起跳点初始伸长（+张紧/-松弛）。
    返回 max|θ|(度)、阻尼耗散能、是否过预注册判据。"""
    global M
    old_m = M
    M = m
    try:
        a = math.radians(alpha_deg)
        state = (X0, -(l0 + init_offset), v0 * math.sin(a), v0 * math.cos(a))
        theta_max = 0.0
        e_diss = 0.0
        overshoot = False
        traj = []
        n = int(T_END / DT)
        for i in range(n):
            x, y, vx, vy = state
            r = math.hypot(x, y)
            if r > l0:
                ux, uy = x / r, y / r
                v_radial = vx * ux + vy * uy
                e_diss += (c * v_radial * v_radial) * DT   # 阻尼功率积分
            if y >= 0.0:
                overshoot = True
            else:
                theta = math.degrees(math.atan2(x, -y))
                theta_max = max(theta_max, abs(theta))
                if i % 500 == 0:
                    traj.append([round(i * DT, 3), round(theta, 3)])
            state = rk4_step(state, DT, k, c, l0)
        passed = (theta_max < THETA_MAX_DEG) and (not overshoot)
        return {
            "theta_max_deg": round(theta_max, 3),
            "e_dissipated_J": round(e_diss, 4),
            "anchor_overshoot": overshoot,
            "pass_15deg": passed,
            "traj_sample": traj[:40],
        }
    finally:
        M = old_m


def sweep():
    rows = []
    n_pass = 0
    for k in K_GRID:
        for c in C_GRID:
            for v0 in V0_GRID:
                for alpha in ALPHA_GRID:
                    for off in (0.2, -0.2):
                        res = run_single(k, c, v0, alpha, init_offset=off)
                        rows.append({"k": k, "c": c, "v0": v0, "alpha_deg": alpha,
                                     "init_offset": off,
                                     "theta_max_deg": res["theta_max_deg"],
                                     "e_dissipated_J": res["e_dissipated_J"],
                                     "anchor_overshoot": res["anchor_overshoot"],
                                     "pass": res["pass_15deg"]})
                        n_pass += res["pass_15deg"]
    # 负对照：纯横跳（alpha=90）子集必须出现失败（模型非空洞）
    lat = [r for r in rows if r["alpha_deg"] == 90.0]
    control_ok = any(not r["pass"] for r in lat)
    by_alpha = {}
    for a in sorted({r["alpha_deg"] for r in rows}):
        sub = [r for r in rows if r["alpha_deg"] == a]
        by_alpha[str(a)] = {
            "n": len(sub),
            "pass_count": sum(r["pass"] for r in sub),
            "theta_max_range": [min(r["theta_max_deg"] for r in sub),
                                max(r["theta_max_deg"] for r in sub)],
        }
    by_init = {}
    for off in (0.2, -0.2):
        sub = [r for r in rows if r["init_offset"] == off]
        by_init[str(off)] = {
            "n": len(sub),
            "pass_count": sum(r["pass"] for r in sub),
            "theta_max_range": [min(r["theta_max_deg"] for r in sub),
                                max(r["theta_max_deg"] for r in sub)],
        }
    return {
        "preregistered_threshold_deg": THETA_MAX_DEG,
        "grid_points": len(rows),
        "pass_count": n_pass,
        "pass_rate": round(n_pass / len(rows), 4),
        "negative_control_lateral_has_failure": control_ok,
        "anchor_overshoot_count": sum(r["anchor_overshoot"] for r in rows),
        "by_alpha_deg": by_alpha,
        "by_init_offset": by_init,
        "rows": rows,
    }


def selftest():
    r1 = run_single(10.0, 1.0, 4.0, 45.0)
    r2 = run_single(10.0, 1.0, 4.0, 45.0)
    assert r1 == r2, "非确定性：同参数两次结果不同"
    vert = run_single(10.0, 1.0, 4.0, 0.0)    # 纯垂直名义工况
    lateral = run_single(1.0, 0.0, 6.0, 90.0)  # 低刚度无阻尼横跳（最坏）
    assert vert["theta_max_deg"] < lateral["theta_max_deg"], \
        "负对照失效：垂直跳摆振应小于横跳"
    assert lateral["theta_max_deg"] > THETA_MAX_DEG, "负对照失效：横跳应出现 >15° 的失败格"
    print("selftest PASS")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="HopTether 绳摆振仿真（预注册 15° 判据）")
    p.add_argument("--selftest", action="store_true")
    p.add_argument("--single", nargs=4, type=float, metavar=("K", "C", "V0", "ALPHA_DEG"))
    args = p.parse_args(argv)

    if args.selftest:
        return selftest()
    if args.single:
        k, c, v0, alpha = args.single
        json.dump(run_single(k, c, v0, alpha), sys.stdout, ensure_ascii=False, indent=2)
        print()
        return 0
    json.dump(sweep(), sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
