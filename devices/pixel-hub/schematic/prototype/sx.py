import re
LIB='/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols'
def parse(t):
    toks=re.findall(r'"(?:\\.|[^"\\])*"|\(|\)|[^\s()"]+',t)
    st=[[]]
    for k in toks:
        if k=='(': st.append([])
        elif k==')': x=st.pop(); st[-1].append(x)
        else: st[-1].append(k)
    return st[0][0]
def dump(n,d=0):
    if not isinstance(n,list): return n
    if all(not isinstance(x,list) for x in n): return '('+' '.join(n)+')'
    head=[]; i=0
    while i<len(n) and not isinstance(n[i],list): head.append(n[i]); i+=1
    out='('+' '.join(head)
    for x in n[i:]:
        out+='\n'+'\t'*(d+1)+(dump(x,d+1) if isinstance(x,list) else x)
    return out+'\n'+'\t'*d+')'
_c={}
def lib(name):
    if name not in _c:
        t=parse(open(f'{LIB}/{name}.kicad_sym').read())
        _c[name]={x[1].strip('"'):x for x in t if isinstance(x,list) and x[0]=='symbol'}
    return _c[name]
def symbol(lid):
    ln,sn=lid.split(':')
    s=lib(ln)[sn]
    ext=[x for x in s if isinstance(x,list) and x[0]=='extends']
    if ext:
        pn=ext[0][1].strip('"'); base=symbol(f'{ln}:{pn}')
        props={x[1]:x for x in s if isinstance(x,list) and x[0]=='property'}
        out=['symbol',f'"{lid}"']
        for x in base[2:]:
            if isinstance(x,list) and x[0]=='property': out.append(props.pop(x[1],x))
            elif isinstance(x,list) and x[0]=='symbol':
                out.append(['symbol','"'+x[1].strip('"').replace(pn,sn,1)+'"']+x[2:])
            else: out.append(x)
        out+=list(props.values())
        return out
    return ['symbol',f'"{lid}"']+s[2:]
def pins(sym):
    """{number:(unit,x,y,angle,type,name)} in library coordinates"""
    out={}
    for u in sym:
        if isinstance(u,list) and u[0]=='symbol':
            unit=int(u[1].strip('"').split('_')[-2])
            for p in u:
                if isinstance(p,list) and p[0]=='pin':
                    d={x[0]:x for x in p if isinstance(x,list)}
                    out[d['number'][1].strip('"')]=(unit,float(d['at'][1]),float(d['at'][2]),int(d['at'][3]),p[1],d['name'][1].strip('"'))
    return out
