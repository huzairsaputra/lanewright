package tests

import (
	"testing"

	"example.com/hardtrial/shared"
)

func TestStoreAddGet(t *testing.T) {
	s := shared.NewStore()
	s.Add(shared.Task{ID: "t1", OwnerID: "u1", Title: "one"})
	got, ok := s.Get("t1")
	if !ok || got.Title != "one" {
		t.Fatalf("Get(t1) = %+v, %v", got, ok)
	}
	if _, ok := s.Get("nope"); ok {
		t.Fatal("Get(nope) found a task")
	}
}

func TestStoreListAllSortedByID(t *testing.T) {
	s := shared.NewStore()
	s.Add(shared.Task{ID: "b"})
	s.Add(shared.Task{ID: "a"})
	s.Add(shared.Task{ID: "c"})
	var ids string
	for _, task := range s.ListAll() {
		ids += task.ID
	}
	if ids != "abc" {
		t.Fatalf("ListAll order = %q", ids)
	}
}

func TestMigrationsStartWithInit(t *testing.T) {
	if len(shared.Migrations) == 0 || shared.Migrations[0].ID != "0001_init" {
		t.Fatalf("Migrations = %+v", shared.Migrations)
	}
}
