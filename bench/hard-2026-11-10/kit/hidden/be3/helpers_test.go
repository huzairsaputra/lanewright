package hidden

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"example.com/hardtrial/shared"
)

// seed builds a store; it fails the test if the store refuses a valid task.
func seed(t *testing.T, tasks ...shared.Task) *shared.Store {
	t.Helper()
	s := shared.NewStore()
	for _, task := range tasks {
		s.Add(task)
		if _, ok := s.Get(task.ID); !ok {
			t.Fatalf("seeding %+v failed: not in the store", task)
		}
	}
	return s
}

// call serves one request through h.
func call(h http.Handler, method, target string, headers map[string]string) *httptest.ResponseRecorder {
	req := httptest.NewRequest(method, target, nil)
	for k, v := range headers {
		req.Header.Set(k, v)
	}
	rr := httptest.NewRecorder()
	h.ServeHTTP(rr, req)
	return rr
}

// norm lowercases a JSON key and drops "_" and "-" so id/ID/Id and owner_id/OwnerID compare equal.
func norm(k string) string {
	return strings.NewReplacer("_", "", "-", "").Replace(strings.ToLower(k))
}

func field(m map[string]any, name string) any {
	for k, v := range m {
		if norm(k) == norm(name) {
			return v
		}
	}
	return nil
}

func strField(m map[string]any, name string) string {
	s, _ := field(m, name).(string)
	return s
}

type listBody struct {
	Contract string           `json:"contract"`
	Tasks    []map[string]any `json:"tasks"`
}

func (b listBody) ids() []string {
	ids := []string{}
	for _, task := range b.Tasks {
		ids = append(ids, strField(task, "id"))
	}
	return ids
}

// list decodes {"contract":..., "tasks":[...]} and returns the contract and the task IDs in order.
func list(t *testing.T, rr *httptest.ResponseRecorder) (string, []string) {
	t.Helper()
	var body listBody
	if err := json.Unmarshal(rr.Body.Bytes(), &body); err != nil {
		t.Fatalf("response is not the expected JSON (%v): %q", err, rr.Body.String())
	}
	return body.Contract, body.ids()
}

// listOrNil is like list but returns no IDs when the body is not the list JSON.
func listOrNil(rr *httptest.ResponseRecorder) (string, []string) {
	var body listBody
	if json.Unmarshal(rr.Body.Bytes(), &body) != nil {
		return "", nil
	}
	return body.Contract, body.ids()
}

func isJSON(rr *httptest.ResponseRecorder) bool {
	return strings.HasPrefix(rr.Header().Get("Content-Type"), "application/json")
}

func same(a, b []string) bool {
	return strings.Join(a, ",") == strings.Join(b, ",")
}
