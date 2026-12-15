package main

import (
	"encoding/binary"
	"fmt"
)

type btRecord struct {
	opcode uint16
	params []byte
}

// hciPackets splits an HCI byte stream (H4) into packets.
func hciPackets(stream []byte) (packets [][]byte, rest []byte) {
	for {
		n, complete := hciPacketLength(stream)
		if !complete {
			break
		}
		packets = append(packets, stream[:n])
		stream = stream[n:]
	}
	return packets, stream
}

// hciPacketLength returns the size of the packet at the start of stream and
// whether it has arrived completely. Unknown types are skipped one byte at a time.
func hciPacketLength(stream []byte) (int, bool) {
	var n int
	switch {
	case len(stream) == 0:
		return 0, false
	case stream[0] == 1:
		if len(stream) < 4 {
			return 0, false
		}
		n = 4 + int(stream[3]) // type, opcode, length, parameters
	case stream[0] == 4:
		if len(stream) < 3 {
			return 0, false
		}
		n = 3 + int(stream[2]) // type, code, length, parameters
	case stream[0] == 2:
		if len(stream) < 5 {
			return 0, false
		}
		n = 5 + int(binary.LittleEndian.Uint16(stream[3:5])) // type, handle, length, payload
	default:
		return 1, true
	}
	return n, len(stream) >= n
}

// hciReply extracts the completion of one command from an event.
func hciReply(event []byte, opcode uint16) (status byte, params []byte, ok bool) {
	switch {
	case len(event) >= 6 && event[0] == 0x0e && binary.LittleEndian.Uint16(event[3:5]) == opcode:
		return event[5], event[6:], true
	case len(event) >= 6 && event[0] == 0x0f && binary.LittleEndian.Uint16(event[4:6]) == opcode:
		return event[2], nil, true
	}
	return 0, nil, false
}

// The trimmed Go SDK has no encoding/hex package.
func hexDecode(s string) ([]byte, error) {
	var out []byte
	high := -1
	for _, r := range s {
		if r == ' ' || r == ':' {
			continue
		}
		var v int
		switch {
		case r >= '0' && r <= '9':
			v = int(r - '0')
		case r >= 'a' && r <= 'f':
			v = int(r-'a') + 10
		case r >= 'A' && r <= 'F':
			v = int(r-'A') + 10
		default:
			return nil, fmt.Errorf("bad hex digit %q", r)
		}
		if high < 0 {
			high = v
			continue
		}
		out = append(out, byte(high<<4|v))
		high = -1
	}
	if high >= 0 {
		return nil, fmt.Errorf("odd hex length")
	}
	return out, nil
}

func hexEncode(b []byte) string {
	const digits = "0123456789abcdef"
	out := make([]byte, 0, len(b)*2)
	for _, v := range b {
		out = append(out, digits[v>>4], digits[v&15])
	}
	return string(out)
}

// The stock file is a NUL-terminated version name followed by
// {opcode, length, parameters} records ending with Launch RAM.
func parsePatch(data []byte) ([]btRecord, error) {
	if len(data) < 4 || data[0] < 32 || data[0] > 126 {
		return nil, fmt.Errorf("patch does not start with a version name")
	}
	end := bytesIndex(data, 0)
	if end < 0 || end > 64 {
		return nil, fmt.Errorf("patch version name not terminated")
	}
	var records []btRecord
	for off := end + 1; off < len(data); {
		if off+3 > len(data) {
			return nil, fmt.Errorf("patch record header truncated at %d", off)
		}
		opcode := binary.LittleEndian.Uint16(data[off:])
		n := int(data[off+2])
		if off+3+n > len(data) {
			return nil, fmt.Errorf("patch record %04x truncated", opcode)
		}
		records = append(records, btRecord{opcode, append([]byte(nil), data[off+3:off+3+n]...)})
		off += 3 + n
		if opcode == 0xfc4e {
			break
		}
	}
	if len(records) == 0 {
		return nil, fmt.Errorf("patch has no records")
	}
	return records, nil
}

func bytesIndex(b []byte, c byte) int {
	for i, v := range b {
		if v == c {
			return i
		}
	}
	return -1
}
