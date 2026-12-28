import re, xml.etree.ElementTree as ET
S='/private/tmp/claude-501/s/434357716380/scratchpad'
md=open('/Users/acondon/dev/github.com/andycondon/iot/.worktrees/pixel-hub-schematic/devices/pixel-hub/schematic-spike/README.md').read()
sec=md.split('### Nets')[1].split('Pico pins not listed')[0]
want={}
for line in sec.splitlines():
    c=[x.strip() for x in line.split('|')]
    if len(c)<4 or c[1] in ('Net','---'): continue
    nodes=set()
    txt=re.sub(r'\([^)]*\)','',c[2])
    for ref,pins in re.findall(r'\b([A-Z]+\d+)\.((?:\d+)(?:, [A-Z]+\d+\.\d+)*)',c[2] if False else txt):
        pass
    for ref,pin in re.findall(r'\b([A-Z]\d+)\.(\d+)',txt): nodes.add((ref,pin))
    want[c[1]]=nodes
x=ET.parse(S+'/net.xml')
got={}; unconn=[]
for n in x.iter('net'):
    name=n.get('name').lstrip('/'); nodes={(m.get('ref'),m.get('pin')) for m in n.findall('node')}
    if name.startswith('unconnected-'): unconn+=sorted(nodes)
    else: got[name]=nodes
diff=0
# Pico's other ground pins are the module's own and not listed in the README
extra_ok={('A1',p) for p in ('8','13','18','23','28')}
for name in sorted(set(want)|set(got)):
    w=want.get(name,set()); g=got.get(name,set())
    if name=='GND': print('GND extra Pico ground pins:',sorted(g&extra_ok)); g=g-extra_ok
    if w!=g: diff+=1; print('DIFF',name,'missing',sorted(w-g),'extra',sorted(g-w))
print(f'nets README={len(want)} schematic={len(got)} nodes README={sum(map(len,want.values()))} differences={diff}')
print('unconnected pins:',len(unconn),sorted({r for r,p in unconn}))
listed={('J1','3')}
print('J1.3 unconnected:',('J1','3') in unconn)
