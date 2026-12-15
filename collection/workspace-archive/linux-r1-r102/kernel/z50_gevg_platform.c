// SPDX-License-Identifier: GPL-2.0
/* Memory bring-up for the Nikon Z50 vector engine. No MMIO during probe. */
#include <linux/dma-mapping.h>
#include <linux/module.h>
#include <linux/of_reserved_mem.h>
#include <linux/platform_device.h>
#include <linux/sizes.h>
#include <linux/iopoll.h>
#include <linux/ktime.h>
#include <linux/mutex.h>
#include "z50_gevg_fill.h"

/* All addresses for the first job must stay inside the same private arena.
 * Leave space on both sides of the target for pixel overrun checks. */
#define TARGET_OFFSET (SZ_64K + 64)
#define SCRATCH_OFFSET SZ_4M
#define MASK_OFFSET SZ_2M
#define SURFACE_WORDS (720 * 480)
#define GUARD_WORDS 16
#define BENCH_COUNT 16

struct z50_gevg {
	void *arena;
	dma_addr_t dma;
	struct mutex lock;
	bool attempted;
	unsigned int submitted;
	int draw_result;
};

static ssize_t dma_probe_show(struct device *dev, struct device_attribute *attr,
			      char *buf)
{
	struct z50_gevg *g = dev_get_drvdata(dev);
	dma_addr_t target = g->dma + TARGET_OFFSET;
	dma_addr_t scratch = g->dma + SCRATCH_OFFSET;

	return sysfs_emit(buf, "arena=%pad bytes=%u target=%pad scratch=%pad cpu_readback=ok submitted=%u\n",
			  &g->dma, (unsigned int)SZ_8M, &target, &scratch, READ_ONCE(g->submitted));
}
static DEVICE_ATTR_RO(dma_probe);

static int verify_surface(u32 *pixels)
{
	int i;

	dma_rmb();
	for (i = -GUARD_WORDS; i < SURFACE_WORDS + GUARD_WORDS; i++) {
		bool white = i >= 272 * 720 && i / 720 < 308 &&
			     i % 720 >= 626 && i % 720 < 698;
		if (READ_ONCE(pixels[i]) != (white ? U32_MAX : 0x56565656))
			return -EIO;
	}
	return 0;
}

static void paint_mask_rectangle(u32 *pixels, int byte)
{
	int y;

	for (y = 272; y < 308; y++)
		memset(pixels + y * 720 + 626, byte, 72 * sizeof(*pixels));
}

/* Compare elapsed time until the result is visible in the same coherent
 * surface. Per-frame readback of the full surface is outside both timers.
 * The CPU baseline is the cheapest equivalent fill for this opaque mask. */
static int draw_mask(struct device *dev, void __iomem *engine,
		     struct z50_gevg *g, struct z50_gevg_list *list,
		     u32 *pixels, bool benchmark)
{
	unsigned int n, count = benchmark ? BENCH_COUNT : 1;
	u32 *last = pixels + 307 * 720 + 697;
	s64 cpu_ns = 0, gevg_ns = 0;
	ktime_t start;
	u32 bits;
	int ret;

	for (n = 0; n < count; n++) {
		if (benchmark) {
			start = ktime_get();
			paint_mask_rectangle(pixels, 0xff);
			mb();
			if (READ_ONCE(*last) != U32_MAX)
				return -EIO;
			cpu_ns += ktime_to_ns(ktime_sub(ktime_get(), start));
			if (verify_surface(pixels))
				return -EIO;
			paint_mask_rectangle(pixels, 0x56);
			mb();
			if (READ_ONCE(*last) != 0x56565656)
				return -EIO;
		}
		start = ktime_get();
		ret = z50_gevg_submit(engine, list, 1);
		if (ret)
			return ret;
		WRITE_ONCE(g->submitted, n + 1);
		ret = read_poll_timeout(READ_ONCE, bits, bits == U32_MAX, 10,
					1000000, false, *last);
		if (!ret)
			ret = readl_poll_timeout(engine + 0x58, bits, !(bits & BIT(26)),
						 10, 100000);
		if (ret)
			return ret;
		gevg_ns += ktime_to_ns(ktime_sub(ktime_get(), start));
		if (verify_surface(pixels))
			return -EIO;
		if (n + 1 < count) {
			paint_mask_rectangle(pixels, 0x56);
			mb();
			if (READ_ONCE(*last) != 0x56565656)
				return -EIO;
		}
	}
	if (benchmark)
		dev_info(dev, "mask benchmark count=%u cpu_total_ns=%lld gevg_total_ns=%lld\n",
			 count, cpu_ns, gevg_ns);
	return 0;
}

