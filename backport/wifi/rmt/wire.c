// Message definitions follow linux-msm/rmtfs qmi_rmtfs.qmi. Validate all
// mandatory fields and both sides of *every* range before moving any data.
#include "wire.h"
#include <stdbool.h>
#include <string.h>

enum { OPEN = 1, CLOSE, RW, ALLOC, DEV_ERROR };
enum { OK = 0, INTERNAL = 1, MALFORMED = 2 };
struct field { const uint8_t *p; size_t len; };
static const char *const paths[PARTS] = {
    "/boot/modem_fs1", "/boot/modem_fs2", "/boot/modem_fsc", "/boot/modem_fsg"
};

static unsigned le16(const uint8_t *p) {
    return p[0] | ((unsigned)p[1] << 8);
}

static uint32_t le32(const uint8_t *p) {
    return le16(p) | ((uint32_t)le16(p + 2) << 16);
}

static int file_id(struct field path) {
    // QMI strings have no internal length here. Accept a single trailing NUL.
    if (path.len && path.p[path.len - 1] == 0) --path.len;
    for (int i = 0; i < PARTS; ++i)
        if (path.len == strlen(paths[i]) && !memcmp(paths[i], path.p, path.len))
            return i;
    return -1;
}

static int transfer(uint8_t *shadow, uint8_t *uio, bool write_ram, struct field vec) {
    if (!vec.len || vec.len != 1u + 12u * vec.p[0]) return MALFORMED;
    // The verified Samsung transport uses both relative and absolute UIO
    // addresses. No host-sized offsets or unchecked sector multiplication.
    for (unsigned pass = 0; pass < 2; ++pass) {
        for (unsigned i = 0; i < vec.p[0]; ++i) {
            const uint8_t *v = vec.p + 1 + 12 * i;
            uint32_t sector = le32(v), addr = le32(v + 4), count = le32(v + 8);
            if (addr >= UIO_BASE) addr -= UIO_BASE;
            if (addr % SECTOR || addr >= WINDOW || sector >= WINDOW / SECTOR ||
                count > WINDOW / SECTOR - sector || count > (WINDOW - addr) / SECTOR)
                return INTERNAL;
            if (pass == 0) continue;
            uint8_t *part = shadow + sector * SECTOR;
            if (write_ram) memcpy(part, uio + addr, count * SECTOR);
            else memcpy(uio + addr, part, count * SECTOR);
        }
    }
    return OK;
}

static int handle(struct snapshots *ram, uint8_t *uio, unsigned op,
                  const uint8_t *p, size_t length, uint64_t *value, size_t *width) {
    struct field tags[5] = {0};
    unsigned fields = op == RW ? 4 : op == ALLOC ? 2 : 1;
    while (length) {
        if (length < 3) return MALFORMED;
        unsigned t = p[0], n = le16(p + 1);
        if (!t || t > fields || tags[t].p || n > length - 3) return MALFORMED;
        tags[t] = (struct field){ p + 3, n };
        p += n + 3;
        length -= n + 3;
    }
    for (unsigned t = 1; t <= fields; t++)
        if (!tags[t].p) return MALFORMED;

    if (op == OPEN) {
        int id = file_id(tags[1]);
        if (id < 0) return INTERNAL;
        ram->opened |= 1u << id;
        *value = id;
        *width = 4;
        return OK;
    }
    if (tags[1].len != 4) return MALFORMED;
    uint32_t id = le32(tags[1].p);
    if (id >= PARTS || !(ram->opened & (1u << id))) return INTERNAL;
    switch (op) {
        case CLOSE:
            ram->opened &= ~(1u << id);
            return OK;
        case RW:
            if (tags[2].len != 1 || tags[4].len != 1 ||
                *tags[2].p > 1 || *tags[4].p > 1) return MALFORMED;
            return transfer(ram->data[id], uio, *tags[2].p, tags[3]);
        case ALLOC:
            if (tags[2].len != 4) return MALFORMED;
            if (le32(tags[2].p) > WINDOW) return INTERNAL;
            *value = UIO_BASE;
            *width = 8;
            return OK;
        case DEV_ERROR:
            *value = 0;
            *width = 1;
            return OK;
        default: return MALFORMED;
    }
}

size_t rmt_request(struct snapshots *ram, uint8_t *uio, const uint8_t *packet,
                   size_t length, uint8_t response[REPLY_MAX]) {
    if (length < 7 || packet[0] || le16(packet + 5) != length - 7) return 0;
    unsigned op = le16(packet + 3);
    if (op < OPEN || op > DEV_ERROR) return 0;
    uint64_t value = 0;
    size_t width = 0;
    int err = handle(ram, uio, op, packet + 7, length - 7, &value, &width);
    // QMI response header echoes transaction and opcode. Only metadata,
    // never partition contents, travels over the socket.
    memset(response, 0, REPLY_MAX);
    response[0] = 2;
    memcpy(response + 1, packet + 1, 4);
    response[7] = 2;
    response[8] = 4;
    response[10] = err != OK;
    response[12] = err;
    size_t used = 14;
    if (width && !err) {
        response[14] = 0x10;
        response[15] = width;
        for (size_t i = 0; i < width; ++i)
            response[17 + i] = value >> (8 * i);
        used = 17 + width;
    }
    response[5] = used - 7;
    return used;
}
