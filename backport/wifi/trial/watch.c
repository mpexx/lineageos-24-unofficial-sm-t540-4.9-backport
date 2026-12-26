// Monitor Samsung's existing modem SSR counter without opening the modem.
#include <fcntl.h>
#include <stdio.h>
#include <errno.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#ifdef __ANDROID__
#include <sys/system_properties.h>
#define MODEM_NODE "/sys/devices/platform/soc/4080000.qcom,mss/"
#endif

// The two attributes in subsystem_restart.c always include a final newline.
// Treat short, malformed or missing values as a failed check.
static int matches(int dir, const char *path, const char *expected) {
    char value[16];
    int fd = openat(dir, path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) return 0;
    ssize_t n = read(fd, value, sizeof(value));
    return close(fd) == 0 && n == (ssize_t)strlen(expected) &&
           memcmp(value, expected, strlen(expected)) == 0;
}

// Kernel probe order differs between recovery and Android. Pin one directory.
static int find_modem(void) {
    int selected = -1;
    for (unsigned i = 0; i < 32; ++i) {
        char path[128];
        snprintf(path, sizeof(path), MODEM_NODE "subsys%u", i);
        int node = open(path, O_RDONLY | O_CLOEXEC | O_DIRECTORY | O_NOFOLLOW);
        if (node < 0 && errno == ENOENT) continue;
        if (node < 0 || !matches(node, "name", "modem\n") || selected >= 0) {
            if (node >= 0) close(node);
            if (selected >= 0) close(selected);
            return -1;
        }
        selected = node;
    }
    return selected;
}

static int healthy(int node) {
    return matches(node, "name", "modem\n") && matches(node, "crash_count", "0\n");
}

int main(void) {
    const struct timespec interval = {.tv_sec = 0, .tv_nsec = 250000000};
    int node = find_modem();
    if (node < 0) return 1;
    int result = 1;
    if (healthy(node)) {
        result = 2;
        if (__system_property_set("vendor.t540.radio.guarded", "1") == 0) {
            while (nanosleep(&interval, NULL) == 0 && healthy(node)) {}
            result = 3;
        }
    }
    close(node);
    return result;
}
