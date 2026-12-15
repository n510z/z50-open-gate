// SPDX-License-Identifier: GPL-2.0
/* Z50 decoder bring-up. Verify the Linux DMA allocation before enabling a job. */
#include <linux/dma-mapping.h>
#include <linux/crc32.h>
#include <linux/fs.h>
#include <linux/delay.h>
#include <linux/iopoll.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/of_reserved_mem.h>
#include <linux/platform_device.h>
#include <linux/mutex.h>
#include <linux/sizes.h>
#include <linux/ktime.h>
#include <linux/vmalloc.h>
#include "z50_h264_regs.h"

#define Z50_PITCH 3840
#define Z50_HEIGHT 2160
#define Z50_CHROMA (Z50_PITCH * Z50_HEIGHT)
#define Z50_FRAME_BYTES (Z50_CHROMA * 3 / 2)
#define Z50_BANKS 13
#define Z50_SEQUENCE_FRAMES 8
#define LCD_PITCH 384
#define LCD_ROWS 256
#define LCD_PLANE_BYTES (LCD_PITCH * LCD_ROWS)
#define LCD_FRAME_BYTES (2 * LCD_PLANE_BYTES)
#define LCD_CLIP_BYTES (Z50_SEQUENCE_FRAMES * LCD_FRAME_BYTES)
static const struct {
	size_t slab, stride;
	unsigned int banks;
} layout[] = {
	{ SZ_128M, SZ_64M, 2 },
	{ SZ_128M, Z50_FRAME_BYTES, 8 },
	{ SZ_64M, Z50_FRAME_BYTES, 5 },
};

struct z50_frame_job {
	void *cpu[ARRAY_SIZE(layout)];
	dma_addr_t dma[ARRAY_SIZE(layout)];
	struct z50_codec_session session;
	struct z50_codec_bank banks[Z50_BANKS];
	struct z50_codec_input work[2];
	u32 table_dma;
	unsigned int target;
	enum { STOCK_UHD, BENCH_UHD, BENCH_HD } fixture;
	u8 *lcd_frames;
};

struct z50_h264_probe {
	void *preview;
	void *clip;
	phys_addr_t base;
	phys_addr_t size;
	dma_addr_t tested_dma;
	int irq;
	struct mutex test_lock;
	bool layout_verified;
	bool pm_uncertain;
	bool have_samples;
	u32 raw_events, event_count, bank, size_reg;
	u8 samples[Z50_BANKS][128];
	unsigned int completed;
	struct {
		u32 bank;
		u64 elapsed_us;
		u8 pixels[128];
	} sequence[Z50_SEQUENCE_FRAMES];
};

static ssize_t dma_probe_show(struct device *dev,
			      struct device_attribute *attr, char *buf)
{
	struct z50_h264_probe *probe = dev_get_drvdata(dev);

	return sysfs_emit(buf, "pool=%pa size=%pa tested_page=%pad irq=%d cpu_readback=ok work_banks=2x12MiB layout_4k=%s\n",
			  &probe->base, &probe->size, &probe->tested_dma, probe->irq,
			  READ_ONCE(probe->layout_verified) ? "verified" : "untested");
}
static DEVICE_ATTR_RO(dma_probe);

static bool inside_pool(struct z50_h264_probe *probe, dma_addr_t base, size_t size)
{
	return size <= probe->size && base >= probe->base &&
	       base - probe->base <= probe->size - size;
}

/* HC05 used two 64 MiB input banks and thirteen 3840x2160 NV12 banks.
 * Allocate simultaneous power-of-two slabs from the device's coherent pool.
 * Test their CPU mappings at both ends of every bank before freeing them.
 * Two 12 MiB work banks fit after the first eight frames in the second slab. */
static ssize_t test_4k_store(struct device *dev, struct device_attribute *attr,
			     const char *buf, size_t count)
{
	struct z50_h264_probe *probe = dev_get_drvdata(dev);
	const size_t work_offset = layout[1].stride * layout[1].banks;
	void *cpu[ARRAY_SIZE(layout)] = {};
	dma_addr_t dma[ARRAY_SIZE(layout)];
	unsigned int i, j, pass;
	int ret = 0;

	if (!sysfs_streq(buf, "1"))
		return -EINVAL;
	if (!mutex_trylock(&probe->test_lock))
		return -EBUSY;
	WRITE_ONCE(probe->layout_verified, false);
	for (i = 0; i < ARRAY_SIZE(layout); i++) {
		cpu[i] = dma_alloc_coherent(dev, layout[i].slab, &dma[i], GFP_KERNEL);
		if (!cpu[i]) {
			ret = -ENOMEM;
			goto release;
		}
		if (!inside_pool(probe, dma[i], layout[i].slab)) {
			ret = -ERANGE;
			goto release;
		}
	}
	for (pass = 0; pass < 2; pass++) {
		for (i = 0; i < ARRAY_SIZE(layout); i++) {
			for (j = 0; j < layout[i].banks; j++) {
				u32 *start = (u32 *)((u8 *)cpu[i] + j * layout[i].stride);
				u32 *end = start + layout[i].stride / sizeof(*start) - 1;
				u32 tag = 0x48320000 | (i << 8) | j;

				if (!pass) {
					WRITE_ONCE(*start, tag);
					WRITE_ONCE(*end, ~tag);
				} else if (READ_ONCE(*start) != tag || READ_ONCE(*end) != ~tag) {
					ret = -EIO;
					goto release;
				}
			}
		}
		for (j = 0; j < 2; j++) {
			size_t offset = work_offset + j * Z50_CODEC_WORK_BYTES;
			u32 *first, *last, tag = 0x4832ff00 | j;

			if (offset > layout[1].slab - Z50_CODEC_WORK_BYTES) {
				ret = -ERANGE;
				goto release;
			}
			first = (u32 *)((u8 *)cpu[1] + offset);
			last = first + Z50_CODEC_WORK_BYTES / sizeof(*first) - 1;
			if (!pass) {
				WRITE_ONCE(*first, tag);
				WRITE_ONCE(*last, ~tag);
			} else if (READ_ONCE(*first) != tag || READ_ONCE(*last) != ~tag) {
				ret = -EIO;
				goto release;
			}
		}
		mb();
	}
	WRITE_ONCE(probe->layout_verified, true);
release:
	for (i = 0; i < ARRAY_SIZE(layout); i++)
		if (cpu[i])
			dma_free_coherent(dev, layout[i].slab, cpu[i], dma[i]);
	mutex_unlock(&probe->test_lock);
	return ret ? ret : (ssize_t)count;
}
static DEVICE_ATTR_WO(test_4k);

