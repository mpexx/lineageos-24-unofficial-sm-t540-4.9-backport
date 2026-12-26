// SPDX-License-Identifier: GPL-2.0-only
// Only the diagnostic RAM system. The board's stock kernel-client list stays intact.
#include <linux/of.h>
static struct platform_device *t540_tee;

static int __init t540_tee_register(void)
{
	struct device_node *mmc;
	u32 board[2];
	bool offline;
	int ret;

	if (!of_device_is_compatible(of_root, "linux,dummy-virt")) {
		if (!of_device_is_compatible(of_root, "samsung,gtactivexlwifi") ||
		    of_property_read_u32_array(of_root, "qcom,board-id", board, 2) ||
		    board[0] != 8 || board[1] != 3 || !qcom_scm_is_available())
			return -ENODEV;
		mmc = of_find_node_by_path("/soc@0/mmc@7c4000");
		offline = mmc && !of_device_is_available(mmc);
		of_node_put(mmc);
		if (!offline)
			return -ENODEV;
	}
	ret = platform_driver_register(&qseecom_tee_driver);
	if (ret)
		return ret;
	t540_tee = platform_device_register_simple("qcom_qseecom_tee", PLATFORM_DEVID_NONE, NULL, 0);
	if (IS_ERR(t540_tee)) {
		platform_driver_unregister(&qseecom_tee_driver);
		return PTR_ERR(t540_tee);
	}
	return 0;
}
module_init(t540_tee_register);
