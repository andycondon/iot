"""How each part behaves, by the part number on the drawing.

These were fitted by hand to the makers' datasheets. They are typical parts unless a test shifts them.
"""
from math import exp, log

# onsemi FDS6679AZ, P-channel MOSFET. Drain current is within about 25% of the datasheet's graph.
# On-resistance is 13.1 mOhm against the datasheet's 12 at a 4.5 V gate, and 6.3 against 7.5 at 10 V.
# {vto} is the gate threshold: -2.5 V fits a typical part.
MOSFETS = {
    "FDS6679AZ": {
        "model": "VDMOS pchan vto={vto} kp=57 rs=1.5m rd=2.5m rg=3 lambda=0.02 ksubthres=0.12 "
                 "cgs=1750p cgdmax=1950p cgdmin=300p a=0.35 cjo=300p is=1.7e-12 n=1 rb=7m bv=30",
        "threshold": {"typical": -2.5, "early": -1.6, "late": -3.6},
        "max_pulse_amps": 65,
        "max_1ms_watts": 250,
    },
}

# SMC Diode Solutions SMBJ5.0A. Breakdown is 6.4 to 7.0 V. The model was fitted to Littelfuse's part of the same
# number, whose datasheet gives the same breakdown, clamping and surge figures.
TVS_DIODES = {"SMBJ5.0A": {"model": "D is=1e-12 n=1.05 rs=0.03 bv={breakdown} ibv=10m cjo=5n",
                           "breakdown": {"low": 6.4, "typical": 6.7, "high": 7.0}},
              # 12 V part of the same series: breakdown is 13.3 to 14.7 V. The forward side is taken as the same.
              "SMBJ12A": {"model": "D is=1e-12 n=1.05 rs=0.03 bv={breakdown} ibv=1m cjo=3n",
                          "breakdown": {"low": 13.3, "typical": 14.0, "high": 14.7}}}

SCHOTTKY_DIODES = {"1N5819": {"model": "D is=2e-6 n=1.05 rs=0.1 cjo=200p", "max_surge_amps": 25}}

# Series resistance of the bulk capacitor: the datasheet's maximum impedance at 100 kHz, and a guess at a
# good one. high_scale is its +20% tolerance. The pair gives the largest surge.
BULK_CAPACITORS = {"ESY477M016AH9": {"esr": "53m", "low_esr": "30m", "high_scale": 1.2},
                   "ESY566M035AE3": {"esr": "130m", "low_esr": "75m", "high_scale": 1.2}}

# Output resistance of the data buffer. An estimate, not a datasheet figure.
BUFFERS = {"SN74LV4T125PWR": {"output_ohms": (15, 40)}}


def _led(volts_1ma, volts_20ma, max_volts_20ma):
    """An LED curve through two points of the datasheet's graph."""
    series_ohms = 2
    slope = (volts_20ma - volts_1ma - 0.019 * series_ohms) / log(20)
    saturation = 1e-3 / exp((volts_1ma - 0.001 * series_ohms) / slope)
    return {"model": f"D is={saturation:.4g} n={slope / 0.025852:.4g} rs={series_ohms}",
            "extra_volts_at_worst": round(max_volts_20ma - volts_20ma, 3)}


LEDS = {"VLMKG3400-GS08": {"red": _led(1.71, 1.92, 2.6), "green": _led(1.86, 2.02, 2.6)}}
