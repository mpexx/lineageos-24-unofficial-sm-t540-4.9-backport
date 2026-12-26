// SPDX-License-Identifier: Apache-2.0
// RAM diagnostic only. Never pass host input to the child.
#include <sched.h>
#include <stdlib.h>
#include <sys/stat.h>
#include <sys/wait.h>

static int once(int fd) {
    if (mkdir("/km-used", 0700))
        return dprintf(fd, "T540 KM DENIED\n") < 0 ? -1 : 0;
    if (dprintf(fd, "T540 KM START\n") < 0) return -1;
    int trace = open("/sys/module/qcom_scm/parameters/milestone", O_RDONLY | O_CLOEXEC);
    if (trace < 0) return -1;
    pid_t pid = fork();
    if (pid < 0) { close(trace); return -1; }
    if (!pid) {
        if (unshare(CLONE_NEWNS)) _exit(26);
        execl("/bin/busybox", "busybox", "sh", "/once", (char *)NULL);
        _exit(27);
    }
    int status;
    int last = -1;
    for (;;) {
        char buf[16] = {0};
        if (pread(trace, buf, sizeof(buf)-1, 0) > 0) {
            int step = atoi(buf);
            if (step != last && step >= 0 && step <= 42) {
                dprintf(fd, "T540 STEP %d\n", step);
                last = step;
            }
        }
        pid_t done = waitpid(pid, &status, WNOHANG);
        if (done == pid) break;
        if (done < 0 && errno != EINTR) { close(trace); return -1; }
        usleep(10000);
    }
    close(trace);
    int code = WIFEXITED(status) ? WEXITSTATUS(status) : 128 + WTERMSIG(status);
    const char *label = "FAILED";
    switch (code) {
        case 20: label = "VM-OFFLINE"; break;
        case 21: label = "VERIFIED-NODELETE"; break;
        case 22: label = "VERIFIED"; break;
        case 23: label = "INIT-FAILED"; break;
        case 24: label = "GENERATE-FAILED"; break;
    }
    return dprintf(fd, "T540 KM %s %d\n", label, code) < 0 ? -1 : 0;
}