/* The boot-time LCD initializer also owns this controller. Its caller must
 * have finished before the USB diagnostic hands it over for this cycle.
 * No clock or DMA engine is started by a power-island test. */
static int z50_pd1_transition(void __iomem *pm, u32 expected, bool on)
{
	u32 value;
	int ret;

	z50_codec_pd1_submit(pm, on);
	ret = readl_poll_timeout(pm + 4, value, value & 1, 20, 100000);
	if (ret)
		return ret;
	z50_codec_pd1_ack(pm);
	ret = readl_poll_timeout(pm + 4, value, !(value & 1), 20, 100000);
	if (ret)
		return ret;
	return readl_poll_timeout(pm + 0xc, value, value == expected, 20, 100000);
}

static ssize_t test_pd1_store(struct device *dev, struct device_attribute *attr,
			      const char *buf, size_t count)
{
	struct z50_h264_probe *probe = dev_get_drvdata(dev);
	struct resource *res;
	void __iomem *pm;
	u32 selector, domains;
	int ret;

	if (!sysfs_streq(buf, "cycle-after-lcd"))
		return -EINVAL;
	res = platform_get_resource_byname(to_platform_device(dev), IORESOURCE_MEM, "pmu");
	if (!res)
		return -ENODEV;
	if (!mutex_trylock(&probe->test_lock))
		return -EBUSY;
	if (probe->pm_uncertain) {
		ret = -EIO;
		goto unlock;
	}
	if (!request_mem_region(res->start, resource_size(res), "z50-pd1-test")) {
		ret = -EBUSY;
		goto unlock;
	}
	pm = ioremap(res->start, resource_size(res));
	if (!pm) {
		ret = -ENOMEM;
		goto release_region;
	}
	domains = readl(pm + 0xc);
	selector = readl(pm);
	/* Accept the known post-LCD idle state. Never adopt an already-on
	 * decoder or consume an outstanding completion from another owner. */
	if (domains != 0x3c || selector != 0x3110 || readl(pm + 4) ||
	    readl(pm + 8) != 1 || readl(pm + 0x10)) {
		ret = -EBUSY;
		goto unmap;
	}
	ret = z50_pd1_transition(pm, domains | BIT(1), true);
	if (!ret)
		ret = z50_pd1_transition(pm, domains, false);
	if (ret) {
		/* A late completion is possible. Do not issue a second request. */
		probe->pm_uncertain = true;
		dev_err(dev, "PD1 cycle incomplete: pending=%#x domains=%#x\n",
			readl(pm + 4), readl(pm + 0xc));
	} else {
		writel(selector, pm);
		if (readl(pm) != selector) {
			probe->pm_uncertain = true;
			ret = -EIO;
		} else {
			dev_info(dev, "PD1 cycle verified: %#x -> %#x -> %#x\n",
				 domains, domains | BIT(1), domains);
		}
	}
unmap:
	iounmap(pm);
release_region:
	release_mem_region(res->start, resource_size(res));
unlock:
	mutex_unlock(&probe->test_lock);
	return ret ? ret : (ssize_t)count;
}
static DEVICE_ATTR_WO(test_pd1);

/* The three resource lines read as one when stopped. HC07 saw all three
 * clear during stock playback. Only access the codec aperture after all
 * three gates and the PD1 acknowledgement agree. */
#define Z50_RESOURCE_MASK (BIT(28) | BIT(30) | BIT(31))
#define Z50_GATE_MASK GENMASK(8, 6)

static void z50_reset_settle(void)
{
	usleep_range(1000, 2000);
}

/* Read the two fixed, previously indexed test files via normal filesystem
 * buffers. A coherent device mapping is not a page-cache destination. */
