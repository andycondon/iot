import sys, uuid, math, json
sys.path.insert(0,'/private/tmp/claude-501/s/434357716380/scratchpad')
import sx
OUT='/Users/acondon/dev/github.com/andycondon/iot/.worktrees/pixel-hub-schematic/devices/pixel-hub/schematic'
G=1.27
def mm(g): return f'{round(g*G,4):g}'
NS=uuid.UUID('5d1f0e0a-7a55-4c2e-9a51-000000000000')
def U(k): return str(uuid.uuid5(NS,k))
ROOT=U('root')
def q(s): return '"'+s.replace('\\','\\\\').replace('"','\\"').replace('\n','\\n')+'"'
libs={}; items=[]; pinpts={}; wires=[]; ncs=[]
def eff(size=1.27,just=None,hide=False,bold=False):
    s=f'(effects (font (size {size} {size}){" (bold yes)" if bold else ""})'
    if just: s+=f' (justify {just})'
    if hide: s+=' (hide yes)'
    return s+')'
def prop(n,v,x,y,a=0,hide=False,just=None):
    return f'\t\t(property {q(n)} {q(v)} (at {mm(x)} {mm(y)} {a}) {eff(just=just,hide=hide)})\n'
def pinpos(lid,num,ox,oy,ang):
    u,lx,ly,*_=sx.pins(libs[lid])[num]
    lx/=G; ly/=G
    t=math.radians(ang)
    rx=lx*math.cos(t)-ly*math.sin(t); ry=lx*math.sin(t)+ly*math.cos(t)
    X,Y=ox+rx,oy-ry
    assert abs(X-round(X))<1e-6 and abs(Y-round(Y))<1e-6,(lid,num,X,Y)
    return (round(X),round(Y))
pwrn=[0]; flgn=[0]
def sym(lid,ref,val,ox,oy,ang=0,unit=1,fp='',rpos=None,vpos=None,extra=None,power=False):
    if lid not in libs: libs[lid]=sx.symbol(lid)
    P=sx.pins(libs[lid])
    mine={n:pinpos(lid,n,ox,oy,ang) for n,p in P.items() if p[0] in (unit,0)}
    for n,pt in mine.items():
        pinpts[(ref,n)]=pt
    fa=90 if ang in (90,270) else 0
    k=f'{ref}.{unit}'
    s=f'\t(symbol (lib_id {q(lid)}) (at {mm(ox)} {mm(oy)} {ang}) (unit {unit}) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{U(k)}")\n'
    rx,ry=rpos or (ox,oy-3); vx,vy=vpos or (ox,oy+3)
    s+=prop('Reference',ref,rx,ry,fa,hide=power)
    s+=prop('Value',val,vx,vy,0 if power else fa)
    s+=prop('Footprint',fp,ox,oy,0,True)
    ex=dict(extra or {})
    for n in ('Datasheet','Description'):
        if n in ex or not power: 
            if n in ex: s+=prop(n,ex.pop(n),ox,oy,0,True)
    for n,v in ex.items(): s+=prop(n,v,ox,oy,0,True)
    for n in mine: s+=f'\t\t(pin {q(n)} (uuid "{U(k+"."+n)}"))\n'
    s+=f'\t\t(instances (project "pixel-hub" (path "/{ROOT}" (reference {q(ref)}) (unit {unit})))))\n'
    items.append(s)
    return mine
def power(kind,x,y,ang=0):
    pwrn[0]+=1
    if kind=='GND': vp={0:(x,y+4)}[ang]
    else: vp={0:(x,y-3),90:(x-4,y),270:(x+4,y)}[ang]
    sym('power:'+kind,f'#PWR{pwrn[0]:02d}',kind,x,y,ang,vpos=vp,power=True)
def flag(x,y,ang=0):
    flgn[0]+=1
    sym('power:PWR_FLAG',f'#FLG{flgn[0]:02d}','PWR_FLAG',x,y,ang,vpos=(x,y-4),power=True)
