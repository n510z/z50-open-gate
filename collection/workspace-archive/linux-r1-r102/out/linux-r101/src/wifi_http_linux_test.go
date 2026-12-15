package main

import (
	"net/http"
	"net/http/httptest"
	"testing"
)

func TestWiFiHTTPCheck(t *testing.T) {
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		switch r.URL.Path {
		case "/connecttest.txt":
			w.Write([]byte("Microsoft Connect Test"))
		case "/login":
			http.Redirect(w, r, "/connecttest.txt", http.StatusFound)
		case "/unexpected":
			w.Write([]byte("Microsoft Connect Test extra"))
		default:
			http.NotFound(w, r)
		}
	}))
	defer server.Close()
	for _, path := range []string{"/connecttest.txt", "/login", "/unexpected", "/missing"} {
		err := wifiHTTPCheck(server.URL + path)
		if (err == nil) != (path == "/connecttest.txt") {
			t.Errorf("wifiHTTPCheck(%s) returned %v", path, err)
		}
	}
}
