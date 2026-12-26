// Only report fixed graphics events and relative code offsets from one crash.
#include <inttypes.h>
#include <stdio.h>
#include <string.h>

// Never copy message text, identifiers or arbitrary numbers to kmsg.
// Both graphics services run as AID_SYSTEM in this build.
static void display_event(unsigned uid, const char *tag, const char *line) {
    if (uid != 1000) return;
    static const struct { const char *tag, *needle, *code; } events[] = {
        {"T540GL", "egl_adreno615", "egl_adreno615"},
        {"T540GL", "egl_other", "egl_other"},
        {"qdgralloc", "Failed to open ion device", "ion_open_failed"},
        {"SDM", "Failed to load", "sdm_load_failed"},
        {"Adreno-GSL", "failed", "adreno_driver_error"},
        {"SurfaceFlinger", "produced a duplicate display ID", "duplicate"},
        {"SurfaceFlinger", "Failed to reconnect unknown", "reconnect"},
        {"SurfaceFlinger", "activeModeHwcId=unknown", "no_active_id"},
        {"SurfaceFlinger", "hwcModes={}", "empty_modes"},
        {"SurfaceFlinger", "HWC failed to report an active mode", "mode_mismatch"},
        {"SurfaceFlinger", "Failed to hotplug", "hotplug"},
        {"drmhwc", "No modes reported by KMS", "no_kms_modes"},
        {"drmhwc", "Skipping legacy SDE writeback connector", "sde_wb_skipped"},
        {"drmhwc", "Using legacy 8-bit plane alpha", "alpha8"},
        {"drmhwc", "Composite failed for pipeline Virtual", "virtual_fail"},
        {"drmhwc", "Failed to update display modes", "query_modes"},
        {"drmhwc", "Disabling display mode", "disabled_mode"},
        {"drmhwc", "Could not find active mode", "bad_config"},
        {"drmhwc", "Failed to init HwcDisplay", "init"},
        {"drmhwc", "Failed to create event worker", "vsync_worker"},
        {"drmhwc", "DRM_IOCTL_MODE_CREATE_DUMB", "create_dumb"},
        {"drmhwc", "DRM_IOCTL_MODE_MAP_DUMB", "map_dumb"},
        {"drmhwc", "Failed to mmap dumb buffer", "mmap_dumb"},
        {"drmhwc", "Failed to export dumb buffer", "export_dumb"},
        {"drmhwc", "import prime fd", "import_prime"},
        {"drmhwc", "could not create drm fb", "addfb"},
        {"drmhwc", "without a layer", "no_layer"},
        {"drmhwc", "No composition for blocking modeset", "no_plan"},
        {"drmhwc", "Failed to get property set", "properties"},
        {"drmhwc", "Failed to set output fence", "out_fence"},
        {"drmhwc", "Failed to set display mode", "set_mode"},
        {"drmhwc", "Failed to set composition", "planes"},
        {"drmhwc", "Failed to commit pset", "atomic"},
        {"drmhwc", "errno=22 ", "einval"},
        {"drmhwc", "errno=13 ", "eacces"},
        {"drmhwc", "errno=16 ", "ebusy"},
        {"drmhwc", "errno=28 ", "enospc"},
        {"drmhwc", "Composite failed for pipeline DSI", "dsi_fail"},
        {"drmhwc", "Composite failed for pipeline DP", "dp_fail"},
        {"drmhwc", "Blocking config failed", "blocking"},
    };
    static unsigned char seen[sizeof(events) / sizeof(events[0])];
    for (size_t i = 0; i < sizeof(seen); ++i) {
        if (!seen[i] && !strcmp(tag, events[i].tag) && strstr(line, events[i].needle)) {
            seen[i] = 1;
            dprintf(1, "T540GFX stage=%s\n", events[i].code);
        }
    }
}

