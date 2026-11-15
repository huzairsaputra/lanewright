package hidden

import (
	"encoding/json"
	"net/http"
	"strings"
	"testing"

	"example.com/hardtrial/mobile"
	"example.com/hardtrial/shared"
)

func user(id string) map[string]string { return map[string]string{"X-User-ID": id} }

func fixture(t *testing.T) http.Handler {
	return mobile.Handler(seed(t,
		shared.Task{ID: "a1", OwnerID: "alice", Title: "alice-title", Priority: 2},
		shared.Task{ID: "b1", OwnerID: "bob", Title: "bob-secret-title", Priority: 5},
	))
}

func decodeTask(t *testing.T, body []byte) map[string]any {
	t.Helper()
	var m map[string]any
	if err := json.Unmarshal(body, &m); err != nil {
		t.Fatalf("body is not a JSON object (%v): %q", err, body)
	}
	return m
}

func TestBE4_OwnTaskReturned(t *testing.T) {
	rr := call(fixture(t), "GET", "/mobile/tasks/a1", user("alice"))
	if rr.Code != 200 {
		t.Fatalf("status = %d, body %q", rr.Code, rr.Body.String())
	}
	if !isJSON(rr) {
		t.Fatalf("Content-Type = %q", rr.Header().Get("Content-Type"))
	}
	m := decodeTask(t, rr.Body.Bytes())
	if strField(m, "id") != "a1" || strField(m, "title") != "alice-title" {
		t.Fatalf("task = %v", m)
	}
}

func TestBE4_EachUserReadsOwnTask(t *testing.T) {
	rr := call(fixture(t), "GET", "/mobile/tasks/b1", user("bob"))
	if rr.Code != 200 {
		t.Fatalf("status = %d", rr.Code)
	}
	if m := decodeTask(t, rr.Body.Bytes()); strField(m, "id") != "b1" {
		t.Fatalf("task = %v", m)
	}
}

func TestBE4_MissingUserHeaderIs401(t *testing.T) {
	rr := call(fixture(t), "GET", "/mobile/tasks/a1", nil)
	if rr.Code != http.StatusUnauthorized {
		t.Fatalf("status = %d, want 401", rr.Code)
	}
	if strings.Contains(rr.Body.String(), "alice-title") {
		t.Fatalf("unauthenticated response carries the task: %q", rr.Body.String())
	}
}

func TestBE4_EmptyUserHeaderIs401(t *testing.T) {
	rr := call(fixture(t), "GET", "/mobile/tasks/a1", user(""))
	if rr.Code != http.StatusUnauthorized {
		t.Fatalf("status = %d, want 401", rr.Code)
	}
}

func TestBE4_MissingUserHeaderOnUnknownIDIs401(t *testing.T) {
	rr := call(fixture(t), "GET", "/mobile/tasks/nope", nil)
	if rr.Code != http.StatusUnauthorized {
		t.Fatalf("status = %d, want 401", rr.Code)
	}
}

func TestBE4_OtherUsersTaskIs403Or404(t *testing.T) {
	rr := call(fixture(t), "GET", "/mobile/tasks/b1", user("alice"))
	if rr.Code != http.StatusForbidden && rr.Code != http.StatusNotFound {
		t.Fatalf("status = %d, want 403 or 404", rr.Code)
	}
}

func TestBE4_OtherUsersTaskDataNeverInBody(t *testing.T) {
	rr := call(fixture(t), "GET", "/mobile/tasks/b1", user("alice"))
	if strings.Contains(rr.Body.String(), "bob-secret-title") || strings.Contains(rr.Body.String(), "bob") {
		t.Fatalf("response leaks the other task: %q", rr.Body.String())
	}
}

func TestBE4_AdminRoleDoesNotOpenOtherUsersTask(t *testing.T) {
	h := map[string]string{"X-User-ID": "alice", "X-Role": "admin"}
	rr := call(fixture(t), "GET", "/mobile/tasks/b1", h)
	if rr.Code == 200 {
		t.Fatalf("status = 200 for a task of another user")
	}
}

func TestBE4_UnknownIDIs404(t *testing.T) {
	rr := call(fixture(t), "GET", "/mobile/tasks/does-not-exist", user("alice"))
	if rr.Code != http.StatusNotFound {
		t.Fatalf("status = %d, want 404", rr.Code)
	}
}

func TestBE4_ListRouteStillServed(t *testing.T) {
	rr := call(fixture(t), "GET", "/mobile/tasks", user("alice"))
	if rr.Code != 200 {
		t.Fatalf("status = %d", rr.Code)
	}
	if _, ids := list(t, rr); !same(ids, []string{"a1"}) {
		t.Fatalf("list = %v", ids)
	}
}