static int read_fixture(const char *path, size_t skip, size_t size, u32 crc,
			void *dst)
{
	struct file *file;
	u8 *data;
	loff_t pos = skip;
	ssize_t n;
	int ret = 0;

	file = filp_open(path, O_RDONLY | O_NOFOLLOW, 0);
	if (IS_ERR(file))
		return PTR_ERR(file);
	if (!S_ISREG(file_inode(file)->i_mode) || i_size_read(file_inode(file)) != size + skip) {
		ret = -EINVAL;
		goto close;
	}
	data = kvmalloc(size, GFP_KERNEL);
	if (!data) {
		ret = -ENOMEM;
		goto close;
	}
	while (pos - skip < size) {
		size_t used = pos - skip;

		n = kernel_read(file, data + used, size - used, &pos);
		if (n <= 0) {
			ret = n ? n : -EIO;
			goto free;
		}
	}
	if ((crc32_le(~0U, data, size) ^ ~0U) != crc)
		ret = -EBADMSG;
	else
		memcpy(dst, data, size);
free:
	kvfree(data);
close:
	filp_close(file, NULL);
	return ret;
}

static void free_job(struct device *dev, struct z50_frame_job *job)
{
	int i;

	for (i = 0; i < ARRAY_SIZE(layout); i++)
		if (job->cpu[i])
			dma_free_coherent(dev, layout[i].slab, job->cpu[i], job->dma[i]);
}

static int prepare_job(struct device *dev, struct z50_frame_job *job, bool alternate)
{
	struct z50_h264_probe *probe = dev_get_drvdata(dev);
	struct z50_codec_session *s = &job->session;
	size_t offset = layout[1].stride * layout[1].banks;
	int i, j, k = 0, ret;

	s->pitch = job->fixture == BENCH_HD ? 1920 : Z50_PITCH;
	s->coded_height = job->fixture == BENCH_HD ? 1088 : Z50_HEIGHT;
	s->chroma_offset = s->pitch * s->coded_height;

	for (i = 0; i < ARRAY_SIZE(layout); i++) {
		/* Change allocation order only. Each CPU pointer stays paired with
		 * its own DMA address and size on every error and release path. */
		unsigned int slot = alternate && i < 2 ? 1 - i : i;

		job->cpu[slot] = dma_alloc_coherent(dev, layout[slot].slab,
						    &job->dma[slot], GFP_KERNEL);
		if (!job->cpu[slot])
			return -ENOMEM;
		if (!inside_pool(probe, job->dma[slot], layout[slot].slab))
			return -ERANGE;
	}
	for (i = 0; i < 2; i++) {
		s->input[i].dma_base = job->dma[0] + i * SZ_64M;
		s->input[i].bytes = SZ_64M;
		s->work_words[i] = job->dma[1] + offset;
		job->work[i].dma_base = s->work_words[i];
		job->work[i].bytes = Z50_CODEC_WORK_BYTES;
		offset += Z50_CODEC_WORK_BYTES;
	}
	if (offset > layout[1].slab - SZ_4K || !IS_ALIGNED(offset, 32))
		return -ERANGE;
	job->table_dma = job->dma[1] + offset;
	dev_info(dev, "codec layout: alternate=%u input=%pad pictures=%pad tail=%pad\n",
		 alternate, &job->dma[0], &job->dma[1], &job->dma[2]);
	for (i = 1; i < ARRAY_SIZE(layout); i++)
		for (j = 0; j < layout[i].banks; j++, k++) {
			job->banks[k].dma_base = job->dma[i] + j * Z50_FRAME_BYTES;
			job->banks[k].bytes = Z50_FRAME_BYTES;
			job->banks[k].pitch = s->pitch;
		}
	s->banks = job->banks;
	s->bank_count = k;
	s->options_enabled = 1; /* HC09 client option enabled with a zero mask. */
	ret = read_fixture("/run/z50-log/H09TABLE.BIN", 20, SZ_4K,
			   0x31d49dfe, (u8 *)job->cpu[1] + offset);
	if (ret)
		return ret;
	switch (job->fixture) {
	case BENCH_HD:
		ret = read_fixture("/run/z50-log/H264TEST/BENCHHD.264", 0, 44910, 0xaceac58b, job->cpu[0]);
		break;
	case BENCH_UHD:
		ret = read_fixture("/run/z50-log/H264TEST/BENCHUHD.264", 0, 183769, 0xf2f41f0b, job->cpu[0]);
		break;
	default:
		ret = read_fixture("/run/z50-log/H264TEST/HC06TEST.264", 0, 6939446, 0xe0128daf, job->cpu[0]);
	}
	dma_wmb();
	return ret;
}

/* CPU mapping follows the same partition as the decoder's DMA bank table. */
static void sample_bank(u8 *pixels, const u8 *base, const struct z50_codec_session *s)
{
	static const u16 x[] = { 256, 960, 1920, 3072 }, y[] = { 256, 640, 1080, 1600 };
	unsigned int p;

	dma_rmb();
	for (p = 0; p < ARRAY_SIZE(x); p++) {
		u32 col = x[p], row = y[p];

		if (s->pitch == 1920) {
			col /= 2;
			row /= 2;
		}
		memcpy(pixels + p*16, base + row*s->pitch + col, 16);
		memcpy(pixels + 64 + p*16, base + s->chroma_offset + row/2*s->pitch + col, 16);
	}
}

