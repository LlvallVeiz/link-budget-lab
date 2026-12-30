"""Bit-error-rate relations for BPSK, QPSK and 16-QAM (AWGN channel).

BPSK and Gray-coded QPSK have the exact per-bit BER
    Pb = Q(sqrt(2*Eb/N0))
on an AWGN channel with coherent detection. The 16-QAM relation is the
standard nearest-neighbour approximation (documented as such).
"""

import math

MODULATIONS = ("bpsk", "qpsk", "16qam")


def q_function(x: float) -> float:
    """Gaussian Q-function Q(x) = 0.5*erfc(x/sqrt(2))."""
    return 0.5 * math.erfc(x / math.sqrt(2.0))


def _ebn0_linear(ebn0_db: float) -> float:
    return 10.0 ** (ebn0_db / 10.0)


def ber_bpsk(ebn0_db: float) -> float:
    """BPSK BER = Q(sqrt(2*Eb/N0)). At Eb/N0 = 0 dB this is ~0.0786."""
    return q_function(math.sqrt(2.0 * _ebn0_linear(ebn0_db)))


def ber_qpsk(ebn0_db: float) -> float:
    """Gray-coded QPSK per-bit BER; identical to BPSK per bit."""
    return ber_bpsk(ebn0_db)


def ber_16qam(ebn0_db: float) -> float:
    """16-QAM BER approximation (Gray coding, AWGN):

        Pb ~= (4/log2(M)) * (1 - 1/sqrt(M))
              * Q(sqrt(3*log2(M)/(M-1) * Eb/N0)),  M = 16
            = 0.75 * Q(sqrt(0.8 * Eb/N0))

    Approximation: accurate at moderate-to-high Eb/N0, optimistic at
    very low Eb/N0 where it can exceed the true BER.
    """
    return 0.75 * q_function(math.sqrt(0.8 * _ebn0_linear(ebn0_db)))


_BER_FUNCS = {"bpsk": ber_bpsk, "qpsk": ber_qpsk, "16qam": ber_16qam}


def ber(modulation: str, ebn0_db: float) -> float:
    """BER for a named modulation ('bpsk', 'qpsk', '16qam')."""
    key = modulation.lower().replace("-", "").replace("_", "")
    if key not in _BER_FUNCS:
        raise ValueError(f"unknown modulation {modulation!r}; "
                         f"choose from {MODULATIONS}")
    return _BER_FUNCS[key](ebn0_db)


def required_ebn0_db(modulation: str, target_ber: float,
                     low_db: float = -10.0, high_db: float = 40.0,
                     tol_db: float = 1e-9) -> float:
    """Eb/N0 (dB) needed for a target BER, by bisection on ber().

    BER decreases monotonically with Eb/N0, so bisection on
    [low_db, high_db] converges to the unique crossing.
    """
    if not 0.0 < target_ber < 0.5:
        raise ValueError("target_ber must be in (0, 0.5)")
    if ber(modulation, low_db) < target_ber:
        raise ValueError("target BER already met at low_db bound")
    if ber(modulation, high_db) > target_ber:
        raise ValueError("target BER not reachable at high_db bound")
    lo, hi = low_db, high_db
    while hi - lo > tol_db:
        mid = 0.5 * (lo + hi)
        if ber(modulation, mid) > target_ber:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)