static ssize_t test_draw_show(struct device *dev, struct device_attribute *attr, char *buf)
{
	struct z50_gevg *g = dev_get_drvdata(dev);

	return sysfs_emit(buf, "submitted=%u result=%d\n", READ_ONCE(g->submitted),
			  READ_ONCE(g->draw_result));
}

static ssize_t test_draw_store(struct device *dev, struct device_attribute *attr,
			       const char *buf, size_t count)
{
	static const char * const names[] = { "engine", "resources", "clock-stop" };
	void __iomem *maps[ARRAY_SIZE(names)];
	struct platform_device *pdev = to_platform_device(dev);
	struct z50_gevg *g = dev_get_drvdata(dev);
	struct z50_gevg_stock *job = g->arena;
	struct z50_gevg_list list[] = {
		{ g->dma, sizeof(job->path) },
		{ g->dma + offsetof(struct z50_gevg_stock, draw), sizeof(job->draw) }
	};
	u32 *pixels = g->arena + TARGET_OFFSET;
	void *group;
	u32 bits;
	int i, ret;
	bool benchmark = sysfs_streq(buf, "stock-mask-benchmark-after-lcd");

	if (!benchmark && !sysfs_streq(buf, "stock-mask-after-lcd"))
		return -EINVAL;
	if (!mutex_trylock(&g->lock))
		return -EBUSY;
	if (g->attempted) {
		ret = -EALREADY;
		goto unlock;
	}
	group = devres_open_group(dev, NULL, GFP_KERNEL);
	if (!group) {
		ret = -ENOMEM;
		goto unlock;
	}
	for (i = 0; i < ARRAY_SIZE(names); i++) {
		maps[i] = devm_platform_ioremap_resource_byname(pdev, names[i]);
		if (IS_ERR(maps[i])) {
			ret = PTR_ERR(maps[i]);
			goto release;
		}
	}
	if (!(readl(maps[2]) & BIT(28)) || (readl(maps[1] + 0x38) & 0xb00) != 0xb00) {
		ret = -EBUSY;
		goto release;
	}
	/* The arena is pinned for the device lifetime. Only this known stock
	 * workload can submit and its bindings are generated entirely here. */
	memset(g->arena, 0, SZ_8M);
	memset(pixels - GUARD_WORDS, 0x56, (SURFACE_WORDS + 2 * GUARD_WORDS) * 4);
	memset(g->arena + MASK_OFFSET, 255, 80 * 40);
	z50_gevg_stock_job(job, g->dma + SCRATCH_OFFSET, g->dma + MASK_OFFSET,
			   g->dma + TARGET_OFFSET);
	g->attempted = true;
	z50_gevg_set_resources(maps[2], maps[1], 1);
	ret = readl_poll_timeout(maps[1] + 0x38, bits, !(bits & 0xb00), 50, 50000);
	if (ret || (readl(maps[2]) & BIT(28))) {
		ret = -EIO;
		goto held;
	}
	if (readl(maps[0] + 0x58) & BIT(26)) {
		ret = -EBUSY;
		goto held;
	}
	ret = draw_mask(dev, maps[0], g, list, pixels, benchmark);
	if (ret)
		goto held;
	z50_gevg_set_resources(maps[2], maps[1], 0);
	ret = readl_poll_timeout(maps[1] + 0x38, bits, (bits & 0xb00) == 0xb00, 50, 50000);
	if (ret || !(readl(maps[2]) & BIT(28))) {
		ret = -EIO;
		goto held;
	}
release:
	devres_release_group(dev, group);
	goto unlock;
held:
	dev_err(dev, "GEVG test result %d, shared resources held until reboot\n", ret);
	devres_close_group(dev, group);
unlock:
	if (ret != -EALREADY)
		WRITE_ONCE(g->draw_result, ret);
	mutex_unlock(&g->lock);
	return ret ? ret : count;
}
static DEVICE_ATTR_RW(test_draw);

