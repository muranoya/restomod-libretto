import re
TOK = re.compile(r'\s*(\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+)')
def parse(s):
    pos=0; stack=[[]]
    for m in TOK.finditer(s):
        t=m.group(1)
        if t=='(':
            stack.append([])
        elif t==')':
            x=stack.pop(); stack[-1].append(x)
        else:
            stack[-1].append(t)
    return stack[0]
def dump(x, ind=0):
    if isinstance(x, list):
        # compact for short lists
        inner=[dump(e, ind+1) for e in x]
        one='('+' '.join(inner)+')'
        if len(one)<100 and '\n' not in one:
            return one
        return '('+inner[0]+'\n'+'\n'.join('  '*(ind+1)+i for i in inner[1:])+'\n'+'  '*ind+')'
    return x
def find(x, head):
    return [e for e in x if isinstance(e, list) and e and e[0]==head]
def unq(s): return s[1:-1] if s.startswith('"') else s
_cache={}
def lib_symbol(lib, name):
    path=f'/usr/share/kicad/symbols/{lib}.kicad_sym'
    if path not in _cache:
        _cache[path]=parse(open(path).read())[0]
    root=_cache[path]
    for s in find(root,'symbol'):
        if unq(s[1])==name: return s
    raise KeyError(name)
def pins(sym):
    out=[]
    def walk(x):
        for e in x:
            if isinstance(e,list) and e and e[0]=='pin':
                at=find(e,'at')[0]; nm=find(e,'name')[0]; no=find(e,'number')[0]
                ln=find(e,'length')[0]
                out.append(dict(type=e[1],x=float(at[1]),y=float(at[2]),rot=float(at[3]) if len(at)>3 else 0,len=float(ln[1]),name=unq(nm[1]),num=unq(no[1])))
            elif isinstance(e,list): walk(e)
    walk(sym); return out
