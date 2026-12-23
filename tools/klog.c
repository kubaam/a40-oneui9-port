/* pid 1 shim: fork a logger that copies /dev/kmsg to a raw partition, then exec the real init. */
#define _GNU_SOURCE
#include <fcntl.h>
#include <linux/reboot.h>
#include <poll.h>
#include <sched.h>
#include <stdio.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/sysmacros.h>
#include <time.h>
#include <unistd.h>
#define PART "mmcblk0p27"
#define SLOT (8L << 20)
#define HANG 240 /* seconds until a boot that never got "klog-stop" is treated as hung */
#define TRIES 2 /* failed boots to record before going to recovery */
static char buf[8192];
static void to_recovery(void) {
    sync();
    syscall(SYS_reboot, LINUX_REBOOT_MAGIC1, LINUX_REBOOT_MAGIC2, LINUX_REBOOT_CMD_RESTART2, "recovery");
    _exit(7);
}
static void logger(void) {
    unsigned maj, min; int dev = -1, k; long off, end; int slot;
    if (unshare(CLONE_NEWNS)) _exit(1);
    mount(0, "/", 0, MS_REC | MS_PRIVATE, 0);
    mkdir("/lg", 0700);
    if (mount("tmpfs", "/lg", "tmpfs", 0, "mode=0700")) _exit(2);
    mkdir("/lg/sys", 0700);
    if (mount("sysfs", "/lg/sys", "sysfs", 0, 0)) _exit(3);
    mknod("/lg/kmsg", S_IFCHR | 0600, makedev(1, 11));
    if ((k = open("/lg/kmsg", O_RDWR | O_CLOEXEC)) < 0) _exit(4);
    for (int i = 0; i < 600 && dev < 0; i++, usleep(50000)) {
        int f = open("/lg/sys/class/block/" PART "/dev", O_RDONLY);
        if (f < 0) continue;
        memset(buf, 0, 64);
        if (read(f, buf, 63) > 0 && sscanf(buf, "%u:%u", &maj, &min) == 2) {
            mknod("/lg/blk", S_IFBLK | 0600, makedev(maj, min));
            dev = open("/lg/blk", O_RDWR | O_DSYNC | O_CLOEXEC);
        }
        close(f);
    }
    if (dev < 0) _exit(5);
    for (slot = 0; slot < TRIES; slot++)
        if (pread(dev, buf, 4, slot * SLOT) != 4 || memcmp(buf, "KLG1", 4)) break;
    if (slot == TRIES) {
        write(k, "<4>klog: tries used, rebooting to recovery\n", 43);
        to_recovery();
    }
    off = slot * SLOT; end = off + SLOT;
    memset(buf, 0, sizeof buf);
    for (long p = off; p < end; p += sizeof buf) pwrite(dev, buf, sizeof buf, p);
    pwrite(dev, "KLG1\n", 5, off); off += 5;
    write(k, "<4>klog: logger started\n", 24);
    struct pollfd pf = { .fd = k, .events = POLLIN };
    struct timespec t;
    for (;;) {
        clock_gettime(CLOCK_MONOTONIC, &t);
        if (t.tv_sec >= HANG) to_recovery();
        if (poll(&pf, 1, 1000) <= 0) continue;
        ssize_t n = read(k, buf, sizeof buf - 1);
        if (n <= 0) continue;
        buf[n] = 0;
        if (strstr(buf, "klog-stop")) break;
        if (off + n < end && pwrite(dev, buf, n, off) == n) off += n;
    }
    _exit(0);
}
int main(int argc, char **argv, char **envp) {
    (void)argc;
    if (fork() == 0) logger();
    argv[0] = "/init";
    execve("/init.real", argv, envp);
    return 1;
}
