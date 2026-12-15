"""r47: (1) drivers/usb/gadget/function/f_acm.c - answer CDC SEND_BREAK with a status ACK. Upstream leaves value at
-EOPNOTSUPP there, so every SEND_BREAK (Windows usbser sends one when a COM port is opened) is STALLed; on the camera
(r46 log) ep0 never recovers from that STALL and the host times out after 68 s. (2) drivers/usb/dwc3/ep0.c - card-log
every SETUP packet with the gadget's answer and every ep0 STALL with the SetStall result. Idempotent."""
import sys

root = sys.argv[1]

p = root + '/drivers/usb/gadget/function/f_acm.c'
c = open(p).read()
if 'z50 r47' not in c:
    old = '''		acm_send_break(&acm->port, w_value);
		break;
'''
    new = '''		acm_send_break(&acm->port, w_value);
		value = 0;	/* z50 r47: ACK instead of the upstream STALL */
		break;
'''
    assert c.count(old) == 1, c.count(old)
    c = c.replace(old, new)
    open(p, 'w').write(c)

p = root + '/drivers/usb/dwc3/ep0.c'
c = open(p).read()
if 'z50 r47' not in c:
    old = '''	if (ret == USB_GADGET_DELAYED_STATUS)
		dwc->delayed_status = true;

out:
	if (ret < 0)
		dwc3_ep0_stall_and_restart(dwc);
'''
    new = '''	if (ret == USB_GADGET_DELAYED_STATUS)
		dwc->delayed_status = true;

out:
	{
		/* z50 r47: every SETUP and the answer (< 0 = STALL) */
		static atomic_t z50_setups = ATOMIC_INIT(0);

		if (atomic_inc_return(&z50_setups) <= 400)
			pr_notice("z50: r47 setup %02x %02x %04x %04x %04x -> %d\\n", ctrl->bRequestType, ctrl->bRequest,
				  le16_to_cpu(ctrl->wValue), le16_to_cpu(ctrl->wIndex), le16_to_cpu(ctrl->wLength), ret);
	}
	if (ret < 0)
		dwc3_ep0_stall_and_restart(dwc);
'''
    assert c.count(old) == 1, c.count(old)
    c = c.replace(old, new)
    old = '''	/* stall is always issued on EP0 */
	dep = dwc->eps[0];
	__dwc3_gadget_ep_set_halt(dep, 1, false);
'''
    new = '''	/* stall is always issued on EP0 */
	dep = dwc->eps[0];
	{
		int z50_ret = __dwc3_gadget_ep_set_halt(dep, 1, false);	/* z50 r47 */

		pr_notice("z50: r47 ep0 STALL, SetStall %d, DEPCMD0 %#x\\n", z50_ret,
			  dwc3_readl(dep->regs, DWC3_DEPCMD));
	}
'''
    assert c.count(old) == 1, c.count(old)
    c = c.replace(old, new)
    open(p, 'w').write(c)
c = open(p).read()
if 'DWC3_DEPCMD(0)' in c:
    c = c.replace('dwc3_readl(dwc->regs, DWC3_DEPCMD(0))', 'dwc3_readl(dep->regs, DWC3_DEPCMD)')
    open(p, 'w').write(c)
print('usb r47 ok')