def W(*pts):
    for a,b in zip(pts,pts[1:]):
        assert a[0]==b[0] or a[1]==b[1],(a,b)
        wires.append((a,b))
def label(name,x,y,just='left',kind='label',shape=None):
    ang=0 if just=='left' else 180
    k=f'L.{name}.{x}.{y}'
    if kind=='global':
        items.append(f'\t(global_label {q(name)} (shape {shape}) (at {mm(x)} {mm(y)} {ang}) {eff(just=just)} (uuid "{U(k)}")\n\t\t(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {mm(x)} {mm(y)} 0) {eff(hide=True)}))\n')
    else:
        items.append(f'\t(label {q(name)} (at {mm(x)} {mm(y)} {ang}) {eff(just=just+" bottom")} (uuid "{U(k)}"))\n')
def glob(name,x,y,just,shape): label(name,x,y,just,'global',shape)
def nc(pt): ncs.append(pt); items.append(f'\t(no_connect (at {mm(pt[0])} {mm(pt[1])}) (uuid "{U("nc.%d.%d"%pt)}"))\n')
def text(t,x,y,size=1.27,bold=False):
    items.append(f'\t(text {q(t)} (exclude_from_sim no) (at {mm(x)} {mm(y)} 0) {eff(size,"left bottom",bold=bold)} (uuid "{U("T."+t)}"))\n')
def region(title,x0,y0,x1,y1):
    items.append(f'\t(rectangle (start {mm(x0)} {mm(y0)}) (end {mm(x1)} {mm(y1)}) (stroke (width 0) (type dash)) (fill (type none)) (uuid "{U("R."+title)}"))\n')
    text(title,x0+2,y0+5,2.54,True)

R='Resistor_SMD:R_0805_2012Metric'
def part(mpn=None,desc=None,**kw):
    d={}
    if mpn: d['MPN']=mpn
    if desc: d['Description']=desc
    d.update(kw); return d
def vres(ref,val,x,y):   # vertical, pins (x,y-3) (x,y+3)
    sym('Device:R',ref,val,x,y,0,fp=R,rpos=(x+4,y-1),vpos=(x+4,y+1))
def hres(ref,val,x,y):   # horizontal, pin1 left
    sym('Device:R',ref,val,x,y,90,fp=R,rpos=(x,y-4),vpos=(x,y-2))

# ---------------- Power input and protection
region('Power input and protection',10,12,104,86)
RY=50
sym('Connector:Barrel_Jack_Switch','J1','5V in, 5.5x2.1 center +',20,52,0,fp='Connector_BarrelJack:BarrelJack_Horizontal',rpos=(20,43),vpos=(23,45),extra=part('RAPC722X','Switchcraft RAPC722X barrel jack, center positive'))
sym('Device:Fuse','F1','5A time-lag',42,RY,90,fp='Fuse:Fuseholder_Cylinder-5x20mm_Schurter_0031_8201_Horizontal_Open',rpos=(42,RY-4),vpos=(42,RY+3),extra=part('0218005','Littelfuse 0218005 5x20 mm fuse in a Littelfuse 656 holder',Holder_MPN='65600001009'))
sym('Transistor_FET:IRF7404','Q1','FDS6679AZ',58,52,90,fp='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',rpos=(58,42),vpos=(58,44),extra=part('FDS6679AZ','onsemi P-channel MOSFET, SO-8, reverse-polarity protection',Datasheet='~'))
W((26,RY),(39,RY)); label('VIN',29,RY)
W((45,RY),(54,RY)); label('VFUSED',45,RY)
W((26,54),(30,54),(30,58)); power('GND',30,58); nc((26,52))
W((58,56),(58,60)); label('GATE',58,59)
vres('R1','100k',58,63); power('GND',58,66)
W((62,RY),(68,RY),(76,RY),(88,RY),(96,RY))
flag(68,RY)
sym('Diode:SMAJ5.0A','D1','SMBJ5.0A',76,58,270,fp='Diode_SMD:D_SMB',rpos=(82,57),vpos=(82,59),extra=part('SMBJ5.0A','Littelfuse 600 W unidirectional TVS, SMB; pin 1 cathode',Datasheet='~'))
W((76,RY),(76,55)); W((76,61),(76,64)); power('GND',76,64)
sym('Device:C_Polarized','C1','1000uF 16V',88,58,0,fp='Capacitor_THT:CP_Radial_D10.0mm_P5.00mm',rpos=(95,57),vpos=(95,59),extra=part('ESY108M016AH4'))
W((88,RY),(88,55)); W((88,61),(88,64)); power('GND',88,64)
power('+5V',96,RY)