static struct attribute *z50_gevg_attrs[] = {
	&dev_attr_dma_probe.attr, &dev_attr_test_draw.attr, NULL
};
ATTRIBUTE_GROUPS(z50_gevg);

static void detach_pool(void *dev)
{
	of_reserved_mem_device_release(dev);
}

static int z50_gevg_probe(struct platform_device *pdev)
{
	struct device *dev = &pdev->dev;
	struct device_node *node;
	struct reserved_mem *pool;
	struct z50_gevg_fill *lists;
	struct z50_gevg *g;
	u32 *pixels, *scratch, *end;
	int ret;

	node = of_parse_phandle(dev->of_node, "memory-region", 0);
	if (!node)
		return -ENODEV;
	pool = of_reserved_mem_lookup(node);
	of_node_put(node);
	if (!pool || pool->size != SZ_8M)
		return -EINVAL;
	ret = dma_set_mask_and_coherent(dev, DMA_BIT_MASK(32));
	if (ret)
		return ret;
	ret = of_reserved_mem_device_init(dev);
	if (ret)
		return ret;
	ret = devm_add_action_or_reset(dev, detach_pool, dev);
	if (ret)
		return ret;
	g = devm_kzalloc(dev, sizeof(*g), GFP_KERNEL);
	if (!g)
		return -ENOMEM;
	mutex_init(&g->lock);
	g->draw_result = -ENODATA;
	g->arena = dmam_alloc_coherent(dev, SZ_8M, &g->dma, GFP_KERNEL);
	if (!g->arena)
		return -ENOMEM;
	if (g->dma != pool->base || g->dma > U32_MAX - (SZ_8M - 1))
		return -ERANGE;
	lists = g->arena;
	ret = z50_gevg_build_fill(lists, g->dma + TARGET_OFFSET, Z50_GEVG_FILL_BYTES);
	if (ret)
		return ret;
	pixels = g->arena + TARGET_OFFSET;
	scratch = g->arena + SCRATCH_OFFSET;
	end = g->arena + SZ_8M - sizeof(*end);
	memset(pixels - 16, 0x56, Z50_GEVG_FILL_BYTES + 128);
	WRITE_ONCE(*scratch, 0x47455647);
	WRITE_ONCE(*end, 0x74657374);
	mb();
	if (READ_ONCE(lists->draw[3]) != g->dma + TARGET_OFFSET ||
	    READ_ONCE(pixels[-16]) != 0x56565656 ||
	    READ_ONCE(pixels[Z50_GEVG_FILL_BYTES / 4 + 15]) != 0x56565656 ||
	    READ_ONCE(*scratch) != 0x47455647 || READ_ONCE(*end) != 0x74657374)
		return -EIO;
	platform_set_drvdata(pdev, g);
	return 0;
}

static const struct of_device_id z50_gevg_match[] = {
	{ .compatible = "nikon,z50-gevg" }, {}
};
MODULE_DEVICE_TABLE(of, z50_gevg_match);

static struct platform_driver z50_gevg_driver = {
	.probe = z50_gevg_probe,
	.driver = {
		.name = "z50-gevg",
		.of_match_table = z50_gevg_match,
		.dev_groups = z50_gevg_groups,
		.suppress_bind_attrs = true,
	},
};
module_platform_driver(z50_gevg_driver);
MODULE_LICENSE("GPL");
