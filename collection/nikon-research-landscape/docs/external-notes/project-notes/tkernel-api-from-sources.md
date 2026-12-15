# T-Kernel: the API and the internals from the local sources

[Русская версия](tkernel-api-from-sources.ru.md)

> Archival document. Original: Z:\proshivka\mv10\sources\m10v_ca7_rtos, Z:\proshivka\mv10\sources\tkernel\tkernel_2, Z:\proshivka\mv10\sources\jr4qpv_rtk_kernel, 2026-11-13.

Reference compiled: 2026-11-13. All facts were obtained by reading files (grep, ls); nothing was run and nothing was changed.
The line numbers refer to the files on Z:\ in the state they were in at the time of reading.

Notation:
- **SMP-SDK** = `<workspace>\mv10\sources\m10v_ca7_rtos` (Socionext, SMP T-Kernel 1.00.01, Milbeaut M10V / Cortex-A7). This is our platform.
- **TK2** = `<workspace>\mv10\sources\tkernel\tkernel_2` (T-Kernel 2.02.00, uniprocessor, the EM1-D512 / ARM port). The complete kernel.
- **RPI** = `<workspace>\mv10\sources\jr4qpv_rtk_kernel\tkernel_source` (a TK2 port to the Raspberry Pi, BCM283x).

---

## 0. Composition of the sources and the key conclusions

| Directory | What is actually there | Status |
|---|---|---|
| `m10v_ca7_rtos` | The Socionext application-level SDK: the headers `include/`, `config/`, `target/if_tkernel/`, `target/cpu_tkernel/` (drivers/ISP/codecs, ~2200 files) | The kernel itself is absent from the delivery (see below) |
| `tkernel\tkernel_2` | The complete T-Kernel 2.02.00 source: kernel, SVC stubs, drivers, T-Monitor | Complete |
| `tkernel\t-kernel` | Only `tkernel_source/Documentation/` (a Linux documentation tree, 22 .c / 7 .h / 3306 files together with .gitignore); it has no relation to T-Kernel | Not T-Kernel |
| `jr4qpv_rtk_kernel` | A TK2 port to RPi (BCM283x) and RZ/T1, SH7760; a README and `doc/rpi/porting_rpi_ja.md` | Complete, but early (2016-2020) |
| `tron-forum_tkernel_2` | The same TK2: `include/tk/syscall.h` matches the local one byte for byte | Duplicate |
| `tron-forum_mtkernel_3` | **μT-Kernel 3.0** (a different OS, a different API: `T_CTSK` with the `stksz` field of type SZ, `dsname`, `bufptr`) | Not T-Kernel SMP |
| `tron-forum_t2ex` | T2EX (network, file system, program loading) | Only the README was viewed |
| `Ninals-GitHub_TRON` | `ReadMe.txt`, `hardware/`, `srcpkg/` | Only the top level, not analyzed |

Main conclusions:

1. **The SMP-SDK has no sources of the kernel itself.** `m10v_ca7_rtos/project/Makefile` links `../lib/libkernel.a` (line 76, `OS_LIBS := ../$(ROOT_DIR)/lib/libkernel.a`), but `lib/` contains only `libcsupport.h`, `newlib_getreent.c`, `newlib_syscalls.c`, `newlib_syscalls_r.c`. Therefore no implementations of `tk_*`, SVC stubs, `EnableInt`/GIC, `start_kernel`, `td_*` were found in our SDK. For SMP there are only the **headers** (prototypes, structures, constants) and the **user code** (usermain.c, interrupt_set.c, os_user_custom.c, the timer and UART drivers).
2. To understand the mechanics (SVC, the entry into an interrupt handler, the dispatcher) one needs to read **TK2**, keeping in mind that SMP changes part of the API (T_CTSK, EnableInt with a level, assprc/domid).
3. The SMP-SDK has **no T-Kernel/SM device API** (`tk_def_dev`, `tk_opn_dev`, `GDefDevice`, `T_DDEV`). `SYSCONF` contains `TMaxRegDev/TMaxOpnDev/TMaxReqDev/TDEvtMbfSz`, but the functions themselves are not declared in the headers. The Socionext drivers (`fj/device_driver`, `fj/file_mng/media_driver`) work through their own APIs.
4. The SMP-SDK has **no T-Monitor** (there is no monitor directory, no `tm_*` in the headers/sources of `target/if_tkernel`). Character output is done directly through the UART (`target/if_tkernel/putc.S`).
5. The SYSCONF key names **differ** between the generations: in SMP `TRealMemEnd`, in TK2 `RealMemEnd`; the `TMaxTskId` values 300 versus 150.

---

## 1. Creating and starting a task

### 1.1 The T_CTSK structure (SMP)
File: `<workspace>\mv10\sources\m10v_ca7_rtos\include\mptk_syscall.h`, lines 296-313 (verbatim):

```c
typedef struct t_ctsk {
	VP	exinf;		/* Extended information */
	ATR	tskatr;		/* Task attribute */
	FP	task;		/* Task startup address */
	PRI	itskpri;	/* Priority at task startup */
	INT	stksz;		/* User stack size (byte) */
	INT	sstksz;		/* System stack size (byte) */
	VP	stkptr;		/* User stack pointer */
	VP	uatb;		/* Task space page table */
	INT	lsid;		/* Logical space ID */
	ID	resid;		/* Resource ID */
	ID	domid;		/* Domain ID */
	UW	assprc;		/* Assign processor */
	UB	oname[8];	/* Object name */
#if TA_GP
	VP	gp;		/* Global pointer (gp) */
#endif
} T_CTSK;
```

Fields of the SMP version that do not exist in TK2: `domid` (ID), `assprc` (UW), `oname[8]` (an object name instead of `dsname`).

### 1.2 The T_CTSK structure (TK2, for comparison)
File: `<workspace>\mv10\sources\tkernel\tkernel_2\include\tk\syscall.h`, lines 226-241:

```c
typedef struct t_ctsk {
	void	*exinf;		/* Extended information */
	ATR	tskatr;		/* Task attribute */
	FP	task;		/* Task startup address */
	PRI	itskpri;	/* Priority at task startup */
	INT	stksz;		/* User stack size (byte) */
	INT	sstksz;		/* System stack size (byte) */
	void	*stkptr;		/* User stack pointer */
	void	*uatb;		/* Task space page table */
	INT	lsid;		/* Logical space ID */
	ID	resid;		/* Resource ID */
	UB	dsname[8];	/* Object name */
#if TA_GP
	void	*gp;		/* Global pointer (gp) */
#endif
} T_CTSK;
```

### 1.3 Attributes (SMP, `mptk_syscall.h`)
| Constant | Value | Line |
|---|---|---|
| TA_ASM | 0x00000000 | 39 |
| TA_HLNG | 0x00000001 | 41 |
| TA_SSTKSZ | 0x00000002 | 43 |
| TA_USERSTACK | 0x00000004 | 44 |
| TA_TASKSPACE | 0x00000008 | 45 |
| TA_RESID | 0x00000010 | 46 |
| TA_DSNAME | 0x00000040 | 47 |
| TA_RNG0..TA_RNG3 | 0x000 / 0x100 / 0x200 / 0x300 | 49-52 |
| TA_COP0..TA_COP3 | 0x1000 / 0x2000 / 0x4000 / 0x8000 | 54-57 |
| TA_ASSPRC | 0x00020000 | 59 |
| TP_PRC1..TP_PRC32 | bit mask 1<<(n-1) | 62-95 |
| TA_DOMID | 0x00010000 | 256 |
| TA_ONAME | 0x00000040 | 257 |
| PRC_SELF | 0 | 259 |
| TA_PRIVATE / TA_PROTECTED / TA_PUBLIC | 0x40000 / 0x80000 / 0 | 262-264 |
| TA_FPU | `TA_COP0` if ENABLE_NEON is defined, otherwise 0 | 268-275 |
| TSK_SELF | 0 | 35 |
| TPRI_INI / TPRI_RUN | 0 | 36-37 |

Note: in the SMP header `TA_DSNAME` and `TA_ONAME` have the same value 0x40 and are repeated in several blocks (this is not a compilation error, but it means the same name is used for different meanings).

Also, TA_HLNG is necessary if the handler/task is written in C; without TA_HLNG assembler is expected.

### 1.4 A real example (SMP): the task table
File: `<workspace>\mv10\sources\m10v_ca7_rtos\target\if_tkernel\tk_usercustom\src\usermain.c`
- lines 150-160: `typedef struct { INT idx; const CHAR* name; T_CTSK ctsk; } T_OS_USR_CTSK;` and `static const T_OS_USR_CTSK gOS_Tsk_Tbl[]` starts at line 158.
- line 160 (an example entry, verbatim):
  `{ TID_FS_RECEIVER_IDX, "FS_RECEIVER", { 0, (TA_FPU | TA_HLNG | TA_SSTKSZ | TA_RNG0 | TA_ASSPRC | TA_ONAME), (FP)&Fs_Receiver, PRI_FS_RECEIVER, 0, STK_TASK_FS_RECEIVER, NULL, NULL, 0, 0, 0, TP_PRC1, "FS_RECV" } },`
  The order of the initializers corresponds to the T_CTSK fields: exinf, tskatr, task, itskpri, stksz=0, sstksz=STK_TASK_..., stkptr=NULL, uatb=NULL, lsid=0, resid=0, domid=0, assprc=TP_PRC1, oname.
