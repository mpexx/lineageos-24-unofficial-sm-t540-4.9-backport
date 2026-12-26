// Exercise the actual descriptor checks and short-read loop with no host
// devices, mounts, real calibration files, sockets, or Android services.
#include <assert.h>
#include <fcntl.h>
#include <stdbool.h>
#include <stdio.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <sys/mman.h>
#include <string.h>
#include <unistd.h>
#include "wire.h"

static int bad_id, short_read, denied, bad_length, bad_type, opened, closed;
static int uio_case, uio_closed;
static uint8_t window[WINDOW];
static const char *names[] = { "modemst1", "modemst2", "fsc", "fsg" };
static int fake_open(const char *path, int flags) {
    char expected[64];
    if (!strcmp(path, "/dev/uio0")) {
        assert(flags == (O_RDWR | O_CLOEXEC | O_NOFOLLOW));
        return uio_case == 1 ? -1 : 42;
    }
    assert(opened < PARTS);
    snprintf(expected, sizeof(expected), "/dev/block/by-name/%s", names[opened]);
    assert(!strcmp(path, expected) && flags == (O_RDONLY | O_CLOEXEC));
    if (opened == denied) return -1;
    return opened++;
}
static int fake_stat(int fd, struct stat *st) {
    if (fd == 42) {
        st->st_mode = uio_case == 2 ? S_IFBLK : S_IFCHR;
        st->st_rdev = makedev(250, uio_case == 3 ? 1 : 0);
        return 0;
    }
    const unsigned minors[] = {26, 27, 28, 8};
    st->st_mode = (fd == bad_type ? S_IFREG : S_IFBLK);
    st->st_rdev = makedev(179, fd == bad_id ? 1 : minors[fd]);
    return 0;
}
static off_t fake_seek(int fd, off_t off, int whence) {
    assert(!off && whence == SEEK_END);
    return fd == bad_length ? WINDOW-1 : WINDOW;
}
static ssize_t fake_read(int fd, void *data, size_t n, off_t off) {
    assert(fd >= 0 && fd < PARTS && off >= 0 && off + n == WINDOW);
    assert(bad_id != fd && bad_length != fd && bad_type != fd);
    if (fd == short_read && off) return 0;
    if (n > 8192) n = 8192;
    memset(data, fd + 1, n);
    return n;
}
static int fake_close(int fd) {
    if (fd == 42) { ++uio_closed; return 0; }
    assert(fd == closed++);
    return 0;
}

static FILE *fake_field(const char *path, const char *mode) {
    assert(!strcmp(mode, "re"));
    const char *v;
    if (!strcmp(path, "/sys/class/uio/uio0/dev")) v = "250:0\n";
    else if (!strcmp(path, "/sys/class/uio/uio0/maps/map0/addr"))
        v = uio_case == 4 ? "0xfe300000\n" : "0x00000000fe301000\n";
    else {
        assert(!strcmp(path,"/sys/class/uio/uio0/maps/map0/size"));
        v = uio_case == 5 ? "0x100000\n" : uio_case == 6 ? "0x200000oops" : "0x200000\n";
    }
    return fmemopen((void *)v, strlen(v), "r");
}
static void *fake_map(void *p, size_t size, int prot, int flags, int fd, off_t off) {
    assert(!p && size == WINDOW && prot == (PROT_READ | PROT_WRITE));
    assert(flags == MAP_SHARED && fd == 42 && off == 0 && !uio_case);
    return window;
}

#define main unused_android_main
#define open(path, flags) fake_open(path, flags)
#define fstat(fd, st) fake_stat(fd, st)
#define lseek(fd, off, pos) fake_seek(fd, off, pos)
#define pread(fd, data, len, off) fake_read(fd, data, len, off)
#define close(fd) fake_close(fd)
#define fopen fake_field
#define mmap fake_map
#include "rmtfs.c"
#undef main

int main(void) {
    static struct snapshots ram;
    int *cases[] = {&bad_id,&bad_type,&bad_length,&denied,&short_read};
    for (unsigned i = 0; i < sizeof(cases)/sizeof(*cases); i++) *cases[i] = -1;
    assert(snapshot(&ram) && opened == PARTS && opened == closed);
    for (int j = 0; j < PARTS; j++) {
        assert(ram.data[j][0] == j+1 && ram.data[j][WINDOW-1] == j+1);
        for (unsigned i = 0; i < sizeof(cases)/sizeof(*cases); i++) {
            *cases[i] = j;
            opened = closed = 0;
            assert(!snapshot(&ram) && opened == closed);
            *cases[i] = -1;
        }
    }
    for (uio_case = 0; uio_case <= 6; ++uio_case) {
        uio_closed = 0;
        assert(map_uio() == (uio_case ? MAP_FAILED : window));
        assert(uio_closed == (uio_case != 1));
    }
    puts("RMTFS: synthetic read-only snapshots, UIO window, 26 failure cases OK");
}
