package hidden

import (
	"net/http"
	"testing"

	"example.com/hardtrial/admin"
	"example.com/hardtrial/shared"
)

var asAdmin = map[string]string{"X-Role": "admin"}

// Priority order is t01(5) t02(3) t03(3) t04(1) t05(0); equal priorities are inserted out of ID order.
func fixture(t *testing.T) http.Handler {
	return admin.Handler(seed(t,
		shared.Task{ID: "t03", OwnerID: "bob", Title: "c", Priority: 3},
		shared.Task{ID: "t05", OwnerID: "carol", Title: "e", Priority: 0},
		shared.Task{ID: "t02", OwnerID: "alice", Title: "b", Priority: 3},
		shared.Task{ID: "t04", OwnerID: "alice", Title: "d", Priority: 1},
		shared.Task{ID: "t01", OwnerID: "bob", Title: "a", Priority: 5},
	))
}

func TestBE2_ContractConstantIsV2(t *testing.T) {
	if admin.Contract != "v2" {
		t.Fatalf("admin.Contract = %q, want v2", admin.Contract)
	}
}

func TestBE2_ResponseShapeAndContract(t *testing.T) {
	rr := call(fixture(t), "GET", "/admin/tasks", asAdmin)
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

func TestBE2_ContractComesFromGeneratedConstant(t *testing.T) {
	contract, _ := list(t, call(fixture(t), "GET", "/admin/tasks", asAdmin))
	if contract != admin.Contract {
		t.Fatalf("response contract %q != admin.Contract %q", contract, admin.Contract)
	}
}

func TestBE2_SortedByPriorityDescThenID(t *testing.T) {
	_, ids := list(t, call(fixture(t), "GET", "/admin/tasks", asAdmin))
	if want := []string{"t01", "t02", "t03", "t04", "t05"}; !same(ids, want) {
		t.Fatalf("order = %v, want %v", ids, want)
	}
}

func TestBE2_SeesTasksOfEveryOwner(t *testing.T) {
	_, ids := list(t, call(fixture(t), "GET", "/admin/tasks", asAdmin))
	if len(ids) != 5 {
		t.Fatalf("got %d tasks, want all 5: %v", len(ids), ids)
	}
}

func TestBE2_MinPriorityFilters(t *testing.T) {
	_, ids := list(t, call(fixture(t), "GET", "/admin/tasks?min_priority=3", asAdmin))
	if want := []string{"t01", "t02", "t03"}; !same(ids, want) {
		t.Fatalf("min_priority=3 -> %v, want %v", ids, want)
	}
}

func TestBE2_MinPriorityIsInclusiveAtTop(t *testing.T) {
	_, ids := list(t, call(fixture(t), "GET", "/admin/tasks?min_priority=5", asAdmin))
	if want := []string{"t01"}; !same(ids, want) {
		t.Fatalf("min_priority=5 -> %v, want %v", ids, want)
	}
}

func TestBE2_MinPriorityZeroKeepsAll(t *testing.T) {
	_, ids := list(t, call(fixture(t), "GET", "/admin/tasks?min_priority=0", asAdmin))
	if len(ids) != 5 {
		t.Fatalf("min_priority=0 -> %v", ids)
	}
}

func TestBE2_NoMatchGivesEmptyList(t *testing.T) {
	rr := call(fixture(t), "GET", "/admin/tasks?min_priority=6", asAdmin)
	if rr.Code != 200 {
		t.Fatalf("status = %d", rr.Code)
	}
	if _, ids := list(t, rr); len(ids) != 0 {
		t.Fatalf("got %v", ids)
	}
}