static int report_line(const char *line) {
    const char *const libs[] = {
        "libc.so", "liblog.so", "libbase.so", "libutils.so", "libhwui.so",
        "libui.so", "libgui.so", "libEGL.so", "libGLESv2.so", "libvulkan.so",
        "libGLESv2_angle.so", "libEGL_angle.so", "vulkan.pastel.so",
        "mapper.minigbm.so", "libminigbm_gralloc.so", "libnativewindow.so",
        "libgraphicsenv.so", "libandroid_runtime.so", "libskia.so",
        "surfaceflinger", "libsurfaceflinger.so", "libcompositionengine.so",
        "libhidlbase.so", "libbinder.so", "libbinder_ndk.so", "libc++.so",
        "libc++_shared.so", "libGLESv1_CM_angle.so", "libdrm.so", "libgralloctypes.so",
        "android.hardware.graphics.composer3-V4-ndk.so", "libsync.so", "libvndksupport.so"
    };
    const char *const tokens[] = {
        "SIGSEGV", "SIGABRT", "SIGBUS", "SIGILL", "SIGSYS", "SIGTRAP",
        "EGL", "egl", "Vulkan", "Skia", "gralloc", "allocate", "mmap",
        "EACCES", "Permission denied", "Invalid argument", "invalid stride",
        "Failed to get memory", "Failed to make", "Failed to choose",
        "dequeueBuffer", "createSurface", "swapBuffers", "Failed to import"
    };
    if (strncmp(line, "signal ", 7) == 0 || strncmp(line, "Abort message:", 14) == 0) {
        for (size_t i = 0; i < sizeof(tokens)/sizeof(tokens[0]); ++i)
            if (strstr(line, tokens[i]))
                dprintf(1, "T540GFX token=%s\n", tokens[i]);
        return 0;
    }
    unsigned number;
    uint64_t pc;
    char path[256];
    if (sscanf(line, " #%3u pc %16" SCNx64 " %255s", &number, &pc, path) != 3 ||
        number >= 24 || pc >= 0x40000000) return 0;
    if (strncmp(path, "/system/", 8) && strncmp(path, "/apex/", 6) &&
        strncmp(path, "/vendor/", 8)) return 0;
    const char *base = strrchr(path, '/') + 1;
    for (size_t i = 0; i < sizeof(libs)/sizeof(libs[0]); ++i) {
        if (!strcmp(base, libs[i])) {
            dprintf(1, "T540GFX #%02u %s+0x%" PRIx64 "\n", number, libs[i], pc);
            return 1;
        }
    }
    return 0;
}

#ifndef HOST_TEST
#include <log/log_read.h>
#include <unistd.h>

static void check_display(void) {
    struct logger_list *logs = android_logger_list_open(LOG_ID_MAIN, ANDROID_LOG_NONBLOCK, 4096, 0);
    if (!logs) return;
    struct log_msg msg;
    int n;
    while ((n = android_logger_list_read(logs, &msg)) > 0) {
        size_t hdr = msg.entry.hdr_size, len = msg.entry.len;
        if (msg.entry.uid != 1000 || hdr < sizeof(msg.entry) || hdr + len > (size_t)n ||
            hdr + len > sizeof(msg.buf) || len < 4) continue;
        const unsigned char *p = msg.buf + hdr;
        if (p[0] < ANDROID_LOG_INFO || p[len - 1] != 0) continue;
        const unsigned char *end = memchr(p + 1, 0, len - 2);
        if (!end) continue;
        display_event(msg.entry.uid, (const char *)p + 1, (const char *)end + 1);
    }
    android_logger_list_free(logs);
}

int main(void) {
    // Sample before the first errors roll out of the ring buffer, then
    // pick up a possible retry and the completed crash report.
    sleep(2);
    check_display();
    sleep(6);
    check_display();
    dprintf(1, "T540GFX stage=checked\n");
    struct logger_list *logs = android_logger_list_open(LOG_ID_CRASH, ANDROID_LOG_NONBLOCK, 500, 0);
    if (!logs) return 1;
    struct log_msg msg;
    int32_t source = -1;
    unsigned frames = 0;
    int n;
    while ((n = android_logger_list_read(logs, &msg)) > 0) {
        size_t hdr = msg.entry.hdr_size;
        if (hdr < sizeof(msg.entry) || hdr + msg.entry.len > (size_t)n ||
            hdr + msg.entry.len > sizeof(msg.buf) || msg.entry.len < 9) continue;
        const unsigned char *p = msg.buf + hdr;
        if (p[0] != ANDROID_LOG_FATAL || memcmp(p + 1, "DEBUG", 6) ||
            p[msg.entry.len - 1] != 0) continue;
        const char *line = (const char *)p + 7;
        if (source < 0 && !strncmp(line, "pid: ", 5) &&
            (strstr(line, ">>> /system/bin/surfaceflinger <<<") ||
             strstr(line, "name: surfaceflinger ") || strstr(line, "name: RenderThread ")))
            source = msg.entry.pid;
        if (source > 0 && source == msg.entry.pid) frames += report_line(line);
        if (frames >= 16) break;
    }
    android_logger_list_free(logs);
    dprintf(1, "T540GFX render=%u frames=%u read=%d\n", (unsigned)(source > 0), frames, n);
    return 0;
}
#else
int main(void) {
    char line[1024];
    while (fgets(line, sizeof(line), stdin)) {
        unsigned uid;
        char tag[32];
        int pos;
        if (sscanf(line, "%u %31s %n", &uid, tag, &pos) == 2)
            display_event(uid, tag, line + pos);
        else
            report_line(line);
    }
    return 0;
}
#endif
