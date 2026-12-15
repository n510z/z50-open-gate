package main

// Track presses by input device so unplugging one keyboard or mouse cannot
// leave a modifier or mouse button held in X, including with two keyboards.
type hidPress struct {
	path string
	op   string
	code int
}

type desktopHID struct {
	down map[hidPress]bool
}

func (h *desktopHID) press(frame *xFrame, k hidPress, down bool) {
	if h.down[k] == down {
		return
	}
	if down {
		if h.down == nil {
			h.down = make(map[hidPress]bool)
		}
		h.down[k] = true
	} else {
		delete(h.down, k)
	}
	for other := range h.down {
		if other != k && other.op == k.op && other.code == k.code {
			return
		}
	}
	value := 0
	if down {
		value = 1
	}
	frame.send(k.op, k.code, value)
}

func (h *desktopHID) release(frame *xFrame, path string) {
	for k := range h.down {
		if k.path == path || path == "" {
			h.press(frame, k, false)
		}
	}
}

func (h *desktopHID) forward(frame *xFrame, e event, x, y int) bool {
	if e.kind == 2 && (e.code == 6 || e.code == 8) { // REL_HWHEEL, REL_WHEEL
		frame.send("move", x, y)
		first := 4
		if e.code == 6 {
			first = 7
		}
		button := first
		if e.value < 0 {
			button = 5
			if e.code == 6 {
				button = 6
			}
		}
		frame.send("scroll", button, max(min(e.value, 32), -32))
		return true
	}
	if e.kind != 1 {
		return false
	}
	k := hidPress{path: e.path}
	switch {
	case e.code > 0 && e.code <= 247:
		k.op, k.code = "key", int(e.code)+8 // XKB evdev keycodes
	case e.code >= 272 && e.code <= 279:
		buttons := [...]int{1, 3, 2, 8, 9, 10, 11, 12}
		k.op, k.code = "button", buttons[e.code-272]
		frame.send("move", x, y)
	default:
		return false // gamepad buttons and axes use the normal camera pointer
	}
	if e.value == 0 || e.value == 1 {
		h.press(frame, k, e.value == 1)
	}
	return true
}