- Creation: lines 1063-1086 (`tk_get_cfn(MPTK_CFG_TKERPRNUM, val, 1)` at 1063; the creation loop, the copy into `wk_ctsk` at 1072-1076, the call `id = tk_cre_tsk( (T_CTSK*)&wk_ctsk );` at 1076). If `TKerPrNum == 1`, then forcibly `wk_ctsk.assprc = TP_PRC1`.

### 1.5 A wrapper without zeroing the structure (a safety remark)
File: `...\tk_usercustom\src\os_user_custom.c`, lines 64-78 (`OS_User_Acre_Tsk`): `T_CTSK ctsk;` is declared without a `memset`; only tskatr, exinf, task, itskpri, stksz, stkptr and (when D_OS_USER_KERNEL) assprc are filled in. The fields **sstksz, uatb, lsid, resid, domid, oname remain uninitialized**. For your own code: always `memset(&ctsk, 0, sizeof ctsk)` (as in the TK2 sample: `MEMSET(&ctsk, 0, sizeof(ctsk));`, `TK2 kernel/sysmain/src/usermain.c`).

### 1.6 A minimal example from TK2 (the reference for task functions)
File: `<workspace>\mv10\sources\tkernel\tkernel_2\kernel\sysmain\src\usermain.c`, lines 41-63 and 65-122.
Verbatim (the key lines):
```c
LOCAL void test_tsk( INT stacd, void *exinf ) {
	...
	tk_dly_tsk(1000);
	...
	tk_wup_tsk(stacd);
	...
	tk_exd_tsk();
}
...
	MEMSET(&ctsk, 0, sizeof(ctsk));
	ctsk.tskatr = TA_HLNG | TA_RNG0;
	ctsk.task = test_tsk;
	ctsk.itskpri = 140;
	ctsk.stksz = 2 * 1024;
	ttskid = tk_cre_tsk(&ctsk);
	er = tk_sta_tsk(ttskid, tk_get_tid());
	...
	tk_slp_tsk(TMO_FEVR);
```
The same pattern in TK2 `driver/tef_em1d/lowkbpd/src/main.c`, lines 44-57 (`kpCreTask`): `tk_cre_tsk` → `tk_sta_tsk(tskid, 0)` → on error `tk_del_tsk`.

### 1.7 Prototypes (SMP, `mptk_syscall.h`)
| Function | Prototype | Line |
|---|---|---|
| tk_cre_tsk | `IMPORT ID tk_cre_tsk( T_CTSK *pk_ctsk );` | 746 |
| tk_del_tsk | `IMPORT ER tk_del_tsk( ID tskid );` | 747 |
| tk_sta_tsk | `IMPORT ER tk_sta_tsk( ID tskid, INT stacd );` | 748 |
| tk_ext_tsk | `IMPORT void tk_ext_tsk( void );` | 749 |
| tk_exd_tsk | `IMPORT void tk_exd_tsk( void );` | 750 |
| tk_ter_tsk | `IMPORT ER tk_ter_tsk( ID tskid );` | 751 |
| tk_slp_tsk | `IMPORT ER tk_slp_tsk( TMO tmout );` | 772 |
| tk_wup_tsk | `IMPORT ER tk_wup_tsk( ID tskid );` | 773 |
| tk_dly_tsk | `IMPORT ER tk_dly_tsk( RELTIM dlytim );` | 827 |
| tk_get_tid | `IMPORT ID tk_get_tid( void );` | 758 |
| tk_get_prc | `IMPORT ID tk_get_prc( void );` | 870 |

TMO/RELTIM: `Z:\...\include\mptk_typedef.h`: `TMO` = INT (line 95), `RELTIM` = UINT (96). TMO_FEVR = -1 (line 110 of `mptk_typedef.h`, per TK2 `include/tk/typedef.h:56`); TMO_POL = 0.

The semantics of `tk_sta_tsk(tskid, stacd)`: `stacd` lands in the `exinf` parameter of the task's first function (`void task(INT stacd, void *exinf)` in the TK2 sample); in the SMP wrapper it is `OS_User_Sta_Tsk(taskid, stacd)` (`os_user_custom.c:86-89`).

The prototypes of `tk_ext_tsk/tk_exd_tsk` and `tk_slp_tsk/tk_wup_tsk/tk_dly_tsk` in TK2 match by signature: `include/tk/syscall.h:622-624, 652-653, 707`.

---

## 2. Synchronization (semaphores, flags, mutexes, mailboxes, buffers, pools)

All the structures `T_C*` (SMP, `mptk_syscall.h`); the line numbers are the closing `} T_X;` lines.

| Object | Creation (SMP) | Structure (SMP, the line of `} T_..;`) | Main calls (SMP) | TK2 creation |
|---|---|---|---|---|
| Semaphore | `ID tk_cre_sem( T_CSEM *pk_csem );` (779) | T_CSEM: exinf, sematr, isemcnt, maxsem, domid, oname[8] (378) | tk_sig_sem(ID,INT) / tk_wai_sem(ID,INT cnt,TMO) (780-782) / tk_ref_sem / tk_del_sem | `tk_cre_sem(CONST T_CSEM*)` (`tk/syscall.h:659`) |
| Event flag | `ID tk_cre_flg( T_CFLG *pk_cflg );` (789) | T_CFLG: exinf, flgatr, iflgptn, domid, oname (418) | tk_set_flg / tk_clr_flg / tk_wai_flg(ID,UINT waiptn,UINT wfmode,UINT*,TMO) (793) | `tk_cre_flg` (669) |
| Mutex | `ID tk_cre_mtx( T_CMTX *pk_cmtx );` (784) | T_CMTX: exinf, mtxatr, ceilpri, domid, oname (398) | tk_loc_mtx(ID,TMO) (786) / tk_unl_mtx | `tk_cre_mtx` (664) |
| Mailbox | `ID tk_cre_mbx( T_CMBX* pk_cmbx );` (795) | T_CMBX: exinf, mbxatr, domid, oname (437); T_MSG (442), T_MSG_PRI (446) | tk_snd_mbx(ID,T_MSG*) (797) / tk_rcv_mbx(ID,T_MSG**,TMO) | `tk_cre_mbx` (675) |
| Message buffer | `ID tk_cre_mbf( T_CMBF *pk_cmbf );` (800) | T_CMBF: exinf, mbfatr, bufsz, maxmsz, domid, oname (470) | tk_snd_mbf(ID,VP,INT,TMO) (802) / tk_rcv_mbf(ID,VP,TMO) (803) | `tk_cre_mbf` (680) |
| Rendezvous port | `ID tk_cre_por( T_CPOR *pk_cpor );` (805) | T_CPOR (494) | tk_cal_por / tk_acp_por / tk_fwd_por / tk_rpl_rdv | `tk_cre_por` (685) |
| Variable-size pool | `ID tk_cre_mpl( T_CMPL *pk_cmpl );` (814) | T_CMPL: exinf, mplatr, mplsz, bufptr, domid, oname (529) | tk_get_mpl(ID,INT blksz,VP*,TMO) (816) / tk_rel_mpl | `tk_cre_mpl` (694) |
| Fixed-size block pool | `ID tk_cre_mpf( T_CMPF *pk_cmpf );` (819) | T_CMPF: exinf, mpfatr, mpfcnt, blfsz, bufptr, domid, oname (553) | tk_get_mpf(ID,VP*,TMO) (821) / tk_rel_mpf | `tk_cre_mpf` (699) |

A remark on TK2: in `T_CSEM`, `T_CFLG`, `T_CMBX`, `T_CMBF`, `T_CMPF`, `T_CMPL`, `T_CMTX` the `UB dsname[8]` is used instead of `domid/oname` (`tk/syscall.h`, lines 323, 361, 379, 411, 488, 466, 342 — the corresponding `} T_X;`).

Real tables in the SMP-SDK: `usermain.c` — `gOS_Sem_Tbl` (406), `gOS_Flag_Tbl` (641), `gOS_Mtx_Tbl` (803), `gOS_MemPool_Tbl` (816), `gOS_MemPoolFixed_Tbl` (842), `gOS_MailBox_Tbl` (871); the creation is in the `OS_User_Ini` chain: sem 981, flg 995, mtx 1009, mpl 1023, mpf 1037, mbx 1051.

An example in TK2 (calls without tables): `driver/tef_em1d/lowkbpd/src/main.c`, lines 99-106: `tk_cre_mbf` (`cmbf.mbfatr = TA_TFIFO`, `bufsz`, `maxmsz`), `tk_cre_flg` (`cflg.flgatr = TA_WMUL`).

Wait constants (SMP `mptk_syscall.h`): TTW_SLP 0x1 (line 105), TTW_DLY 0x2, TTW_SEM 0x4, TTW_FLG 0x8, TTW_MBX 0x40, TTW_MTX 0x80, TTW_SMBF 0x100, TTW_RMBF 0x200, TTW_CAL 0x400, TTW_ACP 0x800, TTW_RDV 0x1000, TTW_MPF 0x2000, TTW_MPL 0x4000, TTW_EV1..TTW_EV3 (up to line 120).

