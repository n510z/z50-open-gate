package main

import (
	"io"
	"log"
	"net"
	"os"
	"time"
)

type videoPacket struct {
	data []byte // nil restores the desktop
	done chan bool
}

var videoPackets = make(chan videoPacket)

func (s *screen) videoPlane(data []byte) bool {
	if len(s.camera) < 0x280000+720*480 || s.w != 720 || s.h != 480 || s.cameraMode != "yyuv" {
		return false
	}
	if !paintVideoPlane(s.camera, data, s.videoVisible) {
		return false
	}
	s.videoVisible = data != nil
	return true
}

func videoPlaneServer() error {
	path := xRoot + "/run/z50-control/video"
	ln, err := net.Listen("unix", path)
	if err != nil {
		return err
	}
	defer ln.Close()
	if err = os.Chown(path, 0, 1000); err != nil {
		return err
	}
	if err = os.Chmod(path, 0660); err != nil {
		return err
	}
	for {
		conn, err := ln.Accept()
		if err != nil {
			return err
		}
		streamPlane(conn)
	}
}

func streamPlane(conn net.Conn) {
	defer conn.Close()
	buf := make([]byte, videoBytes)
	reply := make(chan bool)
	count := 0
	start := time.Now()
	defer func() {
		if count > 0 {
			videoPackets <- videoPacket{nil, reply}
			<-reply
			log.Printf("stage=video.plane frames=%d elapsed=%s", count, time.Since(start))
		}
	}()
	for {
		conn.SetReadDeadline(time.Now().Add(5 * time.Second))
		if _, err := io.ReadFull(conn, buf); err != nil {
			return
		}
		videoPackets <- videoPacket{buf, reply}
		if !<-reply {
			return
		}
		count++
		conn.SetWriteDeadline(time.Now().Add(time.Second))
		if _, err := conn.Write([]byte{1}); err != nil {
			return
		}
	}
}
