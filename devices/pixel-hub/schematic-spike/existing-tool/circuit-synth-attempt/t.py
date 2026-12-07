import os
from circuit_synth import *
@circuit(name="inc")
def inc():
    v5, gnd, nin = Net("+5V"), Net("GND"), Net("PORT1_IN")
    u1 = Component(symbol="74xx:74AHCT125", ref="U1", footprint="Package_SO:SOIC-14_3.9x8.7mm_P1.27mm")
    c2 = Component(symbol="Device:C", ref="C2", value="0.1uF", footprint="Capacitor_SMD:C_0805_2012Metric")
    r2 = Component(symbol="Device:R", ref="R2", value="10k", footprint="Resistor_SMD:R_0805_2012Metric")
    u1[14] += v5; u1[7] += gnd; c2[1] += v5; c2[2] += gnd; u1[2] += nin; r2[1] += nin; r2[2] += gnd
c = inc()
c.generate_kicad_project("inc_proj")