Wait-queue attributes: TA_TFIFO=0, TA_TPRI=1 (a FIFO or a priority queue), TA_NODISWAI=0x80 (SMP `mptk_syscall.h:180-...`).

---

## 3. Time handlers: cyclic and alarm

SMP (`mptk_syscall.h`):
- `T_CCYC` (567-579): `void *exinf`, `ATR cycatr`, `FP cychdr`, `RELTIM cyctim`, `RELTIM cycphs`, `ID domid`, `UW assprc`, `UB oname[8]`, [gp].
  Prototypes: `ID tk_cre_cyc( T_CCYC *pk_ccyc );` (828), `tk_sta_cyc(ID)` (830), `tk_stp_cyc`, `tk_del_cyc`, `tk_ref_cyc`.
  Flags (`mptk_syscall.h`, the "Cycle handler" block): TA_STA 0x2 (line 225, start at creation), TA_PHS 0x4 (226, keep the phase), TCYC_STP 0x00 (230), TCYC_STA 0x01 (231); TA_HLNG — in the same block.
- `T_CALM` (593-603): `void *exinf`, `ATR almatr`, `FP almhdr`, `ID domid`, `UW assprc`, `UB oname[8]`, [gp].
  Prototypes: `ID tk_cre_alm( T_CALM *pk_calm );` (833), `tk_sta_alm( ID almid, RELTIM almtim )` (835), `tk_stp_alm`, `tk_del_alm`, `tk_ref_alm`.

TK2 (`tk/syscall.h`): `T_CCYC` (502-512, the field `UB dsname[8]`), `T_CALM` (542-550). The prototypes `tk_cre_cyc` (708), `tk_cre_alm` (713).

A real example of a cyc wrapper in the SMP-SDK: `os_user_custom.c`, lines 620-650, a function with `ccyc.assprc = (UW)pk_ccyc->assprc;` under `#if D_OS_USER_KERNEL`.

System time: SMP `tk_set_tim(SYSTIM*)` (824), `tk_get_tim(SYSTIM*)` (825), `tk_get_otm`. TK2: `tk/syscall.h:704-705`.

The tick timer in the SMP port (see section 4): `TTimPeriod` = 1 ms (SYSCONF).

---

## 4. Interrupts

### 4.1 API (SMP)
File `<workspace>\mv10\sources\m10v_ca7_rtos\include\mptk_syslib_depend.h`:
- line 53: `IMPORT void SetIntMode( INTVEC intvec, UINT mode );` with the constants IM_LEVEL=0x00 (p. 56), IM_EDGE=0x02 (57), IM_HI=0x00, IM_NN=0x00, IM_1N=0x01 (58-60).
- line 75: `IMPORT void EnableInt( INTVEC intvec, INT level );` — `level` 0..15 (0 — the highest, 15 — the lowest). The value -1 — do not change the level (the comment "UPDATE: 4/19/2016").
- line 84 (UpdateIntLevel): `IMPORT void UpdateIntLevel( INTVEC intvec, INT level );`
- line 90: `IMPORT void DisableInt( INTVEC intvec );`
- line 96: `IMPORT void ClearInt( INTVEC intvec );`
- line 103: `IMPORT BOOL CheckInt( INTVEC intvec );`
- line 108: `IMPORT void EndOfInt( INTVEC intvec );`
- `typedef UINT INTVEC;` (at the beginning of the file), `#define DINTNO(intvec) (intvec)` (line 46).
- `DefineExceptionHandler( UINT excpno, FP excphdr, UINT index )` — also in this file.

The handler registration is `tk_def_int` (SMP `mptk_syscall.h:812`): `IMPORT ER tk_def_int( UINT dintno, T_DINT *pk_dint );`, `tk_ret_int` (813).

`T_DINT` (SMP, `mptk_syscall.h:510-517`):
```c
typedef struct t_dint {
	ATR	intatr;		/* Interrupt handler attribute */
	FP	inthdr;		/* Interrupt handler address */
	UW      assprc;		/* AssignProcessor */
#if TA_GP
	VP	gp;		/* Global pointer (gp) */
#endif
} T_DINT;
```

The TK2 `T_DINT` (`tk/syscall.h:450-456`): only `intatr`, `inthdr`, [gp] — **no assprc**. The TK2 prototype: `IMPORT ER tk_def_int( UINT dintno, CONST T_DINT *pk_dint );` (`tk/syscall.h:692`).

### 4.2 The CA7 port (SMP): GIC and the timer
File `<workspace>\mv10\sources\m10v_ca7_rtos\target\if_tkernel\porting.h`:
- line 67: `#define GIC_DIST_BASE (0x1D001000)`
- line 68: `#define GIC_CPU_BASE (0x1D002000)`
- line 70: `#define MAX_INTID 320`
- lines 75-80: TIMER_BASE 0x1E0000D0, TIMER_TMR +0x04, TIMER_TMRLR1 +0x08, TIMER_TMRLR2 +0x0C, `#define VECNO_TMR1 131`.

The tick timer — `target/if_tkernel/tkdev_timer.c`:
- line 41: `EXPORT void initialize_hw_timer( void )` — writes directly into TIMER_BASE (`0x00000412`, `&= 0xFFFFFFF8`, TMRLR1 = `0x00001A5D` (line 68, the comment "6750 - 1: 1ms"), `|= 0x0B`). This is **active** code.
- lines 76-103: a `#if 0` block (the start_hw_timer function) with `SetIntMode(VECNO_TMR1, IM_LEVEL)`, `define_inthdr(...)`, `EnableInt(VECNO_TMR1, TIMER_INTLEVEL)` — **not compiled**; in the SMP port the timer interrupt is configured by the kernel via `pi->timer_irq_id`.
- line 116: `clear_hw_timer_interrupt` (the reset TIMER_BASE &= 0xFFFFFFFB), line 129: `end_of_hw_timer_interrupt` (calls `OS_Task_Mointor()` when CO_TASK_MONITOR_ON).

`get_platform_interface` (`porting.c:172-186`) passes to the kernel: `gic_cpu_base_addr = GIC_CPU_BASE`, `gic_dist_base_addr = GIC_DIST_BASE`, `timer_irq_id = VECNO_TMR1`, `max_interrupt_source = MAX_INTID`, `lowmem_top`, `lowmem_limit`, and the `usermain` pointer.

### 4.3 The application interrupt table (SMP, a usage example)
File `...\tk_usercustom\src\interrupt_set.c`:
- lines 396-410: `typedef struct { UINT enable; UINT assprc; UINT trigger; UINT priority; } T_OS_USR_INTERRUPT_VER;` and `T_OS_USR_INTERRUPT { UINT dintno; T_DINT dint; ... tkernel_ver; linux_ver; tkernel_only; }`.
- line 412: `static const T_OS_USR_INTERRUPT gOS_Int_Tbl[] = {...}`. Entries of the form `{ 315,{ (TA_HLNG | TA_ASSPRC),(FP)BF_External_Ch32_Int}, {...}, ...}` (line 1067).
- Timer ch13 (VECNO 131) and others are set via `BF_Timer_Ch13_Int` (`target/cpu_tkernel/basefw/fj/system/src/interrupt.c:282`, in the table by the INTID number).
- Handlers: the macro `DEF_INT_HANDLER_0(fn)` = `VOID fn(VOID) {}` and `DEF_INT_HANDLER_1(fn, body, arg)` with saving of the VFP registers (interrupt.c:530-532). Example: `DEF_INT_HANDLER_1( BF_Timer_Ch2_Int, Dd_TMR32_Int_Handler, (2) )` (interrupt.c:959).
- Installation (interrupt_set.c:1089-1140, `Interrupt_Set_Enable`): `TKerPrNum` is read (1098); for each entry: `tk_def_int(dintno, &dint)` (1125), `OS_User_SetIntMode(dintno, trigger)` (1134-1139), `OS_User_EnableInt(dintno, priority)` (1146-1155). The value `assprc == TP_PRC4` is treated as "do not assign" (1108-1113).
- Rebinding a single IRQ to a specific core: `Interrupt_ReSet_Enable` (interrupt_set.c:1162-1177, `tk_def_int` at line 1174): `dint.assprc = cpu_target; tk_def_int(...); OS_User_EnableInt(...)`.

The SMP-SDK wrappers (`os_user_custom.c`): `OS_User_EnableInt` 1387, `OS_User_DisableInt` 1392, `OS_User_EndOfInt` 1397, `OS_User_ClearInt` near 1400-1405, `OS_User_SetIntMode` 1407; `tk_def_int` in the wrapper — 939.

