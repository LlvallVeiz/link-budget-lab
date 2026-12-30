"""Physical constants used by link-budget-lab.

Values are exact SI definitions or standard geodetic/astrodynamic values;
see README.md for sources and notes.
"""

import math

# Speed of light in vacuum, exact SI definition (m/s).
SPEED_OF_LIGHT_M_S = 299_792_458.0

# Boltzmann constant, exact SI definition (J/K).
BOLTZMANN_J_PER_K = 1.380649e-23

# 10*log10(k) in dBW/(K*Hz); about -228.60 dB. Derived, never hardcoded
# as an unexplained magic number elsewhere in the package.
BOLTZMANN_DBW_PER_K_HZ = 10.0 * math.log10(BOLTZMANN_J_PER_K)

# Mean Earth radius (m). The geometry model is a spherical Earth.
EARTH_MEAN_RADIUS_M = 6_371_000.0

# Earth gravitational parameter mu = G*M (m^3/s^2), standard value used
# for circular-orbit velocity/period estimates.
EARTH_MU_M3_PER_S2 = 3.986004418e14
