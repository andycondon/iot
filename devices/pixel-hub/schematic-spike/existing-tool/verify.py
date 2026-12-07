"""Compare nets in a kicad-cli netlist (kicadsexpr) against the README's net table. Usage: verify.py k.net [moved|incomplete]"""
import re, sys
txt = open(sys.argv[1]).read()
nets = {}
for blk in txt.split("(nets", 1)[1].split("\n\t\t(net\n")[1:]:
    name = re.search(r'\(name "([^"]*)"\)', blk).group(1).lstrip("/")
    nets[name] = sorted(f"{r}.{p}" for r, p in re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"\)', blk) if not r.startswith("#"))
exp = {
 "VIN": "J1.1 F1.1", "VFUSED": "F1.2 Q1.5 Q1.6 Q1.7 Q1.8", "GATE": "Q1.4 R1.1", "VSYS": "D2.1 A1.39",
 "+5V": "Q1.1 Q1.2 Q1.3 D1.1 C1.1 D2.2 U1.14 C2.1 J2.2 J3.2 J4.2 J5.2",
 "GND": "J1.2 R1.2 D1.2 C1.2 U1.7 C2.2 U1.1 U1.4 U1.10 U1.13 A1.3 A1.38 R2.2 R3.2 R4.2 R5.2 J2.3 J3.3 J4.3 J5.3 J6.2 D3.1",
 "PORT1_IN": "A1.1 U1.2 R2.1", "PORT2_IN": "A1.2 U1.5 R3.1", "PORT3_IN": "A1.4 U1.9 R4.1", "PORT4_IN": "A1.5 U1.12 R5.1",
 "PORT1_Y": "U1.3 R6.1", "PORT2_Y": "U1.6 R7.1", "PORT3_Y": "U1.8 R8.1", "PORT4_Y": "U1.11 R9.1",
 "PORT1_DATA": "R6.2 J2.1", "PORT2_DATA": "R7.2 J3.1", "PORT3_DATA": "R8.2 J4.1", "PORT4_DATA": "R9.2 J5.1",
 "BTN": "A1.20 J6.1", "LED_DRIVE": "A1.21 R10.1", "LED_A": "R10.2 D3.2"}
exp = {k: sorted(v.split()) for k, v in exp.items()}
if len(sys.argv) > 2 and sys.argv[2] == "moved": exp["PORT1_IN"] = ["A1.6", "R2.1", "U1.2"]
if len(sys.argv) > 2 and sys.argv[2] == "incomplete":
    keep = {"A1", "U1", "C2", "R2", "R6", "J2"}
    exp = {k: [x for x in v if x.split(".")[0] in keep] for k, v in exp.items() if k in ("+5V", "GND", "PORT1_IN", "PORT1_Y", "PORT1_DATA")}
    exp["GND"] = [x for x in exp["GND"] if x in ("U1.7", "U1.1", "C2.2", "J2.3", "A1.3", "A1.38", "R2.2")]
    exp["+5V"] = [x for x in exp["+5V"] if x in ("U1.14", "C2.1", "J2.2")]
# compare connectivity (sets of pins), not names: skidl's .kicad_sch writer loses most net names
SKIP = {"A1.8", "A1.13", "A1.18", "A1.23", "A1.28"}  # Pico's other GND pins, joined to GND inside the KiCad symbol
got_sets = {frozenset(x for x in v if x not in SKIP): k for k, v in nets.items() if len(v) > 1}
bad = 0
for k, v in exp.items():
    g = got_sets.get(frozenset(v))
    print(("OK   " if g else "DIFF ") + k, "->", g if g else "no net with exactly " + str(v))
    bad += not g
print("name kept:", [k for k, v in exp.items() if nets.get(k) and frozenset(nets[k]) - SKIP == frozenset(v)])
print("expected nets:", len(exp), "not found:", bad)
exp_sets = {frozenset(v) for v in exp.values()}
print("netlist multi-pin nets not in expected:", [(k, v) for k, v in nets.items() if len(v) > 1 and frozenset(x for x in v if x not in SKIP) not in exp_sets])
