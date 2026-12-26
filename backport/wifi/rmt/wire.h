// Samsung SM-T540, RMTFS QMI service 14 version 1 (instance 0).
#pragma once
#include <stddef.h>
#include <stdint.h>

enum { PARTS = 4, WINDOW = 0x200000, SECTOR = 512, REPLY_MAX = 25 };
#define UIO_BASE UINT32_C(0xfe301000)
struct snapshots {
    uint8_t data[PARTS][WINDOW];
    unsigned opened;
};

// The caller authenticates the non-local MSM IPC peer. No device I/O here.
size_t rmt_request(struct snapshots *ram, uint8_t *uio, const uint8_t *packet,
                   size_t length, uint8_t response[REPLY_MAX]);
