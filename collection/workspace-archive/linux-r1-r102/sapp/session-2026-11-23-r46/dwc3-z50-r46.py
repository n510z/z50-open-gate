"""r46: drivers/usb/dwc3/gadget.c - card-log trace of the data path after r45 made the controller enumerate:
every event word (dwc3_process_event_entry), every queued request (endpoint, length, physical buffer) and every
giveback (status, actual, dma). First 600 lines, then every 50th, so a storm stays visible without flooding. Idempotent."""
import sys

p = sys.argv[1]
c = open(p).read()
if 'z50 r46' in c:
    print('dwc3 gadget r46 ok (already)')
    sys.exit(0)

helper_anchor = 'void dwc3_gadget_giveback(struct dwc3_ep *dep, struct dwc3_request *req,\n'
helper = '''/* z50 r46: rate-limited data path trace for the card log */
static atomic_t z50_trace_n = ATOMIC_INIT(0);

static bool z50_trace(void)
{
	int n = atomic_inc_return(&z50_trace_n);

	return n <= 600 || !(n % 50);
}

'''
assert c.count(helper_anchor) == 1
c = c.replace(helper_anchor, helper + helper_anchor)

old = '''	if (req->status == DWC3_REQUEST_STATUS_COMPLETED)
		return;

	dwc3_gadget_del_and_unmap_request(dep, req, status);
'''
new = '''	if (req->status == DWC3_REQUEST_STATUS_COMPLETED)
		return;

	if (z50_trace())
		pr_notice("z50: r46 done %s len %u actual %u status %d dma %#llx\\n", dep->name, req->request.length,
			  req->request.actual, status, (unsigned long long)req->request.dma);
	dwc3_gadget_del_and_unmap_request(dep, req, status);
'''
assert c.count(old) == 1
c = c.replace(old, new)

old = '''	trace_dwc3_ep_queue(req);

	list_add_tail(&req->list, &dep->pending_list);
'''
new = '''	trace_dwc3_ep_queue(req);
	if (z50_trace())
		pr_notice("z50: r46 queue %s len %u buf phys %#llx flags %#x\\n", dep->name, req->request.length,
			  req->request.buf ? (unsigned long long)virt_to_phys(req->request.buf) : 0ULL, dep->flags);

	list_add_tail(&req->list, &dep->pending_list);
'''
assert c.count(old) == 1
c = c.replace(old, new)

old = '''	trace_dwc3_event(event->raw, dwc);

	if (!event->type.is_devspec)
'''
new = '''	trace_dwc3_event(event->raw, dwc);
	if (z50_trace())
		pr_notice("z50: r46 event %08x\\n", event->raw);

	if (!event->type.is_devspec)
'''
assert c.count(old) == 1
c = c.replace(old, new)
open(p, 'w').write(c)
print('dwc3 gadget r46 ok')
