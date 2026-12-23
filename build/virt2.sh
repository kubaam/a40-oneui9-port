set -e
cd /root/a40port/virt; rm -rf t e.img; mkdir t; cp -a --preserve=all m/. t/
rm -rf t/etc/fs t/etc/microdroid_initrd_*.img t/priv-app t/bin/crosvm* t/lost+found; du -sm --apparent-size t | cut -f1
S=68878336; mke2fs -q -t ext4 -b 4096 -I 256 -m 0 -O ^has_journal,^64bit,^metadata_csum,^resize_inode,^orphan_file,^metadata_csum_seed -E root_owner=0:2000 -d t e.img $((S/4096)); [ $(stat -c %s e.img) = $S ]; e2fsck -fn e.img | tail -1; dumpe2fs -h e.img 2>/dev/null | grep -i features
mkdir -p n; mount -o ro,loop e.img n; (cd t; find . -type f -exec sha256sum {} + | sort) > a; (cd n; find . -type f -exec sha256sum {} + | sort) > b; cmp a b && echo content same; getfattr -h -n security.selinux n/javalib/framework-virtualization.jar n/bin/virtualizationservice 2>/dev/null | grep sec; stat -c '%a %u %g %n' n n/apex_manifest.pb n/bin/virtmgr; umount n
python3 - <<'P'
import zipfile,struct,zlib,io
s=open('/root/a40port/removed/com.android.virt.apex','rb').read(); n=bytearray(s); p=open('e.img','rb').read()
z=zipfile.ZipFile(io.BytesIO(s)); i=z.getinfo('apex_payload.img'); a,b=struct.unpack_from('<HH',s,i.header_offset+26); o=i.header_offset+30+a+b
assert i.compress_type==0 and len(p)==i.file_size and o%4096==0; n[o:o+len(p)]=p; c=zlib.crc32(p); struct.pack_into('<I',n,i.header_offset+14,c)
q=s.find(b'PK\x01\x02',o+len(p)); ok=0
while q>=0:
    l,=struct.unpack_from('<H',s,q+28)
    if s[q+46:q+46+l]==b'apex_payload.img': struct.pack_into('<I',n,q+16,c); ok=1; break
    q=s.find(b'PK\x01\x02',q+4)
assert ok and zipfile.ZipFile(io.BytesIO(bytes(n))).testzip() is None and len(n)==len(s); open('com.android.virt.apex','wb').write(n); print('apex ok',len(n))
P
cp com.android.virt.apex $WORK/flash/; cp com.android.virt.apex "$OUT/port-oneui9/images/"
