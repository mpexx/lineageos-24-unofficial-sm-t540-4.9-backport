// SPDX-License-Identifier: Apache-2.0
// Query only the standard Linux TEE driver interface. No TA operations.
#include <fcntl.h>
#include <linux/tee.h>
#include <stdio.h>
#include <sys/ioctl.h>
#include <unistd.h>

int main(void) {
    for (unsigned i = 0; i < 8; i++) {
        char path[32];
        snprintf(path, sizeof(path), "/dev/tee%u", i);
        int fd = open(path, O_RDWR | O_CLOEXEC | O_NOFOLLOW);
        if (fd < 0) continue;
        struct tee_ioctl_version_data info = {0};
        int rc = ioctl(fd, TEE_IOC_VERSION, &info);
        close(fd);
        if (!rc && info.impl_id == TEE_IMPL_ID_QTEE &&
            (info.gen_caps & TEE_GEN_CAP_OBJREF)) {
            puts("qtee-objref");
            return 0;
        }
    }
    puts("no-qtee");
    return 1;
}
