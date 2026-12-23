import os,sys,re,hashlib; W=os.environ['WORK']; sys.path.insert(0,W+'/work')
from loke import *
src=W+r'\hw\src\heimdall\source'
v=lambda f,k:int(re.search(k+r'\s*=\s*(0x[0-9A-Fa-f]+|\d+)',open(src+'\\'+f).read())[1],0)
assert [v('FileTransferPacket.h',k) for k in('kRequestFlash','kRequestPart','kRequestEnd')]==[0,2,3]; assert v('EndFileTransferPacket.h','kDestinationPhone')==0
pit=parse(open(W+r'\flash\a40.pit','rb').read())
jobs=[('RECOVERY','recovery.img','8869ad39bcb22b57822be42a61341673e37f96bc9a908244e0ee4a4201c9d645',b'ANDROID!'),('VBMETA','vbmeta.img',None,b'AVB0')]
todo=[]
for name,f,h,mag in jobs:
    d=open(W+'\\flash\\'+f,'rb').read(); e=[x for x in pit if x['name']==name]; assert len(e)==1; e=e[0]
    assert d.startswith(mag) and len(d)<=e['cnt']*512 and (h is None or hashlib.sha256(d).hexdigest()==h)
    todo.append((e,d)); print(name,'id',e['id'],len(d),'of',e['cnt']*512)
def send(l,e,d):
    P=l.part; l.ctl(0x66,0); l.rsp(0x66)
    n=-(-len(d)//P); seqs=[range(i,min(i+l.maxseq,n)) for i in range(0,n,l.maxseq)]
    for q,s in enumerate(seqs):
        l.ctl(0x66,2,len(s)*P); l.rsp(0x66)
        for k,i in enumerate(s):
            l.p.write(d[i*P:(i+1)*P].ljust(P,b'\0')); r=l.rsp(0,30)
            if r!=k: raise LokeError(f'part {k} answered as {r}')
        eff=min(len(d)-s[0]*P,len(s)*P)
        l.ctl(0x66,3,0,eff,0,e['dev'],e['id'],int(q==len(seqs)-1)); l.rsp(0x66,120); print(e['name'],'sequence',q+1,'/',len(seqs),'confirmed',flush=True)
l=Loke()
try: l.begin()
except LokeError as x:
    print('resume:',x)
    if not l.handshake(): sys.exit('no handshake')
    l.begin()
t=sum(len(d) for _,d in todo); l.ctl(0x64,2,t&0xffffffff,t>>32); r=l.rsp(0x64); assert r==0,r
for e,d in todo: send(l,e,d); print(e['name'],'WRITTEN',flush=True)
l.ctl(0x67,0); print('end session reply',hex(l.rsp(0x67,20))); print('SESSION CLOSED, no reboot sent')
