"""Genera index.html compatibile con browser vecchi partendo da index.src.html.
Uso: python3 compat.py index.src.html ../timer-subbuteo-pwa/
"""
import re, sys, base64, os

src, outdir = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()
os.makedirs(os.path.join(outdir, 'img'), exist_ok=True)

# 1) immagini dentro il CSS -> file (evita di duplicarle nelle regole di riserva)
def extract(var, name):
    global s
    m = re.search(r'--' + var + r':url\("data:image/(\w+);base64,([A-Za-z0-9+/=]+)"\)', s)
    if not m: return
    ext = 'jpg' if m.group(1) == 'jpeg' else m.group(1)
    fn = f'img/{name}.{ext}'
    open(os.path.join(outdir, fn), 'wb').write(base64.b64decode(m.group(2)))
    s = s[:m.start()] + f'--{var}:url("{fn}")' + s[m.end():]
extract('logo', 'logo'); extract('photo', 'sfondo')

# 2) regole di riserva per ogni dichiarazione moderna
def split_top(text, sep):
    out, depth, cur, q = [], 0, '', None
    for ch in text:
        if q:
            cur += ch
            if ch == q: q = None
            continue
        if ch in '"\'': q = ch; cur += ch; continue
        if ch == '(': depth += 1
        elif ch == ')': depth -= 1
        if ch == sep and depth == 0: out.append(cur); cur = ''
        else: cur += ch
    out.append(cur); return out

styles = re.findall(r'<style[^>]*>(.*?)</style>', s, re.S)
allcss = '\n'.join(styles)
root = {}
for blk in re.findall(r':root\s*\{([^{}]*)\}', allcss):
    for d in split_top(blk, ';'):
        if ':' in d and d.strip().startswith('--'):
            k, v = d.split(':', 1); root[k.strip()] = v.strip()

def find_call(v, name):
    i = v.find(name + '(')
    while i > 0 and (v[i-1].isalnum() or v[i-1] in '-_'):
        i = v.find(name + '(', i + 1)
    if i < 0: return None
    j = i + len(name) + 1; depth = 1
    while depth:
        if v[j] == '(': depth += 1
        elif v[j] == ')': depth -= 1
        j += 1
    return i, j, v[i+len(name)+1:j-1]

BAD = re.compile(r'cq[whib]|dvh|svh|lvh|env\(|var\(|clamp\(|(?<![\w-])(min|max)\(')
def simple(x): return not BAD.search(x)

def resolve(v, n=0):
    while True:
        c = find_call(v, 'var')
        if not c or n > 20: break
        a = split_top(c[2], ',')
        name = a[0].strip()
        rep = root.get(name, a[1].strip() if len(a) > 1 else '')
        v = v[:c[0]] + rep + v[c[1]:]; n += 1
    for _ in range(30):
        ch = False
        for fn in ('env', 'clamp', 'min', 'max'):
            c = find_call(v, fn)
            if not c: continue
            a = [x.strip() for x in split_top(c[2], ',')]
            if fn == 'env': rep = a[1] if len(a) > 1 else '0px'
            elif fn == 'clamp': rep = a[1] if simple(a[1]) and 'calc' not in a[1] else a[0]
            else:
                ok = [x for x in a if simple(x)]
                rep = (ok[-1] if fn == 'max' else ok[0]) if ok else a[0]
                if fn == 'max' and ok and re.fullmatch(r'[\d.]+(px|rem|em)', ok[0]) and len(ok) == 1 and len(a) > 1:
                    rep = ok[0]
            v = v[:c[0]] + rep + v[c[1]:]; ch = True; break
        if not ch: break
    return v

def fix_block(body):
    decls = split_top(body, ';')
    out = []
    for d in decls:
        if ':' not in d or d.strip().startswith('--'):
            out.append(d); continue
        prop, val = d.split(':', 1)
        p = prop.strip()
        if p == 'inset':
            parts = resolve(val.strip()).split()
            t, r, b, l = (parts * 4)[:4] if len(parts) == 1 else (parts + parts)[:4] if len(parts) == 2 else (parts[0], parts[1], parts[2], parts[1] if len(parts) == 3 else parts[3])
            out += [f'top:{t}', f'right:{r}', f'bottom:{b}', f'left:{l}']
            out.append(d); continue
        if BAD.search(val):
            fb = resolve(val.strip())
            if fb != val.strip() and simple(fb):
                lead = prop[:len(prop) - len(prop.lstrip())]
                out.append(f'{lead}{p}:{fb}')
        out.append(d)
    return ';'.join(out)

def fix_css(css):
    return re.sub(r'\{([^{}]*)\}', lambda m: '{' + fix_block(m.group(1)) + '}', css)

s = re.sub(r'(<style[^>]*>)(.*?)(</style>)', lambda m: m.group(1) + fix_css(m.group(2)) + m.group(3), s, flags=re.S)

# 3) foglio per i browser vecchi + rilevamento
LEGACY = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'legacy.css'), encoding='utf-8').read()
DETECT = '''<script>
(function(){var d=document.documentElement,ok=false;
try{ok=!!(window.CSS&&CSS.supports&&CSS.supports('width','clamp(1px,2px,3px)')&&CSS.supports('display','grid')&&CSS.supports('aspect-ratio','1'));}catch(e){}
if(ok){try{var f=document.createElement('div');f.style.cssText='display:flex;flex-direction:column;row-gap:1px;position:absolute;visibility:hidden';
f.appendChild(document.createElement('div'));f.appendChild(document.createElement('div'));d.appendChild(f);ok=f.scrollHeight===1;d.removeChild(f);}catch(e){ok=false;}}
if(!ok){d.className+=' legacy';}})();
</script>
'''
s = s.replace('<link rel="manifest"', DETECT + '<link rel="manifest"', 1)
s = s.replace('</head>', '<style id="legacy">\n' + LEGACY + '\n</style>\n</head>', 1)
open(os.path.join(outdir, 'index.html'), 'w', encoding='utf-8').write(s)
print('ok', len(s))
