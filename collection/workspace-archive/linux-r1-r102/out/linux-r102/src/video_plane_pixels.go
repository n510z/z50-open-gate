package main

// The camera-proven LCD setup uses an NV16 main layer beneath the A8 OSD.
// Both fixed planes are in the same reserved 4 MiB scanout window as the OSD.
const videoW, videoH = 384, 256
const videoBytes = videoW * videoH * 2

func paintVideoPlane(memory, data []byte, wasVisible bool) bool {
	if len(memory) < 0x280000+720*480 {
		return false
	}
	if data != nil && len(data) != videoBytes {
		return false
	}
	if data == nil && !wasVisible {
		return true
	}
	const origin = ((480-videoH)/2)*720 + (720-videoW)/2
	for row := 0; row < videoH; row++ {
		pos := origin + row*720
		if data != nil {
			i := row * videoW
			copy(memory[0x200000+pos:], data[i:i+videoW])
			j := videoW*videoH + i
			copy(memory[0x280000+pos:], data[j:j+videoW])
		}
		if wasVisible != (data != nil) {
			a := memory[0x180000+pos : 0x180000+pos+videoW]
			if data == nil {
				for i := range a {
					a[i] = 255
				}
			} else {
				clear(a)
			}
		}
	}
	return true
}
