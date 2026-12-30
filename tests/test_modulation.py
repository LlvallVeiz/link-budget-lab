import math
import unittest

from link_budget.modulation import (
    ber, ber_16qam, ber_bpsk, ber_qpsk, q_function, required_ebn0_db,
)


class TestModulation(unittest.TestCase):
    def test_q_function_at_zero(self):
        self.assertAlmostEqual(q_function(0.0), 0.5, places=12)

    def test_bpsk_ber_at_0db(self):
        # Q(sqrt(2)) ~= 0.07865.
        self.assertAlmostEqual(ber_bpsk(0.0), 0.0786, delta=0.0005)

    def test_qpsk_equals_bpsk_per_bit(self):
        for ebn0 in (-2.0, 0.0, 5.0, 10.0):
            self.assertEqual(ber_qpsk(ebn0), ber_bpsk(ebn0))

    def test_ber_decreases_with_ebn0(self):
        values = [ber_bpsk(x) for x in range(-2, 13, 2)]
        self.assertEqual(values, sorted(values, reverse=True))

    def test_16qam_worse_than_bpsk_at_same_ebn0(self):
        self.assertGreater(ber_16qam(10.0), ber_bpsk(10.0))

    def test_16qam_formula_value(self):
        ebn0_linear = 10.0 ** (10.0 / 10.0)
        expected = 0.75 * 0.5 * math.erfc(
            math.sqrt(0.8 * ebn0_linear) / math.sqrt(2.0))
        self.assertAlmostEqual(ber_16qam(10.0), expected, places=12)

    def test_required_ebn0_bpsk_1e_minus_5(self):
        # Textbook value: ~9.6 dB for BER 1e-5 uncoded BPSK.
        self.assertAlmostEqual(required_ebn0_db("bpsk", 1e-5), 9.59, delta=0.05)

    def test_required_ebn0_round_trip(self):
        for modulation in ("bpsk", "qpsk", "16qam"):
            needed = required_ebn0_db(modulation, 1e-6)
            self.assertAlmostEqual(ber(modulation, needed) / 1e-6, 1.0,
                                   delta=0.01)

    def test_16qam_needs_more_ebn0_than_bpsk(self):
        self.assertGreater(required_ebn0_db("16qam", 1e-5),
                           required_ebn0_db("bpsk", 1e-5))

    def test_invalid_inputs_raise(self):
        with self.assertRaises(ValueError):
            ber("8psk", 5.0)
        with self.assertRaises(ValueError):
            required_ebn0_db("bpsk", 0.9)


if __name__ == "__main__":
    unittest.main()
