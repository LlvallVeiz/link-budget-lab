import math
import unittest

from link_budget.constants import EARTH_MEAN_RADIUS_M
from link_budget.geometry import (
    central_angle_deg, circular_orbit_period_s, circular_orbit_velocity_m_s,
    doppler_received_frequency_hz, doppler_shift_hz, footprint_radius_m,
    horizon_slant_range_m, is_visible, max_central_angle_deg,
    max_elevation_deg, slant_range_m,
)

R = EARTH_MEAN_RADIUS_M


class TestSlantRange(unittest.TestCase):
    def test_geo_zenith_equals_altitude(self):
        self.assertAlmostEqual(slant_range_m(35_786e3, 90.0), 35_786e3, places=6)

    def test_leo_zenith_equals_altitude(self):
        self.assertAlmostEqual(slant_range_m(550e3, 90.0), 550e3, places=6)

    def test_horizon_range_formula(self):
        h = 550e3
        expected = math.sqrt((R + h) ** 2 - R ** 2)
        self.assertAlmostEqual(horizon_slant_range_m(h), expected, places=6)
        self.assertAlmostEqual(slant_range_m(h, 0.0), expected, places=6)

    def test_range_decreases_with_elevation(self):
        ranges = [slant_range_m(550e3, el) for el in (0, 10, 30, 60, 90)]
        self.assertEqual(ranges, sorted(ranges, reverse=True))

    def test_geo_range_at_35_degrees(self):
        # Known spherical-Earth value, ~38,179 km.
        self.assertAlmostEqual(slant_range_m(35_786e3, 35.0) / 1e3,
                               38178.5, delta=1.0)

    def test_invalid_inputs_raise(self):
        with self.assertRaises(ValueError):
            slant_range_m(550e3, 91.0)
        with self.assertRaises(ValueError):
            slant_range_m(-1.0, 30.0)


class TestVisibility(unittest.TestCase):
    def test_central_angle_zero_at_zenith(self):
        self.assertAlmostEqual(central_angle_deg(550e3, 90.0), 0.0, places=9)

    def test_max_central_angle_leo(self):
        expected = math.degrees(math.acos(R / (R + 550e3)))
        self.assertAlmostEqual(max_central_angle_deg(550e3), expected, places=9)
        self.assertTrue(22.0 < expected < 24.0)

    def test_footprint_shrinks_with_min_elevation(self):
        self.assertGreater(footprint_radius_m(550e3, 0.0),
                           footprint_radius_m(550e3, 10.0))

    def test_max_elevation_at_subpoint_and_horizon(self):
        self.assertEqual(max_elevation_deg(550e3, 0.0), 90.0)
        psi_max = max_central_angle_deg(550e3)
        self.assertAlmostEqual(max_elevation_deg(550e3, psi_max), 0.0, delta=1e-6)
        self.assertLess(max_elevation_deg(550e3, psi_max + 5.0), 0.0)

    def test_is_visible_mask(self):
        self.assertTrue(is_visible(10.0, 5.0))
        self.assertFalse(is_visible(3.0, 5.0))


class TestOrbitAndDoppler(unittest.TestCase):
    def test_leo_orbital_velocity_and_period(self):
        v = circular_orbit_velocity_m_s(550e3)
        self.assertTrue(7500 < v < 7700)  # ~7.59 km/s
        period_min = circular_orbit_period_s(550e3) / 60.0
        self.assertTrue(94.0 < period_min < 97.0)

    def test_geo_period_is_sidereal_day(self):
        period_h = circular_orbit_period_s(35_786e3) / 3600.0
        self.assertAlmostEqual(period_h, 23.934, delta=0.05)

    def test_doppler_receding_shifts_down(self):
        shift = doppler_shift_hz(2.2e9, 7500.0)
        self.assertLess(shift, 0.0)
        self.assertAlmostEqual(shift, -2.2e9 * 7500.0 / 299_792_458.0, places=6)

    def test_doppler_approaching_shifts_up_and_zero_velocity(self):
        self.assertGreater(doppler_shift_hz(2.2e9, -7500.0), 0.0)
        self.assertEqual(doppler_shift_hz(2.2e9, 0.0), 0.0)
        self.assertAlmostEqual(
            doppler_received_frequency_hz(437e6, 0.0), 437e6, places=6)


if __name__ == "__main__":
    unittest.main()
