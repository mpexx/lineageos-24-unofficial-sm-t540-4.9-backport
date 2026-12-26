// RAM-only hardware gate for the SM-T540 backport. No block device nodes.
#include <errno.h>
#include <time.h>
#include <fcntl.h>
#include <linux/android/binder.h>
#include <linux/bpf.h>
#include <signal.h>
#include <stdio.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/sysmacros.h>
#include <sys/utsname.h>
#include <unistd.h>
#include <string.h>

static int put(const char *p, const char *s) {
    int fd=open(p,O_WRONLY);
    if(fd<0) return -1;
    int ok=write(fd,s,strlen(s))==(ssize_t)strlen(s);
    close(fd);
    return ok?0:-1;
}
static int node(const char *src,const char *dst){
    unsigned a,b;
    FILE *f=fopen(src,"r");
    if(!f) return -1;
    int n=fscanf(f,"%u:%u",&a,&b);
    fclose(f);
    return n==2?mknod(dst,S_IFCHR|0600,makedev(a,b)):-1;
}
static int mount_binderfs(void){
    if(mkdir("/dev/binderfs",0755)) return -errno;
    if(mount("binder","/dev/binderfs","binder",0,"stats=global")) return -errno;
    return 0;
}
static int binder_version(const char *path){
    int fd=open(path,O_RDWR|O_CLOEXEC);
    if(fd<0) return -errno;
    struct binder_version v={0};
    int result=ioctl(fd,BINDER_VERSION,&v)<0 ? -errno : v.protocol_version;
    close(fd);
    return result;
}
int main(void){
    if(getpid()!=1) return 1;
    signal(SIGPIPE,SIG_IGN);
    mount("sysfs","/sys","sysfs",MS_NOSUID|MS_NODEV,NULL);
    mount("configfs","/config","configfs",MS_NOSUID|MS_NODEV,NULL);
    const char *udc="a600000.dwc3";
    while(access("/sys/class/udc/a600000.dwc3",F_OK)) sleep(1);
    for(int i=0;i<10 && put("/sys/class/udc/a600000.dwc3/device/../mode","peripheral");i++) usleep(200000);
    mkdir("/config/usb_gadget/g1",0755);
    if(chdir("/config/usb_gadget/g1")) goto idle;
    put("idVendor","0x1d6b"); put("idProduct","0x0104");
    mkdir("strings/0x409",0755);
    put("strings/0x409/manufacturer","Development");
    put("strings/0x409/product","T540-LOS24-probe");
    put("strings/0x409/serialnumber","probe03");
    mkdir("configs/b.1",0755);
    mkdir("functions/acm.usb0",0755);
    if(symlink("/config/usb_gadget/g1/functions/acm.usb0","configs/b.1/f1")) goto idle;
    while(put("UDC",udc)) sleep(1);
    while(node("/sys/class/tty/ttyGS0/dev","/dev/ttyGS0")) sleep(1);
    struct utsname u={0};
    uname(&u);
    int bfs=mount_binderfs();
    int version=bfs ? bfs : binder_version("/dev/binderfs/binder");
    int hw=bfs ? bfs : binder_version("/dev/binderfs/hwbinder");
    int vendor=bfs ? bfs : binder_version("/dev/binderfs/vndbinder");
    union bpf_attr attr={.map_type=BPF_MAP_TYPE_ARRAY,.key_size=4,.value_size=4,.max_entries=1};
    int map=syscall(SYS_bpf,BPF_MAP_CREATE,&attr,sizeof(attr));
    if(map>=0) close(map);
    for(;;){
        int fd=open("/dev/ttyGS0",O_WRONLY|O_NOCTTY|O_NONBLOCK);
        if(fd>=0){
            struct timespec up={0};
            clock_gettime(CLOCK_BOOTTIME,&up);
            dprintf(fd,"T540 probe03 kernel=%s uptime=%ld binderfs=%d binder=%d hwbinder=%d vndbinder=%d bpf_map=%d kgsl=%d drm=%d mmc=%d\r\n",
                u.release,(long)up.tv_sec,bfs,version,hw,vendor,map>=0,!access("/sys/class/kgsl/kgsl-3d0",F_OK),
                !access("/sys/class/drm/card0",F_OK),!access("/sys/block/mmcblk0",F_OK));
            close(fd);
        }
        sleep(2);
    }
idle:
    for(;;) pause();
}
