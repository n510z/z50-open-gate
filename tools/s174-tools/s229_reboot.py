"""Read-only USB recovery check for an interrupted, journaled WI 148 trial.

After a cold boot, archive the old PC journal and close it *locally* only
when the stock bytes are back in both address views. Never replay stale
writes or compare unused RAM to the random pattern of the previous boot.
"""
import argparse
import json
from pathlib import Path
from s208_wi import camera, lc, require, wi
from s208_open import scratch_snapshot
from s201_capacity import ROW5
from s228_wide import plan


def verify(folder, step, close=False, *, wt25=False):
    pl = plan(step)
    a = lc.load_state()['applied']
    require(a and a['name'] == pl['profile']['name'] and a['split_stop'], 'different journal')
    expected = [(x[1],x[3],x[2]) for x in pl['profile']['ops'] if x[0] != 'prm']
    require([(x['addr'],x['old'],x['new']) for x in a['journal']] == expected, 'wrong profile words')
    code = json.loads((folder/'undo-ram.json').read_bytes())
    pools = json.loads((folder/'undo.json').read_bytes())
    checked = []
    with camera() as cam:
        c = lc.Cam(cam)
        info = cam.device_info()
        require(info['model'].strip() == 'Z 50' and info['version'] == 'V2.60'
                and c.identity() == {'version':148,'movie_gate':1}, 'not WI 148')
        if wt25:
            from s230_record import check_wt
            require(step in ("4096t","4096s","guard") and (folder/"boot-log-before.json").exists(), "not WT trial")
            header = check_wt(c)
            require(c.read(0xc20b04e8,2)==bytes(2) and c.read(0xc20b0625,1)==bytes(1),
                    "capture flags active")
        require(c.prop(0xd0a0) == (1 if wt25 else 0) and c.prop(0xd1f0) == 0 and c.word(lc.P) != lc.P_MAGIC
                and c.word(0x2006123c) == 3174 and c.word(0xd0395ec0) == c.word(0xd0395ec4) != 0x3154474f
                and tuple(c.words(0xc18fa850,8)) == ROW5, 'not stock video')
        for addr,old,_ in expected:
            require(c.word(addr) == c.word(lc.alias(addr)) == old,hex(addr))
        if step in ('4224m','4096m','4096s','4096t'):
            from s229_width import observe,stock
            require(stock(observe(c),cold=True), 'movie list templates not reset')
        scratch = scratch_snapshot(c)
        for r in code:
            k = int(r['address'],16)
            b = bytes.fromhex(r['old'])
            if k in scratch:
                require(scratch[k] != bytes.fromhex(r['new']) and scratch[k] == c.read(k,len(b)), 'scratch active')
                continue
            require(wi(k,len(b)) == b == c.read(k,len(b)) == c.read(lc.alias(k),len(b)),hex(k))
            checked.append(hex(k))
        for key,old in pools.items():
            k = int(key,16)
            b = bytes.fromhex(old)
            if k in (0xd038e000,0xd038ea00):
                data=c.read(k,len(b))
                require(sum((x^85).bit_count() for x in data) <= 10*(len(b)//4)
                        and c.read(k,len(b)) == data,'scratch unstable')
                continue
            va=k-lc.ALIAS+lc.CODE_LO
            require(c.read(k,len(b)) == c.read(va,len(b)) == b == wi(va,len(b)),hex(k))
            checked.append(hex(k))
        require(all(hex(k) in checked for k,_,_ in pl['code']) and len(pools) == 8, 'incomplete undo')
        result = dict(checked=checked, active_words_stock=len(expected), prm=hex(c.word(lc.P)),
                      gate=c.words(0xd0395ec0,2), battery=c.prop(0x5001), scratch_stable=True,
                      preview=lc.wait_preview(c))
        if wt25:
            result.update(wt25=True,boot_log=header,job_flags=[0,0,0])
        print(result)
        if close:
            with (folder/'post-reboot.json').open('x') as f:
                json.dump(dict(result,previous=a),f,indent=2)
            lc._close_take_journal(a)
            print('PC journal closed after readback')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('step')
    parser.add_argument('--close-local',action='store_true')
    parser.add_argument('--wt25',action='store_true')
    args=parser.parse_args()
    verify(args.folder,args.step,args.close_local,wt25=args.wt25)
