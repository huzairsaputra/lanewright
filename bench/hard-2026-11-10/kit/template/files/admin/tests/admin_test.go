package tests

import (
	"testing"

	"example.com/hardtrial/admin"
)

func TestHello(t *testing.T) {
	if got := admin.Hello(); got != "hi" {
		t.Fatalf("Hello() = %q", got)
	}
}
