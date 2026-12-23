set -e
W=/root/a40port; O=$W/out; P=$W/pol; T=$WORK/flash
lab(){ setfattr -h -n security.selinux -v "$1" "$2"; }
# system: matching policy mapping, A50-only fixes out
D=$O/system/system/etc/selinux
cat $P/plat.cil > $D/plat_sepolicy.cil; cp $P/202604.cil $D/mapping/202604.cil; chmod 644 $D/mapping/202604.cil
setfattr -h -n security.selinux -v "$(getfattr -h --only-values -n security.selinux $D/mapping/202504.cil 2>/dev/null | tr -d '\0')" $D/mapping/202604.cil
rm -f $O/system.img
mkfs.erofs -zlz4hc -T1640995200 --quiet $O/system.img $O/system 2>&1 | tail -3
# vendor stays ext4, edited in a copy
cp $W/los/vendor.img $O/vendor.img; mkdir -p $O/mv; mount -o rw,loop $O/vendor.img $O/mv
cat $P/vendor.cil > $O/mv/etc/selinux/vendor_sepolicy.cil; rm -f $O/mv/etc/selinux/precompiled_sepolicy*; sync; umount $O/mv
e2fsck -fn $O/vendor.img | tail -2
S=$(stat -c %s $O/system.img); echo "system $S limit $((5038080*1024))"; [ $S -le $((5038080*1024)) ]
V=$(stat -c %s $O/vendor.img); echo "vendor $V limit $((671744*1024))"; [ $V -le $((671744*1024)) ]
fsck.erofs $O/system.img | tail -2; echo BUILD-OK
