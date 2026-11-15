package shared

// Migration is one ordered schema change.
type Migration struct {
	ID  string
	SQL string
}

// Migrations lists every schema change in the order it is applied.
var Migrations = []Migration{
	{
		ID:  "0001_init",
		SQL: "CREATE TABLE tasks (id TEXT PRIMARY KEY, owner_id TEXT NOT NULL, title TEXT NOT NULL);",
	},
}
