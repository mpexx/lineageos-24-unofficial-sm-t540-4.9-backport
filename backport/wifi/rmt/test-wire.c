// Device-free conformance checks against linux-msm's service descriptions.
#include "wire.h"
#include "qmi_rmtfs.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static struct snapshots ram;
static uint8_t uio[WINDOW];
static uint8_t raw[4096], reply[REPLY_MAX];

static unsigned exchange(unsigned op, void *request, struct qmi_elem_info *req_ei,
                         void *response, struct qmi_elem_info *resp_ei) {
    struct qrtr_packet req = {.data = raw, .data_len = sizeof(raw)};
    // The pinned generated OPEN descriptor is intended for decoding only.
    // libqrtr expects a scalar QMI_STRING for encoding a top-level TLV.
    struct qmi_elem_info path[2] = {rmtfs_open_req_ei[0], {0}};
    path[0].array_type = NO_ARRAY;
    int n = qmi_encode_message(&req, QMI_REQUEST, op, 0x5bad, request,
                               op == QMI_RMTFS_OPEN ? path : req_ei);
    assert(n > 0);
    if (op == QMI_RMTFS_OPEN) {
        struct rmtfs_open_req decoded = {0};
        assert(qmi_decode_message(&decoded, NULL, &req, QMI_REQUEST, op, req_ei) >= 0);
        assert(!strcmp(decoded.path, ((struct rmtfs_open_req *)request)->path));
    }
    for (int i = 0; i < n; ++i)
        assert(!rmt_request(&ram, uio, raw, i, reply));
    size_t r = rmt_request(&ram, uio, raw, n, reply);
    assert(r >= 14 && r <= REPLY_MAX);
    struct qrtr_packet resp = {.data = reply, .data_len = r};
    unsigned txn = 0;
    assert(qmi_decode_message(response, &txn, &resp, QMI_RESPONSE, op, resp_ei) >= 0);
    assert(txn == 0x5bad);
    return ((struct rmtfs_qmi_result *)response)->result;
}
#define X(op, kind, req, resp) exchange(op, &(req), rmtfs_##kind##_req_ei, &(resp), rmtfs_##kind##_resp_ei)

int main(void) {
    const char *names[] = {"/boot/modem_fs1","/boot/modem_fs2","/boot/modem_fsc","/boot/modem_fsg"};
    struct rmtfs_open_req op = { .path = "/boot/other" };
    struct rmtfs_open_resp opened = {0};
    assert(X(1, open, op, opened) == 1 && !opened.caller_id_valid);
    for (unsigned i = 0; i < PARTS; ++i) {
        strcpy(op.path, names[i]);
        assert(X(1, open, op, opened) == 0 && opened.caller_id_valid && opened.caller_id == i);
    }
    struct rmtfs_alloc_buf_req a = { .caller_id = 0, .buff_size = WINDOW };
    struct rmtfs_alloc_buf_resp ar = {0};
    assert(!X(4, alloc_buf, a, ar) && ar.buff_address_valid && ar.buff_address == UIO_BASE);
    ++a.buff_size;
    assert(X(4, alloc_buf, a, ar));

    struct rmtfs_iovec_req io = {.caller_id = 0, .iovec_len = 2,
        .iovec = {{1, SECTOR, 1}, {4095, UIO_BASE + WINDOW - SECTOR, 1}}};
    struct rmtfs_iovec_resp ior = {0};
    ram.data[0][SECTOR] = 0x43;
    ram.data[0][WINDOW-1] = 0x25;
    assert(!X(3, iovec, io, ior));
    assert(uio[SECTOR] == 0x43 && uio[WINDOW-1] == 0x25);
    io.direction = 1;
    io.is_force_sync = 1;
    uio[SECTOR] = 0x61;
    assert(!X(3, iovec, io, ior));
    assert(ram.data[0][SECTOR] == 0x61 && ram.data[1][SECTOR] == 0);

    // Every invalid second range must also leave the first one untouched.
    uio[SECTOR] = 0x57;
    const struct rmtfs_iovec_entry bad[] = {
        {4096,0,1},{0,WINDOW,1},{0,UIO_BASE+WINDOW,1},{0,1,1},
        {0,UINT32_MAX,1},{0,0,UINT32_MAX},{UINT32_MAX,0,1},
        {4095,0,2},{0,UIO_BASE+WINDOW-SECTOR,2},
    };
    for (unsigned i = 0; i < sizeof(bad)/sizeof(*bad); ++i) {
        io.iovec[1] = bad[i];
        assert(X(3, iovec, io, ior) && ram.data[0][SECTOR] == 0x61);
    }
    io.iovec_len = 1;
    io.direction = 2;
    assert(X(3, iovec, io, ior));
    io.direction = 1;
    io.caller_id = UINT32_MAX;
    assert(X(3, iovec, io, ior));
    struct rmtfs_dev_error_req er = {.caller_id = 0};
    struct rmtfs_dev_error_resp es = {0};
    assert(!X(5, dev_error, er, es) && es.status_valid && es.status == 0);
    struct rmtfs_close_req c = {.caller_id = 0};
    struct rmtfs_close_resp cr = {0};
    assert(!X(2, close, c, cr));
    assert(X(2, close, c, cr));
    assert(X(5, dev_error, er, es));
    io.caller_id = 0;
    assert(X(3, iovec, io, ior));
    strcpy(op.path, names[0]);
    assert(!X(1, open, op, opened) && ram.data[0][SECTOR] == 0x61);
    const uint8_t duplicate[] = {0,1,0,2,0,14,0, 1,4,0,0,0,0,0, 1,4,0,0,0,0,0};
    assert(rmt_request(&ram,uio,duplicate,sizeof(duplicate),reply) == 14 && reply[10]);
    assert(ram.opened == 15);
    puts("RMTFS: five QMI methods, four known snapshots, read/write bounds, malformed requests OK");
}
