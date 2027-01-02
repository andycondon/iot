#!/usr/bin/env python3
"""Simulate the pixel hub's power input, PWM port, data lines and indicator. See README.md.

    python3 simulate.py [schematic]

Exits 0 when every check passes, 1 when one fails, and 2 when it can't run.
"""
import sys
from itertools import product
from pathlib import Path

import models
from drawing import Drawing, DrawingError
from ngspice import SimulationError, run_all

SCHEMATIC = Path(__file__).parent.parent / "schematic" / "pixel-hub.kicad_sch"

# What the hand-written circuits below assume is joined. KiCad's pin numbers.
CONNECTIONS = {
    "supply input": ["J1.1", "Q1.5", "Q1.6", "Q1.7", "Q1.8"],
    "gate": ["Q1.4", "R1.1"],
    "5 V rail": ["Q1.1", "Q1.2", "Q1.3", "D1.1", "C1.1", "C3.1", "C2.1", "D2.2", "U1.14", "J2.2", "J3.2", "J4.2", "J5.2", "D4.1"],
    "Pico supply": ["D2.1", "A1.39"],
    "ground": ["J1.2", "R1.2", "D1.2", "C1.2", "C3.2", "C2.2", "U1.7", "J2.3", "J3.3", "J4.3", "J5.3", "D3.1", "D3.3",
               "Q2.1", "Q2.2", "Q2.3"],
    "PWM port": ["Q2.5", "Q2.6", "Q2.7", "Q2.8", "J5.1", "D4.2"],
    "port 1 buffer": ["U1.3", "R6.1"], "port 1 data": ["R6.2", "J2.1"],
    "port 2 buffer": ["U1.6", "R7.1"], "port 2 data": ["R7.2", "J3.1"],
    "port 3 buffer": ["U1.8", "R8.1"], "port 3 data": ["R8.2", "J4.1"],
    "red pin": ["A1.21", "R10.1"], "red LED": ["R10.2", "D3.2"],
    "green pin": ["A1.22", "R11.1"], "green LED": ["R11.2", "D3.4"],
}

SUPPLY_MAX = 5.25   # V, the top of the MEAN WELL supply's range
SUPPLY_MIN = 4.75   # V, the bottom of it
RAIL_MAX = 5.5      # V, the pixels' and the Pico's limit
RAIL_MIN = 4.0      # V, above the 3.7 V the SK6812 needs
# Hz, A on J5 and A of pixels, 4 A in all at most. The sign draws an estimated 1.6 to 1.9 A.
PWM_LOADS = ((25000, 1.9, 1.5), (25000, 2.1, 1.5), (1000, 3, 1))
POWER_VECTORS = ["time", "v(rail)", "i(Vin)", "i(Vtvs)", "i(Vpico)", "v(vin)"]


class Report:
    def __init__(self):
        self.failed = 0

    def section(self, title):
        print(f"\n{title}")

    def check(self, name, ok, detail):
        self.failed += not ok
        print(f"  {'pass' if ok else 'FAIL'}  {name}: {detail}")

    def known(self, name, detail):
        print(f"  note  {name}: {detail}")


# --- Power input ---------------------------------------------------------------------------------

def bulk(board, best, volts):
    """C1 and C3, each with its series resistance. Vbulk1 and Vbulk3 measure their currents."""
    lines = []
    for ref in ("C1", "C3"):
        model, n = board.model(ref, models.BULK_CAPACITORS), ref[1]
        lines += [f"{ref} plate{n} 0 {board.value(ref)} IC={volts} m={model['high_scale'] if best else 1}",
                  f"Vbulk{n} rail lead{n} 0", f"Resr{n} lead{n} plate{n} {model['low_esr' if best else 'esr']}"]
    return lines