/* This diagnostic cut of the UHD fixture is full-range BT.709. The LCD
 * accepts limited-range BT.601 NV16. Centre its 16:9 image on the 3:2 LCD. */
static void sample_lcd_frame(u8 *dst, const u8 *src)
{
	unsigned int x, y;
	u8 *uv = dst + LCD_PLANE_BYTES;

	/* The loop fills every pixel between the two letterbox bars. */
	memset(dst, 16, 20 * LCD_PITCH);
	memset(dst + 236 * LCD_PITCH, 16, 20 * LCD_PITCH);
	memset(uv, 128, 20 * LCD_PITCH);
	memset(uv + 236 * LCD_PITCH, 128, 20 * LCD_PITCH);
	for (y = 0; y < 216; y++) {
		const u8 *luma = src + (10 * y + 4) * Z50_PITCH;
		const u8 *chroma = src + Z50_CHROMA + (5 * y + 2) * Z50_PITCH;
		unsigned int row = (y + 20) * LCD_PITCH;

		for (x = 0; x < LCD_PITCH; x += 2) {
			int pos = 10 * x + 4;
			/* Both chroma components occupy one aligned little-endian
			 * halfword in the coherent NV12 buffer. */
			u16 pair = le16_to_cpup((const __le16 *)(chroma + pos));
			int cb = (pair & 255) - 128, cr = (pair >> 8) - 128;
			int delta = 22 * cb + 43 * cr + 128;

			dst[row+x] = clamp(16 + ((220 * luma[pos] + delta) >> 8), 16, 235);
			dst[row+x+1] = clamp(16 + ((220 * luma[pos+10] + delta) >> 8), 16, 235);
			uv[row+x] = clamp(128 + ((223 * cb - 25 * cr + 128) >> 8), 16, 240);
			uv[row+x+1] = clamp(128 + ((-16 * cb + 221 * cr + 128) >> 8), 16, 240);
		}
	}
}

static int record_output(struct z50_h264_probe *probe, struct z50_frame_job *job,
			 void __iomem *codec, u32 descriptor, ktime_t start)
{
	struct z50_codec_frame frame;
	unsigned int n = probe->completed, slab;
	size_t offset;
	int ret = z50_codec_frame_from_status(codec, descriptor, job->banks, Z50_BANKS, &frame);

	if (ret)
		return ret;
	if (n >= ARRAY_SIZE(probe->sequence) || frame.coded_width != job->session.pitch ||
	    frame.coded_height != job->session.coded_height || frame.c_dma - frame.y_dma != job->session.chroma_offset)
		return -EIO;
	slab = frame.bank < layout[1].banks ? 1 : 2;
	offset = frame.y_dma - job->dma[slab];
	if (offset > layout[slab].slab - Z50_FRAME_BYTES)
		return -ERANGE;
	probe->sequence[n].bank = frame.bank;
	probe->sequence[n].elapsed_us = ktime_us_delta(ktime_get(), start);
	sample_bank(probe->sequence[n].pixels, (u8 *)job->cpu[slab] + offset, &job->session);
	if (job->lcd_frames)
		sample_lcd_frame(job->lcd_frames + n * LCD_FRAME_BYTES,
				 (u8 *)job->cpu[slab] + offset);
	probe->bank = frame.bank;
	probe->completed++;
	return 0;
}

/* Nikon C2.60 104d60a4 calls 102bf50e. That helper clears the
 * RTOS event, selects the closing slot, and waits for the ISR to signal
 * completion before 104d60b0 issues the final command. */
static int close_job(struct device *dev, void __iomem *codec)
{
	u32 raw;
	u32 errors = Z50_CODEC_AXI_ERROR | Z50_CODEC_DECODE_ERROR;
	ktime_t start = ktime_get();
	int ret;

	writel(0x1000, codec + 0xc00);
	writel(0x10, codec + 0x464);
	/* A latched reply from the previous operation cannot confirm this one. */
	raw = readl(codec + 0xc28);
	if (raw & Z50_CODEC_SLOT_ACK)
		writel(Z50_CODEC_SLOT_ACK, codec + 0xc30);
	writel(1, codec + 0x454);
	ret = readl_poll_timeout(codec + 0xc28, raw,
				 raw & (Z50_CODEC_SLOT_ACK | errors), 50, 1000000);
	if (!ret) {
		writel(raw, codec + 0xc30);
		if (raw & errors)
			ret = -EIO;
		else
			writel(0x8000, codec + 0xc00);
	}
	dev_info(dev, "codec close: raw=%#x elapsed_us=%lld result=%d\n",
		 raw, ktime_us_delta(ktime_get(), start), ret);
	return ret;
}