### 4.4 How a C handler is declared (TA_HLNG)
- In SMP: `T_DINT.intatr = TA_HLNG | TA_ASSPRC` (see gOS_Int_Tbl); the function `VOID handler(VOID)` without arguments; inside, `ClearInt` is usually called at the beginning and `EndOfInt` at the end (see the comments in `tkdev_timer.c:108-115`: "clear at the beginning / end depending on hardware").
- In TK2 (em1d): `_tk_def_int` (`kernel/sysdepend/cpu/em1d/cpu_calls.c:77-120`): `CHECK_RSATR(pk_dint->intatr, TA_HLNG)`; for TA_HLNG `hll_inthdr[dintno] = inthdr;` and `define_inthdr(dintno, inthdr_startup)`; a FIQ cannot be TA_HLNG (`CHECK_PAR(!(dintno == EIT_FIQ && (intatr & TA_HLNG)))`). The purpose of `hll_inthdr[]` — `cpu_calls.c:63`.
- An example of a registration from TK2: `kernel/sysdepend/device/tef_em1d/patch.c:35-45`: `dint.intatr = TA_HLNG; dint.inthdr = ignore_interrupt; tk_def_int(DINTNO(IV_IRQ(95)), &dint);`.

### 4.5 The TK2 port (em1d) — what differs
File `include/tk/sysdepend/tef_em1d/syslib_depend.h`: `SetIntMode` (102), `EnableInt(INTVEC)` **without a level** (118), `DisableInt` (124), `ClearInt` (131), `EndOfInt(intvec)` — a dummy macro (146).
That is, on the EM1-D512 there is no priority level (no GIC); in the CA7 SMP the level 0..15 is passed to `EnableInt`.

The GIC on the Cortex-A7 (SMP): the implementation of `EnableInt/DisableInt/...` is NOT part of the SDK (libkernel.a). From `porting.h` the addresses of the distributor and the CPU interface are visible; from `interrupt_set.c` — the priorities are set via `D_INT_PRI00..31` (the values 0x00..0xF8, step 0x08, lines 354-381 of `interrupt_set.c`).

---

## 5. T-Kernel/SM device drivers and GDI

### 5.1 What the SMP-SDK has
`tk_def_dev`, `tk_opn_dev`, `tk_rea_dev`, `tk_wri_dev`, `tk_srea_dev`, `tk_swri_dev`, `tk_wai_dev`, `T_DDEV`, `T_DEVREQ`, `GDefDev`, `GDefDevice` — **not found in the SMP-SDK** (a search over `include/` and `target/if_tkernel`, and also over `target/cpu_tkernel/system`; the `fj/` drivers use their own APIs).

### 5.2 What TK2 has (the full model)
File `<workspace>\mv10\sources\tkernel\tkernel_2\include\tk\devmgr.h`:

The registration structure (lines 171-186, verbatim):
```c
typedef struct t_ddev {
	void	*exinf;		/* Extended information */
	ATR	drvatr;		/* Driver attribute */
	ATR	devatr;		/* Device attribute */
	INT	nsub;		/* Number of subunits */
	INT	blksz;		/* Specific data block size (-1: Unknown) */
	FP	openfn;		/* Open function */
	FP	closefn;	/* Close function */
	FP	execfn;		/* Execute function */
	FP	waitfn;		/* Completion wait function */
	FP	abortfn;	/* Abort function */
	FP	eventfn;	/* Event function */
#if TA_GP
	void	*gp;		/* Global pointer (gp) */
#endif
} T_DDEV;
```
The function signatures (a comment, lines 188-201):
- `ER openfn( ID devid, UINT omode, void *exinf )`
- `ER closefn( ID devid, UINT option, void *exinf )`
- `ER execfn( T_DEVREQ *devreq, TMO tmout, void *exinf )`
- `INT waitfn( T_DEVREQ *devreq, INT nreq, TMO tmout, void *exinf )`
- `ER abortfn( ID tskid, T_DEVREQ *devreq, INT nreq, void *exinf)`
- `INT eventfn( INT evttyp, void *evtinf, void *exinf )`

Driver attributes (206-208): `TDA_OPENREQ 0x0001`, `TDA_TMO_U 0x0002`, `TDA_DEV_D 0x0004`.
`T_IDEV` (213-215): `ID evtmbfid`.

`T_DEVREQ` (222-236, verbatim):
```c
typedef struct t_devreq {
	struct t_devreq	*next;	/* I:Link to request packet (NULL:End) */
	void	*exinf;		/* X:Extended information */
	ID	devid;		/* I:Target device ID */
	INT	cmd:4;		/* I:Request command */
	BOOL	abort:1;	/* I:When executing abort request, TRUE */
	BOOL	nolock:1;	/* I:When lock (resident) is not required, TRUE */
	INT	rsv:26;		/* I:Reserved (always 0) */
	T_TSKSPC tskspc;	/* I:Task space of request task */
	W	start;		/* I:Start data number */
	W	size;		/* I:Request size */
	void	*buf;		/* I:Input/output buffer address */
	W	asize;		/* O:Result size */
	ER	error;		/* O:Result error */
} T_DEVREQ;
```
`TDC_READ 1`, `TDC_WRITE 2` (256-257). `T_DEVREQ_D` (237-251) — the 64-bit version (`D start_d`).

Application API prototypes (lines 282-305):
- `ID tk_opn_dev( CONST UB *devnm, UINT omode );` (282)
- `ER tk_cls_dev( ID dd, UINT option );` (283)
- `ID tk_rea_dev( ID dd, W start, void *buf, W size, TMO tmout );` (284)
- `ER tk_srea_dev( ID dd, W start, void *buf, W size, W *asize );` (285)
- `ID tk_wri_dev( ID dd, W start, CONST void *buf, W size, TMO tmout );` (286)
- `ER tk_swri_dev( ID dd, W start, CONST void *buf, W size, W *asize );` (287)
- `ID tk_wai_dev( ID dd, ID reqid, W *asize, ER *ioer, TMO tmout );` (288)
- `ID tk_get_dev( ID devid, UB *devnm );` (290), `ID tk_ref_dev( CONST UB *devnm, T_RDEV *rdev );` (291), `INT tk_evt_dev( ID devid, INT evttyp, void *evtinf );` (294)
- `ID tk_def_dev( CONST UB *devnm, CONST T_DDEV *ddev, T_IDEV *idev );` (305)
- 64-bit variants: `tk_rea_dev_du`, `tk_srea_dev_d`, `tk_wri_dev_du`, `tk_swri_dev_d`, `tk_wai_dev_u` (297-301).

A TK2 driver defines the type `TDEvtTyp` and the events (`T_DEVEVT`, `T_DEVEVT_ID`, lines 152-164).

### 5.3 GDI (General Driver Interface, the libdrvif library)
File `<workspace>\mv10\sources\tkernel\tkernel_2\include\device\gdrvif.h`:
- `typedef struct GeneralDriverInterface * GDI;` (55).
- `GDefDev` (60-95): the fields `void *exinf`, `UB devnm[L_DEVNM+1]`, `UH maxreqq`, `ATR drvatr`, `ATR devatr`, `INT nsub`, `INT blksz`, `open`, `close`, `abort`, `event` (functions of the GDI kind: `ER open(ID devid, UINT omode, GDI)`, `ER close(ID devid, UINT option, GDI)`, `ER abort(T_DEVREQ*, GDI)`, `INT event(INT evttyp, void*, GDI)`). The `exec/wait` handler in GDI is replaced by `GDI_Accept` (see below).
- Attributes: `TDA_OPENREQ 0x0001` (104), `TDA_LOCKREQ 0x8000` (106), `TDA_LIMITEDREQ 0x4000` (107).
- Registration: `IMPORT ER GDefDevice( const GDefDev *ddev, T_IDEV *idev, GDI* );` (126). Inside, the library calls `tk_def_dev` (`lib/libdrvif/src/gdrvif.c:861`); the definition of `GDefDevice` — `gdrvif.c:880`. Deletion — `GDelDevice` (128).
- Receiving requests: `IMPORT ER GDI_Accept( T_DEVREQ **devreq, INT acpptn, TMO tmout, GDI );` (192); `GDI_Reply( T_DEVREQ*, GDI )` (247); `GDI_SendCmd` (238); `GDI_devid` (135), `GDI_exinf` (136), `GDI_ddev` (137).
- Masks: `DEVREQ_ACPPTN(cmd) = 1<<(cmd)` (195), `DRP_READ`, `DRP_WRITE`, `DRP_NORMREQ` (197-199).

### 5.4 The simplest driver to copy from (an assessment)
There is no minimal GDI driver in the sources. What actually exists:
- **sysdsk** (`driver/tef_em1d/sysdsk/src/main.c`, 235 lines): a registration via GDI, a complete example. The initializer `GDefDev ddev = {...}` is in `ExecTask`, lines 86-99; `GDefDevice(&ddev, &idev, &drv->Gdi)` line 128; `sdSetUpAccFn(drv)` 132; `drv->DevId = GDI_devid(drv->Gdi)` 136. The request-serving loop — `driver/tef_em1d/sysdsk/src/accept.c:484-522` (`sdAcceptRequest`): `for(;;) { GDI_Accept(&req, NORMAL_REQPTN, drv->ReqTmout, drv->Gdi); ...; GDI_Reply(req, drv->Gdi); }`.
- **console/main.c** (67 lines) and **clk/src/main.c** (169) and **kbpd/src/main.c** (205) — GDI is not called in them (by grep); console registers a service subsystem via `tk_def_ssy` (`driver/tef_em1d/console/src/main.c`, the function `con_def_subsys`, lines 34-46).
- **lowkbpd/src/main.c** (178) — a client: `kpStartUp` (line 67) opens `kbpd` via `tk_opn_dev` (83), creates an mbf (99) and a flg (106), two tasks via `kpCreTask` (44) at lines 111 and 117.

