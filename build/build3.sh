set -e
W=/root/a40port; C=$W/out/system; T="$OUT/port-oneui9/images"; X=$C/system/apex
O=$X/com.google.android.tethering_compressed.apex; N=$X/com.google.android.tethering.apex; [ -e $O ] || ls $X | grep tether
c=$(getfattr -h --only-values -n security.selinux $O | tr -d '\0'); mkdir -p $W/removed; cp $W/teth/tethering-a40.apex $N; chmod 644 $N; chown 0:0 $N; setfattr -n security.selinux -v "$c" $N; mv $O $W/removed/; [ -e $X/com.android.virt.apex ] && mv $X/com.android.virt.apex $W/removed/
ls -lZ $X | grep -E 'tether|virt' || true; ls $X | wc -l
rm -f $W/out/system-v3.img; mkfs.erofs -zlz4hc -T1640995200 --quiet $W/out/system-v3.img $C; fsck.erofs $W/out/system-v3.img | tail -1
s=$(stat -c %s $W/out/system-v3.img); [ $s -le 5158993920 ] && [ $((s%4096)) = 0 ]; rm -f "$T/system.img" "$T/system-v2.img"; cp $W/out/system-v3.img "$T/"; sha256sum "$T/system-v3.img" | cut -c1-64 > $W/v3.sha; cp $W/v3.sha $WORK/flash/v3.sha; echo "$s $((s/4096))" > $WORK/flash/v3.size; cat $W/v3.sha; echo "$s BUILD3-OK"