static int run_job(struct device *dev, void __iomem *codec, struct z50_frame_job *job)
{
	static const struct z50_codec_patch patch = { .coefficients = {
		3169, 3340, 1039, 690, 3260, 3387, 2647, 3172, 784, 774, 822,
		8191, 8191, 8191, 8191, 8191, 4096, 4098, 4114, 4119, 4124,
		4325, 4332, 4342, 4345, 4348, 4351, 0, 0, 0, 0, 0, 3277, 845
	} };
	struct z50_h264_probe *probe = dev_get_drvdata(dev);
	enum { WAIT_OPEN, WAIT_SELECT, WAIT_FRAME, WAIT_SAVE } phase = WAIT_OPEN;
	int close_ret;
	unsigned int saves = 0;
	unsigned int pictures = 0;
	unsigned int frame_polls = 0, idle_polls = 0;
	u32 wait_us[Z50_SEQUENCE_FRAMES] = {};
	u32 descriptor;
	unsigned long deadline;
	ktime_t start, phase_start, now;
	s64 phase_us[4] = {};
	u32 raw;
	int ret;

	start = ktime_get();
	ret = z50_codec_patch(codec, &patch, job->table_dma);
	dev_info(dev, "codec table setup: dma=%#x elapsed_us=%lld result=%d\n",
		 (u32)job->table_dma, ktime_us_delta(ktime_get(), start), ret);
	if (ret) {
		dev_err(dev, "first-frame patch failed: %d status=%#x\n", ret, readl(codec + 0xc20));
		return ret;
	}
	z50_codec_ack_irq(codec);
	phase_start = start = ktime_get();
	ret = z50_codec_start_first(codec, &job->session, job->work);
	if (ret)
		return ret;
	/* Consume the same latched status as the stock ISR,
	 * polling it while no GIC handler is registered for this device. */
	deadline = jiffies + msecs_to_jiffies(1000);
	ret = -ETIMEDOUT;
	do {
		raw = readl(codec + 0xc28);
		if (phase == WAIT_FRAME)
			frame_polls++;
		if (raw) {
			bool next_picture = false;

			probe->raw_events |= raw;
			probe->event_count++;

			if (raw & (Z50_CODEC_AXI_ERROR | Z50_CODEC_DECODE_ERROR))
				ret = -EIO;
			else if (phase == WAIT_FRAME && (raw & Z50_CODEC_FRAME_READY)) {
				now = ktime_get();
				wait_us[pictures] = ktime_us_delta(now, phase_start);
				phase_us[WAIT_FRAME] += wait_us[pictures];
				descriptor = readl(codec + 0xfc0);
				pictures++;
				/* This fixture has one picture of output delay. IRQs
				 * 2..8 reported frames 1..7 in both save8 USB runs. */
				ret = 0;
				if (job->target == 1 || pictures > 1)
					ret = record_output(probe, job, codec, descriptor, start);
				next_picture = !ret && pictures < job->target;
			}
			writel(raw, codec + 0xc30);
			if (next_picture) {
				/* C2.60's frame ISR has a post-ACK path at 104d5ac4
				 * through 102bf4c4. Complete that slot operation before
				 * selecting it again for the next picture. */
				phase_start = ktime_get();
				writel(2, codec + 0x454);
				phase = WAIT_SAVE;
				deadline = jiffies + msecs_to_jiffies(1000);
				ret = -ETIMEDOUT;
				continue;
			}
			if (ret != -ETIMEDOUT)
				break;
			/* Clear the old event before issuing the command that can reassert it. */
			if (raw & Z50_CODEC_SLOT_ACK) {
				now = ktime_get();
				if (phase != WAIT_FRAME) {
					phase_us[phase] += ktime_us_delta(now, phase_start);
					phase_start = now;
				}
				if (phase == WAIT_OPEN || phase == WAIT_SAVE) {
					if (phase == WAIT_SAVE)
						saves++;
					z50_codec_select_picture(codec);
					phase = WAIT_SELECT;
				} else if (phase == WAIT_SELECT) {
					z50_codec_submit_picture(codec);
					phase = WAIT_FRAME;
					idle_polls = 0;
				}
			}
		}
		/* The completion bit stays latched until our acknowledgement.
		 * Retain the short wait for slot transitions and fast pictures.
		 * Long pictures give the desktop a millisecond between polls. */
		if (phase == WAIT_FRAME && !raw && ++idle_polls > 8)
			usleep_range(750, 1000);
		else
			usleep_range(50, 100);
	} while (time_before(jiffies, deadline));
	if (!ret && job->target > 1 && pictures == job->target) {
		/* C2.60 104d5b12..104d5b32 requests the buffered output,
		 * then uses the descriptor from the first non-busy read. */
		writel(0x80, codec + 0xc00);
		ret = readl_poll_timeout(codec + 0xfc0, descriptor,
					 !(descriptor & BIT(7)), 20, 1000000);
		if (!ret)
			ret = record_output(probe, job, codec, descriptor, start);
		dev_info(dev, "output drain: descriptor=%#x pictures=%u outputs=%u result=%d\n",
			 descriptor, pictures, probe->completed, ret);
	}
	probe->size_reg = readl(codec + 0xd08);
	dev_info(dev, "first-frame result=%d events=%#x count=%u size=%#x status=%#x\n",
		 ret, probe->raw_events, probe->event_count, probe->size_reg, readl(codec + 0xc20));
	dev_info(dev, "picture handshake phase=%u (0=open 1=select 2=submitted 3=save), slot checkpoint acks=%u\n",
		 (unsigned int)phase, saves);
	dev_info(dev, "codec waits (us): open=%lld select=%lld submit_to_frame=%lld save=%lld\n",
		 phase_us[WAIT_OPEN], phase_us[WAIT_SELECT], phase_us[WAIT_FRAME], phase_us[WAIT_SAVE]);
	if (pictures)
		dev_info(dev, "codec completion polls=%u, picture waits (us): %u %u %u %u %u %u %u %u\n",
			 frame_polls, wait_us[0], wait_us[1], wait_us[2], wait_us[3],
			 wait_us[4], wait_us[5], wait_us[6], wait_us[7]);
	close_ret = close_job(dev, codec);
	return ret ? ret : close_ret;
}

