// SPDX-License-Identifier: GPL-2.0-or-later
// Offline verification for decoded Z50 C2.60 EG images and s174_trace.py JSON.
// node s174_sdes.cjs [decoded-EG] [trace.json] [frontend-table.bin]
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {createHash} = require('node:crypto');
const [input = path.resolve(__dirname, '../../emulator/firmware/extracted/z50-eg-stock.bin'),
       traceFile, tableFile] = process.argv.slice(2);
const image = fs.readFileSync(input);
const base = 0x10020000;
const hex = n => '0x' + n.toString(16);
const report = {image: path.basename(input), sha256: createHash('sha256').update(image).digest('hex')};
// Check instructions and literal pools before using these PC-specific interpretations.
function check(pc, ...words) {
    for (const word of words) {
        const got = image.readUInt16LE(pc - base);
        if (got !== word) throw Error(hex(pc) + ': expected ' + hex(word) + ', got ' + hex(got));
        pc += 2;
    }
}
check(0x100d99d0, 0x4852,0x2901,0xd100,0x4852,0x6801,0xf421,0x4140,0xea41,0x3182,0x6001,0x4770);
check(0x100d9b1c, 0x5104,0x2006,0x5504,0x2006);
check(0x100d9ab2, 0x481b,0x6800,0xf8d8,0x1000,0xb131,0xf040,0x0001);
check(0x100d9aca, 0xf020,0x0001);
check(0x100d9ad6, 0x4683);
check(0x100d9bce, 0x4ba4,0x4ea3,0x3624,0x1d34,0xf8c3,0xb000);
check(0x100d9d4e, 0x4844,0x3008,0x6001);
check(0x100d9e60, 0x5504,0x2006);
check(0x10075ac8, 0x4a06,0xeb00,0x0080,0xeb02,0x0080,0x5c40);
check(0x10075ae4, 0x09b0,0xc18c);
check(0x1014364c, 0xe8df,0xf000);
check(0x10143842, 0xe0d7);
check(0x101439f4, 0x7c60,0x2806,0xd009,0x2002,0xf7ff,0xfaf4);
check(0x100bf698, 0x7800,0x7070);
check(0x100be724, 0x7860,0x2804,0xd02a,0x2802,0xd02b,0x2000,0xf04e,0xff0d);
check(0x100be786, 0x2001,0xe7d2);
check(0x1010d596, 0xb14d,0x2001,0xf7fc,0xfce3);
check(0x10109f70, 0x2001,0xf012,0xfb5a);
report.stores = {mode: '0x100d99e2: [r0] = (old & ~0xc000) | (r2 << 14)',
                 config: '0x100d9bd6: [r3] = r11, RMW bit 0',
                 enable: '0x100d9d52: [r0] = r1'};
report.wrappers = [];
for (const [pc, op, load, branch] of [[0x100e4954, 1, 0x48b5, 0xb838],
        [0x100e4960, 2, 0x48b2, 0xb832],[0x100e496c, 0, 0x48af, 0xb82c]]) {
    check(pc, 0x4601, load, 0x2200+op,0x6840,0xf7f5,branch);
    report.wrappers.push({pc:hex(pc), request:op});
}
report.next16 = hex(0x10143650 + 2*image[0x10143650-base+16]);
if (report.next16 !== '0x10143842') throw Error('Unexpected capture dispatch table');
let table;
if (traceFile) {
    const trace = JSON.parse(fs.readFileSync(traceFile,'utf8'));
    const sha = trace.provenance?.firmware?.sha256;
    if (sha && sha !== report.sha256) throw Error('Trace and decoded firmware hashes differ');
    if (trace.transitions) table = Buffer.from(trace.transitions, 'hex');
    const seen = [];
    for (const e of trace.events) {
        if (!e.regs) continue;
        const regs = e.regs;
        const pc = Number(e.pc);
        if (pc === 0x10143628 || pc === 0x10142fe8 || pc === 0x100bf69a)
            seen.push({t:e.t, kind:e.name, arg:Number(regs.r0), lr:regs.r14});
        if (pc === 0x100be724 && e.capture) {
            const selector = Buffer.from(e.capture, 'hex')[1];
            const target = selector === 4 ? '0x1010d808' : selector === 2 ? '0x1010d54e(1)' : '0x1010d54e(0)';
            seen.push({t:e.t, kind:'select', selector, target});
        }
        if (pc === 0x100d99e2 && Number(regs.r0) === 0x20065504)
            seen.push({t:e.t, kind:'mode', operation:regs.r2, data:regs.r1, lr:regs.r14, caller:e.caller});
        if (pc === 0x100d9bd6 && Number(regs.r3) === 0x20065504)
            seen.push({t:e.t, kind:'config', data:regs.r11 || null, caller:e.caller});
        if (pc === 0x100d9d52 && Number(regs.r0) === 0x2006550c)
            seen.push({t:e.t, kind:'enable', data:regs.r1});
    }
    report.observed = seen;
    report.modelRequests = (trace.log || []).filter(line => line.includes('Z50_SDES_MODE_REQUEST'));
    report.scope = 'Only observed breakpoints. Missing hits do not prove that no command was issued.';
}
if (tableFile) table = fs.readFileSync(tableFile);
if (table) {
    if (table.length !== 18*20) throw Error('Expected exactly 0x168 bytes from 0xc18c09b0');
    report.transitionsTo16 = [];
    table.forEach((next,i) => {
        if (next === 16) report.transitionsTo16.push({from:Math.floor(i/20),event:i%20});
    });
}
console.log(JSON.stringify(report,null,2));
