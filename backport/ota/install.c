// Fixed-layout, non-A/B SM-T540 updater. Recovery verifies the whole ZIP first.
#define _GNU_SOURCE
#define _FILE_OFFSET_BITS 64
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <zlib.h>
#include "unzip.h"
#include <mbedtls/sha256.h>
#ifndef HOST_TEST
#include <sys/system_properties.h>
#endif
#include "digests.h"

static int ui = 2;
#define MUST(x) do { if (!(x)) { dprintf(ui,"ui_print ERROR LineageOS 24.0 line %d: %s\n",__LINE__,#x); exit(1); } } while(0)
struct part { const char *name, *node, *hash; off_t size; int fd; };
static struct part parts[] = {
    {"system",  "/dev/block/mmcblk0p50", HASH_system,  9633792LL*512, -1},
    {"vendor",  "/dev/block/mmcblk0p51", HASH_vendor,  1835008LL*512, -1},
#ifdef HASH_product
    {"product", "/dev/block/mmcblk0p52", HASH_product, 1228800LL*512, -1},
#endif
    {"boot",    "/dev/block/mmcblk0p48", HASH_boot,      67108864LL, -1}
};

static void target(struct part *p) {
    char path[160];
    struct stat st;
#ifdef HOST_TEST
    snprintf(path,sizeof(path),"%s.test",p->name);
    p->fd=open(path,O_RDWR|O_NOFOLLOW);
    MUST(p->fd>=0 && !fstat(p->fd,&st) && S_ISREG(st.st_mode) && st.st_nlink==1);
#else
    snprintf(path,sizeof(path),"/dev/block/platform/soc/7c4000.sdhci/by-name/%s",p->name);
    char *node=realpath(path,NULL);
    MUST(node && !strcmp(node,p->node));
    // Exclusive block opens fail on mounted filesystems. Keep every FD until done.
    p->fd=open(node,O_RDWR|O_EXCL|O_NOFOLLOW);
    free(node);
    MUST(p->fd>=0 && !fstat(p->fd,&st) && S_ISBLK(st.st_mode));
#endif
    MUST(lseek(p->fd,0,SEEK_END)==p->size);
}

static unsigned char in[262144], out[1048576];
// Read only group zero and inode 2 on the SM-T540's 400 MiB ext4 CACHE.
// Samsung CWJ1 stores cache_file inline. Do not mount or replay a journal.
static void check_metadata(void) {
#ifdef HOST_TEST
    int fd=open("metadata.test",O_RDONLY);
#else
    int fd=open("/dev/block/platform/soc/7c4000.sdhci/by-name/cache",O_RDONLY);
#endif
    MUST(fd>=0 && lseek(fd,0,SEEK_END)==419430400);
    unsigned char sb[1024],gd[64],root[256];
    MUST(pread(fd,sb,sizeof sb,1024)==sizeof sb);
    MUST(sb[56]==0x53 && sb[57]==0xef && sb[88]==0 && sb[89]==1);
    MUST(sb[24]<=2 && !sb[25] && !sb[26] && !sb[27]);
    unsigned bs=1024u<<sb[24];
    MUST(pread(fd,gd,sizeof gd,bs==1024?2048:bs)==sizeof gd);
    uint32_t table=gd[8]|(gd[9]<<8)|(gd[10]<<16)|((uint32_t)gd[11]<<24);
    MUST(table>0 && table<419430400/bs);
    MUST(pread(fd,root,sizeof root,(off_t)table*bs+256)==sizeof root);
    close(fd);
    MUST((root[1]&0xf0)==0x40);
    static const char label[]="u:object_r:cache_file:s0";
    if(memmem(root,sizeof root,label,sizeof label-1)){
        dprintf(ui,"ui_print Samsung CACHE detected. Back up data.\n"
                   "ui_print Use Lineage Recovery Factory reset before sideload.\n");
        exit(1);
    }
}
static void progress(struct part *p,int phase,off_t pos,int *last){
    int step=(int)(pos*10/p->size);
    if(step<=*last || step>=10)return;
    *last=step;
    dprintf(ui,"ui_print %s %s %d%%\n",phase==0?"Checking":phase==1?"Writing":"Verifying",p->name,step*10);
}

