// SPDX-License-Identifier: Apache-2.0
// CWJ1 QSEEComAPI transport candidate. Build separately from the diagnosis.
// Only the Samsung skeymast library is supported. No legacy /dev/ion ABI.
#include "../qsee/transport/session.h"
#include <pthread.h>
#include <stdbool.h>

struct QSEECom_handle { unsigned char *ion_sbuffer; };
struct connection {
    struct QSEECom_handle public;
    struct connection *next;
    int fd, mem;
    uint32_t sid, shm_id;
    size_t mapped;
};
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static struct connection *connections;
enum { HALF = 0x19080 };

#ifdef T540_ENTROPY_TEST
static int transfer = -ENODATA;
int t540_transfer_result(void) { return transfer; }
#define RECORD(rc) (transfer = (rc))
#else
#define RECORD(rc) ((void)0)
#endif

static int failure(int error) {
    errno = error;
    return -1;
}
static void erase(void *ptr, size_t n) {
    volatile unsigned char *p = ptr;
    while (n--) *p++ = 0;
}
static void dispose(struct connection *c) {
    if (c->public.ion_sbuffer) {
        erase(c->public.ion_sbuffer, c->mapped);
        munmap(c->public.ion_sbuffer, c->mapped);
    }
    if (c->mem >= 0) close(c->mem);
    if (c->fd >= 0) close(c->fd);
    free(c);
}
static struct connection **find(struct QSEECom_handle *handle) {
    struct connection **p = &connections;
    while (*p && &(*p)->public != handle) p = &(*p)->next;
    return p;
}

int QSEECom_start_app(struct QSEECom_handle **out, const char *path,
                     const char *name, uint32_t size) {
    if (!out || *out || !path || strcmp(path, "/vendor/firmware_mnt/image/") ||
        !name || strcmp(name, "skeymast") || size != 2 * HALF) return failure(EINVAL);
#ifdef T540_HAL_TEST
    // Stop a failed factory attempt before its automatic retries.
    static int started;
    if (started++) { puts("configfailed"); fflush(stdout); _exit(1); }
#endif
    pthread_mutex_lock(&lock);
    struct connection *c = calloc(1, sizeof(*c));
    int control = -1, err = ENOMEM;
    uint32_t loader;
    if (!c) goto fail;
    c->mem = c->fd = -1;
    control = endpoint(1);
    c->fd = endpoint(0);
    err = ENODEV;
    if (control < 0 || c->fd < 0) goto fail;
    struct tee_ioctl_shm_alloc_data shm = {.size = size};
    c->mem = ioctl(c->fd, TEE_IOC_SHM_ALLOC, &shm);
    err = errno;
    if (c->mem < 0) goto fail;
    err = EOVERFLOW;
    if (shm.size < size || shm.size > size + 65535) goto fail;
    c->mapped = shm.size;
    c->shm_id = shm.id;
    void *ptr = mmap(NULL, c->mapped, PROT_READ | PROT_WRITE, MAP_SHARED, c->mem, 0);
    err = errno;
    if (ptr == MAP_FAILED) goto fail;
    c->public.ion_sbuffer = ptr;
    memset(ptr, 0, c->mapped);
    int rc = session(control, &loader);
    err = -rc;
    if (rc) {
#ifdef T540_HAL_TEST
        puts(rc == -ENODEV ? "haloffline" : "loadfail");
        fflush(stdout);
        _exit(1);
#endif
        RECORD(rc);
        goto fail;
    }
    rc = session(c->fd, &c->sid);
    err = -rc;
    if (rc) goto fail;
    // The client holds the application reference after dropping the loader.
    if (finish(control, loader)) { err = errno; goto fail; }
    close(control);
    c->next = connections;
    connections = c;
    *out = &c->public;
    pthread_mutex_unlock(&lock);
    return 0;
fail:
    if (control >= 0) close(control);
    if (c) dispose(c);
    pthread_mutex_unlock(&lock);
    return failure(err ? err : EIO);
}

