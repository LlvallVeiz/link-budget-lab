import math
import unittest

from link_budget.antennas import (
    beamwidth_deg, dbm_from_w, dbw_from_w, eirp_dbw, parabolic_gain_dbi,
    parabolic_gain_linear, pointing_loss_db, w_from_dbw, wavelength_m,
)
from link_budget.budget import (
    Losses, cn0_dbhz, cn0_from_ebn0, compute_link_budget, ebn0_from_cn0,
    fspl_db, gt_db_per_k, link_margin_db, noise_power_dbw, noise_power_w,
    received_power_dbw, required_eirp_dbw, required_tx_power_w,
    shannon_capacity_bps, snr_from_cn0,
)
from link_budget.constants import BOLTZMANN_J_PER_K

C = 299_792_458.0


class TestAntennas(unittest.TestCase):
    def test_wavelength_1ghz(self):
        self.assertAlmostEqual(wavelength_m(1e9), 0.299792458, places=9)

    def test_parabolic_gain_known_case(self):
        # 1 m dish, 12 GHz, eta=0.65: G = 0.65*(pi*1/lambda)^2.
        lam = C / 12e9
        expected = 10 * math.log10(0.65 * (math.pi * 1.0 / lam) ** 2)
        self.assertAlmostEqual(parabolic_gain_dbi(1.0, 12e9, 0.65),
                               expected, places=9)
        self.assertTrue(40.0 < expected < 41.0)

    def test_gain_scales_with_diameter_squared(self):
        g1 = parabolic_gain_linear(1.0, 2.2e9)
        g2 = parabolic_gain_linear(2.0, 2.2e9)
        self.assertAlmostEqual(g2 / g1, 4.0, places=9)

    def test_beamwidth_approximation(self):
        lam = C / 12e9
        self.assertAlmostEqual(beamwidth_deg(1.0, 12e9), 70 * lam / 1.0,
                               places=9)

    def test_pointing_loss_at_half_and_full_beamwidth(self):
        self.assertAlmostEqual(pointing_loss_db(0.5, 1.0), 3.0, places=9)
        self.assertAlmostEqual(pointing_loss_db(1.0, 1.0), 12.0, places=9)
        self.assertEqual(pointing_loss_db(0.0, 1.0), 0.0)

    def test_power_conversions_round_trip(self):
        self.assertAlmostEqual(w_from_dbw(dbw_from_w(37.5)), 37.5, places=9)
        self.assertAlmostEqual(dbw_from_w(1.0), 0.0, places=12)
        self.assertAlmostEqual(dbm_from_w(1.0), 30.0, places=9)

    def test_eirp(self):
        self.assertAlmostEqual(eirp_dbw(10.0, 20.0), 30.0, places=9)
        self.assertAlmostEqual(eirp_dbw(10.0, 20.0, feeder_loss_db=1.0),
                               29.0, places=9)

    def test_invalid_efficiency_raises(self):
        with self.assertRaises(ValueError):
            parabolic_gain_dbi(1.0, 1e9, efficiency=1.5)


