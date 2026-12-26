// RAM-only T540 driver check. No block devices, biometric payloads or TEE commands.
#include <errno.h>
#include <fcntl.h>
#include <linux/reboot.h>
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/sysmacros.h>
#include <time.h>
#include <unistd.h>

static int node(const char *src, const char *dst) {
    unsigned major_id, minor_id;
    FILE *f = fopen(src, "r");
    if (!f) return -errno;
    int n = fscanf(f, "%u:%u", &major_id, &minor_id);
    fclose(f);
    if (n != 2 || !major_id) return -EINVAL;
    return mknod(dst, S_IFCHR|0600, makedev(major_id,minor_id)) ? -errno : 0;
}
static int query(const char *src, const char *dst, unsigned cmd, unsigned *out) {
    int rc = node(src,dst);
    if (rc) return rc;
    int fd = open(dst,O_RDONLY|O_CLOEXEC);
    if (fd < 0) return -errno;
    *out = ~0u;
    rc = ioctl(fd,cmd,out) < 0 ? -errno : (*out == ~0u ? -ENODATA : 0);
    close(fd);
    return rc;
}
static int put(const char *file, const char *value) {
    int fd = open(file,O_WRONLY);
    if (fd < 0) return -1;
    int rc = write(fd,value,strlen(value)) == (ssize_t)strlen(value) ? 0 : -1;
    close(fd);
    return rc;
}
static int number(const char *file) {
    FILE *f = fopen(file,"r");
    if (!f) return -999;
    int value;
    int rc = fscanf(f,"%d",&value);
    fclose(f);
    return rc == 1 ? value : -998;
}
static void report(void) {
    if (mount("sysfs","/sys","sysfs",MS_NOSUID|MS_NODEV,NULL) ||
        mount("configfs","/config","configfs",MS_NOSUID|MS_NODEV,NULL)) return;
    for (int i=0;i<15 && access("/sys/class/udc/a600000.dwc3",F_OK);++i) sleep(1);
    for (int i=0;i<10 && put("/sys/class/udc/a600000.dwc3/device/../mode","peripheral");++i) usleep(200000);
    mkdir("/config/usb_gadget/g1",0755);
    if (chdir("/config/usb_gadget/g1")) return;
    mkdir("strings/0x409",0755);
    mkdir("configs/b.1",0755);
    mkdir("functions/acm.usb0",0755);
    if (put("idVendor","0x1d6b") || put("idProduct","0x0104") ||
        put("strings/0x409/manufacturer","Development") ||
        put("strings/0x409/product","T540-LOS24-fp01") ||
        put("strings/0x409/serialnumber","fp01") ||
        symlink("/config/usb_gadget/g1/functions/acm.usb0","configs/b.1/f1")) return;
    int ready=0;
    for(int i=0;i<10;i++) { if (!put("UDC","a600000.dwc3")) { ready=1;break; } sleep(1); }
    if (!ready) return;
    for(int i=0;i<10 && node("/sys/class/tty/ttyGS0/dev","/dev/ttyGS0");i++) sleep(1);
    unsigned orient=0, version=0;
    int gf=query("/sys/class/goodix_fp/goodix_fp/dev","/dev/goodix_fp",_IOR('g',22,unsigned int),&orient);
    int qsee=query("/sys/class/qseecom/qseecom/dev","/dev/qseecom",_IOWR(0x97,10,unsigned int),&version);
    int type=number("/sys/class/fingerprint/fingerprint/type_check");
    for(int i=0;i<60;i++){
        int fd=open("/dev/ttyGS0",O_WRONLY|O_NOCTTY|O_NONBLOCK);
        if(fd>=0){
            dprintf(fd,"T540 fp01 gf=%d orient=%u type=%d qsee=%d version=%x elapsed=%d\r\n",
                    gf,orient,type,qsee,version,i);
            close(fd);
        }
        sleep(1);
    }
}
int main(void) {
    if (getpid()!=1) return 1;
    signal(SIGPIPE,SIG_IGN);
    report();
    sleep(3);
    syscall(SYS_reboot,LINUX_REBOOT_MAGIC1,LINUX_REBOOT_MAGIC2,LINUX_REBOOT_CMD_RESTART2,"download");
    for(;;) pause();
}
