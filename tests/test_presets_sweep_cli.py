import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from link_budget.cli import main
from link_budget.presets import PRESETS, get_preset, list_presets
from link_budget.sweep import (
    margin_vs_elevation, margin_vs_frequency, plot_sweep, write_csv,
)

ROOT = Path(__file__).resolve().parents[1]


def run_cli(argv):
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        code = main(argv)
    return code, buffer.getvalue()


class TestPresets(unittest.TestCase):
    def test_three_presets_exist(self):
        self.assertEqual(sorted(PRESETS),
                         ["cubesat-uhf", "geo-ku", "leo-s-band"])
        self.assertEqual(len(list_presets()), 3)

    def test_preset_parameters(self):
        self.assertEqual(get_preset("leo-s-band").altitude_m, 550e3)
        self.assertEqual(get_preset("leo-s-band").frequency_hz, 2.2e9)
        self.assertEqual(get_preset("geo-ku").altitude_m, 35_786e3)
        self.assertEqual(get_preset("geo-ku").frequency_hz, 12e9)
        self.assertEqual(get_preset("cubesat-uhf").frequency_hz, 437e6)

    def test_all_presets_close_with_positive_margin(self):
        for preset in list_presets():
            result = preset.evaluate()
            self.assertGreater(result.margin_db, 0.0, preset.name)
            self.assertGreater(result.cn0_dbhz, 0.0, preset.name)

    def test_geo_slant_range_far_exceeds_leo(self):
        geo = get_preset("geo-ku").evaluate().slant_range_m
        leo = get_preset("leo-s-band").evaluate().slant_range_m
        self.assertGreater(geo, 30 * leo)

    def test_unknown_preset_raises(self):
        with self.assertRaises(ValueError):
            get_preset("nope")


class TestSweep(unittest.TestCase):
    def test_margin_increases_with_elevation(self):
        rows = margin_vs_elevation(get_preset("leo-s-band"),
                                   [5.0, 30.0, 90.0])
        margins = [r["margin_db"] for r in rows]
        self.assertEqual(margins, sorted(margins))
        self.assertAlmostEqual(rows[-1]["slant_range_km"], 550.0, places=6)

    def test_margin_decreases_with_frequency_gains_fixed(self):
        rows = margin_vs_frequency(get_preset("leo-s-band"),
                                   [1.1e9, 2.2e9, 4.4e9])
        margins = [r["margin_db"] for r in rows]
        self.assertEqual(margins, sorted(margins, reverse=True))
        # Doubling frequency adds ~6.02 dB FSPL.
        self.assertAlmostEqual(margins[0] - margins[1], 6.0206, delta=0.001)

    def test_csv_export(self):
        rows = margin_vs_elevation(get_preset("leo-s-band"), [10.0, 20.0])
        with tempfile.TemporaryDirectory() as tmp:
            path = write_csv(rows, Path(tmp) / "sweep.csv")
            lines = path.read_text(encoding="utf-8").strip().splitlines()
        self.assertEqual(len(lines), 3)
        self.assertIn("margin_db", lines[0])

    def test_plot_export_on_demand(self):
        rows = margin_vs_elevation(get_preset("leo-s-band"), [10.0, 45.0, 90.0])
        with tempfile.TemporaryDirectory() as tmp:
            path = plot_sweep(rows, "elevation_deg", "margin_db",
                              Path(tmp) / "plot.png")
            self.assertTrue(path.exists())
            self.assertGreater(path.stat().st_size, 0)


class TestCli(unittest.TestCase):
    def test_budget_json(self):
        code, out = run_cli(["budget", "--preset", "leo-s-band", "--json"])
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertAlmostEqual(payload["slant_range_m"] / 1e3, 992.8, delta=0.5)
        self.assertGreater(payload["margin_db"], 0.0)

    def test_budget_defaults_run(self):
        code, out = run_cli(["budget"])
        self.assertEqual(code, 0)
        self.assertIn("Link margin", out)

    def test_preset_list_and_single(self):
        code, out = run_cli(["preset"])
        self.assertEqual(code, 0)
        self.assertIn("geo-ku", out)
        code, out = run_cli(["preset", "cubesat-uhf"])
        self.assertEqual(code, 0)
        self.assertIn("437 MHz", out)

    def test_ber_and_target_ber(self):
        code, out = run_cli(["ber", "--modulation", "bpsk", "--ebn0-db", "0"])
        self.assertEqual(code, 0)
        self.assertIn("0.07865", out)
        code, out = run_cli(["ber", "--target-ber", "1e-5", "--json"])
        self.assertEqual(code, 0)
        self.assertAlmostEqual(json.loads(out)["required_ebn0_db"], 9.59,
                               delta=0.05)

    def test_required_power_json(self):
        code, out = run_cli(["required-power", "--preset", "leo-s-band",
                             "--json"])
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertGreater(payload["required_tx_power_w"], 0.0)
        self.assertLess(payload["required_tx_power_w"], 2.0)

    def test_sweep_cli(self):
        code, out = run_cli(["sweep", "--preset", "leo-s-band", "--steps", "3"])
        self.assertEqual(code, 0)
        self.assertIn("margin_db", out)

    def test_module_subprocess_smoke(self):
        proc = subprocess.run(
            [sys.executable, "-m", "link_budget", "preset", "leo-s-band"],
            cwd=ROOT, capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Link margin", proc.stdout)


if __name__ == "__main__":
    unittest.main()
