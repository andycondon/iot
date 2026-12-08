"""Pixel hub test circuit in SKiDL. Usage: python hub.py <clean|faults|incomplete|moved> <outdir>"""
import os, sys, re
SS = "/Applications/KiCad/KiCad.app/Contents/SharedSupport"
for k in ("KICAD_SYMBOL_DIR", "KICAD10_SYMBOL_DIR", "KICAD9_SYMBOL_DIR", "KICAD8_SYMBOL_DIR"):
    os.environ[k] = SS + "/symbols"
os.environ["KICAD_FOOTPRINT_DIR"] = SS + "/footprints"
HERE = os.path.dirname(os.path.abspath(__file__))
variant, outdir = sys.argv[1], sys.argv[2]
os.makedirs(outdir, exist_ok=True); os.chdir(outdir)
import random; random.seed(int(os.environ.get("SEED", "1")))  # placement/routing is stochastic
from skidl import *

R = lambda ref, val, fp="Resistor_SMD:R_0805_2012Metric": Part("Device", "R", ref=ref, value=val, footprint=fp)
C = lambda ref, val, fp, sym="C": Part("Device", sym, ref=ref, value=val, footprint=fp)
HDR3 = lambda ref: Part("Connector_Generic", "Conn_01x03", ref=ref, footprint="Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical")

# Q1: no 8-pin P-MOSFET symbol (3 S, G, 4 D) exists in KiCad's libs: define inline from the README's pin list.
def fds6679az():
    return Part(os.path.join(HERE, "lib/pixel_hub.kicad_sym"), "FDS6679AZ", ref="Q1", tool=KICAD10)

U1_FP = "Package_TO_SOT_SMD:SOT-23-5" if variant == "faults" else "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm"

gnd, v5 = Net("GND"), Net("+5V")
a1 = Part("MCU_Module", "RaspberryPi_Pico_W", ref="A1", footprint="Module:RaspberryPi_Pico_Common_THT")
u1 = Part("74xx", "74AHCT125", ref="U1", footprint=U1_FP)
c2 = C("C2", "0.1uF", "Capacitor_SMD:C_0805_2012Metric")
r2, r6 = R("R2", "10k"), R("R6", "330")
j2 = HDR3("J2")
n_in, n_y, n_data = Net("PORT1_IN"), Net("PORT1_Y"), Net("PORT1_DATA")

gp_pin = "6" if variant == "moved" else "1"   # GP4 vs GP0
a1[gp_pin] += n_in; u1["2"] += n_in; r2[1] += n_in; r2[2] += gnd
u1["3"] += n_y; r6[1] += n_y; r6[2] += n_data; j2["1"] += n_data
j2["2"] += v5; j2["3"] += gnd
F = variant == "faults"
if not F: u1["14"] += v5   # fault 1
u1["7"] += gnd; c2[1] += v5; c2[2] += gnd
u1["1"] += gnd

if variant != "incomplete":
    a1["3"] += gnd; a1["38"] += gnd
    u1["4"] += gnd; u1["10"] += gnd
    if not F: u1["13"] += gnd   # fault 2
    j1 = Part("Connector", "Barrel_Jack_Switch", ref="J1", footprint="Connector_BarrelJack:BarrelJack_Wuerth_6941xx301002")  # no RAPC722X footprint in KiCad libs
    f1 = Part("Device", "Fuse", ref="F1", value="5A", footprint="Fuse:Fuseholder_Cylinder-5x20mm_Schurter_0031_8201_Horizontal_Open")
    q1 = fds6679az()
    r1 = R("R1", "100k"); d1 = Part("Device", "D_TVS", ref="D1", value="SMBJ5.0A", footprint="Diode_SMD:D_SMB")
    c1 = C("C1", "1000uF", "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm", "C_Polarized")
    d2 = Part("Device", "D_Schottky", ref="D2", value="1N5819", footprint="Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal")
    vin, vfused, gate, vsys = Net("VIN"), Net("VFUSED"), Net("GATE"), Net("VSYS")
    j1[1] += vin; f1[1] += vin; f1[2] += vfused
    for p in (5, 6, 7, 8): q1[p] += vfused
    for p in (1, 2, 3): q1[p] += v5
    q1[4] += gate; r1[1] += gate; r1[2] += gnd; j1[2] += gnd
    d1[1] += v5; d1[2] += gnd          # TVS: lib pins A1/A2, README K/A
    c1[1] += v5; c1[2] += gnd
    d2[2] += v5; d2[1] += vsys; a1["39"] += vsys
    for i, (gp, ur) in enumerate([(None, None), ("2", "5"), ("4", "9"), ("5", "12")], 1):
        if i == 1: continue
        rp = R(f"R{i+1}", "10k"); rs = R(f"R{i+5}", "330"); jp = HDR3(f"J{i+1}")
        nin, ny, nd = Net(f"PORT{i}_IN"), Net(f"PORT{i}_Y"), Net(f"PORT{i}_DATA")
        if not (variant == "faults" and i == 2): a1[gp] += nin   # fault 3: GP1 off PORT2_IN
        u1[ur] += nin; rp[1] += nin; rp[2] += gnd
        yp = {2: "6", 3: "8", 4: "11"}[i]
        u1[yp] += ny; rs[1] += ny; rs[2] += nd; jp["1"] += nd; jp["2"] += v5; jp["3"] += gnd
    j6 = Part("Connector_Generic", "Conn_01x02", ref="J6", footprint="Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical")
    d3 = Part("Device", "LED", ref="D3", footprint="LED_SMD:LED_0805_2012Metric"); r10 = R("R10", "330")
    btn, led_drive, led_a = Net("BTN"), Net("LED_DRIVE"), Net("LED_A")
    a1["20"] += btn; j6[1] += btn; j6[2] += gnd
    a1["21"] += led_drive; r10[1] += led_drive; r10[2] += led_a; d3[2] += led_a; d3[1] += gnd