# ---------------- Pico and VSYS diode
region('Pico and VSYS diode',108,12,184,136)
PX,PY=148,90
pico=sym('MCU_Module:RaspberryPi_Pico_W','A1','Raspberry Pi Pico 2 W',PX,PY,0,fp='Module:RaspberryPi_Pico_Common_THT',rpos=(PX+12,PY+27),vpos=(PX+12,PY+29),extra=part('Raspberry Pi Pico 2 W','Pico 2 W on female headers (KiCad Pico W symbol, same pinout)',Datasheet='~'))
sym('Device:D_Schottky','D2','1N5819',134,52,180,fp='Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal',rpos=(134,48),vpos=(134,55),extra=part('1N5819'))
W((126,52),(131,52)); W((126,52),(126,48)); power('+5V',126,48)
W((137,52),(141,52),(144,52),(144,60)); label('VSYS',144,58)
flag(141,52)
power('GND',PX,PY+28)
used={}
for i,pin in enumerate(['1','2','4','5']):
    x,y=pico[pin]; W((x,y),(x-4,y)); glob(f'PORT{i+1}_IN',x-4,y,'right','output')
x,y=pico['20']; W((x,y),(x-4,y)); glob('BTN',x-4,y,'right','input')
x,y=pico['21']; W((x,y),(x+4,y)); glob('LED_DRIVE',x+4,y,'left','output')
usedp={'1','2','4','5','20','21','39','3','8','13','18','23','28','38'}
done=set()
for n,pt in pico.items():
    if n not in usedp and pt not in done: nc(pt); done.add(pt)

# ---------------- Level shifting and ports
region('Level shifting',188,12,256,172)
region('Pixel ports',260,12,320,144)
BUF='74xx:74AHCT125'; SO14='Package_SO:SOIC-14_3.9x8.7mm_P1.27mm'
ux=extra=part('SN74AHCT125DR','Quad bus buffer, TTL inputs, SOIC-14 (D)',Datasheet='https://www.ti.com/lit/ds/symlink/sn74ahct125.pdf')
pinmap=[('2','3','1'),('5','6','4'),('9','8','10'),('12','11','13')]
for i,(a,yp,oe) in enumerate(pinmap):
    y=30+28*i; n=i+1
    m=sym(BUF,'U1','SN74AHCT125',228,y,0,unit=n,fp=SO14,rpos=(233,y-4),vpos=(237,y+4),extra=ux)
    glob(f'PORT{n}_IN',198,y,'right','input')
    W((198,y),(210,y),m[a])
    W((210,y),(210,y+2)); vres(f'R{n+1}','10k',210,y+5); power('GND',210,y+8)
    W(m[oe],(228,y+8)); power('GND',228,y+8)
    W(m[yp],(244,y)); glob(f'PORT{n}_Y',244,y,'left','output')
    # port
    glob(f'PORT{n}_Y',272,y,'right','input')
    W((272,y),(277,y)); hres(f'R{n+5}','330',280,y)
    W((283,y),(306,y)); label(f'PORT{n}_DATA',285,y)
    sym('Connector_Generic:Conn_01x03',f'J{n+1}',f'Port {n}',310,y+2,0,fp='Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical',rpos=(315,y+1),vpos=(315,y+3))
    W((306,y+2),(297,y+2)); power('+5V',297,y+2,90)
    W((306,y+4),(302,y+4),(302,y+7)); power('GND',302,y+7)
    text('Header pins: 1 DATA, 2 5V, 3 GND',282,y-9) if i==0 else None