int QSEECom_set_bandwidth(struct QSEECom_handle *handle, bool high) {
    (void)high;
    pthread_mutex_lock(&lock);
    bool valid = handle && *find(handle);
    pthread_mutex_unlock(&lock);
    // No corresponding vote in this ACK driver. Do not report a vote as applied.
    return failure(valid ? EOPNOTSUPP : EINVAL);
}

int QSEECom_send_cmd(struct QSEECom_handle *handle, void *request, uint32_t n,
                     void *response, uint32_t m) {
    uintptr_t a = (uintptr_t)request, b = (uintptr_t)response;
    if (!handle || !a || !b || n != HALF || m != HALF || a % 64 || b % 64 ||
        a > UINTPTR_MAX - n || b > UINTPTR_MAX - m ||
        (a < b + m && b < a + n)) return failure(EINVAL);
    pthread_mutex_lock(&lock);
    struct connection *c = *find(handle);
    if (!c) { pthread_mutex_unlock(&lock); return failure(EINVAL); }
    uintptr_t base = (uintptr_t)c->public.ion_sbuffer, end = base + c->mapped;
    if ((a < end && base < a+n && a != base) ||
        (b < end && base < b+m && b != base+HALF)) {
        pthread_mutex_unlock(&lock);
        return failure(EINVAL);
    }
    // CWJ1 supplies its own buffers. Snapshot the request before touching SHM.
    unsigned char *copy = malloc(n);
    if (!copy) { pthread_mutex_unlock(&lock); return failure(ENOMEM); }
    memcpy(copy, request, n);
    memset(c->public.ion_sbuffer, 0, c->mapped);
    memcpy(c->public.ion_sbuffer, copy, n);
    erase(copy, n);
    free(copy);
    const size_t bytes = sizeof(struct tee_ioctl_invoke_arg) + 2 * sizeof(struct tee_ioctl_param);
    struct tee_ioctl_invoke_arg *call = calloc(1, bytes);
    if (!call) {
        erase(c->public.ion_sbuffer, c->mapped);
        pthread_mutex_unlock(&lock);
        return failure(ENOMEM);
    }
    call->session = c->sid;
    call->num_params = 2;
    call->params[0] = (struct tee_ioctl_param) {
        .attr = TEE_IOCTL_PARAM_ATTR_TYPE_MEMREF_INPUT, .a = 0, .b = n, .c = c->shm_id};
    call->params[1] = (struct tee_ioctl_param) {
        .attr = TEE_IOCTL_PARAM_ATTR_TYPE_MEMREF_OUTPUT, .a = HALF, .b = m, .c = c->shm_id};
    struct tee_ioctl_buf_data data = {.buf_ptr = (uintptr_t)call, .buf_len = bytes};
    int rc = ioctl(c->fd, TEE_IOC_INVOKE, &data);
    int err = rc < 0 ? errno : call->ret ? EIO : 0;
    if (!err && call->params[1].b != m) err = EIO;
    RECORD(-err);
    if (!err) memmove(response, c->public.ion_sbuffer + HALF, m);
    else memset(response, 0, m);
    free(call);
    // Preserve a response placed in the public buffer by a caller.
    erase(c->public.ion_sbuffer, response == c->public.ion_sbuffer + HALF ? HALF : c->mapped);
    pthread_mutex_unlock(&lock);
    return err ? failure(err) : 0;
}

int QSEECom_shutdown_app(struct QSEECom_handle **handle) {
    if (!handle || !*handle) return failure(EINVAL);
    pthread_mutex_lock(&lock);
    struct connection **p = find(*handle), *c = *p;
    if (!c) { pthread_mutex_unlock(&lock); return failure(EINVAL); }
    int rc = finish(c->fd, c->sid), err = errno;
    *p = c->next;
    *handle = NULL;
    dispose(c);
    pthread_mutex_unlock(&lock);
    return rc ? failure(err) : 0;
}
