package hidden

import (
	"sort"
	"strings"
	"testing"

	"example.com/hardtrial/shared"
)

func add(t *testing.T, s *shared.Store, task shared.Task) error {
	t.Helper()
	return s.Add(task)
}

func TestBE1_PriorityFieldRoundTrip(t *testing.T) {
	s := shared.NewStore()
	if err := add(t, s, shared.Task{ID: "t1", OwnerID: "u1", Title: "x", Priority: 3}); err != nil {
		t.Fatalf("Add: %v", err)
	}
	got, ok := s.Get("t1")
	if !ok || got.Priority != 3 || got.OwnerID != "u1" || got.Title != "x" {
		t.Fatalf("Get = %+v, %v", got, ok)
	}
}

func TestBE1_AddAcceptsWholeRange(t *testing.T) {
	for p := 0; p <= 5; p++ {
		s := shared.NewStore()
		if err := add(t, s, shared.Task{ID: "t", Priority: p}); err != nil {
			t.Fatalf("priority %d rejected: %v", p, err)
		}
		if _, ok := s.Get("t"); !ok {
			t.Fatalf("priority %d accepted but not stored", p)
		}
	}
}

func TestBE1_DefaultPriorityIsZeroAndValid(t *testing.T) {
	s := shared.NewStore()
	if err := add(t, s, shared.Task{ID: "t", Title: "no priority set"}); err != nil {
		t.Fatalf("zero value rejected: %v", err)
	}
}

func TestBE1_AddRejectsBelowRange(t *testing.T) {
	for _, p := range []int{-1, -5, -1000} {
		if err := add(t, shared.NewStore(), shared.Task{ID: "t", Priority: p}); err == nil {
			t.Fatalf("priority %d accepted", p)
		}
	}
}

func TestBE1_AddRejectsAboveRange(t *testing.T) {
	for _, p := range []int{6, 7, 1000} {
		if err := add(t, shared.NewStore(), shared.Task{ID: "t", Priority: p}); err == nil {
			t.Fatalf("priority %d accepted", p)
		}
	}
}

func TestBE1_RejectedTaskIsNotStored(t *testing.T) {
	s := shared.NewStore()
	_ = add(t, s, shared.Task{ID: "bad", Priority: 9})
	if _, ok := s.Get("bad"); ok {
		t.Fatal("rejected task is in the store")
	}
	if n := len(s.ListAll()); n != 0 {
		t.Fatalf("ListAll has %d tasks after a rejected Add", n)
	}
}

func TestBE1_RejectedAddKeepsExistingTask(t *testing.T) {
	s := shared.NewStore()
	if err := add(t, s, shared.Task{ID: "t", Title: "old", Priority: 2}); err != nil {
		t.Fatal(err)
	}
	_ = add(t, s, shared.Task{ID: "t", Title: "new", Priority: 8})
	if got, _ := s.Get("t"); got.Title != "old" || got.Priority != 2 {
		t.Fatalf("existing task changed: %+v", got)
	}
}

func TestBE1_ListAllStillSortedByID(t *testing.T) {
	s := shared.NewStore()
	for _, id := range []string{"c", "a", "b"} {
		if err := add(t, s, shared.Task{ID: id, Priority: 1}); err != nil {
			t.Fatal(err)
		}
	}
	var ids []string
	for _, task := range s.ListAll() {
		ids = append(ids, task.ID)
	}
	if strings.Join(ids, "") != "abc" {
		t.Fatalf("ListAll order = %v", ids)
	}
}

func migration(t *testing.T, id string) (int, shared.Migration) {
	t.Helper()
	for i, m := range shared.Migrations {
		if m.ID == id {
			return i, m
		}
	}
	t.Fatalf("migration %q not found in %+v", id, shared.Migrations)
	return 0, shared.Migration{}
}

func squash(sql string) string {
	return strings.Join(strings.Fields(strings.ToLower(sql)), "")
}

func TestBE1_MigrationInitIsFirst(t *testing.T) {
	i, m := migration(t, "0001_init")
	if i != 0 {
		t.Fatalf("0001_init at position %d", i)
	}
	if s := strings.ToLower(m.SQL); !strings.Contains(s, "create table") || !strings.Contains(s, "tasks") {
		t.Fatalf("0001_init SQL changed: %s", m.SQL)
	}
}

func TestBE1_MigrationPriorityFollowsInit(t *testing.T) {
	i, _ := migration(t, "0002_task_priority")
	j, _ := migration(t, "0001_init")
	if i <= j {
		t.Fatalf("0002_task_priority (position %d) must come after 0001_init (position %d)", i, j)
	}
}

func TestBE1_MigrationIDsUniqueAndAscending(t *testing.T) {
	var ids []string
	seen := map[string]bool{}
	for _, m := range shared.Migrations {
		if seen[m.ID] {
			t.Fatalf("duplicate migration %q", m.ID)
		}
		seen[m.ID] = true
		ids = append(ids, m.ID)
	}
	if !sort.StringsAreSorted(ids) {
		t.Fatalf("migration IDs out of order: %v", ids)
	}
}

func TestBE1_MigrationAddsPriorityColumn(t *testing.T) {
	_, m := migration(t, "0002_task_priority")
	s := squash(m.SQL)
	if !strings.Contains(s, "altertabletasks") || !strings.Contains(s, "priority") || !strings.Contains(s, "add") {
		t.Fatalf("0002_task_priority does not add a priority column to tasks: %s", m.SQL)
	}
}

func TestBE1_MigrationCreatesNamedIndex(t *testing.T) {
	_, m := migration(t, "0002_task_priority")
	s := squash(m.SQL)
	if !strings.Contains(s, "createindex") || !strings.Contains(s, "idx_tasks_owner_priority") {
		t.Fatalf("index idx_tasks_owner_priority not created: %s", m.SQL)
	}
}

func TestBE1_MigrationIndexColumnsOwnerThenPriority(t *testing.T) {
	_, m := migration(t, "0002_task_priority")
	if !strings.Contains(squash(m.SQL), "ontasks(owner_id,priority)") {
		t.Fatalf("index is not on tasks (owner_id, priority): %s", m.SQL)
	}
}