The recommendation for an "own driver" skeleton on TK2 — the sysdsk structure (GDefDev + GDefDevice + a GDI_Accept/GDI_Reply loop in its own task). For the SMP-SDK this path is **not applicable**: there is no GDI there.

### 5.5 A driver for the SMP-SDK (what is used instead of GDI)
The practical way in the SMP-SDK is not the T-Kernel device API but direct access to the registers (like `tkdev_timer.c`) and an interrupt handler via `tk_def_int` (section 4). The UART/ISP/sensor blocks are in `target/cpu_tkernel/board/` and `target/cpu_tkernel/basefw/fj/device_driver/include/` (`uart.h`, `i2c.h`, `spi.h`, `timer32.h`, `wdog.h`, `pwm.h`, `gyroif.h`, `pmu.h`, `sio.h`, ...). I did not look into the prototypes of these drivers in detail; only the files are mentioned.

---

## 6. Subsystems and system calls (SVC)

### 6.1 Subsystems (tk_def_ssy)
- SMP: `T_DSSY` (`mptk_syscall.h:639-651`):
  ```c
  typedef struct t_dssy {
  	ATR	ssyatr;		/* Subsystem attribute */
  	PRI	ssypri;		/* Subsystem priority */
  	FP	svchdr;		/* Extended SVC handler address */
  	FP	breakfn;	/* Break function address */
  	FP	startupfn;	/* Startup function address */
  	FP	cleanupfn;	/* Cleanup function address */
  	FP	eventfn;	/* Event function address */
  	INT	resblksz;	/* Resource management block size (byte) */
  #if TA_GP
  	VP	gp;		/* Global pointer (gp) */
  #endif
  } T_DSSY;
  ```
  Prototype: `IMPORT ER tk_def_ssy( ID ssid, ...)`: in the SMP header, line 637 is only a comment; **the declaration of `tk_def_ssy` is absent from the SMP header**; there are only `TMaxSsyId`/`TMaxSsyPri` in SYSCONF. (Verified by grep: in mptk_syscall.h it is found only in a comment, line 637.)
- TK2: `T_DSSY` (`tk/syscall.h:591-603`), `IMPORT ER tk_def_ssy( ID ssid, CONST T_DSSY *pk_dssy );` (`tk/syscall.h:720`).
- A real registration example: `driver/tef_em1d/console/src/main.c` (con_def_subsys), lines 34-46.

### 6.2 How the SVC is invoked (ARM, TK2)
- The instruction: `swi SWI_SVC`, where `SWI_SVC = 6` (`include/tk/sysdepend/tef_em1d/sysdef_depend.h:136`); the neighbours: SWI_MONITOR=4 (131), SWI_RETINT=7 (137), SWI_DISPATCH=8 (138), SWI_DEBUG=9 (139), SWI_RETTEX=10, SWI_KILLPROC=11.
- The function number — in `ip`, the value `TFN_*` from `include/sys/svc/tkfncd.h` (for example `TFN_CRE_TSK 0x80010100` (line 19), `TFN_DEF_INT 0x80490200` (line 91)).
- The assembly stub (verbatim, `lib/libsvc/src/sysdepend/em1d/tk_cre_tsk.S`, lines 29-37):
  ```
  Csym(tk_cre_tsk):
  	stmfd	sp!, {r4}
  	add	r4, sp, #4
  	stmfd	sp!, {lr}
  	ldr	ip, =TFN_CRE_TSK
  	swi	SWI_SVC
  	ldmfd	sp!, {lr}
  	ldmfd	sp!, {r4}
  	bx	lr
  ```
- The entry into the handler: `kernel/sysdepend/cpu/em1d/cpu_support.S`:
  - `call_entry` with the registration via `define_inthdr(SWI_SVC, call_entry)` (`cpu_init.c:66`).
  - Arguments: when `lr` (the function code) is `< 0` — a T-Kernel system call, `>= 0` — an extended SVC (a subsystem), line ~629 (`bge l_esvc_function`).
  - The level check: `svc_call_limit` (line 637) with `TSVCLimit` from SYSCONF; `bhi l_oacv_err` on exceeding it.
  - The system call number: `r10 = lr asr #16` (the function number); the number of arguments in bytes 8..15 of the code (`lr lsr #8 & 0xff`) — copying the 5th and further arguments from the stack (lines ~640-660).
  - The table: `_svctbl` (line 559), `#include <sys/svc/tksvctbl.h>` (562); the call `ldr pc, [ip, r10, lsl #2]` (~line 665).
  - The return: restoring svc_ssp and taskmode, the DCT handling (lines ~690-700).
- The system call table: `include/sys/svc/tksvctbl.h` (generated, a list of `.int Csym(tk_xxx)`), `include/sys/svc/tdsvctbl.h` (for td_*), `include/sys/svc/fndevmgr.h`, `ifdevmgr.h` and so on.
- The inner kernel: `kernel/tkernel/src/isyscall.h` (the declarations of `_tk_*`, line 197 — `_tk_def_int`). The implementation of `_tk_cre_tsk` — `kernel/tkernel/src/task_manage.c:32`.

### 6.3 SVC in SMP (what is known)
- The SMP-SDK has the macro markers `/*** DEFINE_TKSVC ***/` and `/* [BEGIN SYSCALLS] */ ... /* [END SYSCALLS] */` (`mptk_syscall.h`, lines 743-745 and 873). The interface library is generated from them (the utility `mktksvc`). The stubs themselves and the `_svctbl` table are **not part of the SDK**.
- The function constants for SMP were not found (neither `TFN_*` nor `tksvctbl.h` exists in m10v).
- The application wrappers (`os_user_custom.c`) call `tk_*` directly — which means the stub is generated automatically on the user side.

---

## 7. Memory

### 7.1 System memory (TK2, to describe the mechanism)
- `Kmalloc/Kcalloc/Krealloc/Kfree` — resident memory (`include/tk/sysmgr.h:72-77`).
- `Vmalloc/Vcalloc/Vrealloc/Vfree` — non-resident (`sysmgr.h:64-69`).
- `tk_get_smb(void **addr, INT nblk, UINT attr)` and `tk_rel_smb(void *addr)`, `tk_ref_smb(T_RSMB*)` — system block memory (`sysmgr.h:103-105`).
- `Imalloc/Icalloc/Ifree`, `IAmalloc/IAcalloc/IAfree`, `GetSysMemBlk/RelSysMemBlk/RefSysMemInfo` — `include/sys/imalloc.h:40-71`.
- `LockSpace(CONST void *laddr, INT len)` — `include/sys/segment.h:56`, `include/tk/syslib.h:52`.
- `SetCacheMode(void *addr, INT len, UINT mode)` — `include/sys/segment.h:68`, `include/tk/sysext.h:37`. The modes — `sysext.h:47`.
- SVC stubs: `lib/libsvc/src/sysdepend/em1d/lockspace.S`, `setcachemode.S`, `flushmemcache.S`, `controlcache.S`, `setmemoryaccess.S`, `mapmemory.S`, `makespace.S`, `changespace.S`.
- The TK2 memory manager `_tkm_init`, `_mem_malloc` etc. — `include/sys/memalloc.h:66-80`.

### 7.2 SMP (m10v): what was found
- The prototypes of `tk_get_smb`, `Kmalloc`, `Vmalloc`, `Imalloc`, `LockSpace`, `SetCacheMode`, `FlushCache`, `tk_rel_smb` are **absent from the SMP headers** (`mptk_syscall.h` — for the full SYSCALLS list see lines 741-878). There are only `tk_get_cfn`, `tk_get_tsp/tk_set_tsp`, `tk_cre_dom/tk_fnd_*`.
- `usermain.c:14-15` declares `extern void clean_dcache(void);` and `extern void clean_dcache_l2(void);` — I did not find the definitions (the search was limited to `target/if_tkernel`; only the declaring file was found).
- Kernel memory and stacks: `porting.c:6-14`: `extern UW __kernel_memory_start; __kernel_memory_end;` (linker symbols), `kernel_memory_length`. `init_stack(INT prid)` (`porting.c:64-127`): the layout of `abt_stack`, `und_stack`, `irq_stack`, `fiq_stack` for all MAX_PROC=4 cores (`porting.h:4`); the sizes come from SYSCONF `TAbtStkSz/TUndStkSz/TIrqStkSz/TFiqStkSz`. Core #0 computes the addresses, the others wait (the `else` branch, lines 113-124).
- The MMU translation table: `boot.S:93-95` — `LDR r0, =MMU_PageTable; MCR p15,0,r0,c2,c0,0` (writing TTBR0). The definition of `MMU_PageTable` was not found in the SDK (in `boot.S:27` there is only `.extern`).
- The SDRAM map: `target/cpu_tkernel/board/sdram/include/sdram_map_define.h` — constants of the form `SDRAM_ADR_CH0_TOP 0x40000000` (line 14), `SDRAM_ADR_LINUX_KERNEL 0x41000000` (20), `SDRAM_ADR_LINUX_RTOS_COMMON 0x4FE00000` (32), `SDRAM_ADR_LINUX_RTOS_COMMON_IPCU_BUFFER 0x4FE00000` (35). This is memory shared with the Linux side (coop mode).
- `RealMemEnd` (SYSCONF) = `0xDFFFFFFF` (`kernel_cfg.cfg:58`).