static void transfer(unzFile zip, struct part *p, int phase) {
    dprintf(ui,"ui_print %s %s\n",phase==0?"Checking":phase==1?"Writing":"Verifying",p->name);
    mbedtls_sha256_context sha;
    mbedtls_sha256_init(&sha);
    MUST(!mbedtls_sha256_starts(&sha,0));
    off_t pos=0;
    int last=0;
    MUST(!lseek(p->fd,0,SEEK_SET));
    if (phase==2) {
        while(pos<p->size) {
            ssize_t n=read(p->fd,out,sizeof(out));
            MUST(n>0 && pos+n<=p->size);
            MUST(!mbedtls_sha256_update(&sha,out,n));
            pos+=n;
            progress(p,phase,pos,&last);
        }
    } else {
        char file[48];
        snprintf(file,sizeof(file),"%s.img.gz",p->name);
        MUST(unzLocateFile(zip,file,1)==UNZ_OK);
        MUST(unzOpenCurrentFile(zip)==UNZ_OK);
        z_stream z={0};
        MUST(inflateInit2(&z,31)==Z_OK);
        int rc;
        do {
            if (!z.avail_in) {
                int n=unzReadCurrentFile(zip,in,sizeof(in));
                MUST(n>0);
                z.next_in=in; z.avail_in=n;
            }
            z.next_out=out; z.avail_out=sizeof(out);
            rc=inflate(&z,Z_NO_FLUSH);
            MUST(rc==Z_OK || rc==Z_STREAM_END);
            size_t len=sizeof(out)-z.avail_out;
            MUST((off_t)len<=p->size-pos);
            MUST(!mbedtls_sha256_update(&sha,out,len));
            if (phase==1) {
                for (size_t off=0;off<len;) {
                    ssize_t n=write(p->fd,out+off,len-off);
                    MUST(n>0);
                    off+=n;
                }
            }
            pos+=(off_t)len;
            progress(p,phase,pos,&last);
        } while (rc!=Z_STREAM_END);
        MUST(!z.avail_in && unzReadCurrentFile(zip,in,1)==0);
        MUST(inflateEnd(&z)==Z_OK && unzCloseCurrentFile(zip)==UNZ_OK);
        if (phase==1) MUST(!fsync(p->fd));
    }
    unsigned char digest[32];
    char hex[65];
    MUST(pos==p->size && !mbedtls_sha256_finish(&sha,digest));
    mbedtls_sha256_free(&sha);
    for(int i=0;i<32;i++) snprintf(hex+i*2,3,"%02x",digest[i]);
    MUST(!strcmp(hex,p->hash));
}

int main(int argc,char **argv) {
    MUST(argc==4 && !strcmp(argv[1],"3"));
    ui=atoi(argv[2]);
    MUST(ui>0);
#ifndef HOST_TEST
    char prop[PROP_VALUE_MAX];
    MUST(__system_property_get("ro.product.device",prop)>0 && !strcmp(prop,"gtactivexlwifi"));
    MUST(!access("/system/etc/t540-ota35",F_OK));
#endif
    check_metadata();
    unzFile zip=unzOpen64(argv[3]);
    MUST(zip);
    const int count=sizeof(parts)/sizeof(*parts);
    for(int i=0;i<count;i++) target(&parts[i]);
    dprintf(ui,"ui_print SM-T540 LineageOS 24.0 - keep USB connected\nprogress 1.0 0\n");
    for(int i=0;i<count;i++) transfer(zip,&parts[i],0);
    for(int i=0;i<count;i++) {
        transfer(zip,&parts[i],1);
        transfer(zip,&parts[i],2);
        dprintf(ui,"set_progress %.3f\n",(i+1.0)/count);
    }
    MUST(!unzClose(zip));
    dprintf(ui,"ui_print LineageOS 24.0 verified. Reboot system now.\n");
    return 0;
}