for p in default_circuit.parts: p.tag = p.ref   # stable tags so regenerated output is reproducible
# --- explicit "not connected" declarations (the README says these Pico pins and J1.3 are deliberately open)
for p in a1.pins:
    if not p.nets: p += NC
if variant != "incomplete": j1[3] += NC
for n in (gnd, v5): n.drive = POWER          # sources are off-board (jack, Pico VBUS); tell the ERC
if variant != "incomplete": vsys.drive = POWER

# --- a few lines on top of SKiDL's ERC: checks it does not have
PART_RECORD = "/Users/acondon/dev/github.com/andycondon/ai-workspace/graph/part/part_1035qe.md"
rec = open(PART_RECORD).read()
rec_pins = dict(re.findall(r"^\| (\d+) \| (\w+) \|", rec.split("## Package and pinout")[1], re.M))
rec_pkgs = {"SOIC": "D", "SSOP": "DB", "TVSOP": "DGV", "DIP": "N", "SO": "NS", "TSSOP": "PW", "VQFN": "RGY", "WQFN": "BQA"}
for p in u1.pins: p.name = rec_pins.get(p.num, p.name)   # pin names come from the part record, not KiCad's symbol (which has none for the gates)
RECORDS = {"U1": "part_1035qe", "J1": "part_53jsha", "A1": "part_nr1jjd"}   # refs that have a part record in the graph
def extra_checks():
    out = []
    for part in default_circuit.parts:
        if part.ref not in RECORDS: out.append(f"NO_PART_RECORD {part.ref} ({part.name}): no part record, pins not checked against data")
    # footprint vs record packages: package family from footprint name, 14 pins
    fp = u1.footprint
    ok = re.search(r"(SOIC|SSOP|TVSOP|DIP|SO|TSSOP|VQFN|WQFN)-14", fp)
    out.append(f"FOOTPRINT_MISMATCH U1: {fp} is not a 14-pin package in part_1035qe" if not ok else None)
    # pin set vs record
    lib = {p.num for p in u1.pins}
    if lib != set(rec_pins): out.append(f"PIN_SET U1: symbol {sorted(lib)} vs record {sorted(rec_pins)}")
    # nets: load with no driver
    for net in default_circuit.get_nets():
        if net.name in ("NC",) or net.drive == POWER: continue
        f = [p.func for p in net.pins]
        P = Pin.types
        has_drv = any(x in (P.OUTPUT, P.TRISTATE, P.BIDIR, P.PWROUT) for x in f)
        has_load = any(x in (P.INPUT, P.PWRIN) for x in f)
        if has_load and not has_drv:
            out.append(f"NO_DRIVER net {net.name}: " + ", ".join(f"{p.part.ref}.{p.num}" for p in net.pins))
    # decoupling: each PWRIN pin named VCC needs a cap from its net to the GND net of the same part
    for part in default_circuit.parts:
        for p in part.pins:
            if p.name == "VCC" and p.nets:
                caps = [q.part.ref for q in p.nets[0].pins if q.part.ref.startswith("C")]
                if not caps: out.append(f"NO_DECOUPLING {part.ref}.{p.num} VCC net {p.nets[0].name} has no capacitor")
    return [o for o in out if o]
for line in extra_checks(): print("EXTRA", line)

ERC()   # SKiDL's own ERC: writes hub.erc and prints
generate_netlist(file_=f"hub_{variant}.net")
if "--sch" in sys.argv:
    generate_schematic(filepath=".", top_name=f"hub_{variant}", title=f"hub {variant}")
