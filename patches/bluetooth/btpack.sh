# rebuild com.android.bt.apex with the patched service-bluetooth.jar, signed with our own key
set -e
F=$WORK; cd /root/a40port/bt; V=/root/a40port/virt; cp apex_payload.img p.img
python3 $V/avbtool.py info_image --image p.img | grep -E 'Image size|Original image|Algorithm|Prop|Partition Name|Hash Algorithm|Salt' | head -8
S=$(( $(stat -c %s p.img) + 1048576 )); python3 $V/avbtool.py erase_footer --image p.img
J=/javalib/service-bluetooth.jar; debugfs -R "stat $J" p.img 2>/dev/null | grep -E 'Inode|Mode|User|Size' | head -3; debugfs -R "ea_get $J security.selinux" p.img 2>/dev/null
B=$(debugfs -R "blocks $J" p.img 2>/dev/null); python3 - "$F/flash/service-bluetooth.jar" $B <<'P'
import sys
d=open(sys.argv[1],'rb').read(); b=[int(x) for x in sys.argv[2:]]; f=open('p.img','r+b'); old=b''.join((f.seek(x*4096),f.read(4096))[1] for x in b)[:len(d)]
assert old==open('service-bluetooth.jar','rb').read(),'block map mismatch'
for i,x in enumerate(b):
    c=d[i*4096:(i+1)*4096]; f.seek(x*4096); f.write(c)
print('replaced',len(b),'blocks')
P
e2fsck -fn p.img | tail -1
python3 $V/avbtool.py add_hashtree_footer --image p.img --partition_size $S --partition_name '' --hash_algorithm sha256 --algorithm SHA256_RSA4096 --key $V/key.pem --prop apex.key:com.android.bt --do_not_generate_fec
python3 $V/avbtool.py verify_image --image p.img --key $V/key.pem | tail -1
[ -s $V/pub ]; python3 - <<'P'
# new apex: same entries, payload + public key replaced, payload 4K aligned (the APK signature is not checked for preinstalled APEXes)
import zipfile
i=zipfile.ZipFile('a.apex'); o=zipfile.ZipFile('out.apex','w'); R={'apex_payload.img':open('p.img','rb').read(),'apex_pubkey':open('/root/a40port/virt/pub','rb').read()}
for e in i.infolist():
    d=R.get(e.filename) or i.read(e.filename); z=zipfile.ZipInfo(e.filename,(2009,1,1,0,0,0)); z.compress_type=e.compress_type; z.external_attr=e.external_attr
    if z.compress_type==0:
        a=4096 if e.filename=='apex_payload.img' else 4; z.extra=b'\0'*((-(o.fp.tell()+30+len(e.filename)))%a)
    o.writestr(z,d)
o.close(); print('apex ok',zipfile.ZipFile('out.apex').testzip())
P
ls -l out.apex a.apex; cp out.apex $F/flash/com.android.bt.apex