class TestBudget(unittest.TestCase):
    def test_fspl_known_case_1ghz_1000km(self):
        lam = C / 1e9
        expected = 20 * math.log10(4 * math.pi * 1e6 / lam)
        self.assertAlmostEqual(fspl_db(1e6, 1e9), expected, places=9)
        self.assertAlmostEqual(expected, 152.45, delta=0.05)

    def test_fspl_doubling_distance_adds_6db(self):
        self.assertAlmostEqual(fspl_db(2e6, 1e9) - fspl_db(1e6, 1e9),
                               20 * math.log10(2), places=9)

    def test_noise_power_ktb(self):
        self.assertAlmostEqual(noise_power_w(290.0, 1e6),
                               BOLTZMANN_J_PER_K * 290.0 * 1e6, places=18)
        # k*T at 290 K is about -203.98 dBW/Hz; +60 dB for 1 MHz.
        self.assertAlmostEqual(noise_power_dbw(290.0, 1e6), -143.98, delta=0.02)

    def test_gt(self):
        self.assertAlmostEqual(gt_db_per_k(30.0, 100.0), 10.0, places=9)

    def test_cn0_constant_comes_from_boltzmann(self):
        # EIRP=FSPL=L=G/T=0 leaves -10*log10(k) ~= +228.60 dBHz.
        self.assertAlmostEqual(cn0_dbhz(0.0, 0.0, 0.0, 0.0), 228.60, delta=0.01)

    def test_ebn0_cn0_relation_round_trip(self):
        cn0 = cn0_from_ebn0(7.0, 10e6)
        self.assertAlmostEqual(cn0, 77.0, places=9)
        self.assertAlmostEqual(ebn0_from_cn0(cn0, 10e6), 7.0, places=9)

    def test_snr_and_margin_and_received_power(self):
        self.assertAlmostEqual(snr_from_cn0(90.0, 1e6), 30.0, places=9)
        self.assertAlmostEqual(link_margin_db(9.0, 5.0), 4.0, places=12)
        self.assertAlmostEqual(received_power_dbw(50.0, 200.0, 3.0, 40.0),
                               -113.0, places=9)

    def test_losses_total(self):
        losses = Losses(atmospheric_db=0.5, rain_db=2.0,
                        polarization_db=0.3, pointing_db=0.2)
        self.assertAlmostEqual(losses.total_db, 3.0, places=12)

    def test_required_power_inverse_round_trip(self):
        # Solve for TX power, plug it back: margin must be exactly the
        # requested margin (0 dB here, then 3 dB).
        gt = gt_db_per_k(27.0, 290.0)
        for margin in (0.0, 3.0):
            power = required_tx_power_w(
                required_ebn0_db=5.0, bit_rate_bps=20e6,
                distance_m=992.8e3, frequency_hz=2.2e9,
                tx_gain_dbi=14.6, gt=gt, losses_db=1.5, margin_db=margin)
            # Rebuild via compute_link_budget at the matching geometry:
            # altitude/elevation chosen so slant range ~= 992.8 km is not
            # needed; instead verify through required_eirp consistency.
            eirp_req = required_eirp_dbw(5.0, 20e6, fspl_db(992.8e3, 2.2e9),
                                         1.5, gt, margin)
            self.assertAlmostEqual(dbw_from_w(power) + 14.6, eirp_req,
                                   places=9)

    def test_required_power_plugged_into_full_budget(self):
        base = dict(altitude_m=550e3, elevation_deg=30.0,
                    frequency_hz=2.2e9, tx_gain_dbi=14.6, rx_gain_dbi=27.0,
                    system_temp_k=290.0, bit_rate_bps=20e6,
                    bandwidth_hz=24e6, required_ebn0_db=5.0,
                    losses=Losses(other_db=1.5))
        from link_budget.geometry import slant_range_m
        power = required_tx_power_w(
            5.0, 20e6, slant_range_m(550e3, 30.0), 2.2e9, 14.6,
            gt_db_per_k(27.0, 290.0), losses_db=1.5, margin_db=0.0)
        result = compute_link_budget(tx_power_w=power, **base)
        self.assertAlmostEqual(result.margin_db, 0.0, places=9)

    def test_shannon_known_cases(self):
        # SNR = 0 dB -> C = B*log2(2) = B.
        self.assertAlmostEqual(shannon_capacity_bps(1e6, 0.0), 1e6, places=6)
        # SNR = 30 dB -> log2(1001) ~= 9.967 bit/s/Hz.
        self.assertAlmostEqual(shannon_capacity_bps(1e6, 30.0) / 1e6,
                               math.log2(1001), places=9)

    def test_full_budget_internal_consistency(self):
        result = compute_link_budget(
            altitude_m=550e3, elevation_deg=30.0, frequency_hz=2.2e9,
            tx_power_w=2.0, tx_gain_dbi=14.6, rx_gain_dbi=27.0,
            system_temp_k=290.0, bit_rate_bps=20e6, bandwidth_hz=24e6,
            required_ebn0_db=5.0, losses=Losses(other_db=1.5))
        self.assertAlmostEqual(
            result.ebn0_db,
            result.cn0_dbhz - 10 * math.log10(20e6), places=9)
        self.assertAlmostEqual(result.margin_db, result.ebn0_db - 5.0,
                               places=9)
        self.assertAlmostEqual(
            result.snr_db,
            (result.received_power_dbw - result.noise_power_dbw), places=9)


if __name__ == "__main__":
    unittest.main()