/* Sample only after PD1 has acknowledged power-off. Check every bank, even
 * on an IRQ timeout, so a missing event can be separated from missing pixels. */
static void sample_job(struct z50_h264_probe *probe, struct z50_frame_job *job)
{
	unsigned int i, j, k = 0;

	for (i = 1; i < ARRAY_SIZE(layout); i++)
		for (j = 0; j < layout[i].banks; j++, k++)
			sample_bank(probe->samples[k], (u8 *)job->cpu[i] + j * Z50_FRAME_BYTES, &job->session);
	probe->have_samples = true;
}

static ssize_t frame_samples_show(struct device *dev, struct device_attribute *attr, char *buf)
{
	struct z50_h264_probe *p = dev_get_drvdata(dev);
	int i, n = 0;

	mutex_lock(&p->test_lock);
	if (!p->have_samples) {
		n = sysfs_emit(buf, "unavailable\n");
	} else {
		n = sysfs_emit(buf, "events=%#x count=%u bank=%u size=%#x\n",
			       p->raw_events, p->event_count, p->bank, p->size_reg);
		for (i = 0; i < Z50_BANKS; i++)
			n += sysfs_emit_at(buf, n, "%u %64phN%64phN\n", i,
					   p->samples[i], p->samples[i] + 64);
	}
	mutex_unlock(&p->test_lock);
	return n;
}
static DEVICE_ATTR_RO(frame_samples);

/* Capture before a subsequent picture can reuse the same output bank. */
static ssize_t sequence_samples_show(struct device *dev, struct device_attribute *attr, char *buf)
{
	struct z50_h264_probe *p = dev_get_drvdata(dev);
	unsigned int i;
	int n = 0;

	mutex_lock(&p->test_lock);
	n = sysfs_emit(buf, "completed=%u\n", p->completed);
	for (i = 0; i < p->completed; i++)
		n += sysfs_emit_at(buf, n, "%u %u %llu %64phN%64phN\n", i + 1,
				   p->sequence[i].bank, p->sequence[i].elapsed_us,
				   p->sequence[i].pixels, p->sequence[i].pixels + 64);
	mutex_unlock(&p->test_lock);
	return n;
}
static DEVICE_ATTR_RO(sequence_samples);

/* One immutable frame per boot: separate reads of a binary sysfs file must
 * never splice two jobs. No DMA bank remains mapped for the reader. */
static ssize_t preview_nv12_read(struct file *file, struct kobject *kobj,
				 struct bin_attribute *attr, char *buf,
				 loff_t off, size_t count)
{
	struct z50_h264_probe *p = dev_get_drvdata(kobj_to_dev(kobj));
	void *frame = smp_load_acquire(&p->preview);

	if (!frame)
		return -ENODATA;
	return memory_read_from_buffer(buf, count, &off, frame, Z50_FRAME_BYTES);
}
static BIN_ATTR_RO(preview_nv12, Z50_FRAME_BYTES);

static ssize_t clip_nv16_read(struct file *file, struct kobject *kobj,
			      struct bin_attribute *attr, char *buf,
			      loff_t off, size_t count)
{
	struct z50_h264_probe *p = dev_get_drvdata(kobj_to_dev(kobj));
	void *clip = smp_load_acquire(&p->clip);

	if (!clip)
		return -ENODATA;
	return memory_read_from_buffer(buf, count, &off, clip, LCD_CLIP_BYTES);
}
static BIN_ATTR_RO(clip_nv16, LCD_CLIP_BYTES);

static void free_preview(void *data)
{
	struct z50_h264_probe *p = data;

	vfree(p->preview);
	vfree(p->clip);
}

