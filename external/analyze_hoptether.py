#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HopTether 外协数据分析脚本 v0.1（零依赖）

读 data_template.csv（沙箱实测），按 external/PREREGISTRATION.md 预注册判据判定：
  J1 摆振：单跳 max|θ| < 15°
  J2 越锚面：anchor_overshoot 任何真值 = 该跳 FAIL
  J3 重建误差：recon_error_cm < 10
  J4 样本量：每工况 >=10 跳、合计 >=50 跳

无数据 -> verdict=EXTERNAL_NOT_RUN；样本不足 -> INSUFFICIENT_DATA。
回执带 scope：结论仅覆盖 CSV 中实际记录的工况。

用法：python analyze_hoptether.py [data_template.csv]"""

from __future__ import annotations

import csv
import json
import os
import sys

THETA_MAX_DEG = 15.0
RECON_MAX_CM = 10.0
MIN_RUNS_PER_COND = 10
MIN_RUNS_TOTAL = 50


def _f(x):
    try:
        return float(x) if x not in (None, "", "NA", "—") else None
    except (TypeError, ValueError):
        return None


def analyze(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rows = [r for r in csv.DictReader(fh) if r.get("run_id")]
    if not rows:
        return {"verdict": "EXTERNAL_NOT_RUN",
                "scope": "沙箱数据未回填；结论仅限零硬件仿真 C-T1",
                "conditions": {}}

    conds = {}
    for r in rows:
        key = "alpha=%s/init=%s" % (r.get("alpha_deg", "?"), r.get("init_state", "?"))
        theta = _f(r.get("theta_max_deg"))
        overshoot = str(r.get("anchor_overshoot", "")).strip().lower() in ("1", "true", "yes", "y")
        recon = _f(r.get("recon_error_cm"))
        ok_j1 = theta is not None and theta < THETA_MAX_DEG
        ok_j2 = not overshoot
        ok_j3 = recon is None or recon < RECON_MAX_CM
        c = conds.setdefault(key, {"n": 0, "pass_j1j2": 0, "recon_values": [], "fail_examples": []})
        c["n"] += 1
        if ok_j1 and ok_j2:
            c["pass_j1j2"] += 1
        else:
            if len(c["fail_examples"]) < 3:
                c["fail_examples"].append({"run_id": r.get("run_id"),
                                           "theta_max_deg": theta, "overshoot": overshoot})
        if recon is not None:
            c["recon_values"].append(recon)

    out_conds = {}
    all_recon = []
    nominal_pass = None
    for key, c in sorted(conds.items()):
        rate = c["pass_j1j2"] / c["n"]
        recon_mean = round(sum(c["recon_values"]) / len(c["recon_values"]), 3) if c["recon_values"] else None
        all_recon.extend(c["recon_values"])
        out_conds[key] = {
            "n": c["n"],
            "pass_rate_j1j2": round(rate, 3),
            "verdict": "PASS" if (c["n"] >= MIN_RUNS_PER_COND and rate >= 0.8) else
                       ("INSUFFICIENT_DATA" if c["n"] < MIN_RUNS_PER_COND else "FAIL"),
            "recon_error_mean_cm": recon_mean,
            "fail_examples": c["fail_examples"],
        }

    total = len(rows)
    if total < MIN_RUNS_TOTAL:
        verdict = "INSUFFICIENT_DATA"
    else:
        nominal = [k for k in out_conds if k.startswith("alpha=0.0") or k.startswith("alpha=2.0")]
        nominal_pass = all(out_conds[k]["verdict"] == "PASS" for k in nominal) if nominal else False
        recon_ok = (max(all_recon) < RECON_MAX_CM) if all_recon else None
        verdict = "PASS" if (nominal_pass and recon_ok) else "FAIL"

    return {"verdict": verdict,
            "scope": "结论仅覆盖 CSV 实际记录工况；α>2° 结果单独报告，不外推",
            "preregistered": {"theta_max_deg": THETA_MAX_DEG, "recon_max_cm": RECON_MAX_CM,
                              "min_runs_per_cond": MIN_RUNS_PER_COND, "min_runs_total": MIN_RUNS_TOTAL},
            "total_runs": total,
            "nominal_pass": nominal_pass,
            "conditions": out_conds}


def main(argv=None):
    path = argv[0] if argv else os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                             "data_template.csv")
    json.dump(analyze(path), sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
