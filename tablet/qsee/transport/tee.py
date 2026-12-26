"""Generate the optional external TEE front-end from the same pinned source."""
from pathlib import Path
import hashlib
import re

root = Path(__file__).resolve().parents[3]
work = root/"work/qsee/transport"
diff = (work/"tee.diff").read_bytes()
if hashlib.sha256(diff).hexdigest() != "6efd0b5fc73b6d0bad38c1f50d47077a4718169be6ab32fa0c8871b6f76fae74":
    raise SystemExit("Unexpected TEE source")
lines = diff.decode().split("+++ b/drivers/tee/qseecom/core.c\n")[1].split("diff --git")[0].splitlines()[1:]
if len(lines) != 1934 or not all(line.startswith("+") for line in lines):
    raise SystemExit("Unexpected core.c")
core = "".join(line[1:] + "\n" for line in lines)
core = re.sub(r'kzalloc_obj\((\*\w+)\)', r'kzalloc(sizeof(\1), GFP_KERNEL)', core)
out = work/"tee"
out.mkdir(exist_ok=True)
(out/"core.c").write_text(core)
(out/"Makefile").write_text("obj-m := qseecomtee.o\nqseecomtee-objs := core.o\nccflags-y += -DTEE_IMPL_ID_QSEECOM=5\n")

# A second, restricted build for the RAM-only Android client test. Keep only the
# session operations. No invoke, listener callbacks, other names or data payloads.
def replace_once(old, new):
    global core
    if core.count(old) != 1:
        raise SystemExit(f"Unexpected TEE source around {old!r}")
    core = core.replace(old, new)

for field, fn in (("invoke_func","invoke_func"), ("supp_recv","supp_recv"), ("supp_send","supp_send")):
    replace_once(f"\t.{field} = qseecom_tee_{fn},\n", "")
    replace_once(f"static int qseecom_tee_{fn}(", f"static int __maybe_unused qseecom_tee_{fn}(")
# The privileged endpoint can only load. Exclude all listener registrations.
a = core.index("static int qseecom_tee_supp_open_session(")
b = core.index("\n}",a)
c = core.index("\n{",a)
core = core[:c] + """
{
	if (!qseecom_tee_uuid_is_null(arg->uuid))
		return -EINVAL;
	return qseecom_tee_supp_load_app(ctx, arg, param);""" + core[b:]
replace_once("static int qseecom_tee_listener_service(", "static int __maybe_unused qseecom_tee_listener_service(")
replace_once("if (!size || size > name_len)", """if (size != sizeof("skeymast") || size > name_len ||
	    param->u.memref.shm_offs || size > tee_shm_get_size(param->u.memref.shm))""")
replace_once("strscpy(name, va, name_len);", """memcpy(name, va, size);
	if (memcmp(name, "skeymast", sizeof("skeymast")))
		return -EPERM;""")
# Validate only the bounded local copy, never re-read an untrusted string.
a = core.index("\tif (strnlen(va, size)")
b = core.index("\tmemcpy(name, va, size);",a)
core = core[:a] + core[b:]
replace_once("if (!app_id) {\n\t\tret = qcom_scm_qseecom_app_get_id", """if (!app_id) {
		if (!qcom_scm_is_available())
			return -ENOENT;
		ret = qcom_scm_qseecom_app_get_id""")
replace_once('snprintf(fw_name, sizeof(fw_name), "%s.mdt", app_name);', '''if (!qcom_scm_is_available())
		return -ENODEV;
	snprintf(fw_name, sizeof(fw_name), "%s.mdt", app_name);''')
replace_once("qtee->mempool = devm_qcom_tzmem_pool_new(dev, &pool_config);",
             "if (qcom_scm_is_available())\n\t\tqtee->mempool = devm_qcom_tzmem_pool_new(dev, &pool_config);")
replace_once("if (len > QSEECOM_TEE_MAX_IMAGE) {", """if (!split || mdt_len != 7004 || len != 1236179) {
		ret = -EINVAL;
		goto out_release;
	}
	if (len > QSEECOM_TEE_MAX_IMAGE) {""")
replace_once("if (split) {\n\t\tlen = qcom_mdt_read_image", """if (!stage_phys || img_phys > U32_MAX - (img_len - 1)) {
		len = -ERANGE;
	} else if (split) {
		len = qcom_mdt_read_image""")
