/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _LINUX_Z50_STAGE_H
#define _LINUX_Z50_STAGE_H

#include <linux/types.h>

#ifdef CONFIG_Z50_STAGE_LED
void z50_boot_stage(unsigned int n);
void z50_led_final(bool on);
void z50_log_flush(void);
void z50_early_mark(unsigned int id, unsigned long value);
void z50_early_console(void);
void z50_early_fixmap(void);
#else
static inline void z50_boot_stage(unsigned int n) { }
static inline void z50_led_final(bool on) { }
static inline void z50_log_flush(void) { }
static inline void z50_early_mark(unsigned int id, unsigned long value) { }
static inline void z50_early_console(void) { }
static inline void z50_early_fixmap(void) { }
#endif

#endif
