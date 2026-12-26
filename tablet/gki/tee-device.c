// SPDX-License-Identifier: GPL-2.0-only
// Only expose the Samsung backend on the tested board. SCM may bind later.
#include <linux/of.h>
static int __init t540_register(void)
{
	struct platform_device *pdev;
	u32 board[2];
	int ret;

	if (of_device_is_compatible(of_root, "linux,dummy-virt"))
		return 0;
	if (!of_device_is_compatible(of_root, "samsung,gtactivexlwifi") ||
	    of_property_read_u32_array(of_root, "qcom,board-id", board, 2) ||
	    board[0] != 8 || board[1] != 3)
		return -ENODEV;

	ret = platform_driver_register(&qseecom_tee_driver);
	if (ret)
		return ret;
	pdev = platform_device_register_simple("qcom_qseecom_tee", PLATFORM_DEVID_NONE, NULL, 0);
	if (IS_ERR(pdev)) {
		platform_driver_unregister(&qseecom_tee_driver);
		return PTR_ERR(pdev);
	}
	return 0;
}
module_init(t540_register);
