// Samsung SM-T540 only. Transport and address checks adapted from this
// device's postmarketos/radio/{transport.c,linux/qrtr.h,uio.c} on kernel 4.9.
#include "wire.h"
#include <android/log.h>
#include <errno.h>
#include <fcntl.h>
#include <grp.h>
#include <signal.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/prctl.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <sys/system_properties.h>
#include <unistd.h>

#define READY "vendor.t540.rmt.ready"
#define REPORT(message) __android_log_write(ANDROID_LOG_INFO, "T540RMT", message)
#define SYS_UIO "/sys/class/uio/uio0/"
enum { MSM_IPC = 27, IPC_NAME = 1, IPC_ID = 2, LOCAL_NODE = 1, RMT_UID = 2991 };

struct endpoint {
    uint16_t family, padding;
    uint8_t addrtype, kind[3];
    uint32_t node, port;
    uint8_t reserved;
};
_Static_assert(offsetof(struct endpoint, addrtype) == 4 &&
               offsetof(struct endpoint, node) == 8 &&
               sizeof(struct endpoint) == 20, "Samsung MSM IPC layout");

static volatile sig_atomic_t stopping;
static void stop(int sig) { (void)sig; stopping = 1; }

static bool snapshot(struct snapshots *ram) {
    static const char *const paths[PARTS] = {
        "/dev/block/by-name/modemst1", "/dev/block/by-name/modemst2",
        "/dev/block/by-name/fsc", "/dev/block/by-name/fsg"
    };
    static const unsigned expected_minor[PARTS] = {26, 27, 28, 8};
    for (unsigned i = 0; i < PARTS; ++i) {
        // Android by-name entries are symlinks. Check the actual fd before
        // reading, including the 2 MiB size, and close before publishing.
        int fd = open(paths[i], O_RDONLY | O_CLOEXEC);
        if (fd < 0) return false;
        struct stat st;
        bool valid = !fstat(fd, &st) && S_ISBLK(st.st_mode) &&
                     major(st.st_rdev) == 179 && minor(st.st_rdev) == expected_minor[i] &&
                     lseek(fd, 0, SEEK_END) == WINDOW;
        size_t used = 0;
        while (valid && used < WINDOW) {
            ssize_t n = pread(fd, ram->data[i] + used, WINDOW - used, used);
            if (n < 0 && errno == EINTR) continue;
            if (n <= 0) break;
            used += n;
        }
        close(fd);
        if (used != WINDOW) return false;
    }
    return true;
}

static bool check_field(const char *path, unsigned long expected) {
    FILE *f = fopen(path, "re");
    if (!f) return false;
    unsigned long value;
    char extra;
    bool ok = fscanf(f, "%lx %c", &value, &extra) == 1 && value == expected;
    fclose(f);
    return ok;
}

static void *map_uio(void) {
    // Match the opened character device to sysfs as well as validating the
    // window. Retry briefly when ueventd has not created the node yet.
    int fd = open("/dev/uio0", O_RDWR | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) return MAP_FAILED;
    struct stat st;
    FILE *f = fopen(SYS_UIO "dev", "re");
    unsigned maj, min;
    bool ok = f && fscanf(f, "%u:%u", &maj, &min) == 2 &&
              !fstat(fd, &st) && S_ISCHR(st.st_mode) &&
              major(st.st_rdev) == maj && minor(st.st_rdev) == min &&
              check_field(SYS_UIO "maps/map0/addr", UIO_BASE) &&
              check_field(SYS_UIO "maps/map0/size", WINDOW);
    if (f) fclose(f);
    void *p = ok ? mmap(NULL, WINDOW, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0) : MAP_FAILED;
    close(fd);
    return p;
}

static int publish(void) {
    struct endpoint service = {.family = MSM_IPC, .addrtype = IPC_NAME, .node = 14, .port = 1};
    int fd = socket(MSM_IPC, SOCK_DGRAM | SOCK_CLOEXEC, 0);
    if (fd < 0) return -1;
    if (bind(fd, (const struct sockaddr *)&service, sizeof(service)) ||
        setgroups(0, NULL) || setgid(RMT_UID) || setuid(RMT_UID) ||
        prctl(PR_SET_DUMPABLE, 0) || prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0)) {
        close(fd);
        return -1;
    }
    return fd;
}

static void serve(int fd, struct snapshots *ram, uint8_t *uio) {
    bool first_read = true, first_error = true;
    uint32_t peer_node = UINT32_MAX;
    while (!stopping) {
        uint8_t rx[4096], tx[REPLY_MAX];
        struct endpoint peer = {0};
        socklen_t sl = sizeof(peer);
        ssize_t n = recvfrom(fd, rx, sizeof(rx), 0, (struct sockaddr *)&peer, &sl);
        if (n < 0 && errno == EINTR) continue;
        if (n < 0) break;
        // Never allow HLOS loopback. Keep the remote node from the first
        // valid OPEN. Different modem client ports may share an open handle.
        if (!n || sl != sizeof(peer) || peer.family != MSM_IPC || peer.addrtype != IPC_ID ||
            peer.port >= UINT32_MAX - 1 || peer.node == LOCAL_NODE || peer.node == UINT32_MAX ||
            (peer_node != UINT32_MAX && peer.node != peer_node)) continue;
        size_t count = rmt_request(ram, uio, rx, (size_t)n, tx);
        if (!count) continue;
        if (tx[10] == 0 && rx[3] == 1) peer_node = peer.node;
        if (sendto(fd, tx, count, 0, (const struct sockaddr *)&peer, sl) != (ssize_t)count)
            break;
        if (tx[10] && first_error) {
            first_error = false;
            REPORT("request rejected");
        } else if (rx[3] == 3 && !tx[10]) {
            if (first_read) {
                first_read = false;
                REPORT("sector transfer accepted");
            }
        }
    }
}

int main(void) {
    struct sigaction action = {.sa_handler = stop};
    if (__system_property_set(READY, "0") || prctl(PR_SET_DUMPABLE, 0) ||
        sigaction(SIGTERM, &action, NULL) || sigaction(SIGINT, &action, NULL))
        return 1;
    uint8_t *uio = MAP_FAILED;
    for (int i = 0; i < 100 && !stopping; ++i) {
        uio = map_uio();
        if (uio != MAP_FAILED) break;
        usleep(100000);
    }
    if (uio == MAP_FAILED) {
        REPORT("UIO check failed");
        return 1;
    }
    struct snapshots *ram = mmap(NULL, sizeof(*ram), PROT_READ | PROT_WRITE,
                                 MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (ram == MAP_FAILED || madvise(ram, sizeof(*ram), MADV_DONTDUMP) || !snapshot(ram)) {
        REPORT("snapshot failed");
        return 1;
    }
    int fd = stopping ? -1 : publish();
    if (fd < 0 || __system_property_set(READY, "1")) {
        REPORT("publish failed");
        return 1;
    }
    REPORT("ready");
    serve(fd, ram, uio);
    __system_property_set(READY, "0");
    close(fd);
    munmap(ram, sizeof(*ram));
    munmap(uio, WINDOW);
    return stopping ? 0 : 1;
}
