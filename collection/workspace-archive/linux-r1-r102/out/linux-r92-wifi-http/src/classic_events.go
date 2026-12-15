package main

// C2.60 c1018df6 sends service 2, type 0 followed by code, p1 and p2.
// Device indications can repeat for the same peer.
type classicEvents struct {
	initDone, inquiryDone     bool
	initStatus, inquiryStatus uint32
	reports                   int
}

func (e *classicEvents) observe(msg [8]uint32) {
	if msg[1] != 2 || msg[2] != 0 || msg[7] != 0 {
		return
	}
	switch msg[3] {
	case 0x2000:
		e.initDone, e.initStatus = true, msg[4]
	case 0x4006:
		e.reports++
	case 0x4007:
		e.inquiryDone, e.inquiryStatus = true, msg[4]
	}
}