def power_circuit(board, volts, *, threshold="typical", breakdown="typical", jack="30m", cable="1u",
                  supply_cap=None, amps=None, best_bulk=False, charged_to=0):
    """The supply is connected to the board through its cable and jack.

    amps makes the supply fold back at that current. charged_to starts the board charged, and connects the
    supply 3 ms later, once the MOSFET's gate has settled.
    """
    mosfet = board.model("Q1", models.MOSFETS)
    tvs = board.model("D1", models.TVS_DIODES)
    schottky = board.model("D2", models.SCHOTTKY_DIODES)
    supply_cap = supply_cap or ("1000u" if amps else None)
    if amps:
        source = [f"Bs 0 s I=min({amps}, max(0, ({volts}-v(s))*200))"]
    else:
        source = [f"Vs s1 0 {volts}", f"Rs s1 s {'50m' if supply_cap else '10m'}"]
    if supply_cap:
        source += [f"Cs s2 0 {supply_cap} IC={volts}", "Rcs s s2 20m"]
    start = 3e-3 if charged_to else 10e-6
    length = start + (60e-3 if amps else 3e-3)
    return "\n".join([
        "power input", *source,
        "Rcable s c 26m", f"Lcable c plug {cable} IC=0",
        "Splug plug tip control 0 PLUG", f"Vcontrol control 0 PWL(0 0 {start} 0 {start + 1e-7} 1)",
        ".model PLUG SW(Ron=0.1m Roff=1e8 Vt=0.5 Vh=0.1)",
        f"Rjack tip j {jack}", "Vin j vin 0",
        "M1 vin gate source QP", "Vsource source rail 0", f"R1 gate 0 {board.value('R1')}",
        "D1 0 tvs DTVS", "Vtvs rail tvs 0", *bulk(board, best_bulk, charged_to),
        f"C2 rail 0 {board.value('C2')} IC={charged_to}",
        "D2 rail d2 DPICO", "Vpico d2 vsys 0", f"Cpico vsys 0 47u IC={max(charged_to - 0.3, 0)}",
        f"Rpico vsys 0 {'5k' if charged_to else '50'}",
        ".model QP " + mosfet["model"].format(vto=mosfet["threshold"][threshold]),
        ".model DTVS " + tvs["model"].format(breakdown=tvs["breakdown"][breakdown]),
        ".model DPICO " + schottky["model"],
        ".options reltol=1e-3 method=gear gmin=1e-10",
        f".tran 0.2u {length} 0 {'20u' if amps else '0.5u'} uic", ".end"])


def summarise_power(result, charged_to):
    first = next(i for i, t in enumerate(result["time"]) if t >= (2.99e-3 if charged_to else 0))
    rail, amps, tvs, pico, vin = (result[name][first:] for name in POWER_VECTORS[1:])
    return {"amps": max(map(abs, amps)), "rail_max": max(rail), "rail_min": min(rail), "rail_end": rail[-1],
            "tvs_end": tvs[-1], "tvs_max": max(map(abs, tvs)), "pico_amps": max(map(abs, pico)),
            "mosfet_watts": max(abs((v - r) * a) for v, r, a in zip(vin, rail, amps))}


def simulate_power(board, report):
    mosfet = board.model("Q1", models.MOSFETS)
    schottky = board.model("D2", models.SCHOTTKY_DIODES)
    worst_contact = dict(jack="5m", best_bulk=True)
    cases = [("plug", f"{threshold} MOSFET", SUPPLY_MAX, dict(threshold=threshold)) for threshold in mosfet["threshold"]]
    cases += [("plug", name, SUPPLY_MAX, options) for name, options in (
        ("best contact, short cable", dict(worst_contact, cable="0.5u")),
        ("best contact, long cable", dict(worst_contact, cable="2u")),
        ("supply with 1000 uF inside", dict(supply_cap="1000u")),
        ("supply with 3300 uF inside, best contact", dict(worst_contact, supply_cap="3300u")))]
    cases += [("reversed", f"{t} MOSFET", -SUPPLY_MAX, dict(threshold=t)) for t in mosfet["threshold"]]
    cases += [("charged", f"board at {v} V, {t} MOSFET", -SUPPLY_MAX, dict(charged_to=v, threshold=t))
              for v in (5, 2, 1) for t in ("typical", "early")]
    cases += [("wrong", f"{v} V {a} A supply, {b} TVS", v, dict(amps=a, breakdown=b))
              for v, a in ((9, 2), (12, 1), (12, 5)) for b in ("low", "high")]
    results = run_all([(power_circuit(board, volts, **options), POWER_VECTORS) for _, _, volts, options in cases])
    rows = {}
    for (group, name, _, options), result in zip(cases, results):
        rows.setdefault(group, []).append((name, summarise_power(result, options.get("charged_to", 0))))

    report.section(f"Plugging in a live {SUPPLY_MAX} V supply")
    for name, r in rows["plug"]:
        ok = (r["amps"] < mosfet["max_pulse_amps"] and r["mosfet_watts"] < mosfet["max_1ms_watts"]
              and r["rail_max"] < RAIL_MAX and r["tvs_max"] < 0.1 and r["pico_amps"] < schottky["max_surge_amps"])
        report.check(name, ok, f"{r['amps']:.0f} A peak, MOSFET {r['mosfet_watts']:.0f} W peak, "
                               f"5 V rail up to {r['rail_max']:.2f} V")
    report.section(f"A reversed {SUPPLY_MAX} V supply, board discharged")
    for name, r in rows["reversed"]:
        report.check(name, r["rail_min"] > -0.3, f"5 V rail down to {r['rail_min']:.2f} V")
    report.section("Known limits of the design: avoid these, nothing here is a pass")
    for name, r in rows["charged"]:
        over = " (over the MOSFET's pulse rating)" if r["amps"] > mosfet["max_pulse_amps"] else ""
        report.known(f"reversed supply, {name}", f"{r['amps']:.0f} A{over}, 5 V rail down to {r['rail_min']:.2f} V")
    for name, r in rows["wrong"]:
        report.known(name, f"5 V rail settles at {r['rail_end']:.2f} V, D1 takes {r['rail_end'] * r['tvs_end']:.0f} W")


