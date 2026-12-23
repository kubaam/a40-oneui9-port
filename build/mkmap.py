import re,os,subprocess,sys
W='/root/a40port';A=W+'/mnt/a50sys/system';L=W+'/mnt/system/system';V=W+'/mnt/vendor/etc/selinux'
rd=lambda p:open(p,encoding='utf8').read() if os.path.exists(p) else ''
splat=rd(A+'/etc/selinux/plat_sepolicy.cil'); sext=rd(A+'/system_ext/etc/selinux/system_ext_sepolicy.cil')
decl=lambda t:set(re.findall(r'^\s*\(type (\S+?)\)',t,re.M)); attr=lambda t:set(re.findall(r'^\s*\(typeattribute (\S+?)\)',t,re.M))
have=decl(splat+sext); hattr=attr(splat+sext)
lsrc=''.join(rd(p) for p in(L+'/etc/selinux/plat_sepolicy.cil',L+'/system_ext/etc/selinux/system_ext_sepolicy.cil',L+'/product/etc/selinux/product_sepolicy.cil'))
maps=''.join(rd(p) for p in(L+'/etc/selinux/mapping/202604.cil',L+'/system_ext/etc/selinux/mapping/202604.cil',L+'/product/etc/selinux/mapping/202604.cil'))
ven=rd(V+'/plat_pub_versioned.cil')+rd(V+'/vendor_sepolicy.cil')
vtypes=decl(ven); need=set(re.findall(r'[\w.]+_202604\b',ven))
need-=attr(ven)
m={}
for a,t in re.findall(r'\(typeattributeset (\S+_202604) \(([^()]*)\)\)',maps): m.setdefault(a,set()).update(t.split())
out=[];add=set();lost=[]
va=attr(ven)
for a in sorted(need|set(m)):
    base=a[:-7]; src=m.get(a,{base})
    ok=[t for t in sorted(src) if t in have]
    if not ok and a in need:
        if base in vtypes: ok=[base]
        else: add.add(base); ok=[base]
    if a not in va: out.append(f'(typeattribute {a})')
    if ok: out.append(f'(typeattributeset {a} ({" ".join(ok)}))')
    out.append(f'(expandtypeattribute ({a}) true)')
used=set(re.findall(r'[A-Za-z_][\w.]*',ven))
aadd=sorted((attr(lsrc)-hattr-attr(ven))&used)
extra=[f'(typeattribute {x})' for x in aadd]
for t in sorted(add): extra+= [f'(type {t})',f'(roletype object_r {t})']
os.makedirs(W+'/pol',exist_ok=True)
open(W+'/pol/202604.cil','w').write('\n'.join(extra+out)+'\n')
print('need',len(need),'mapped',len(m),'added types',len(add),sorted(add)[:60]); print('added attrs',aadd)
S=A+'/etc/selinux/';X=A+'/system_ext/etc/selinux/'
c=['/root/src/selinux/secilc/secilc',S+'plat_sepolicy.cil','-m','-M','true','-G','-N','-c','30',W+'/pol/202604.cil',X+'system_ext_sepolicy.cil',V+'/plat_pub_versioned.cil',V+'/vendor_sepolicy.cil','-o',W+'/pol/policy.bin','-f','/dev/null']
r=subprocess.run(c,capture_output=True,text=True,timeout=80); print('rc',r.returncode,(r.stdout+r.stderr)[-1300:])
