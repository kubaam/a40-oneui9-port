import struct,zipfile,io,zlib,re,sys
R='/root/a40port/teth/'; KV=0x60100b1
def secs(b):
    so,=struct.unpack_from('<Q',b,40); n,ni=struct.unpack_from('<HH',b,60); H=[struct.unpack_from('<IIQQQQIIQQ',b,so+64*i) for i in range(n)]; st=H[ni][4]
    return {b[st+h[0]:b.index(b'\0',st+h[0])].decode():(h[4],h[5],h[1]) for h in H}
def progs(b):
    r={}
    for n,(o,s,t) in secs(b).items():
        if t==1 and s and '/' in n: r[n]=[(o+i,struct.unpack_from('<i',b,o+i+4)[0]) for i in range(0,s,8) if b[o+i]==0x85 and b[o+i+1]>>4==0]
    return r
A={x:open(R+f'mo/etc/bpf/mainline/{x}.o','rb').read() for x in('netd','netd@funcs','offload','clatd','dscpPolicy')}
for x,b in A.items():
    try: l=progs(open(R+f'ml/etc/bpf/mainline/{x}.o','rb').read())
    except FileNotFoundError: l={}
    for n,c in progs(b).items():
        if re.search(r'\$(6_1|5_1|5_4)',n) or '$' not in n:
            h={i for _,i in c}; g={i for _,i in l.get(n,[])}
            if n in l and h-g: print(x,n,'extra helpers vs LOS',sorted(h-g))
data=open(R+'one/orig.apex','rb').read(); new=bytearray(data); cnt=0
z=zipfile.ZipFile(io.BytesIO(data)); zi=z.getinfo('apex_payload.img'); nl,el=struct.unpack_from('<HH',data,zi.header_offset+26); ps=zi.header_offset+30+nl+el
done=set()
for x in('netd','netd@funcs','offload','clatd','dscpPolicy'):
    b=A[x]
    for n,c in progs(b).items():
        off=[i for i in c if i[1]==122]
        if not off: continue
        o,s_,_=secs(b)[n]; code=b[o:o+s_]; hits=[]; i=data.find(code,ps)
        while i>=0: hits.append(i); i=data.find(code,i+1)
        assert hits and all(ps<=h<ps+zi.file_size for h in hits),(x,n)
        for h in hits:
            for a_,_i in off:
                q=h+a_-o
                assert data[q]==0x85 and struct.unpack_from('<i',data,q+4)[0]==122
                if q not in done: done.add(q); new[q:q+8]=bytes.fromhex('b700000000000000'); cnt+=1
        print(x,n,'calls',len(off),'copies',len(hits))
left=sum(1 for x in A for n,c in progs(A[x]).items() for i in c if i[1]==122); print('calls in objects',left)
assert cnt; crc=zlib.crc32(new[ps:ps+zi.file_size]); struct.pack_into('<I',new,zi.header_offset+14,crc)
cd=data.find(b'PK\x01\x02',ps+zi.file_size)
while cd>=0:
    fn,=struct.unpack_from('<H',data,cd+28)
    if data[cd+46:cd+46+fn]==b'apex_payload.img': struct.pack_into('<I',new,cd+16,crc); break
    cd=data.find(b'PK\x01\x02',cd+4)
assert zipfile.ZipFile(io.BytesIO(bytes(new))).testzip() is None and len(new)==len(data)
open(R+'tethering-a40.apex','wb').write(new); print('patched copies',cnt,'bytes differ',sum(a!=b for a,b in zip(new,data)))