# --- PWM port ------------------------------------------------------------------------------------

def pwm_circuit(board, volts, amps, duty, hertz, cable, pixel_amps):
    """A resistive light on J5 is switched while the pixels draw a steady current. Q2 is an ideal switch here."""
    period = 1 / hertz
    return "\n".join([
        "pwm port", f"Vs s 0 {volts}", "Rcable s c 36m", f"Lcable c j {cable}", "Rjack j vin 30m", "Rq1 vin rail 15m",
        *bulk(board, False, volts), f"Ipixels rail 0 {pixel_amps}", f"Rload rail out {volts / amps}", "Sq2 out 0 g 0 Q2",
        ".model Q2 SW(Ron=15m Roff=1e7 Vt=2.5 Vh=0.1)",
        f"Vgate g 0 PULSE(0 5 0 2u 2u {duty * period - 2e-6} {period})",
        f".tran 1u {14 * period} {10 * period} 1u", ".end"])


def ripple_limit(model, hertz):
    """The datasheet's rating, times its factor for the nearest listed frequency below this one."""
    return model["ripple_amps"] * max((f, factor) for f, factor in model["ripple_factors"].items() if f <= hertz)[1]


def rms(times, values):
    """Root mean square of values over unevenly spaced times."""
    total = sum((b - a) * (x * x + x * y + y * y) / 3 for a, b, x, y in zip(times, times[1:], values, values[1:]))
    return (total / (times[-1] - times[0])) ** 0.5


def simulate_pwm(board, report):
    report.section("PWM port, with the pixels also lit")
    for hertz, amps, pixels in PWM_LOADS:
        corners = list(product((0.1, 0.25, 0.5, 0.75, 0.9), ("0.5u", "2u")))
        vectors = ["time", "v(rail)", "i(Vbulk1)", "i(Vbulk3)"]
        results = run_all([(pwm_circuit(board, SUPPLY_MIN, amps, duty, hertz, cable, pixels), vectors)
                           for duty, cable in corners])
        ripple = max(rms(r["time"], r[name]) for r in results for name in vectors[2:])
        limit = min(ripple_limit(board.model(ref, models.BULK_CAPACITORS), hertz) for ref in ("C1", "C3"))
        low, high = min(min(r["v(rail)"]) for r in results), max(max(r["v(rail)"]) for r in results)
        report.check(f"{hertz} Hz, {amps} A light, {pixels} A of pixels",
                     low > RAIL_MIN and high < RAIL_MAX and ripple < limit,
                     f"5 V rail from {low:.2f} to {high:.2f} V on a {SUPPLY_MIN} V supply, "
                     f"C1 and C3 carry {ripple * 1e3:.0f} mA of ripple each (limit {limit * 1e3:.0f})")


# --- Pixel data ----------------------------------------------------------------------------------

def data_circuit(volts, output_ohms, series, load_pf, cable_ohms, metres, pulse_ns):
    """The buffer drives one pulse through the series resistor and the cable into the first pixel."""
    delay = 5e-9  # seconds a metre
    return "\n".join([
        "pixel data", f"Vdata a 0 PULSE(0 {volts} 50n 3n 3n {pulse_ns - 3}n 3000n)",
        f"Rout a y {output_ohms}", f"Rseries y port {series}", "Ocable port 0 din 0 CABLE",
        f".model CABLE LTRA(R=0.35 L={cable_ohms * delay} G=0 C={delay / cable_ohms} LEN={metres})",
        f"Cin din 0 {load_pf}p", f".tran 0.2n {pulse_ns + 700}n 0 0.2n", ".end"])


