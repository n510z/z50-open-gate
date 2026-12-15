package main

// The NES S145 input convention uses the first neutral HID input report to
// locate the hat and the two 8-bit left-stick axes. Learn the click button
// separately, since Pro 2 modes do not share a fixed button layout.
type padMapping struct {
	rest      []byte
	hat, x, y int
	button    int
	mask      byte
	old       [3]int
}

func (p *padMapping) update(report []byte) (state [3]int, learned bool, valid bool) {
	if len(report) < 3 || len(report) > 128 {
		return p.old, false, false
	}
	if p.rest == nil {
		p.hat, p.x, p.y, p.button = -1, -1, -1, -1
		for i, v := range report[1:] {
			switch {
			case p.hat < 0 && (v&15 == 8 || v&15 == 15):
				p.hat = i + 1
			case v >= 0x60 && v <= 0xa0:
				if p.x < 0 {
					p.x = i + 1
				} else if p.y < 0 {
					p.y = i + 1
				}
			}
		}
		if p.y < 0 && p.hat < 0 {
			return p.old, false, false
		}
		p.rest = append([]byte(nil), report...)
		return state, false, true
	}
	if len(report) != len(p.rest) || report[0] != p.rest[0] {
		return p.old, false, false
	}
	for axis, offset := range []int{p.x, p.y} {
		if offset >= 0 {
			switch {
			case report[offset] < 0x40:
				state[axis] = -1
			case report[offset] > 0xc0:
				state[axis] = 1
			}
		}
	}
	if p.hat >= 0 {
		h := report[p.hat] & 15
		dirs := [8][2]int{{0, -1}, {1, -1}, {1, 0}, {1, 1}, {0, 1}, {-1, 1}, {-1, 0}, {-1, -1}}
		if h < 8 {
			state[0], state[1] = dirs[h][0], dirs[h][1]
		}
	}
	if p.button < 0 {
		for i := 1; i < len(report); i++ {
			diff := report[i] ^ p.rest[i]
			if i == p.hat {
				diff &= 0xf0
			}
			if diff == 0 || diff&(diff-1) != 0 || p.rest[i] >= 0x60 && p.rest[i] <= 0xa0 {
				continue
			}
			p.button, p.mask = i, diff
			return state, true, true
		}
	} else if (report[p.button]^p.rest[p.button])&p.mask != 0 {
		state[2] = 1
	}
	return state, false, true
}