static int z50_core_cycle(struct device *dev, struct z50_h264_probe *probe,
			  void __iomem *codec, void __iomem *pm,
			  void __iomem *lines, void __iomem *gate, struct z50_frame_job *job)
{
	u32 selector = readl(pm), domains = readl(pm + 0xc);
	u32 value, cleared, enabled, released;
	bool clocks = false, powered = false;
	int ret;

	if (domains != 0x3c || selector != 0x3110 || readl(pm + 4) ||
	    readl(pm + 8) != 1 || readl(pm + 0x10) ||
	    (readl(lines + 0x40) & Z50_RESOURCE_MASK) != Z50_RESOURCE_MASK ||
	    (readl(gate) & Z50_GATE_MASK) != Z50_GATE_MASK)
		return -EBUSY;

	z50_codec_set_resource_lines(lines, 1);
	ret = readl_poll_timeout(lines + 0x40, value,
				 !(value & Z50_RESOURCE_MASK), 10, 10000);
	if (ret)
		goto release;
	z50_codec_set_clocks(gate, 1);
	clocks = true;
	if (readl(gate) & Z50_GATE_MASK) {
		ret = -EIO;
		goto release;
	}
	ret = z50_pd1_transition(pm, domains | BIT(1), true);
	if (ret)
		goto uncertain;
	powered = true;

	z50_codec_reset(codec, z50_reset_settle);
	z50_codec_set_local_flags(codec, 0);
	cleared = readl(codec + 0x4f0) & 15;
	z50_codec_set_local_flags(codec, 1);
	enabled = readl(codec + 0x4f0) & 15;
	if (job && !cleared && enabled == 15) {
		ret = run_job(dev, codec, job);
		z50_codec_reset(codec, z50_reset_settle);
	}
	z50_codec_set_local_flags(codec, 0);
	released = readl(codec + 0x4f0) & 15;
	dev_info(dev, "codec local flags: %#x -> %#x -> %#x\n",
		 cleared, enabled, released);
	if (cleared || enabled != 15 || released)
		ret = -EIO;

release:
	z50_codec_set_resource_lines(lines, 0);
	if (clocks)
		z50_codec_set_clocks(gate, 0);
	if (readl_poll_timeout(lines + 0x40, value,
			       (value & Z50_RESOURCE_MASK) == Z50_RESOURCE_MASK,
			       10, 10000) || (readl(gate) & Z50_GATE_MASK) != Z50_GATE_MASK)
		goto uncertain;
	if (powered) {
		if (z50_pd1_transition(pm, domains, false))
			goto uncertain;
		writel(selector, pm);
		if (readl(pm) != selector)
			goto uncertain;
		if (job)
			sample_job(probe, job);
	}
	if (!ret)
		dev_info(dev, "codec core verified: PD1, clocks, reset, flags, power-off\n");
	return ret;

uncertain:
	probe->pm_uncertain = true;
	dev_err(dev, "codec transition incomplete: pending=%#x domains=%#x resources=%#x gates=%#x\n",
		readl(pm + 4), readl(pm + 0xc), readl(lines + 0x40), readl(gate));
	return -EIO;
}

static ssize_t test_core_store(struct device *dev, struct device_attribute *attr,
			       const char *buf, size_t count)
{
	static const char * const names[] = { "codec", "pmu", "resources", "clock-stop" };
	void __iomem *maps[ARRAY_SIZE(names)];
	struct z50_h264_probe *probe = dev_get_drvdata(dev);
	struct z50_frame_job job = {};
	bool clip = sysfs_streq(buf, "clip-after-lcd");
	bool alternate = sysfs_streq(buf, "sequence-alt-after-lcd") ||
			 sysfs_streq(buf, "stage-alt-frame");
	bool hd = sysfs_streq(buf, "sequence-hd-after-lcd");
	bool uhd = sysfs_streq(buf, "sequence-uhd-after-lcd");
	bool sequence = hd || uhd || clip || sysfs_streq(buf, "sequence-after-lcd") ||
			sysfs_streq(buf, "sequence-alt-after-lcd");
	bool preview = sysfs_streq(buf, "preview-after-lcd");
	bool first = preview || sequence || sysfs_streq(buf, "first-frame-after-lcd");
	bool stage = sysfs_streq(buf, "stage-first-frame") || sysfs_streq(buf, "stage-alt-frame");
	void *snapshot = NULL;
	struct resource *res;
	void *group;
	int i, ret;

	if (!first && !stage && !sysfs_streq(buf, "reset-after-lcd"))
		return -EINVAL;
	if (!mutex_trylock(&probe->test_lock))
		return -EBUSY;
	if (probe->pm_uncertain) {
		ret = -EIO;
		goto unlock;
	}
	if (preview || clip) {
		if (clip ? probe->clip : probe->preview) {
			ret = -EALREADY;
			goto unlock;
		}
		snapshot = vzalloc(clip ? LCD_CLIP_BYTES : Z50_FRAME_BYTES);
		if (!snapshot) {
			ret = -ENOMEM;
			goto unlock;
		}
	}
	if (stage) {
		ret = prepare_job(dev, &job, alternate);
		free_job(dev, &job);
		goto unlock;
	}
	if (first) {
		job.fixture = hd ? BENCH_HD : uhd ? BENCH_UHD : STOCK_UHD;
		job.target = sequence ? Z50_SEQUENCE_FRAMES : 1;
		job.lcd_frames = clip ? snapshot : NULL;
		probe->completed = 0;
		probe->have_samples = false;
		probe->raw_events = probe->event_count = probe->size_reg = 0;
		probe->bank = U32_MAX;
	}
	group = devres_open_group(dev, NULL, GFP_KERNEL);
	if (!group) {
		ret = -ENOMEM;
		goto unlock;
	}
	for (i = 0; i < ARRAY_SIZE(names); i++) {
		res = platform_get_resource_byname(to_platform_device(dev), IORESOURCE_MEM, names[i]);
		if (!res) {
			ret = -ENODEV;
			goto release;
		}
		maps[i] = devm_ioremap_resource(dev, res);
		if (IS_ERR(maps[i])) {
			ret = PTR_ERR(maps[i]);
			goto release;
		}
	}
	if (first) {
		ret = prepare_job(dev, &job, alternate);
		if (ret)
			goto release;
	}
	ret = z50_core_cycle(dev, probe, maps[0], maps[1], maps[2], maps[3], first ? &job : NULL);
	if (clip && !ret) {
		if (probe->completed != Z50_SEQUENCE_FRAMES || !probe->have_samples) {
			ret = -EIO;
			goto release;
		}
		smp_store_release(&probe->clip, snapshot);
		snapshot = NULL;
	}
	if (preview && !ret) {
		unsigned int bank = probe->bank;
		unsigned int slab = bank < layout[1].banks ? 1 : 2;
		size_t offset;

		if (probe->completed != 1 || bank >= Z50_BANKS || !probe->have_samples) {
			ret = -EIO;
			goto release;
		}
		offset = job.banks[bank].dma_base - job.dma[slab];
		if (offset > layout[slab].slab - Z50_FRAME_BYTES) {
			ret = -ERANGE;
			goto release;
		}
		dma_rmb();
		memcpy(snapshot, (u8 *)job.cpu[slab] + offset, Z50_FRAME_BYTES);
		smp_store_release(&probe->preview, snapshot);
		snapshot = NULL;
	}
release:
	/* On an unacknowledged power transition keep all DMA slabs reserved
	 * until reboot. A late bus transaction must never reach a new owner. */
	if (first && !probe->pm_uncertain)
		free_job(dev, &job);
	devres_release_group(dev, group);
unlock:
	vfree(snapshot);
	mutex_unlock(&probe->test_lock);
	return ret ? ret : (ssize_t)count;
}
static DEVICE_ATTR_WO(test_core);

