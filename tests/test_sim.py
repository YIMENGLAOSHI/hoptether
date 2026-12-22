# -*- coding: utf-8 -*-
"""tether_sim / analyze_hoptether 单元测试（零依赖）"""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "sim"))
sys.path.insert(0, os.path.join(ROOT, "external"))

import tether_sim  # noqa: E402
import analyze_hoptether  # noqa: E402


class TestTetherSim(unittest.TestCase):
    def test_deterministic(self):
        r1 = tether_sim.run_single(10.0, 1.0, 4.0, 5.0)
        r2 = tether_sim.run_single(10.0, 1.0, 4.0, 5.0)
        self.assertEqual(r1, r2)

    def test_pure_vertical_no_overshoot(self):
        r = tether_sim.run_single(10.0, 1.0, 2.0, 0.0, init_offset=0.2)
        self.assertFalse(r["anchor_overshoot"])
        self.assertEqual(r["theta_max_deg"], 0.0)

    def test_lateral_fails_threshold(self):
        r = tether_sim.run_single(1.0, 0.0, 6.0, 90.0)
        self.assertGreater(r["theta_max_deg"], tether_sim.THETA_MAX_DEG)
        self.assertFalse(r["pass_15deg"])

    def test_selftest_script(self):
        out = subprocess.run([sys.executable, os.path.join(ROOT, "sim", "tether_sim.py"),
                              "--selftest"], capture_output=True, text=True, check=True)
        self.assertIn("PASS", out.stdout)

    def test_sweep_negative_control(self):
        result = tether_sim.sweep()
        self.assertTrue(result["negative_control_lateral_has_failure"])
        self.assertEqual(result["grid_points"], 360)


class TestAnalyze(unittest.TestCase):
    def test_empty_is_external_not_run(self):
        verdict = analyze_hoptether.analyze(os.path.join(ROOT, "external", "data_template.csv"))
        self.assertEqual(verdict["verdict"], "EXTERNAL_NOT_RUN")

    def test_insufficient_data(self):
        import csv, tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="",
                                         encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["run_id", "alpha_deg", "init_state", "theta_max_deg",
                        "anchor_overshoot", "recon_error_cm"])
            w.writerow(["R1", "0.0", "taut", "2.0", "0", "3.0"])
            path = fh.name
        verdict = analyze_hoptether.analyze(path)
        self.assertEqual(verdict["verdict"], "INSUFFICIENT_DATA")
        os.unlink(path)


if __name__ == "__main__":
    unittest.main()
