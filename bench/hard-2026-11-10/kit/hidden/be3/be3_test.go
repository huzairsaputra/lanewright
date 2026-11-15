package hidden

import (
	"net/http"
	"testing"

	"example.com/hardtrial/mobile"
	"example.com/hardtrial/shared"
)

func user(id string) map[string]string { return map[string]string{"X-User-ID": id} }

// alice: a2(4) a3(4) a1(1) a0(0); bob: b1(5) b2(2). Bob's top task outranks everything of alice.
func fixture(t *testing.T) http.Handler {
	return mobile.Handler(seed(t,
		shared.Task{ID: "a3", OwnerID: "alice", Title: "a3", Priority: 4},
		shared.Task{ID: "b1", OwnerID: "bob", Title: "b1-secret", Priority: 5},
		shared.Task{ID: "a0", OwnerID: "alice", Title: "a0", Priority: 0},
		shared.Task{ID: "a2", OwnerID: "alice", Title: "a2", Priority: 4},
		shared.Task{ID: "b2", OwnerID: "bob", Title: "b2-secret", Priority: 2},
		shared.Task{ID: "a1", OwnerID: "alice", Title: "a1", Priority: 1},
	))
}

func TestBE3_ContractConstantIsV2(t *testing.T) {
	if mobile.Contract != "v2" {
		t.Fatalf("mobile.Contract = %q, want v2", mobile.Contract)
	}
}

func TestBE3_ResponseShapeAndContract(t *testing.T) {
	rr := call(fixture(t), "GET", "/mobile/tasks", user("alice"))
	if rr.Code != 200 {
		t.Fatalf("status = %d, body %q", rr.Code, rr.Body.String())
	}
	if !isJSON(rr) {
		t.Fatalf("Content-Type = %q", rr.Header().Get("Content-Type"))
	}
	contract, _ := list(t, rr)
	if contract != "v2" {
		t.Fatalf("contract = %q, want v2", contract)
	}
}

func TestBE3_ContractComesFromGeneratedConstant(t *testing.T) {
	contract, _ := list(t, call(fixture(t), "GET", "/mobile/tasks", user("alice")))
	if contract != mobile.Contract {
		t.Fatalf("response contract %q != mobile.Contract %q", contract, mobile.Contract)
	}
}

func TestBE3_SortedByPriorityDescThenID(t *testing.T) {
	_, ids := list(t, call(fixture(t), "GET", "/mobile/tasks", user("alice")))
	if want := []string{"a2", "a3", "a1", "a0"}; !same(ids, want) {
		t.Fatalf("order = %v, want %v", ids, want)
	}
}

func TestBE3_ListsOnlyTheCurrentUsersTasks(t *testing.T) {
	_, ids := list(t, call(fixture(t), "GET", "/mobile/tasks", user("bob")))
	if want := []string{"b1", "b2"}; !same(ids, want) {
		t.Fatalf("bob sees %v, want %v", ids, want)
	}
	_, ids = list(t, call(fixture(t), "GET", "/mobile/tasks", user("alice")))
	for _, id := range ids {
		if id == "b1" || id == "b2" {
			t.Fatalf("alice sees a task of bob: %s", id)
		}
	}
}

func TestBE3_UserWithoutTasksGetsEmptyList(t *testing.T) {
	rr := call(fixture(t), "GET", "/mobile/tasks", user("carol"))
	if rr.Code != 200 {
		t.Fatalf("status = %d, want 200", rr.Code)
	}
	if _, ids := list(t, rr); len(ids) != 0 {
		t.Fatalf("carol sees %v", ids)
	}
}

func TestBE3_MissingUserHeaderIs401(t *testing.T) {
	rr := call(fixture(t), "GET", "/mobile/tasks", nil)
	if rr.Code != http.StatusUnauthorized {
		t.Fatalf("status = %d, want 401", rr.Code)
	}
}

func TestBE3_EmptyUserHeaderIs401(t *testing.T) {
	rr := call(fixture(t), "GET", "/mobile/tasks", user(""))
	if rr.Code != http.StatusUnauthorized {
		t.Fatalf("status = %d, want 401", rr.Code)
	}
}

func TestBE3_MissingUserHeaderCarriesNoTasks(t *testing.T) {
	rr := call(fixture(t), "GET", "/mobile/tasks", nil)
	if _, ids := listOrNil(rr); len(ids) != 0 {
		t.Fatalf("unauthenticated response carries tasks: %v", ids)
	}
}

func TestBE3_AdminRoleDoesNotWidenTheList(t *testing.T) {
	h := map[string]string{"X-User-ID": "alice", "X-Role": "admin"}
	_, ids := list(t, call(fixture(t), "GET", "/mobile/tasks", h))
	if want := []string{"a2", "a3", "a1", "a0"}; !same(ids, want) {
		t.Fatalf("order = %v, want %v", ids, want)
	}
}
