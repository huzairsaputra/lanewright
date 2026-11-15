package tests

import (
	"testing"

	"example.com/hardtrial/mobile"
)

func TestPing(t *testing.T) {
	if got := mobile.Ping(); got != "pong" {
		t.Fatalf("Ping() = %q", got)
	}
}