def width_above(result, volts, *, unbroken):
    """How long the input is above volts: the longest unbroken stretch, or first to last."""
    above = [t for t, v in zip(result["time"], result["v(din)"]) if v > volts]
    if not unbroken:
        return (above[-1] - above[0]) * 1e9 if above else 0
    best, start, last = 0, None, None
    for t, v in zip(result["time"], result["v(din)"]):
        if v > volts:
            start = t if start is None else start
            best = max(best, t - start)
        else:
            start = None
    return best * 1e9


def simulate_data(board, report):
    report.section("Pixel data, at the first pixel's input")
    ports = {port: board.value(ref) for port, ref in enumerate(("R6", "R7", "R8"), 1)}
    outputs = board.model("U1", models.BUFFERS)["output_ohms"]
    pulses = {"0": (300, 150, 450), "1": (600, 450, 750)}  # ns sent, and what an SK6812 accepts
    corners = list(product(outputs, (5, 40), (80, 130), (5.0, 4.43)))
    for series in sorted(set(ports.values())):
        names = ", ".join(str(p) for p, v in ports.items() if v == series)
        for bit, (sent, low, high) in pulses.items():
            results = run_all([(data_circuit(volts, out, series, load, cable, 0.81, sent), ["time", "v(din)"])
                               for out, load, cable, volts in corners])
            # 3.4 V is surely a high and 1.6 V surely a low, so the real width is between these two.
            shortest = min(width_above(r, 3.4, unbroken=True) for r in results)
            longest = max(width_above(r, 1.6, unbroken=False) for r in results)
            over = max(max(r["v(din)"]) - corner[3] for r, corner in zip(results, corners))
            under = min(min(r["v(din)"]) for r in results)
            report.check(f"port {names}, {series} ohm, a {bit}",
                         low <= shortest and longest <= high and over <= 0.5 and under >= -0.5,
                         f"{sent} ns sent, {shortest:.0f} to {longest:.0f} ns arrives ({low} to {high} accepted), "
                         f"overshoot {max(over, 0):.2f} V")


# --- Indicator -----------------------------------------------------------------------------------

def led_circuit(pin_volts, pin_ohms, series, led, extra_volts, shorted):
    load = "Rshort k 0 1m" if shorted else f"D3 k 0 LED\n.model LED {led['model']}"
    return "\n".join(["indicator", f"Vpin p 0 {pin_volts}", f"Rpin p a {pin_ohms}", f"Rseries a b {series}",
                      f"Vled b k {extra_volts}", load, ".op", ".end"])


def simulate_led(board, report):
    report.section("Indicator LED")
    # Pin voltage and output resistance are estimates around a 3.3 V Pico pin.
    corners = {"typical": (3.3, 50, 0), "brightest": (3.4, 30, -0.1), "dimmest": (3.2, 90, None)}
    for colour, ref in (("red", "R10"), ("green", "R11")):
        led, series = board.model("D3", models.LEDS)[colour], board.value(ref)
        jobs = [(led_circuit(v, r, series, led, led["extra_volts_at_worst"] if e is None else e, False), ["i(Vled)"])
                for v, r, e in corners.values()]
        jobs.append((led_circuit(3.4, 30, series, led, 0, True), ["i(Vled)", "v(a)", "v(b)"]))
        *lit, short = run_all(jobs)
        amps = dict(zip(corners, (r["i(Vled)"][0] * 1e3 for r in lit)))
        report.check(colour, amps["dimmest"] > 1 and amps["brightest"] < 4,
                     f"{amps['typical']:.1f} mA, from {amps['dimmest']:.1f} to {amps['brightest']:.1f} (1 to 4 wanted)")
        watts = (short["v(a)"][0] - short["v(b)"][0]) * short["i(Vled)"][0]
        report.check(f"{colour}, LED shorted", short["i(Vled)"][0] < 12e-3 and watts < 0.25,
                     f"{short['i(Vled)'][0] * 1e3:.1f} mA from the pin, {watts * 1e3:.0f} mW in the resistor")


def main():
    schematic = Path(sys.argv[1]) if len(sys.argv) > 1 else SCHEMATIC
    report = Report()
    try:
        board = Drawing(schematic)
        board.require_connected(CONNECTIONS)
        print(f"{schematic.name}: the parts and connections match what the simulations assume")
        simulate_power(board, report)
        simulate_pwm(board, report)
        simulate_data(board, report)
        simulate_led(board, report)
    except (DrawingError, SimulationError) as problem:
        print(f"can't simulate: {problem}", file=sys.stderr)
        return 2
    print(f"\n{f'{report.failed} checks failed' if report.failed else 'every check passed'}")
    return 1 if report.failed else 0


if __name__ == "__main__":
    sys.exit(main())