Porting your own code: access to memory not owned by the kernel must be coordinated with the map in `sdram_map_define.h` and with RealMemEnd.

---

## 8. T-Kernel/DS debugging: td_*, hooks

### 8.1 SMP (`include/mptk_dbgspt.h`, 367 lines)
Structures:
- `TD_ITSK` (`mptk_dbgspt.h:199-...`): `RELTIM stime; RELTIM utime;`
- `TD_RSYS` (`td_ref_sys`): `INT sysstat; ID runtskid; ID schedtskid;`
- `TD_HSVC` (219): `FP enter; FP leave;` — "Hook routine before/after calling" (system call / extended SVC).
- `TD_HDSP` (227-230): `FP exec; FP stop;` — dispatch hooks.
- `TD_HINT` (235-238): `FP enter; FP leave;` — before/after an interrupt handler.
- `TD_DMI` (`td_dmi_xxx`): `ATR domatr; ID domid; ID kdmid; UB oname[8];`
- `TD_CALINF` (255): `VP ssp; VP r11;`

Prototypes (`mptk_dbgspt.h`):
- `td_lst_tsk( ID list[], INT nent )` — line 272 (similarly td_lst_sem..td_lst_dom, 273-284).
- `td_ref_tsk( ID tskid, TD_RTSK *rtsk )` — 299; `td_inf_tsk( ID tskid, TD_ITSK *itsk, BOOL clr )` — 301;
- `td_get_reg( ID tskid, T_REGS *regs, T_EIT *eit, T_CREGS *cregs )` — 302; `td_set_reg` — 303;
- `td_ref_sys( TD_RSYS *rsys )` — 306; `td_get_tim` — 307;
- `td_rdy_que` and the wait queues — lines 308-321;
- **`td_hok_svc( TD_HSVC *hsvc )` — 326; `td_hok_dsp( TD_HDSP *hdsp )` — 327; `td_hok_int( TD_HINT *hint )` — 328.**
- Names: `td_ref_dsname/td_set_dsname` (331-332).
- Finding an ID by name: `td_fnd_tsk(...)` (349) and further.

The user-facing wrappers in the SMP-SDK: `os_user_custom.c`: `td_lst_tsk` — 1113; `td_hok_svc` — 1343; `td_hok_int` — 1353.

What this gives (from the signatures): the interception of the entry/exit of system calls and extended SVCs (`TD_HSVC`), task switches (`TD_HDSP`), the entry/exit of interrupt handlers (`TD_HINT`). Important: in TK2 these hooks are implemented in `cpu_support.S` and are enabled by the `USE_DBGSPT` macro (the `#if USE_DBGSPT` blocks inside `call_entry`, the calls `hook_enter_jmp`/`hook_leave_jmp`). The presence of these lines in the SMP kernel **cannot be checked**: the SMP kernel is not in the SDK.

### 8.2 TK2 (em1d) — the same functions
- `include/tk/dbgspt.h`: `TD_HSVC` (242), `TD_HDSP` (250), `TD_HINT` (258), `td_hok_svc/dsp/int` — lines 327-329.
- Implementations (only SVC stubs): `lib/libsvc/src/sysdepend/em1d/td_hok_svc.S`, `td_hok_dsp.S`, `td_hok_int.S`, `td_get_reg.S`, `td_lst_tsk.S` and so on.
- The ID lists for the dispatchers: `include/sys/svc/tdsvctbl.h`.

### 8.3 Conclusion on item 8
The standard hooks `td_hok_svc/dsp/int` are **declared in the SMP header** (`mptk_dbgspt.h:326-328`). Their usability is to be checked against the binary/`libkernel.a` (it is not in the delivery).

---

## 9. T-Monitor: console output

### 9.1 TK2
- Prototypes: `Z:\...\tkernel_2\include\tm\tmonitor.h`: `tm_monitor()` (81), `tm_getchar(INT wait)` (82), `tm_putchar(INT c)` (83), `tm_getline` (84), `tm_putstring(const UB *buff)` (85), `tm_command` (86), `tm_readdisk`/`tm_writedisk`/`tm_infodisk` (87-89), `tm_exit` (90), `tm_extsvc` (91), `tm_vprintf`/`tm_printf` (96-99).
- Call numbers: `lib/libtm/src/tmon.h`: `TM_MONITOR 0` (35), `TM_GETCHAR 1` (36), `TM_PUTSTRING 4` (39); duplicated in `monitor/include/tmonitor.h:99-103`.
- The call: `lib/libtm/src/sysdepend/tef_em1d/tmsvc.h` (the macro `_TMCALL`, lines 28-41): `stmfd sp!, {lr}; ldr ip, =\fno; swi SWI_MONITOR` — that is, `swi 4`.
- The implementation on the monitor side: `monitor/cmdsvc/src/svc.c` (a reference to tm_extsvc at line 161); the monitor SVC entry — `monitor/hwdepend/tef_em1d/src/eitent.S:43` (`b svc_entry`), `svc_entry` at line 222.
- A usage example: `kernel/sysmain/src/usermain.c` (`tm_putstring("ConsoleIO - OK\n")` and others) and `tm_getchar(-1)` (line 165).

### 9.2 SMP (m10v)
- T-Monitor is absent from the SDK. The output is done by the custom UART code `target/if_tkernel/putc.S`: `uart_putc` is declared (a label at line 171), `uart_puts_core1` (line 79), the macros `UART_THR/UART_LCR/...` (lines ~10-25); the UART0 base address is set by `UART0_BASE`.
- Also `target/if_tkernel/excep_ints.c` uses `uart_putc/uart_puts/uart_putx` (declarations at lines 24-26) and prints the registers on exceptions (`show_regs`).
- For our code: output via `uart_puts`, declared in `excep_ints.c`, or a custom UART driver.

### 9.3 RPI
- `monitor/hwdepend/rpi_bcm283x/src/sio.c` — the SIO for the monitor; `driver/rpi_bcm283x/console/src/pl011.c` and `miniuart.c` — two UART variants (PL011 and the mini UART); the choice is via `pl011sys.h` / `miniuartsys.h`.
- Loading: `_misc/etc/tftp-put-rpi` copies `tmonitor.bin`, `rominfo-rom.bin`, `kernel-rom.bin` to the TFTP server (the script uses `${BD}/bin/rpi_bcm283x/...`).

---

## 10. SYSCONF / DEVCONF

### 10.1 The mechanism
- In TK2 the source is `config/src/sysdepend/tef_em1d/SYSCONF` (the text "key value"). The keys are obtained via `tk_get_cfn(name, val, max)` / `tk_get_cfs(name, buf, max)` (`tk/sysmgr.h:97-98`).
- In SMP — `config/kernel_cfg.cfg` (the source) and `config/kernel_cfg.c` (generated by the script `cnvcfg.pl`). In `kernel_cfg.c`: `EXPORT const UB system_conf [] = { "TSysPrNum\t4\n" ... }` (lines 9-48).
- The key names in the SMP code are defined in `include/mptk_cfg_label.h` (lines 8-60): `MPTK_CFG_TMAXTSKID ((UB*)"TMaxTskId")` and so on. These macros are used in `os_user_custom.c:1464-1521` and `usermain.c:1063`.
- The SMP prototype: `IMPORT INT tk_get_cfn( UB *name, INT *val, INT max );` (`mptk_syscall.h`, line 871).

### 10.2 The SMP values (`config/kernel_cfg.cfg`, lines 10-79) and their meaning
| Key | Value | Meaning (a comment in the cfg) |
|---|---|---|
| TSysPrNum | 4 | The number of processors of the whole system |
| TKerPrNum | 2 | The number of processors controlled by the kernel |
| TMaxTskId | 300 | Max. task ID |
| TMaxSemId | 300 | |
| TMaxFlgId | 500 | |
| TMaxMbxId | 50 | |
| TMaxMtxId | 200 | |
| TMaxMbfId | 100 | |
| TMaxPorId | 50 | |
| TMaxMpfId | 50 | |
| TMaxMplId | 20 | |
| TMaxDomId | 100 | |
| TMaxCycId | 80 | |
| TMaxAlmId | 40 | |
| TMaxResId | 60 | |
| TMaxSsyId | 50 | |
| TMaxSsyPri | 16 | |
| TSysStkSz | 16384 | The default system stack size (bytes) |
| TSVCLimit | 3 | The protection level for SVC (the max. CPL allowed to call) |
| TOAPLimit | 0 | The lowest level from which the protection is "effective" (label file: "lowest protection level that protection is effective") |
| TTimPeriod | 1 | The tick period, ms |
| TMaxRegDev | 32 | Device registration (T-Kernel/SM) |
| TMaxOpnDev | 64 | Open devices |
| TMaxReqDev | 64 | Requests to devices |
| TDEvtMbfSz | 1024 64 | The device event buffer (bytes) and the max. message length |
| TEV_MsgEvt | 1 | The task event number: message reception |
| TEV_MsgBrk | 2 | Breaking out of a message wait |
| TEV_GDI | 3 | The GDI interface |
| TEV_FFLock | 4 | Releasing a FIFO-lock wait |
| TRealMemEnd | 0xDFFFFFFF | The upper RAM boundary (logical address) |
| TSmpcallIpiIrq | 1 | The IRQ number of the interprocessor call (IPI) |
| TSmpcallIpiLevel | 0 | The IPI level |
| TAbtStkSz | 64 | The abort stack (MMU) |
| TUndStkSz | 64 | The undefined-instruction stack |
| TIrqStkSz | 512 | The IRQ stack |
| TFiqStkSz | 128 | The FIQ stack |
| TMaxExcpHdr | 10 | The max. number of exception handlers |
| TInitTskPri | 250 | The priority of the init task |

