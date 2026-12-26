"""Instrument a private copy of the vendor module for the RAM test only."""
from pathlib import Path
import shutil

src = Path("work/vendor-kmi")
dst = Path("work/trace-kmi")
dst.mkdir(exist_ok=True)
for pattern in ("Makefile", "*.h", "*.c"):
    for path in src.glob(pattern):
        if not path.name.endswith(".mod.c"):
            shutil.copyfile(path, dst/path.name)

p = dst/"qsee-core.c"
s = p.read_text()
pos = s.index("#define QSEECOM_TEE_MAX_APP_NAME")
s = s[:pos] + "extern void t540_mark_step(unsigned int n);\n" + s[pos:]

def wrap(n, start):
    global s
    if s.count(start) != 1:
        raise ValueError(start)
    a = s.index(start)
    b = s.index(";", a)+1
    s = s[:a] + "{ t540_mark_step(%d); " % n + s[a:b] + " t540_mark_step(%d); }" % (n+1) + s[b:]

for n, start in enumerate((
    "ret = qseecom_tee_open(ctx);",
    "ret = tee_dyn_shm_alloc_helper(",
    "ret = firmware_request_nowarn(",
    "len = qcom_mdt_get_image_size(",
    "pool = qcom_tzmem_pool_new(&pool_config);",
    "stage = qcom_tzmem_alloc(",
    "stage_phys = qcom_tzmem_to_phys(",
    "len = qcom_mdt_read_image(",
    "ret = qcom_scm_qseecom_app_load(",
    "qcom_tzmem_free(stage);",
    "ret = qseecom_tee_app_remember(",
    "app_id = qseecom_tee_app_get(",
    "bp = qcom_tzmem_pool_new(",
    "b = qcom_tzmem_alloc(",
    "ret = qcom_scm_qseecom_app_send(",
    "memcpy(rsp, b + req_size, rsp_size);",
    "qcom_tzmem_free(b);",
), 1):
    wrap(2*n, start)
p.write_text(s)

# Track only the non-atomic, five-argument QSEE application request.
p = dst/"qcom_scm-smc.c"
s = p.read_text()
pos = s.index("static DEFINE_MUTEX")
s = s[:pos] + """
#include <linux/module.h>
static unsigned int milestone;
module_param(milestone, uint, 0400);
void t540_mark_step(unsigned int n);
void t540_mark_step(unsigned int n)
{
    WRITE_ONCE(milestone, n);
    msleep(100);
}
EXPORT_SYMBOL_GPL(t540_mark_step);
""" + s[pos:]
s = s.replace("int arglen = desc->arginfo & 0xf;", """int arglen = desc->arginfo & 0xf;
    bool trace = !atomic && desc->owner == 48 && desc->cmd == 1 && arglen == 5;""")
for n, start in ((36, "args_virt = qcom_tzmem_alloc("),
                 (38, "smc.args[SCM_SMC_LAST_REG_IDX] = qcom_tzmem_to_phys("),
                 (40, "ret = __scm_smc_do(dev,")):
    wrap(n, start)
s = s.replace("{ t540_mark_step(", "{ if (trace) t540_mark_step(").replace("; t540_mark_step(", "; if (trace) t540_mark_step(")
s = s.replace("{ if (trace) t540_mark_step(40);", """if (trace) {
        phys_addr_t ext = smc.args[SCM_SMC_LAST_REG_IDX];
        if (!ext || ext > U32_MAX - SCM_SMC_N_EXT_ARGS * sizeof(u64) ||
            !desc->args[1] || !desc->args[3] ||
            desc->args[3] != desc->args[1] + desc->args[2] ||
            desc->args[3] + desc->args[4] > (1ULL << 32)) {
            t540_mark_step(42);
            return -ERANGE;
        }
        dma_wmb();
    }
    { if (trace) t540_mark_step(40);""")
p.write_text(s)
