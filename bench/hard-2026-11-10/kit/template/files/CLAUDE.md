# hardtrial

Go module with two apps, `admin/` and `mobile/`, a shared package `shared/`, and a code generator
`tools/gen`. Standard library only; data is in memory. Tests live in `<module>/tests/`.
Agent workflow configuration: `.claude/kit.json`.
Gates: `go vet ./... && go test ./...` (same as CI). Commit messages: short imperative English.
