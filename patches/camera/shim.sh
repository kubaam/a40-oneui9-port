set -e
D=/root/a40port/cam/shim; mkdir -p $D; cd $D; F=$WORK; G=aarch64-linux-gnu-gcc
st(){ echo "$2" > $1.c; $G -shared -nostdlib -fPIC -Wl,-soname,$1.so -o $1.so $1.c; }
st libdl 'void*dlopen(const char*a,int b){return 0;} void*dlsym(void*a,const char*b){return 0;}'; st liblog 'int __android_log_print(int a,const char*b,const char*c,...){return 0;}'; st libc 'int __a40_unused(void){return 0;}'
$G -shared -nostdlib -fPIC -O2 -Wall -Wextra -fno-stack-protector -fno-builtin -fvisibility=hidden -mno-outline-atomics -Wl,-soname,camera.exynos7904.so -Wl,--hash-style=both -Wl,-z,max-page-size=16384 -Wl,-z,relro -Wl,--no-as-needed -Wl,--build-id=none -o shim.so $F/work/camshim7904.c libc.so libdl.so liblog.so -L.
readelf -d shim.so | grep -E 'NEEDED|SONAME|INIT|TEXTREL|HASH'; readelf -sW --dyn-syms shim.so | grep -E 'HMI|UND'; cp shim.so $F/flash/camera.shim.so
