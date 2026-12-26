// SPDX-License-Identifier: GPL-2.0-only
/* SM-T540 development only. The bootloader keeps DSI scanning reserved RAM. */
#include <linux/module.h>
#include <linux/of_address.h>
#include <linux/platform_device.h>
#include <drm/drm_atomic_helper.h>
#include <drm/drm_drv.h>
#include <drm/drm_fourcc.h>
#include <drm/drm_framebuffer.h>
#include <drm/drm_gem_framebuffer_helper.h>
#include <drm/drm_gem_shmem_helper.h>
#include <drm/drm_probe_helper.h>
#include <drm/drm_simple_kms_helper.h>

#define W 1200
#define H 1920
struct t540 {
	struct drm_device drm;
	struct drm_connector connector;
	struct drm_simple_display_pipe pipe;
	void __iomem *splash;
	u32 row[W];
};

static const struct drm_display_mode native = {
	DRM_MODE("1200x1920", DRM_MODE_TYPE_DRIVER | DRM_MODE_TYPE_PREFERRED,
		 150528, W, 1216, 1248, 1280, 0, H, 1928, 1936, 1960, 0, 0),
};

static int get_modes(struct drm_connector *c)
{
	struct drm_display_mode *m = drm_mode_duplicate(c->dev, &native);
	if (!m)
		return -ENOMEM;
	drm_mode_probed_add(c, m);
	return 1;
}

static const struct drm_connector_helper_funcs helper = { .get_modes = get_modes };
static const struct drm_connector_funcs connector = {
	.fill_modes = drm_helper_probe_single_connector_modes,
	.destroy = drm_connector_cleanup,
	.reset = drm_atomic_helper_connector_reset,
	.atomic_duplicate_state = drm_atomic_helper_connector_duplicate_state,
	.atomic_destroy_state = drm_atomic_helper_connector_destroy_state,
};

static int check(struct drm_simple_display_pipe *p, struct drm_plane_state *s,
		 struct drm_crtc_state *c)
{
	c->no_vblank = true;
	if (c->mode.hdisplay != W || c->mode.vdisplay != H)
		return -EINVAL;
	return 0;
}

static void update(struct drm_simple_display_pipe *p, struct drm_plane_state *old)
{
	struct t540 *t = container_of(p, struct t540, pipe);
	struct drm_plane_state *s = p->plane.state;
	struct drm_framebuffer *fb = s->fb;
	struct drm_gem_object *obj;
	struct iosys_map map = IOSYS_MAP_INIT_VADDR(NULL);
	u64 off;
	int y;

	if (!fb || !s->visible)
		return;
	obj = drm_gem_fb_get_obj(fb, 0);
	off = fb->offsets[0] + (u64)(s->src_y >> 16) * fb->pitches[0] +
		(u64)(s->src_x >> 16) * 4;
	if (!obj || off + (H - 1ULL) * fb->pitches[0] + W * 4 > obj->size ||
	    drm_gem_vmap(obj, &map))
		return;
	if (!map.is_iomem) {
		u32 fmt = fb->format->format;
		bool swap_rb = fmt == DRM_FORMAT_ABGR8888 || fmt == DRM_FORMAT_XBGR8888;

		dev_info_once(t->drm.dev, "First display update %p4cc\n", &fmt);
		for (y = 0; y < H; y++) {
			const u32 *row = map.vaddr + off + (u64)y * fb->pitches[0];
			int x;

			if (swap_rb) {
				for (x = 0; x < W; x++) {
					u32 v = row[x];
					t->row[x] = (v & 0xff00ff00) |
						((v & 255) << 16) | ((v >> 16) & 255);
				}
				row = t->row;
			}
			memcpy_toio(t->splash + y * W * 4, row, W * 4);
		}
	}
	drm_gem_vunmap(obj, &map);
}

static const struct drm_simple_display_pipe_funcs ops = {
	.check = check, .update = update,
};
static const struct drm_mode_config_funcs config = {
	.fb_create = drm_gem_fb_create,
	.atomic_check = drm_atomic_helper_check,
	.atomic_commit = drm_atomic_helper_commit,
};
DEFINE_DRM_GEM_FOPS(t540_fops);
static const struct drm_driver driver = {
	.fops = &t540_fops,
	.driver_features = DRIVER_GEM | DRIVER_MODESET | DRIVER_ATOMIC,
	DRM_GEM_SHMEM_DRIVER_OPS,
	.name = "t540drm", .desc = "SM-T540 boot display", .major = 1,
};
static int probe(struct platform_device *pdev)
{
	static const u32 formats[] = { DRM_FORMAT_XRGB8888, DRM_FORMAT_ARGB8888,
		DRM_FORMAT_XBGR8888, DRM_FORMAT_ABGR8888 };
	struct device *dev = &pdev->dev;
	struct resource r;
	struct t540 *t;
	struct drm_device *d;
	int ret;

	if (of_address_to_resource(dev->of_node, 0, &r) ||
	    r.start != 0x9c000000 || resource_size(&r) != W * H * 4)
		return -EINVAL;
	t = devm_drm_dev_alloc(dev, &driver, struct t540, drm);
	if (IS_ERR(t))
		return PTR_ERR(t);
	t->splash = devm_ioremap_wc(dev, r.start, resource_size(&r));
	if (!t->splash)
		return -ENOMEM;
	d = &t->drm;
	ret = drmm_mode_config_init(d);
	if (ret)
		return ret;
	d->mode_config.funcs = &config;
	d->mode_config.max_width = d->mode_config.max_height = 4096;
	drm_connector_helper_add(&t->connector, &helper);
	ret = drm_connector_init(d, &t->connector, &connector, DRM_MODE_CONNECTOR_DSI);
	if (ret)
		return ret;
	ret = drm_simple_display_pipe_init(d, &t->pipe, &ops, formats,
					   ARRAY_SIZE(formats), NULL, &t->connector);
	if (ret)
		return ret;
	drm_mode_config_reset(d);
	platform_set_drvdata(pdev, d);
	return drm_dev_register(d, 0);
}
static void detach(struct platform_device *pdev)
{
	struct drm_device *d = platform_get_drvdata(pdev);
	drm_dev_unregister(d);
	drm_atomic_helper_shutdown(d);
}
static const struct of_device_id ids[] = {
	{ .compatible = "samsung,t540-boot-display" }, {}
};
MODULE_DEVICE_TABLE(of, ids);
static struct platform_driver display = {
	.probe = probe, .remove = detach,
	.driver = { .name = "t540drm", .of_match_table = ids },
};
module_platform_driver(display);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("SM-T540 reserved boot display");
