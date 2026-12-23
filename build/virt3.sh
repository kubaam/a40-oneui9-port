set -e
cd /root/a40port/virt; [ -s avbtool.py ] || { curl -fsSL --max-time 40 "https://android.googlesource.com/platform/external/avb/+/refs/heads/main/avbtool.py?format=TEXT" | base64 -d > avbtool.py; }; head -c 60 avbtool.py | head -1; wc -c avbtool.py
[ -s key.pem ] || openssl genrsa -out key.pem 4096 2>/dev/null; python3 avbtool.py extract_public_key --key key.pem --output pub; stat -c 'pub %s' pub
S=68878336; F=$((60*1048576)); rm -f e.img; mke2fs -q -t ext4 -b 4096 -I 256 -m 0 -O ^has_journal,^64bit,^metadata_csum,^resize_inode,^orphan_file,^metadata_csum_seed -E root_owner=0:2000 -d t e.img $((F/4096)); e2fsck -fn e.img | tail -1
python3 avbtool.py add_hashtree_footer --image e.img --partition_size $S --partition_name '' --hash_algorithm sha256 --algorithm SHA256_RSA4096 --key key.pem --prop apex.key:com.android.virt --do_not_generate_fec
[ $(stat -c %s e.img) = $S ]; python3 avbtool.py info_image --image e.img | grep -E 'Algorithm|Public key|Hash Alg|Tree Size|Image size|Prop'; python3 avbtool.py verify_image --image e.img --key key.pem | tail -2
python3 - <<'P'
import zipfile,struct,zlib,io
s=open('/root/a40port/removed/com.android.virt.apex','rb').read(); n=bytearray(s); z=zipfile.ZipFile(io.BytesIO(s))
for name,data in(('apex_payload.img',open('e.img','rb').read()),('apex_pubkey',open('pub','rb').read())):
    i=z.getinfo(name); a,b=struct.unpack_from('<HH',s,i.header_offset+26); o=i.header_offset+30+a+b
    assert i.compress_type==0 and len(data)==i.file_size,(name,i.compress_type,i.file_size,len(data))
    n[o:o+len(data)]=data; c=zlib.crc32(data); struct.pack_into('<I',n,i.header_offset+14,c); q=s.find(b'PK\x01\x02'); ok=0
    while q>=0:
        l,=struct.unpack_from('<H',s,q+28)
        if s[q+46:q+46+l]==name.encode() and struct.unpack_from('<I',s,q+42)[0]==i.header_offset: struct.pack_into('<I',n,q+16,c); ok=1; break
        q=s.find(b'PK\x01\x02',q+4)
    assert ok
assert zipfile.ZipFile(io.BytesIO(bytes(n))).testzip() is None; open('com.android.virt.apex','wb').write(n); print('apex signed ok',len(n))
P
cp com.android.virt.apex $WORK/flash/; cp com.android.virt.apex "$OUT/port-oneui9/images/"