replace_once("module_platform_driver(qseecom_tee_driver);", Path(__file__).with_name("session-module.c").read_text())
out = work/"sessions"
out.mkdir(exist_ok=True)
(out/"core.c").write_text(core)
(out/"Makefile").write_text("obj-m := t540_sessions.o\nt540_sessions-objs := core.o\nccflags-y += -DTEE_IMPL_ID_QSEECOM=5\n")

# Dedicated one-call test. No address patching, no listener registration.
replace_once("static int __maybe_unused qseecom_tee_invoke_func(",
             "static int qseecom_tee_invoke_func(")
replace_once("\t.close_session = qseecom_tee_close_session,",
             "\t.close_session = qseecom_tee_close_session,\n\t.invoke_func = qseecom_tee_invoke_func,")
replace_once("if (arg->func)\n\t\treturn -EINVAL;", """static atomic_t sent = ATOMIC_INIT(0);
	if (arg->func || arg->num_params != 2 ||
	    param[0].attr != TEE_IOCTL_PARAM_ATTR_TYPE_MEMREF_INPUT ||
	    param[1].attr != TEE_IOCTL_PARAM_ATTR_TYPE_MEMREF_OUTPUT ||
	    param[0].u.memref.shm != param[1].u.memref.shm ||
	    param[0].u.memref.shm_offs || param[1].u.memref.shm_offs != 102528 ||
	    param[0].u.memref.size != 102528 || param[1].u.memref.size != 102528)
		return -EINVAL;
	if (atomic_xchg(&sent, 1))
		return -EALREADY;""")
replace_once("ret = qcom_scm_qseecom_app_send(app_id, b, req_size,", """if (!qcom_tzmem_to_phys(b) ||
		    qcom_tzmem_to_phys(b) > U32_MAX - (need - 1)) {
			ret = -ERANGE;
			goto out_free;
		}
		ret = qcom_scm_qseecom_app_send(app_id, b, req_size,""")
replace_once("out_free:\n\t\tqcom_tzmem_free(b);",
             "out_free:\n\t\tmemzero_explicit(b, bc.initial_size);\n\t\tqcom_tzmem_free(b);")
out = work/"entropy"
out.mkdir(exist_ok=True)
(out/"core.c").write_text(core)
(out/"Makefile").write_text("obj-m := t540_entropy.o\nt540_entropy-objs := core.o\nccflags-y += -DTEE_IMPL_ID_QSEECOM=5\n")

# One Samsung factory configuration and a single addRngEntropy request.
replace_once("if (atomic_xchg(&sent, 1))", "if (atomic_inc_return(&sent) > 2)")
out = work/"halcheck"
out.mkdir(exist_ok=True)
(out/"core.c").write_text(core)
(out/"Makefile").write_text("obj-m := t540_halcheck.o\nt540_halcheck-objs := core.o\nccflags-y += -DTEE_IMPL_ID_QSEECOM=5\n")

# Bounded in-process KeyMint interoperability test. No external clients.
replace_once("if (atomic_inc_return(&sent) > 2)", "if (atomic_inc_return(&sent) > 12)")
out = work/"kmcheck"
out.mkdir(exist_ok=True)
(out/"core.c").write_text(core)
(out/"Makefile").write_text("obj-m := t540_kmcheck.o\nt540_kmcheck-objs := core.o\nccflags-y += -DTEE_IMPL_ID_QSEECOM=5\n")

# GKI vendor module. Retain the single TA, exact buffer geometry and cleanup.
# The RAM test client is bounded separately. A published HAL needs repeated calls.
replace_once("static atomic_t sent = ATOMIC_INIT(0);", "")
replace_once("if (atomic_inc_return(&sent) > 12)\n\t\treturn -EALREADY;", "")
replace_once(Path(__file__).with_name("session-module.c").read_text(),
             (root/"tablet/gki/tee-device.c").read_text())
replace_once("if (qcom_scm_is_available())\n\t\tqtee->mempool =",
             "if (!qcom_scm_is_available())\n\t\treturn -EPROBE_DEFER;\n\tqtee->mempool =")
(work/"tee/t540.c").write_text(core)
