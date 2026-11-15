// Package shared holds the data model used by both apps.
package shared

import (
	"sort"
	"sync"
)

// Task is a unit of work.
type Task struct {
	ID      string
	OwnerID string
	Title   string
}

// Store is an in-memory, mutex-protected task store.
type Store struct {
	mu    sync.RWMutex
	tasks map[string]Task
}

// NewStore returns an empty store.
func NewStore() *Store {
	return &Store{tasks: make(map[string]Task)}
}

// Add stores a task, replacing any task with the same ID.
func (s *Store) Add(t Task) {
	s.mu.Lock()
	defer s.mu.Unlock()
	s.tasks[t.ID] = t
}

// ListAll returns every task sorted by ID.
func (s *Store) ListAll() []Task {
	s.mu.RLock()
	defer s.mu.RUnlock()
	out := make([]Task, 0, len(s.tasks))
	for _, t := range s.tasks {
		out = append(out, t)
	}
	sort.Slice(out, func(i, j int) bool { return out[i].ID < out[j].ID })
	return out
}

// Get returns the task with the given ID.
func (s *Store) Get(id string) (Task, bool) {
	s.mu.RLock()
	defer s.mu.RUnlock()
	t, ok := s.tasks[id]
	return t, ok
}
