"""r48: drivers/usb/dwc3/gadget.c - the Z50 DWC3 executes End Transfer (DEPCMD CmdAct clears, status 0) but never
raises the EPCMDCMPLT event the driver waits for (camera logs r46/r47: no event after CLEAR_FEATURE(HALT) on 0x82 nor
after the disconnect End Transfers 0x808). Upstream then keeps ep0 in delayed status forever: Windows usbser times out
opening the COM port (68 s) and the port is dead. After every End Transfer issued with CmdIOC, deliver that event
ourselves 2 ms later from a work item under dwc->lock, through the upstream handler. Idempotent."""
import sys

p = sys.argv[1]
c = open(p).read()
if 'z50 r48' in c:
    print('dwc3 gadget r48 ok (already)')
    sys.exit(0)

anchor = 'static int __dwc3_stop_active_transfer(struct dwc3_ep *dep, bool force, bool interrupt)\n'
helper = '''/*
 * z50 r48: the Z50 DWC3 executes End Transfer (DEPCMD CmdAct clears, status 0) but never raises its EPCMDCMPLT
 * event (camera logs r46/r47). Deliver that event ourselves shortly after the command, through the upstream handler.
 */
static void dwc3_gadget_endpoint_command_complete(struct dwc3_ep *dep, const struct dwc3_event_depevt *event);
static struct dwc3 *z50_endxfer_dwc;

static void z50_endxfer_fn(struct work_struct *work)
{
	struct dwc3 *dwc = READ_ONCE(z50_endxfer_dwc);
	unsigned long flags;
	int i;

	if (!dwc)
		return;
	spin_lock_irqsave(&dwc->lock, flags);
	for (i = 2; i < DWC3_ENDPOINTS_NUM; i++) {
		struct dwc3_ep *dep = dwc->eps[i];
		struct dwc3_event_depevt ev = { 0 };

		if (!dep || !(dep->flags & DWC3_EP_END_TRANSFER_PENDING))
			continue;
		ev.endpoint_number = i;
		ev.endpoint_event = DWC3_DEPEVT_EPCMDCMPLT;
		ev.parameters = DWC3_DEPCMD_ENDTRANSFER << 8;
		pr_notice("z50: r48 End Transfer complete (synthesized) %s flags %#x\\n", dep->name, dep->flags);
		dwc3_gadget_endpoint_command_complete(dep, &ev);
	}
	spin_unlock_irqrestore(&dwc->lock, flags);
}

static DECLARE_DELAYED_WORK(z50_endxfer_work, z50_endxfer_fn);

'''
assert c.count(anchor) == 1
c = c.replace(anchor, helper + anchor)

old = '''	if (!interrupt)
		dep->flags &= ~DWC3_EP_TRANSFER_STARTED;
	else if (!ret)
		dep->flags |= DWC3_EP_END_TRANSFER_PENDING;
'''
new = '''	if (!interrupt) {
		dep->flags &= ~DWC3_EP_TRANSFER_STARTED;
	} else if (!ret) {
		dep->flags |= DWC3_EP_END_TRANSFER_PENDING;
		/* z50 r48: the controller will not report completion */
		WRITE_ONCE(z50_endxfer_dwc, dep->dwc);
		mod_delayed_work(system_wq, &z50_endxfer_work, msecs_to_jiffies(2));
	}
'''
assert c.count(old) == 1
c = c.replace(old, new)
open(p, 'w').write(c)
print('dwc3 gadget r48 ok')
