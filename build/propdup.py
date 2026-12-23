import os,re
W='/root/a40port';A=W+'/out/system/system/etc/selinux/';X=W+'/out/system/system/system_ext/etc/selinux/';V=W+'/mnt/vendor/etc/selinux/'
os.makedirs(W+'/pol/ctx',exist_ok=True)
def ents(p):
    for i,l in enumerate(open(p,encoding='utf8')):
        t=l.split('#')[0].split()
        if len(t)>=2: yield i,t,l
def key(kind,t):
    if kind=='property': return (t[0],'exact' if len(t)>2 and t[2]=='exact' else 'prefix')
    return t[0]
for kind in('property','service','hwservice','keystore2_key','tee_service'):
    seen={};src=[(A+f'plat_{kind}_contexts'),(X+f'system_ext_{kind}_contexts')]; v=V+f'vendor_{kind}_contexts'
    for p in src:
        if not os.path.exists(p): continue
        for i,t,l in ents(p):
            k=key(kind,t)
            if k in seen: print(kind,'SYSTEM-INTERNAL',k,seen[k],t[1:])
            seen.setdefault(k,t[1:])
    if not os.path.exists(v): print(kind,'no vendor file'); continue
    drop=set();vs={}
    for i,t,l in ents(v):
        k=key(kind,t)
        if k in seen or k in vs: drop.add(i); print(kind,'DUP',k,'vendor',t[1:],'| kept',seen.get(k,vs.get(k)))
        vs.setdefault(k,t[1:])
    out=[l for i,l in enumerate(open(v,encoding='utf8')) if i not in drop]
    open(W+f'/pol/ctx/vendor_{kind}_contexts','w').writelines(out); print(kind,'total sys',len(seen),'vendor',len(vs),'dropped',len(drop))
