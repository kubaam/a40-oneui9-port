import re,subprocess,shutil,time
W='/root/a40port';A=W+'/mnt/a50sys/system';V=W+'/mnt/vendor/etc/selinux'
files={'plat':A+'/etc/selinux/plat_sepolicy.cil','sext':A+'/system_ext/etc/selinux/system_ext_sepolicy.cil'}
for k,p in files.items(): shutil.copy(p,f'{W}/pol/{k}.cil')
c=['/root/src/selinux/secilc/secilc',W+'/pol/plat.cil','-m','-M','true','-G','-N','-c','30',W+'/pol/202604.cil',W+'/pol/sext.cil',V+'/plat_pub_versioned.cil',V+'/vendor_sepolicy.cil','-o',W+'/pol/policy.bin','-f','/dev/null']
t=time.time();n=0
while time.time()-t<85:
    r=subprocess.run(c,capture_output=True,text=True,timeout=60);e=r.stdout+r.stderr
    if r.returncode==0: print('OK removed',n); break
    m=re.search(r'at (/root/a40port/pol/(plat|sext)\.cil):(\d+)',e)
    if not m: print('STOP',e[-1500:]); break
    L=open(m[1]).read().split('\n');i=int(m[3])-1
    if not (L[i].startswith('(') and L[i].count('(')==L[i].count(')')) or (m[2]=='plat' and i<78000): print('REFUSE',m[2],i+1,L[i][:200],e[-700:]); break
    print('drop',m[2],i+1,L[i][:150]); L[i]='; a40: '+L[i]; open(m[1],'w').write('\n'.join(L)); n+=1
subprocess.run(['ls','-l',W+'/pol'])