### 10.3 The TK2 values (`config/src/sysdepend/tef_em1d/SYSCONF`, lines 46-93) — the differences
- The keys are **without the T prefix** for part of the parameters: `RealMemEnd` (line 85), `AbtStkSz`, `UndStkSz`, `IrqStkSz`, `FiqStkSz` (90-93). In the SMP label file the names have the `T` (`TRealMemEnd`, `TAbtStkSz`).
- The values: TMaxTskId 150, TSysStkSz 2048, TSVCLimit 1, TTimPeriod **10**, TMaxCycId 20, TMaxMpfId 10, TMaxMplId 10; RealMemEnd 0x40000000 (EM1-D512).
- The version: `SpecVer 0x7201`, `ProductVer 0x0202` (lines 38-39), used in `tk_ref_ver` (`T_RVER`, `tk/syscall.h:569-576`).
- TK2 has no `TSysPrNum/TKerPrNum/TOAPLimit/TSmpcall*`.

### 10.4 The RPI values (`jr4qpv_rtk_kernel/tkernel_source/config/src/sysdepend/rpi_bcm283x/SYSCONF`)
TMaxTskId 150 (line 50), TSysStkSz 2048 (65), TSVCLimit 1 (66), TTimPeriod **1** (67) — changed from 10 to 1 on 2016/07/19 (a comment at line 104), RealMemEnd **0x20000000** (89) — changed 2017/12/25 (line 105).

### 10.5 DEVCONF
- TK2: `config/src/sysdepend/tef_em1d/DEVCONF`, line 27: `DEBUGMODE 1` (1 — debug mode). Read via `GetDevConf` (an example in `lowkbpd/src/main.c`: `GetDevConf("KBTYPE", w)`, `GetDevConf("LowKbPdDrvEnable", v)`).
- SMP: the key `LowKbPdDrvEnable` and so on — an SMP DEVCONF was not found in the delivery (only `config/kernel_cfg.*`).

---

## 11. The kernel startup sequence

### 11.1 SMP (m10v), what is visible in the SDK
1. Reset → `_c_start` (`target/if_tkernel/icrt0.S:37`). The core is determined by MPIDR (`mrc p15,0,r5,c0,c0,5; and #3`, lines 39-40): core0 (`core0_boot`, line 48), core1 (83), core2 (101).
2. The SVC/SYS stacks on each core (`icrt0.S:50-74`, 84-95); `blx pre_start_kernel` (79, 97, 115).
3. `pre_start_kernel()` — `porting.c:142`: core0 → `init_stack(0)`; the others → `init_stack(prid)`; then **`start_kernel()`** (an external function, not found in the SDK, it must be in `libkernel.a`).
4. Via `get_platform_interface(PLATFORM_INTERFACE *pi)` (`porting.c:172-186`) the kernel receives: the timer functions (`initialize_hw_timer` and others), `usermain`, the GIC/timer bases, `lowmem_top/limit`.
5. The timer initialization: `initialize_hw_timer` (`tkdev_timer.c:41`).
6. The user initialization: **`INT usermain(void)`** (`usermain.c:918`): `BF_Com_Buff_Ini` (conditionally), `myheap_init()`, `newlib_getreent_init_intr_tbl()`, `OS_User_Ini()` (925), `OS_Resource_ID_Init()`, **`Interrupt_Set_Enable()`** (927), writing `D_END_SET_GIC_FLAG` (0x123) into `SDRAM_ADR_START_LINUX_RESUME`, then `SEV` and `CPSIE if`.
7. The creation of the resources (`OS_User_Ini`, line 968): sem → flg → mtx → mpl → mpf → mbx → **tsk (1076)**.
8. The interrupts: `Interrupt_Set_Enable` (`interrupt_set.c:1089`).

The order in usermain between 918 and 1076 was established from the line numbers; the actual `tk_cre_tsk` calls happen in the loop at 1063-1086.

### 11.2 TK2 (em1d), the full path through the sources
1. Entry: `icrt0.S` (in `kernel/sysdepend/device/tef_em1d/icrt0.S`) → `main()` — `kernel/sysinit/src/sysinit_main.c:112-122`.
2. `init_system()` — `kernel/sysinit/src/sysstartup.c:53-95`: `init_device()`, `init_subsystems()`, `init_segmgr()`, `init_memmgr()`, `init_Imalloc()`.
3. `t_kernel_main((T_CTSK*)&c_init_task)` — `kernel/tkernel/src/tkstart.c:78-141`:
   - `DISABLE_INTERRUPT`; `InitModule(cpu)` (line 88), `InitModule(tkdev)`, then `task`, `semaphore`, `eventflag`, `mailbox`, `messagebuffer`, `rendezvous`, `mutex`, `memorypool`, `fix_memorypool`, `cyclichandler`, `alarmhandler`, `subsystem`, `resource_group`, `timer` (up to line 128).
   - `init_task_startup(inittask)` (134) — `tkstart.c:29-55`: `_tk_cre_tsk` + `_tk_sta_tsk`.
   - `force_dispatch()` (line 140) — the transition into the init task.
4. The init task: `init_task()` — `kernel/sysinit/src/sysinit_main.c:80-103`: `start_system()` → `init_task_main()` → `shutdown_system(fin)`.
5. `init_task_main()` — `kernel/sysmain/src/inittask_main.c:36-60`: `ROMInfo->userinit` (if set), then `usermain()`.
6. `usermain()` — `kernel/sysmain/src/usermain.c:128-...`: starting the drivers `ConsoleIO`, `ClockDrv`, `SysDiskDrv`, `ScreenDrv`, `KbPdDrv`, `LowKbPdDrv` (lines 130-165), then `tm_getchar`.
- The init-task structure `c_init_task`: declared as `IMPORT const T_CTSK c_init_task;` (`sysinit_main.c:107`); the definition — `kernel/sysmain/src/inittask_def.c`, line 28 (`EXPORT const T_CTSK c_init_task = {`).

---

## 12. SMP: domains, processor binding, inter-processor facilities

### 12.1 The SMP headers (`mptk_syscall.h`)
- The binding of a task/handler: the `assprc` fields (`UW`) in `T_CTSK` (308), `T_DINT` (513), `T_CCYC` (574), `T_CALM` (598); the flag `TA_ASSPRC = 0x00020000` (59); the constants `TP_PRC1..TP_PRC32` (62-95).
- Domains: `TA_DOMID = 0x00010000` (256), `TMaxDomId` (SYSCONF=100). Prototypes: `tk_cre_dom(T_CDOM*)` (841), `tk_del_dom`, `tk_fdel_dom`, `tk_fnd_dom(ID, UB*oname)`, `tk_ref_dom`, `tk_dmi_dom/_tsk/_sem/...`.
- Processor: `ID tk_get_prc( void )` (870), `ID tk_get_kdm( ID prcid )` (846) — the kernel domain of a processor; `PRC_SELF = 0` (259).
- Structures: `T_CDOM` (665-670): `exinf, domatr, domid, oname[8]`; `T_RDOM` (675-679): `exinf, domid, objcnt`; `T_DMI` (684-689): `domatr, domid, kdmid, oname[8]`.
- Object names: `TA_ONAME = 0x40` (257), `OBJECT_NAME_LENGTH 8` (258) — `oname[8]` in all the T_C*.
- Version: `void GetReleaseVersion( UINT* relver );` (875) — `tk_ref_ver` (T_RVER, 617-624).
- Protection: `TA_PRIVATE`/`TA_PROTECTED`/`TA_PUBLIC` (262-264).

### 12.2 What the SMP port actually does (from usermain.c / interrupt_set.c / icrt0.S)
- The number of cores: `TKerPrNum` is read at startup (`usermain.c:1063`, `interrupt_set.c:1098`). If it is 1 — all tasks and interrupts are forcibly placed on `TP_PRC1` (`usermain.c:1072-1074`, `interrupt_set.c:1123-1124`).
- The value `TP_PRC4` in the interrupt table = "do not assign" (`interrupt_set.c:1108,1112`; the comparisons).
- The core is determined by the `MPIDR` register: `get_prid_excep_ints` (`excep_ints.c:33-40`, `mrc p15,0,%0,c0,c0,5`, the mask `& 0x03`).
- Each core has its own set of stacks (ABT/UND/IRQ/FIQ) — `porting.c:64-127`.
- IPI: `TSmpcallIpiIrq = 1` (SYSCONF) and `TSmpcallIpiLevel = 0`. The IPI driver code itself (`smpcall`) was not found in the SDK.
- Interprocessor locks/spinlocks: not found in the SDK (they are to be looked for in libkernel.a).

