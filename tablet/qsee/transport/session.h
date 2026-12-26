// SPDX-License-Identifier: Apache-2.0
#pragma once
#include <errno.h>
#include <fcntl.h>
#include <linux/tee.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>

static int endpoint(int privileged) {
    for (int i = 0; i < 32; ++i) {
        char path[40];
        snprintf(path, sizeof(path), "/dev/tee%s%d", privileged ? "priv" : "", i);
        int fd = open(path, O_RDWR | O_CLOEXEC);
        if (fd < 0) continue;
        struct tee_ioctl_version_data v = {};
        if (ioctl(fd, TEE_IOC_VERSION, &v) == 0 && v.impl_id == TEE_IMPL_ID_QSEECOM &&
            !!(v.gen_caps & TEE_GEN_CAP_PRIVILEGED) == privileged)
            return fd;
        close(fd);
    }
    return -1;
}

static int session(int fd, uint32_t *id) {
    static const char name[] = "skeymast";
    struct tee_ioctl_shm_alloc_data shm = {.size = sizeof(name)};
    int mem = ioctl(fd, TEE_IOC_SHM_ALLOC, &shm);
    if (mem < 0) return -errno;
    void *ptr = mmap(NULL, shm.size, PROT_READ | PROT_WRITE, MAP_SHARED, mem, 0);
    if (ptr == MAP_FAILED) {
        int error = errno;
        close(mem);
        return -error;
    }
    memcpy(ptr, name, sizeof(name));
    size_t bytes = sizeof(struct tee_ioctl_open_session_arg) + sizeof(struct tee_ioctl_param);
    struct tee_ioctl_open_session_arg *args = calloc(1, bytes);
    if (!args) {
        munmap(ptr, shm.size);
        close(mem);
        return -ENOMEM;
    }
    args->clnt_login = TEE_IOCTL_LOGIN_PUBLIC;
    args->num_params = 1;
    args->params[0].attr = TEE_IOCTL_PARAM_ATTR_TYPE_MEMREF_INPUT;
    args->params[0].b = sizeof(name);
    args->params[0].c = shm.id;
    struct tee_ioctl_buf_data data = {.buf_ptr = (uintptr_t)args, .buf_len = bytes};
    int ret = ioctl(fd, TEE_IOC_OPEN_SESSION, &data);
    ret = ret < 0 ? -errno : args->ret ? -EIO : 0;
    if (!ret) *id = args->session;
    free(args);
    munmap(ptr, shm.size);
    close(mem);
    return ret;
}

static inline int finish(int fd, uint32_t id) {
    struct tee_ioctl_close_session_arg arg = {.session = id};
    return ioctl(fd, TEE_IOC_CLOSE_SESSION, &arg);
}

