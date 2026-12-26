// SPDX-License-Identifier: Apache-2.0
// Fixed commands only. An optional RAM lab build adds a single gated test.
#include <errno.h>
#include <fcntl.h>
#include <linux/reboot.h>
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <termios.h>
#include <unistd.h>

#ifdef T540_ONCE
#include "../gki/once.h"
#endif

static int command(int fd, const char *line) {
#ifdef T540_ONCE
    if (!strcmp(line, "T540 KEYMINT ONCE")) return once(fd);
#endif
    const char *mode = NULL;
    if (!strcmp(line, "T540 STATUS")) {
        const char reply[] = "T540 CONTROL 1 status bootloader recovery\n";
        return write(fd, reply, sizeof(reply)-1) < 0 ? -1 : 0;
    }
    if (!strcmp(line, "T540 REBOOT BOOTLOADER")) mode = "bootloader";
    if (!strcmp(line, "T540 REBOOT RECOVERY")) mode = "recovery";
    if (!mode) return 0;
    char reply[80];
    int n = snprintf(reply, sizeof(reply), "T540 RESTART %s\n", mode);
    if (write(fd, reply, n) != n) return -1;
    tcdrain(fd);
    sleep(1);
    syscall(SYS_reboot, LINUX_REBOOT_MAGIC1, LINUX_REBOOT_MAGIC2,
            LINUX_REBOOT_CMD_RESTART2, mode);
    const char failed[] = "T540 RESTART FAILED\n";
    write(fd, failed, sizeof(failed)-1);
    return -1;
}

int main(int argc, char **argv) {
#ifdef T540_ONCE
    if (argc == 2 && !strcmp(argv[1], "--vm-check")) {
        if (command(STDOUT_FILENO, "T540 KEYMINT ONCE")) return 1;
        return command(STDOUT_FILENO, "T540 KEYMINT ONCE");
    }
#endif
    if (argc != 1) return 2;
    (void)argv;
    // Keep serving after carrier loss. Failed reads and writes reopen the port.
    signal(SIGHUP, SIG_IGN);
    signal(SIGPIPE, SIG_IGN);
    for (;;) {
        int fd = open("/dev/ttyGS0", O_RDWR | O_NOCTTY | O_CLOEXEC);
        if (fd < 0) { sleep(1); continue; }
        struct termios t;
        if (tcgetattr(fd, &t)) { close(fd); sleep(1); continue; }
        cfmakeraw(&t);
        t.c_cflag |= CLOCAL | CREAD;
        if (tcsetattr(fd, TCSANOW, &t)) { close(fd); sleep(1); continue; }
        char line[64];
        size_t used = 0;
        int discard = 0;
        unsigned char ch;
        while (read(fd, &ch, 1) == 1) {
            if (ch == '\n') {
                line[used] = 0;
                if (!discard && command(fd, line)) break;
                used = 0;
                discard = 0;
            } else if (ch == '\r') {
                continue;
            } else if (ch < 32 || ch > 126 || used == sizeof(line)-1) {
                discard = 1;
            } else if (!discard) {
                line[used++] = ch;
            }
        }
        close(fd);
        sleep(1);
    }
}
