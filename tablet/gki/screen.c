// SPDX-License-Identifier: GPL-2.0-only
// RAM diagnosis only. Display short progress lines in the reserved r03 splash.
#include <linux/module.h>
#include <linux/io.h>
#include <linux/of_address.h>
#include "glyphs.h"
static void __iomem *fb;
static unsigned int row;
static DEFINE_MUTEX(screen_lock);

static int line_set(const char *text, const struct kernel_param *param)
{
	unsigned int x, y, i;
	static u32 pixels[1200];

	if (!fb)
		return -ENODEV;
	mutex_lock(&screen_lock);
	for (y = 0; y < 32; y++) {
		memset(pixels, 0, sizeof(pixels));
		for (i = 0; i < 75 && text[i] && text[i] != '\n'; i++) {
			u8 bits = glyphs[16 * (u8)text[i] + y / 2];
			for (x = 0; x < 16; x++)
				if (bits & (0x80 >> (x / 2)))
					pixels[i * 16 + x] = 0xffffffff;
		}
		memcpy_toio(fb + (96 + row * 32 + y) * 4800, pixels, sizeof(pixels));
	}
	row = (row + 1) % 57;
	mutex_unlock(&screen_lock);
	return 0;
}
static const struct kernel_param_ops line_ops = { .set = line_set };
module_param_cb(line, &line_ops, NULL, 0200);

static int __init screen_init(void)
{
	struct device_node *np;
	struct resource r;
	u32 board[2];
	bool ok;

	if (of_device_is_compatible(of_root, "linux,dummy-virt"))
		return 0;
	if (!of_device_is_compatible(of_root, "samsung,gtactivexlwifi") ||
	    of_property_read_u32_array(of_root, "qcom,board-id", board, 2) ||
	    board[0] != 8 || board[1] != 3)
		return -ENODEV;
	np = of_find_node_by_path("/reserved-memory/reserved@9c000000");
	ok = np && of_property_read_bool(np, "no-map") &&
	     !of_address_to_resource(np, 0, &r) && r.start == 0x9c000000 &&
	     resource_size(&r) == 0x2300000;
	of_node_put(np);
	if (!ok)
		return -ENODEV;
	np = of_find_node_by_path("/chosen/framebuffer@9c000000");
	ok = np && of_device_is_compatible(np, "simple-framebuffer") &&
	     !of_address_to_resource(np, 0, &r) && r.start == 0x9c000000 &&
	     resource_size(&r) == 4800 * 1920;
	of_node_put(np);
	if (!ok)
		return -ENODEV;
	fb = ioremap_wc(r.start, resource_size(&r));
	if (!fb)
		return -ENOMEM;
	return line_set("SM-T540 GKI 6.18 RAM init", NULL);
}
module_init(screen_init);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("SM-T540 r03 RAM test status display");