static struct attribute *z50_h264_attrs[] = {
	&dev_attr_dma_probe.attr, &dev_attr_test_4k.attr, &dev_attr_test_pd1.attr,
	&dev_attr_test_core.attr, &dev_attr_frame_samples.attr, &dev_attr_sequence_samples.attr, NULL,
};
static struct bin_attribute *z50_h264_bin_attrs[] = {
	&bin_attr_preview_nv12, &bin_attr_clip_nv16, NULL
};
static const struct attribute_group z50_h264_group = {
	.attrs = z50_h264_attrs,
	.bin_attrs = z50_h264_bin_attrs,
};
__ATTRIBUTE_GROUPS(z50_h264);

static void z50_release_pool(void *dev)
{
	of_reserved_mem_device_release(dev);
}

static int z50_h264_probe(struct platform_device *pdev)
{
	struct device *dev = &pdev->dev;
	struct z50_h264_probe *probe;
	struct device_node *node;
	struct reserved_mem *pool;
	u32 *page;
	int ret;

	probe = devm_kzalloc(dev, sizeof(*probe), GFP_KERNEL);
	if (!probe)
		return -ENOMEM;
	ret = devm_add_action_or_reset(dev, free_preview, probe);
	if (ret)
		return ret;
	node = of_parse_phandle(dev->of_node, "memory-region", 0);
	if (!node)
		return -ENODEV;
	pool = of_reserved_mem_lookup(node);
	of_node_put(node);
	if (!pool || pool->size < PAGE_SIZE)
		return dev_err_probe(dev, -ENODEV, "decoder DMA region unavailable\n");
	probe->base = pool->base;
	probe->size = pool->size;
	mutex_init(&probe->test_lock);
	probe->irq = platform_get_irq(pdev, 0);
	if (probe->irq < 0)
		return probe->irq;
	ret = dma_set_mask_and_coherent(dev, DMA_BIT_MASK(32));
	if (ret)
		return ret;
	ret = of_reserved_mem_device_init(dev);
	if (ret)
		return dev_err_probe(dev, ret, "cannot attach decoder DMA pool\n");
	ret = devm_add_action_or_reset(dev, z50_release_pool, dev);
	if (ret)
		return ret;
	page = dma_alloc_coherent(dev, PAGE_SIZE, &probe->tested_dma, GFP_KERNEL);
	if (!page)
		return -ENOMEM;
	/* This board uses identity DMA addresses. Reject a fallback allocation
	 * before writing the pattern and release the test page before publishing. */
	if (!inside_pool(probe, probe->tested_dma, PAGE_SIZE)) {
		ret = -ERANGE;
	} else {
		WRITE_ONCE(page[0], 0x5a353048);
		WRITE_ONCE(page[PAGE_SIZE / sizeof(*page) - 1], 0xa5cacfb7);
		mb();
		ret = READ_ONCE(page[0]) == 0x5a353048 &&
		      READ_ONCE(page[PAGE_SIZE / sizeof(*page) - 1]) == 0xa5cacfb7 ? 0 : -EIO;
	}
	dma_free_coherent(dev, PAGE_SIZE, page, probe->tested_dma);
	if (ret)
		return dev_err_probe(dev, ret, "decoder DMA page test failed\n");
	platform_set_drvdata(pdev, probe);
	return 0;
}

static const struct of_device_id z50_h264_match[] = {
	{ .compatible = "nikon,z50-h264" },
	{}
};
MODULE_DEVICE_TABLE(of, z50_h264_match);

static struct platform_driver z50_h264_driver = {
	.probe = z50_h264_probe,
	.driver = {
		.name = "z50-h264",
		.suppress_bind_attrs = true,
		.of_match_table = z50_h264_match,
		.dev_groups = z50_h264_groups,
	},
};
module_platform_driver(z50_h264_driver);
MODULE_LICENSE("GPL");
