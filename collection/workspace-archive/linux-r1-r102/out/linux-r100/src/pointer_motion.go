package main

import "time"

// Accumulate fractional pixels so speed stays the same across timer jitter.
type pointerMotion struct {
	direction, remainder [2]int
}

func (m *pointerMotion) step(held map[string][2]int, elapsed time.Duration) (int, int) {
	var dir, delta [2]int
	for _, v := range held {
		dir[0] += v[0]
		dir[1] += v[1]
	}
	speed := 360
	if dir[0] != 0 && dir[1] != 0 {
		speed = 255
	}
	us := int(min(max(elapsed, time.Duration(0)), 50*time.Millisecond).Microseconds())
	for i := range dir {
		dir[i] = max(-1, min(1, dir[i]))
		if dir[i] != m.direction[i] {
			m.remainder[i] = 0
		}
		value := m.remainder[i] + dir[i]*speed*us
		delta[i], m.remainder[i] = value/1000000, value%1000000
	}
	m.direction = dir
	return delta[0], delta[1]
}
