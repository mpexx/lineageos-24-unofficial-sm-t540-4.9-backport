// SPDX-License-Identifier: GPL-2.0-only
// One fixed app-directory query on an otherwise idle r03 diagnostic boot.
// No app registration, load, send, raw SMC, user input or key access.
#include <linux/firmware/qcom/qcom_scm.h>
#include <linux/module.h>
#include <linux/of.h>

static int __init t540_residency_init(void)
{
    struct device_node *mmc;
    u32 board[2], id = 0;
    int ret;

    if (!of_device_is_compatible(of_root, "samsung,gtactivexlwifi") ||
        of_property_read_u32_array(of_root, "qcom,board-id", board, 2) ||
        board[0] != 8 || board[1] != 3 || !qcom_scm_is_available()) {
        pr_info("T540 skeymast lookup: skipped\n");
        return 0;
    }
    mmc = of_find_node_by_path("/soc@0/mmc@7c4000");
    if (!mmc || of_device_is_available(mmc)) {
        of_node_put(mmc);
        return -ENODEV;
    }
    of_node_put(mmc);
    ret = qcom_scm_qseecom_app_get_id("skeymast", &id);
    if (!ret && id)
        pr_info("T540 skeymast lookup: resident\n");
    else if (ret == -ENOENT)
        pr_info("T540 skeymast lookup: notfound\n");
    else
        pr_info("T540 skeymast lookup: inconclusive\n");
    return 0;
}
module_init(t540_residency_init);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("SM-T540 r03 isolated skeymast residency test");