# power unit and decoupling
m=sym(BUF,'U1','SN74AHCT125',232,150,0,unit=5,fp=SO14,rpos=(244,149),vpos=(244,151),extra=ux)
sym('Device:C','C2','0.1uF',212,150,0,fp='Capacitor_SMD:C_0805_2012Metric',rpos=(217,149),vpos=(217,151))
W((212,147),(212,138),(222,138),(232,138),m['14']); W((222,138),(222,136)); power('+5V',222,136)
W((212,153),(212,162),(222,162),(232,162),m['7']); W((222,162),(222,164)); power('GND',222,164)
text('U1 supply; C2 beside U1',191,170)
text('First board populates two ports\n(ports 1 and 2 assumed).',264,132)
text('R2-R5 (10k) and R6-R9 (330) are\nplaceholder values.',264,140)

# ---------------- Button and indicator
region('Button and indicator',10,156,150,196)
glob('BTN',24,176,'right','output')
W((24,176),(44,176))
sym('Connector_Generic:Conn_01x02','J6','Button (off-board)',48,176,0,fp='Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical',rpos=(52,173),vpos=(56,180))
W((44,178),(40,178),(40,182)); power('GND',40,182)
glob('LED_DRIVE',86,176,'right','input')
W((86,176),(95,176)); hres('R10','330',98,176)
W((101,176),(118,176),(118,177)); label('LED_A',104,176)
sym('Device:LED','D3','Indicator',118,180,90,fp='LED_SMD:LED_0805_2012Metric',rpos=(124,179),vpos=(124,181))
power('GND',118,183)
text('BTN uses the Pico internal pull-up. R10 (330) is a placeholder value.',12,193)

# ---------------- checks, junctions, write
pts={}
for a,b in wires:
    for p in (a,b): pts[p]=pts.get(p,0)+1
allp=set(pts)|set(pinpts.values())
for a,b in wires:
    assert a!=b,('zero',a)
    for p in allp:
        if p not in (a,b) and min(a[0],b[0])<=p[0]<=max(a[0],b[0]) and min(a[1],b[1])<=p[1]<=max(a[1],b[1]):
            print('WARNING point inside wire',p,a,b)
pc={}
for p in set(pinpts.values()): pc[p]=1   # stacked pins count once
for p,n in pts.items():
    if n+pc.get(p,0)>=3: items.append(f'\t(junction (at {mm(p[0])} {mm(p[1])}) (diameter 0) (color 0 0 0 0) (uuid "{U("J.%d.%d"%p)}"))\n')
for a,b in wires:
    items.append(f'\t(wire (pts (xy {mm(a[0])} {mm(a[1])}) (xy {mm(b[0])} {mm(b[1])})) (stroke (width 0) (type default)) (uuid "{U("W.%d.%d.%d.%d"%(a+b))}"))\n')
ls=''.join('\t\t'+sx.dump(s if s[1].startswith('"') else s,2)+'\n' for s in libs.values())
out=f'''(kicad_sch
\t(version 20260306)
\t(generator "eeschema")
\t(generator_version "10.0")
\t(uuid "{ROOT}")
\t(paper "A3")
\t(title_block (title "Pixel hub") (date "2026-12-21") (rev "A draft"))
\t(lib_symbols
{ls}\t)
{''.join(items)}\t(sheet_instances (path "/" (page "1")))
\t(embedded_fonts no)
)
'''
open(OUT+'/pixel-hub.kicad_sch','w').write(out)
open(OUT+'/pixel-hub.kicad_pro','w').write(json.dumps({"meta":{"filename":"pixel-hub.kicad_pro","version":3},"schematic":{"legacy_lib_dir":"","legacy_lib_list":[]},"sheets":[],"text_variables":{}},indent=2)+'\n')
