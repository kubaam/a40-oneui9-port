import os,subprocess,sys,shutil,glob,zipfile,re
R='/root/a40port/';V=R+'mnt/a50ven';L=R+'mnt/vendor';out=R+'seh';VN=R+'vndk/m'
if not os.path.isdir(VN+'/lib64'):
    os.makedirs(VN,exist_ok=True); a=glob.glob(R+'out/system/system/apex/com.android.vndk.v33.apex')[0]; open(R+'vndk/p.img','wb').write(zipfile.ZipFile(a).read('apex_payload.img')); subprocess.run(['mount','-o','ro,loop',R+'vndk/p.img',VN],check=True)
LL={'libc.so','libm.so','libdl.so','liblog.so','libbinder_ndk.so','libandroid_net.so','libcgrouprc.so','libEGL.so','libGLESv2.so','libnativewindow.so','libselinux.so','libsync.so','libvndksupport.so','libvulkan.so','libmediandk.so','libft2.so','libneuralnetworks.so','libGLESv3.so','libGLESv1_CM.so','libRS.so'}
need=lambda f:re.findall(r'NEEDED.*\[(.*?)\]',subprocess.run(['readelf','-d',f],capture_output=True,text=True).stdout)
def find(l):
    for d in(V+'/lib64',V+'/lib64/hw',VN+'/lib64'):
        if os.path.exists(d+'/'+l): return d+'/'+l
KEEP=LL|{'libc++.so'}  # one shared C++ runtime, everything else from the A13 VNDK gets a private name
inL=lambda l:os.path.exists(L+'/lib64/'+l) or os.path.exists(L+'/lib64/hw/'+l)
priv=lambda l:'3'+l[1:]
shutil.rmtree(out,ignore_errors=True); os.makedirs(out+'/lib64'); os.makedirs(out+'/bin/hw'); todo=[];seen=set();miss=[];files=[];ren=set()
for b in sys.argv[1:]: d=out+'/bin/hw/'+b; shutil.copy2(V+'/bin/hw/'+b,d); files.append(d); todo+=need(d)
while todo:
    l=todo.pop()
    if l in seen or l in KEEP: continue
    seen.add(l); p=find(l)
    if not p: miss.append(l); continue
    n=priv(l) if inL(l) else l
    if n!=l: ren.add(l)
    d=out+'/lib64/'+n; shutil.copy2(p,d); files.append(d); todo+=need(p)
for f in files:
    x=open(f,'rb').read()
    for l in ren: x=x.replace(b'\0'+l.encode()+b'\0',b'\0'+priv(l).encode()+b'\0').replace(b'\0'+l.encode()+b'\0',b'\0'+priv(l).encode()+b'\0')
    open(f,'wb').write(x)
    bad=[l for l in need(f) if l in ren]
    if bad: print('NOT RENAMED in',f,bad)
print(len(files),'files; private:',sorted(ren)); print('unresolved',miss)
subprocess.run(['tar','cf',os.environ['WORK']+'/flash/seh.tar','-C',out,'.'],check=True)
