// SPDX-License-Identifier: GPL-2.0-only
// One-shot r03 diagnostic. No client commands, listener emulation or userspace API.
#include <crypto/sha2.h>
#include <linux/device.h>
#include <linux/firmware.h>
#include <linux/firmware/qcom/qcom_scm.h>
#include <linux/firmware/qcom/qcom_tzmem.h>
#include <linux/mm.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/soc/qcom/mdt_loader.h>
#include <linux/vmalloc.h>

#define T540_MDT_SIZE 7004
#define T540_IMG_SIZE 1236179
#define T540_MDT "skeymast.mdt"

static bool matches(const void *buf, size_t size, const char *hex)
{
	u8 actual[SHA256_DIGEST_SIZE], expected[SHA256_DIGEST_SIZE];

	if (hex2bin(expected, hex, sizeof(expected)))
		return false;
	sha256(buf, size, actual);
	return !memcmp(actual, expected, sizeof(actual));
}

static bool isolated_r03(void)
{
	struct device_node *mmc;
	u32 board[2];
	bool offline;

	if (!of_device_is_compatible(of_root, "samsung,gtactivexlwifi") ||
	    of_property_read_u32_array(of_root, "qcom,board-id", board, 2) ||
	    board[0] != 8 || board[1] != 3 || !qcom_scm_is_available())
		return false;
	mmc = of_find_node_by_path("/soc@0/mmc@7c4000");
	offline = mmc && !of_device_is_available(mmc);
	of_node_put(mmc);
	return offline;
}

static const char *test_lifetime(const void *image)
{
	const struct qcom_tzmem_pool_config cfg = {
		.initial_size = PAGE_ALIGN(T540_IMG_SIZE),
		.policy = QCOM_TZMEM_POLICY_STATIC,
	};
	struct qcom_tzmem_pool *pool;
	u32 id = 0, observed = 0;
	const char *result = "allocation";
	phys_addr_t start;
	void *buf;
	int ret;

	ret = qcom_scm_qseecom_app_get_id("skeymast", &observed);
	if (!ret)
		return "preexisting";
	if (ret != -ENOENT)
		return "lookup";
	pool = qcom_tzmem_pool_new(&cfg);
	if (IS_ERR(pool))
		return result;
	buf = qcom_tzmem_alloc(pool, T540_IMG_SIZE, GFP_KERNEL);
	if (!buf)
		goto release_pool;
	start = qcom_tzmem_to_phys(buf);
	/* Conservative DMA bounds for this diagnostic on legacy firmware. */
	if (!start || start > U32_MAX - (T540_IMG_SIZE - 1) ||
	    qcom_tzmem_to_phys(buf + T540_IMG_SIZE - 1) != start + T540_IMG_SIZE - 1) {
		result = "range";
		goto release_buf;
	}
	memcpy(buf, image, T540_IMG_SIZE);
	dma_wmb();
	pr_info("T540 skeymast verified, requesting authenticated start\n");
	ret = qcom_scm_qseecom_app_load(buf, T540_MDT_SIZE, T540_IMG_SIZE, &id);
	if (ret || !id) {
		pr_info("T540 skeymast start status %d\n", ret);
		/* No further calls, retries or reuse of the DMA buffer on uncertainty. */
		return ret == -EBUSY ? "busy" : ret == -EIO ? "rejected" : "startfail";
	}
	observed = 0;
	ret = qcom_scm_qseecom_app_get_id("skeymast", &observed);
	if (ret || observed != id)
		return "mismatch";
	pr_info("T540 skeymast start and directory match\n");
	if (qcom_scm_qseecom_app_shutdown(id))
		return "stopfail";
	if (qcom_scm_qseecom_app_get_id("skeymast", &observed) != -ENOENT)
		return "postcheck";
	result = "cycle";
release_buf:
	qcom_tzmem_free(buf);
release_pool:
	qcom_tzmem_pool_free(pool);
	return result;
}

static const char *verify_image(struct device *dev, const struct firmware *mdt, bool vm)
{
	const char *result = "segments";
	void *image;
	ssize_t ret;

	if (mdt->size != T540_MDT_SIZE ||
	    !matches(mdt->data, mdt->size, "ac527111a6260405e624c20a4d32847f57ac3f176df4676536e733affc8b1ed7"))
		return "metadata";
	if (qcom_mdt_get_image_size(mdt) != T540_IMG_SIZE)
		return "size";
	image = vzalloc(T540_IMG_SIZE);
	if (!image)
		return "allocation";
	if (vm && qcom_mdt_read_image(dev, mdt, T540_MDT, image, T540_IMG_SIZE - 1) != -ENOSPC) {
		result = "bounds";
		goto out;
	}
	ret = qcom_mdt_read_image(dev, mdt, T540_MDT, image, T540_IMG_SIZE);
	if (ret != T540_IMG_SIZE)
		goto out;
	if (!matches(image, ret, "00120dba63b6831d0f754b69539691f088ea1d27f4f45c3da0532b6f7fe86ff8")) {
		result = "digest";
		goto out;
	}
	result = vm ? "assembled" : test_lifetime(image);
out:
	vfree(image);
	return result;
}

static int __init t540_lifecycle_init(void)
{
	bool vm = of_device_is_compatible(of_root, "linux,dummy-virt");
	const char *result = "missing";
	const struct firmware *mdt;
	struct device *dev;

	if (!vm && !isolated_r03())
		return -ENODEV;
	dev = root_device_register("t540-mdt-test");
	if (IS_ERR(dev))
		return PTR_ERR(dev);
	if (!request_firmware_direct(&mdt, T540_MDT, dev)) {
		result = verify_image(dev, mdt, vm);
		release_firmware(mdt);
	}
	root_device_unregister(dev);
	pr_info("T540 skeymast lifecycle: %s\n", result);
	return 0;
}
module_init(t540_lifecycle_init);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("SM-T540 r03 isolated CWJ1 application lifecycle test");