### 12.3 TK2 (uniprocessor)
TK2 has neither `assprc`, nor domains, nor `tk_get_prc`; in `T_CTSK` there is `dsname` instead (`tk/syscall.h:237`), and `T_DINT` has no assprc (`tk/syscall.h:450-456`). Therefore, when porting code from SMP to TK2 one must delete all `domid/assprc/oname` (as done in `lowkbpd/src/main.c`, which uses none of the SMP parameters).

---

## 13. The T-Kernel port to the Raspberry Pi (`jr4qpv_rtk_kernel`)

- What it is: an independent port of TK2 (2.02.00) to BCM283x (Pi Zero / Pi 1 B+ / Pi 2 B / Pi 3 B) + ports to RZ/T1 and SH7760 ([`README.md`](../../../README.md), `tkernel_source/config/build/{rpi_bcm283x,app_rzt1,app_sh7760,tef_em1d}`). The author is T.Yokobayashi (jr4qpv). The license is T-License 2.x.
- Structure: `tkernel_source/` (the kernel and drivers), `doc/rpi/porting_rpi_ja.md` (49 lines, short notes on the Pi models and links to the wiki), `_misc/etc/` (the scripts toolenv.sh, tftp-put-rpi, the msys2/macOS/cygwin environments).
- Building: the variables `BD` (the path to tkernel_source) and `GNU_BD` (the path to the ARM GCC toolchain) — [`README.md`](../../../README.md) (the section "コンパイルに必要な環境変数"); `_misc/etc/toolenv.sh` sets `BD=${PRJPATH}/tkernel_source`. The build target — `config/build/rpi_bcm283x/Makefile` (`TYPE_RPI = 1` by default; the variants `rpi_bcm283x.rpi2`, `rpi_bcm283x.rpi3` — with `TYPE_RPI=2/3`). The output binaries: `tmonitor.bin`, `kernel-rom.bin`, `rominfo-rom.bin`, `kernel-ram.bin` (`config/src/Makefile.common`: `%.bin` via `objcopy -O binary`).
- Running: the images are loaded via TFTP (`tftp-put-rpi`); T-Monitor works through the UART (PL011 or the mini UART).
- Drivers (`driver/rpi_bcm283x/`): clk, console, kbpd, lowkbpd, netdrv, screen, sysdsk (ready directories with `src/`). `netdrv` and `inthdr.c` — an example of an interrupt handler of a network driver.
- Examples: `module/sample/src/main.c` — the system program "Hello, system program" (via `tm_putstring`); `driver/...` and `module/test`, `module/test-sys`, `module/test-usr`.
- The support on the bench: `monitor/hwdepend/rpi_bcm283x/src` (eitent.S, reset.S, startup.c, sio.c, setup_bcm283x.h, memattr.S — MMU/attributes).
- Suitability as a trial bench: useful for **debugging the logic of tasks, semaphores and GDI drivers on T-Kernel 2.0** (the same base code base as TK2), but it **does not reproduce the SMP API** (no assprc/domid, no GIC with levels; `EnableInt` was not found by search in the RPi port). For SMP code a bench on m10v (via the SDK) is needed, or direct experiments on the camera.
- Limitations: the 2016-2020 branch; the documentation is mostly in a wiki (yokoweb.net) — the wiki is not in the local copy; the README refers to external URLs.

---

## 14. What was not found (item by item)

1. The sources of the SMP T-Kernel kernel (libkernel.a / tkernel/src SMP): **not found** in `m10v_ca7_rtos`. There is no implementation of `tk_cre_tsk` for SMP, `start_kernel`, `EnableInt/DisableInt/SetIntMode/EndOfInt/ClearInt`, the SVC table, `_svctbl`, `td_*` implementations, `tk_def_ssy`.
2. The prototypes of `tk_def_ssy` in the SMP header: only a comment (line 637).
3. The T-Kernel/SM device API (`tk_def_dev`, `tk_opn_dev` etc.) and GDI in the SMP-SDK: **not found**.
4. T-Monitor in the SMP-SDK: **not found**. The output is a custom UART.
5. `MMU_PageTable` (the table definition): **not found**.
6. `clean_dcache`, `clean_dcache_l2` (the definitions): **not found** in `target/if_tkernel` (declared in `usermain.c:14-15`).
7. The prototypes of `LockSpace`, `SetCacheMode`, `FlushCache`, `tk_get_smb/tk_rel_smb`, `Kmalloc/Vmalloc/Imalloc` in the SMP headers: **not found**.
8. The `TFN_*` function codes and `tksvctbl.h` for SMP: **not found**.
9. The `init_stack` format `kernel_memory_start/end` — the linker script (`gcclink.via` and `.ld`) was not examined in detail.
10. The specifications: `tkernel/SMP-T-Kernel-spec-1.00.01-ja.pdf` and `...1.00.00-en.pdf` are present in the directory but **not analyzed** (I did not read the PDFs — a separate pass over the pages describing tk_cre_tsk / tk_def_int / td_hok_* is needed).
11. `Ninals-GitHub_TRON` and `tron-forum_t2ex`: only the top-level contents were checked; their contribution to the API was not examined.
12. μT-Kernel 3.0 (`tron-forum_mtkernel_3`): a different API, not analyzed in detail for this reference (only T_CTSK, lines 173-188 in `include/tk/syscall.h`).
13. The signatures of `tk_get_cfs`, `tk_ref_ver` in SMP: only in `mptk_syscall.h`; the behavior was not verified.

---

## Appendix. The paths the material was read from

- SMP: `<workspace>\mv10\sources\m10v_ca7_rtos\include\{mptk_syscall.h, mptk_syslib_depend.h, mptk_dbgspt.h, mptk_cfg_label.h, mptk_typedef.h, mptk_errno.h}`; `...\config\{kernel_cfg.c, kernel_cfg.cfg}`; `...\etc\sysdepend\std_smp_ca7mpcore\makerules.sysdepend`; `...\target\if_tkernel\{icrt0.S, boot.S, porting.c, porting.h, excep_ints.c, tkdev_timer.c, putc.S, vector.S, Makefile}`; `...\target\if_tkernel\tk_usercustom\{src\usermain.c, src\interrupt_set.c, src\os_user_custom.c, include\TKernel_id.h}`; `...\target\cpu_tkernel\board\sdram\include\sdram_map_define.h`; `...\target\cpu_tkernel\basefw\fj\system\src\interrupt.c`; `...\target\cpu_tkernel\project\Makefile`.
- TK2: `<workspace>\mv10\sources\tkernel\tkernel_2\include\tk\{syscall.h, devmgr.h, dbgspt.h, sysmgr.h, typedef.h, syslib.h, sysext.h}`; `...\include\sys\{imalloc.h, memalloc.h, segment.h, svc\tkfncd.h, svc\tksvctbl.h, svc\tdsvctbl.h}`; `...\include\tk\sysdepend\tef_em1d\{syslib_depend.h, sysdef_depend.h}`; `...\include\device\gdrvif.h`; `...\include\tm\tmonitor.h`; `...\kernel\tkernel\src\{tkstart.c, task_manage.c, isyscall.h}`; `...\kernel\sysinit\src\{sysinit_main.c, sysstartup.c}`; `...\kernel\sysmain\src\{usermain.c, inittask_main.c}`; `...\kernel\sysdepend\cpu\em1d\{cpu_support.S, cpu_calls.c, cpu_init.c}`; `...\kernel\sysdepend\device\tef_em1d\patch.c`; `...\lib\libsvc\src\sysdepend\em1d\{tk_cre_tsk.S, lockspace.S, setcachemode.S, td_hok_svc.S}`; `...\lib\libtm\src\{tmon.h, tm_putstring.S, sysdepend\tef_em1d\tmsvc.h}`; `...\lib\libdrvif\src\gdrvif.c`; `...\driver\tef_em1d\{sysdsk\src\{main.c, accept.c}, console\src\main.c, lowkbpd\src\main.c, clk\src\main.c, kbpd\src\main.c}`; `...\config\src\sysdepend\tef_em1d\{SYSCONF, DEVCONF}`.
- RPI: `<workspace>\mv10\sources\jr4qpv_rtk_kernel\{README.md, doc\rpi\porting_rpi_ja.md, _misc\etc\{toolenv.sh, tftp-put-rpi}, tkernel_source\config\build\rpi_bcm283x\Makefile, tkernel_source\config\src\sysdepend\rpi_bcm283x\SYSCONF, tkernel_source\driver\rpi_bcm283x\, tkernel_source\module\sample\src\main.c}`.
- Other: `<workspace>\mv10\sources\tkernel\t-kernel\` (Documentation only), `<workspace>\mv10\sources\tron-forum_tkernel_2\include\tk\syscall.h` (identical to TK2), `<workspace>\mv10\sources\tron-forum_mtkernel_3\include\tk\syscall.h` (μT-Kernel 3.0).

## Provenance

- `<workspace>` — the research workspace [`Z:\proshivka`](../../../../README.md) (not included in the repository); `<tmp>` — the temporary directory of the workstation `C:\tmp`.
