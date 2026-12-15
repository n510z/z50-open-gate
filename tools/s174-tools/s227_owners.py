"""Test identifiability of the sampled S214 counters. No camera access."""
import json
from s226_s214_gap import (ROOT, REPORTS, WI, Context, checked, require,
                          _make_wi_queue_harness, load_s214_samples, RAM)


def observations():
    rec, stops, _ = load_s214_samples()
    return [(x["lists"][2], x["status"]["sequence"], x["pending"])
            for _, x in [rec, *stops]]


def fit(rows):
    # Order in s214_take.telemetry is queue, sequence, pending. Assume
    # three pre-existing allocations. Fit a nondecreasing number of
    # removals compatible with earlier queue reads. This is NOT predictive.
    removes = [s+3-q for q,s,_ in rows]
    for i in range(len(rows)-2,-1,-1):
        removes[i] = min(removes[i],removes[i+1])
    plan = []
    previous = 0
    for (q,s,p), n in zip(rows,removes,strict=True):
        require(n >= 0 and previous <= q+n <= s+3 <= p, "incompatible poll order")
        plan.append((n,q+n,s+3,p))
        previous = p
    return plan


def replay(image, rows, delayed_bit):
    require(delayed_bit in (1,2), "owner")
    c, alloc, finish, fe, counts = _make_wi_queue_harness(Context(image))
    allocated = removed = 0
    delayed = []
    samples = []

    def advance(target):
        nonlocal allocated
        while allocated < target:
            alloc(allocated)
            if delayed_bit == 2:
                require(fe(allocated) == 2, "FE release")
            allocated += 1

    for n,at_q,at_sequence,at_pending in fit(rows):
        advance(at_q)
        while removed < n:
            if delayed_bit == 1:
                require(finish(removed) == 1, "IIP release")
            else:
                delayed.append(finish(removed,defer_callback=True))
            removed += 1
        q = counts()["iip"]
        advance(at_sequence)
        # Sequence is supplied as a schedule, not produced by this fragment.
        seq = allocated-3
        advance(at_pending)
        samples.append((q,seq,counts()["pending"]))
    require(samples == rows, "sample mismatch")
    # The sampled triples cannot distinguish which bit is still present.
    masks = [c.read_word(RAM+0x18000+i*0x100+0xA0+12) for i in range(removed)]
    require(set(masks) == {delayed_bit}, "owner mismatch")
    last = counts()
    for i in range(removed):
        if delayed_bit == 1:
            require(fe(i) == 0, "late FE")
        else:
            require(c.call(0x1014903A,(delayed[i],2)) == 0, "late IIP")
            c.call(0x1014900A)
    released = counts()
    for i in range(removed,allocated):
        if delayed_bit == 1:
            require(fe(i) == 2, "unblocked FE")
        require(finish(i) == 0, "drain")
    require(counts() == {"pending":0,"iip":0,"gap":0}, "did not drain")
    return dict(samples_matched=len(samples), queued_owner_mask_after_unlink=delayed_bit,
                records_held=len(masks),last=last,after_delayed_callbacks=released,
                after_synthetic_drain=counts())


def run():
    image = bytes(checked(ROOT/"mv10/apps/out/usbw/EG1630WI.BIN",WI))
    rows = observations()
    return dict(scope="Fitted to sampled queue, sequence and pending. RTOS delivery mocked. "
                "Only WI list and mask operations execute. No physical owner observed.",
                observed_q_seq_pending=rows, fitted_schedule=fit(rows),
                late_FE=replay(image,rows,1), late_IIP_callback=replay(image,rows,2))


if __name__ == "__main__":
    result=run()
    path=REPORTS/"s227-evidence/owners.json"
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print(result["late_FE"],result["late_IIP_callback"])
