// Evaluate the actual policy, including MLS, with the observed contexts.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sepol/policydb/services.h>

#define CHECK(expr) do { if (!(expr)) { fprintf(stderr,"failure: %s\n", #expr); return 2; } } while (0)
static int access_check(const char *source, const char *target, const char *kind,
                        const char *access, int expected) {
    sepol_security_id_t s, t;
    sepol_security_class_t cls;
    sepol_access_vector_t perm;
    struct sepol_av_decision decision;
    CHECK(!sepol_context_to_sid(source,strlen(source)+1,&s));
    CHECK(!sepol_context_to_sid(target,strlen(target)+1,&t));
    CHECK(!sepol_string_to_security_class(kind,&cls));
    CHECK(!sepol_string_to_av_perm(cls,access,&perm));
    CHECK(!sepol_compute_av(s,t,cls,perm,&decision));
    if (!!(decision.allowed & perm) != expected) {
        fprintf(stderr,"%s %s:%s %s expected %d\n",source,target,kind,access,expected);
        return 1;
    }
    return 0;
}

int main(int argc, char **argv) {
    CHECK(argc == 3);
    int trial = !strcmp(argv[2],"system16") || !strcmp(argv[2],"system17") || !strcmp(argv[2],"system18") || !strcmp(argv[2],"system19") || !strcmp(argv[2],"system20") || !strcmp(argv[2],"system21") || !strcmp(argv[2],"system24") || !strcmp(argv[2],"system26") || !strcmp(argv[2],"system28");
    int wlan = trial || !strcmp(argv[2],"system14") || !strcmp(argv[2],"system15");
    int caf = wlan || !strcmp(argv[2],"system13");
    int health = caf || !strcmp(argv[2],"system12");
    int clients = (health || !strcmp(argv[2],"system11")) ? 7 :
                  (!strcmp(argv[2],"system04") || !strcmp(argv[2],"system05") ||
                   !strcmp(argv[2],"system06") || !strcmp(argv[2],"system07") ||
                   !strcmp(argv[2],"system08") || !strcmp(argv[2],"system09")) ? 6 :
                  !strcmp(argv[2],"system03") ? 5 :
                  !strcmp(argv[2],"system02") ? 3 : !strcmp(argv[2],"system01") ? 0 : -1;
    int vnd = !strcmp(argv[2], "auth34e");
    int ssd = vnd || !strcmp(argv[2], "auth34c");
    int qsee = ssd || !strcmp(argv[2], "auth34b");
    CHECK(clients >= 0 || !strcmp(argv[2], "auth") || qsee);
    FILE *f = fopen(argv[1],"rb");
    CHECK(f && !fseek(f,0,SEEK_END));
    long len = ftell(f);
    CHECK(len > 0 && !fseek(f,0,SEEK_SET));
    void *data = malloc(len);
    CHECK(data && fread(data,1,len,f)==(size_t)len);
    fclose(f);
    CHECK(!sepol_load_policy(data,len));
    if (!strcmp(argv[2], "auth") || qsee) {
        const char *fp = "u:r:hal_fingerprint_default:s0";
        const char *sensor = "u:object_r:vendor_t540_goodix_device:s0";
        const char *tee = "u:object_r:tee_device:s0";
        const char *gk = "u:object_r:gatekeeper_vendor_data_file:s0";
        const char *apps[] = {"u:r:shell:s0", "u:r:untrusted_app:s0:c512,c768",
                              "u:r:system_app:s0", "u:r:hal_camera_default:s0"};
        const char *permissions[] = {"open", "read", "write", "ioctl"};
        for (size_t i = 0; i < sizeof(permissions)/sizeof(*permissions); ++i) {
            CHECK(!access_check(fp, sensor, "chr_file", permissions[i], 1));
            CHECK(!access_check(fp, tee, "chr_file", permissions[i], 1));
            for (size_t j = 0; j < sizeof(apps)/sizeof(*apps); ++j)
                CHECK(!access_check(apps[j], sensor, "chr_file", permissions[i], 0));
        }
        CHECK(!access_check("u:r:tee:s0", gk, "dir", "add_name", 1));
        CHECK(!access_check("u:r:tee:s0", gk, "file", "create", 1));
        CHECK(!access_check("u:r:tee:s0", gk, "file", "write", 1));
        CHECK(!access_check(fp, gk, "file", "write", 0));
        if (qsee) {
            const char *service = "u:r:tee:s0";
            const char *rpmb = "u:object_r:vendor_t540_rpmb_device:s0";
            CHECK(!access_check("u:r:vendor_init:s0", tee, "chr_file", "getattr", 1));
            CHECK(!access_check(service, "u:object_r:hwservicemanager_prop:s0", "file", "read", 1));
            CHECK(!access_check(service, "u:object_r:block_device:s0", "dir", "search", 1));
            CHECK(!access_check(service, "u:object_r:block_device:s0", "blk_file", "write", 0));
            CHECK(!access_check(service, rpmb, "blk_file", "open", 1));
            CHECK(!access_check(fp, rpmb, "blk_file", "open", 0));
            for (size_t j=0; j<sizeof(apps)/sizeof(*apps); ++j)
                CHECK(!access_check(apps[j], rpmb, "blk_file", "open", 0));
            if (vnd) {
                const char *node = "u:object_r:vndbinder_device:s0";
                const char *manager = "u:r:vndservicemanager:s0";
                const char *ops[] = {"open", "read", "write", "ioctl", "map"};
                for (size_t j=0; j<sizeof(ops)/sizeof(*ops); ++j)
                    CHECK(!access_check(service, node, "chr_file", ops[j], 1));
                CHECK(!access_check(service, manager, "binder", "call", 1));
                CHECK(!access_check(service, manager, "binder", "transfer", 1));
                puts("PASS TEE vendor Binder access");
            }
            if (ssd) {
                const char *storage = "u:object_r:vendor_t540_ssd_device:s0";
                CHECK(!access_check(service, storage, "blk_file", "open", 1));
                CHECK(!access_check(fp, storage, "blk_file", "open", 0));
                CHECK(!access_check(fp, fp, "netlink_socket", "create", 1));
                CHECK(!access_check(service, "u:object_r:vendor_t540_qsee_hwservice:s0",
                                    "hwservice_manager", "add", 1));
                for (size_t j=0; j<sizeof(apps)/sizeof(*apps); ++j)
                    CHECK(!access_check(apps[j], storage, "blk_file", "open", 0));
                puts("PASS SSD isolation, QSEE registration and Goodix socket");
            }
            puts("PASS Qualcomm service and RPMB isolation");
        }
        puts("PASS Goodix isolation and TEE Gatekeeper record permissions");
        return 0;
    }
    const char *src[] = {"u:r:system_app:s0","u:r:priv_app:s0:c512,c768",
                         "u:r:platform_app:s0:c512,c768","u:r:system_server:s0","u:r:surfaceflinger:s0",
                         "u:r:bootanim:s0", "u:r:hal_graphics_composer_default:s0",
                         "u:r:untrusted_app:s0:c512,c768"};
    const char *dst = "u:object_r:hal_graphics_allocator_default_tmpfs:s0";
    sepol_security_id_t s,t;
    sepol_security_class_t cls;
    if (!caf) CHECK(!sepol_context_to_sid(dst,strlen(dst)+1,&t));
    CHECK(!sepol_string_to_security_class("file",&cls));
    const char *perms[] = {"read","write","getattr","map","open","execute","create","unlink"};
    int errors = 0;
    if (caf) {
        const char *hwc = "u:r:hal_graphics_composer_default:s0";
        const char *allocator = "u:r:hal_graphics_allocator_default:s0";
        const char *qservice = "u:object_r:vendor_t540_qdisplay_service:s0";
        const char *gpu = "u:object_r:gpu_device:s0";
        const char *ion = "u:object_r:ion_device:s0";
        const char *clients_gpu[] = {hwc, allocator, src[4], src[5], src[7]};
        CHECK(!access_check(hwc,qservice,"service_manager","add",1));
        CHECK(!access_check(hwc,qservice,"service_manager","find",1));
        CHECK(!access_check(src[7],qservice,"service_manager","add",0));
        CHECK(!access_check(hwc,"u:object_r:vndbinder_device:s0","chr_file","open",1));
        for (size_t i=0;i<sizeof(clients_gpu)/sizeof(*clients_gpu);i++) {
            const char *client = clients_gpu[i];
            CHECK(!access_check(client,ion,"chr_file","open",1));
            CHECK(!access_check(client,ion,"chr_file","read",1));
            CHECK(!access_check(client,gpu,"chr_file","open",1));
            CHECK(!access_check(client,gpu,"chr_file","map",1));
            CHECK(!access_check(client,gpu,"chr_file","ioctl",1));
        }
        puts("PASS QService registration, graphics device and ION access");
    } else for (size_t i=0;i<sizeof(src)/sizeof(src[0]);i++) {
        CHECK(!sepol_context_to_sid(src[i],strlen(src[i])+1,&s));
        printf("%s allowed:",src[i]);
        for (int j=0;j<8;j++) {
            struct sepol_av_decision decision;
            sepol_access_vector_t perm;
            CHECK(!sepol_string_to_av_perm(cls,perms[j],&perm));
            CHECK(!sepol_compute_av(s,t,cls,perm,&decision));
            int allowed = !!(decision.allowed & perm);
            if (allowed) printf(" %s",perms[j]);
            if (allowed != (j<4 && i<(size_t)clients)) errors++;
        }
        puts("");
    }
    if (clients >= 6) {
        const char *diag = "u:r:vendor_t540_gfxdiag:s0";
        const char *kmsg = "u:object_r:kmsg_debug_device:s0";
        CHECK(!sepol_context_to_sid(diag,strlen(diag)+1,&s));
        CHECK(!sepol_context_to_sid(kmsg,strlen(kmsg)+1,&t));
        CHECK(!sepol_string_to_security_class("chr_file",&cls));
        const char *checks[] = {"write","getattr","open","read"};
        for (size_t j=0;j<4;j++) {
            struct sepol_av_decision decision;
            sepol_access_vector_t perm;
            CHECK(!sepol_string_to_av_perm(cls,checks[j],&perm));
            CHECK(!sepol_compute_av(s,t,cls,perm,&decision));
            CHECK(!!(decision.allowed & perm) == (j<2));
        }
        puts("PASS debug output via inherited fd only");
    }
    if (wlan) {
        const char *rmt = "u:r:vendor_t540_rmt:s0";
        const char *cal = "u:object_r:vendor_t540_modemst_block:s0";
        const char *fw = "u:object_r:vendor_t540_radio_block:s0";
        const char *clients[] = {"u:r:vendor_t540_cnss:s0","u:r:vendor_t540_pm:s0",
            "u:r:vendor_t540_proxy:s0","u:r:vendor_t540_pd:s0",
            "u:r:vendor_t540_tftp:s0","u:r:vendor_t540_irsc:s0", rmt};
        for (size_t i=0;i<sizeof(clients)/sizeof(*clients);i++) {
            CHECK(!access_check(clients[i],cal,"blk_file","write",0));
            CHECK(!access_check(clients[i],fw,"blk_file","write",0));
        }
        CHECK(!access_check("u:r:vendor_init:s0","u:object_r:vendor_t540_boot_wlan:s0","file","write",1));
        CHECK(!access_check("u:r:kernel:s0","u:object_r:vendor_t540_wifi_fw:s0","file","read",1));
        CHECK(!access_check("u:r:init:s0",fw,"blk_file","read",1));
        if (trial) {
            const char *watch = "u:r:vendor_t540_watch:s0";
            const char *shell = "u:r:shell:s0";
            const char *ready = "u:object_r:vendor_t540_rmt_prop:s0";
            CHECK(!access_check(watch,cal,"blk_file","read",0));
            CHECK(!access_check(watch,"u:object_r:vendor_t540_ssr_sysfs:s0","file","read",1));
            CHECK(!access_check(watch,"u:object_r:vendor_t540_guard_prop:s0","property_service","set",1));
            CHECK(!access_check(rmt,cal,"blk_file","open",1));
            CHECK(!access_check(rmt,cal,"blk_file","read",1));
            CHECK(!access_check(rmt,ready,"property_service","set",1));
            CHECK(!access_check(shell,ready,"property_service","set",0));
            CHECK(!access_check(shell,"u:object_r:vendor_t540_state_prop:s0","property_service","set",0));
            CHECK(!access_check(shell,"u:object_r:debug_prop:s0","property_service","set",1));
            CHECK(!access_check(shell,"u:object_r:vendor_t540_guard_prop:s0","property_service","set",0));
            CHECK(!access_check("u:r:vendor_t540_tftp:s0","u:object_r:vendor_t540_wifi_fw:s0","file","read",1));
            puts("PASS diagnostic request, readiness and guard isolation");
        }
        puts("PASS WLAN trigger, firmware access and no service block writes");
    }
    if (health) {
        const char *service = "u:r:hal_health_default:s0";
        const char *label = "u:object_r:sysfs_batteryinfo:s0";
        sepol_security_id_t expected;
        CHECK(!sepol_context_to_sid(service,strlen(service)+1,&s));
        CHECK(!sepol_context_to_sid(label,strlen(label)+1,&expected));
        CHECK(!sepol_string_to_security_class("file",&cls));
        const char *nodes[] = {
            "battery/type", "battery/status", "battery/capacity",
            "battery/present", "battery/voltage_now", "usb/online", "ac/online"
        };
        const char *access[] = {"getattr", "open", "read", "write"};
        for (size_t i=0;i<sizeof(nodes)/sizeof(*nodes);i++) {
            char path[160];
            int n=snprintf(path,sizeof(path),"/devices/platform/soc/soc:battery/power_supply/%s",nodes[i]);
            CHECK(n>0 && (size_t)n<sizeof(path));
            CHECK(!sepol_genfs_sid("sysfs",path,cls,&t));
            CHECK(t==expected);
            for (size_t j=0;j<4;j++) {
                struct sepol_av_decision decision;
                sepol_access_vector_t perm;
                CHECK(!sepol_string_to_av_perm(cls,access[j],&perm));
                CHECK(!sepol_compute_av(s,t,cls,perm,&decision));
                CHECK(!!(decision.allowed & perm)==(j<3));
            }
        }
        const char *generic = "u:object_r:sysfs:s0";
        sepol_security_id_t other;
        CHECK(!sepol_context_to_sid(generic,strlen(generic)+1,&other));
        struct sepol_av_decision decision;
        sepol_access_vector_t read_perm;
        CHECK(!sepol_string_to_av_perm(cls,"read",&read_perm));
        CHECK(!sepol_compute_av(s,other,cls,read_perm,&decision));
        CHECK(!(decision.allowed & read_perm));
        puts("PASS Samsung power supply labels and read-only health access");
    }
    return errors != 0;
}
