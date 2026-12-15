package main

import (
	"bytes"
	"os"
	"testing"
)

func TestHciPacketsSplitsAndResynchronises(t *testing.T) {
	stream := []byte{4, 0x0e, 4, 1, 3, 0x0c, 0, 2, 0x40, 0, 2, 0, 1, 2, 1, 0x40, 0, 3, 1}
	packets, rest := hciPackets(stream)
	if len(packets) != 2 || len(rest) != 5 || !bytes.Equal(rest, []byte{1, 0x40, 0, 3, 1}) {
		t.Fatalf("packets=%d rest=%x", len(packets), rest)
	}
	if !bytes.Equal(packets[1], []byte{2, 0x40, 0, 2, 0, 1, 2}) {
		t.Fatalf("ACL packet %x", packets[1])
	}
	if packets, rest = hciPackets([]byte{9, 9, 4, 1, 0}); len(packets) != 3 || !bytes.Equal(packets[1], []byte{9}) || !bytes.Equal(packets[2], []byte{4, 1, 0}) || len(rest) != 0 {
		t.Fatalf("unknown type: %x %x", packets, rest)
	}
}

func TestHciReplyMatchesTheCommandCompletion(t *testing.T) {
	complete := []byte{0x0e, 4, 1, 0x03, 0x0c, 0, 0x01, 0x02}
	status, params, ok := hciReply(complete, 0x0c03)
	if !ok || status != 0 || !bytes.Equal(params, []byte{1, 2}) {
		t.Fatal("command complete not recognised", status, params, ok)
	}
	if _, _, ok = hciReply(complete, 0x1001); ok {
		t.Fatal("completion of another command accepted")
	}
	commandStatus := []byte{0x0f, 4, 0x07, 1, 0x01, 0x10}
	if status, params, ok = hciReply(commandStatus, 0x1001); !ok || status != 7 || len(params) != 0 {
		t.Fatal("command status not recognised", status, params, ok)
	}
	if _, _, ok = hciReply([]byte{0x0e, 1, 0}, 0x0c03); ok {
		t.Fatal("truncated event accepted")
	}
}

// The shipped patch is the Nikon file for this module; the records must end
// with Launch RAM so that nothing beyond the Bluetooth patch is downloaded.
func TestStockPatchParses(t *testing.T) {
	data, err := os.ReadFile("firmware/brcm/BCM4345C0.hcd")
	if err != nil {
		t.Skip("stock image not extracted here:", err)
	}
	records, err := parsePatch(data)
	if err != nil {
		t.Fatal(err)
	}
	if len(records) != 328 || records[0].opcode != 0xfc4c || len(records[0].params) != 70 {
		t.Fatalf("first records: %d %04x %d", len(records), records[0].opcode, len(records[0].params))
	}
	last := records[len(records)-1]
	if last.opcode != 0xfc4e || !bytes.Equal(last.params, []byte{0xff, 0xff, 0xff, 0xff}) {
		t.Fatalf("last record %04x %x", last.opcode, last.params)
	}
	if len(data) != 65125 {
		t.Fatal("patch size", len(data))
	}
	for _, bad := range [][]byte{nil, {65, 66}, []byte("BCM4345C0\xff\x4c\xfc")} {
		if _, err = parsePatch(bad); err == nil {
			t.Fatalf("bad patch %x accepted", bad)
		}
	}
}

func TestHexCodec(t *testing.T) {
	raw, err := hexDecode("0c 03:fc2e")
	if err != nil || !bytes.Equal(raw, []byte{0x0c, 3, 0xfc, 0x2e}) {
		t.Fatal(raw, err)
	}
	if hexEncode(raw) != "0c03fc2e" {
		t.Fatal(hexEncode(raw))
	}
	for _, bad := range []string{"abc", "0g"} {
		if _, err = hexDecode(bad); err == nil {
			t.Fatal("bad hex accepted", bad)
		}
	}
}
