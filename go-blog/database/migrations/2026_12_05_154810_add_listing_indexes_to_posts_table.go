package migrations

import (
	"context"

	"go.laravel.com/schema"
)

func addListingIndexesToPostsTable(ctx context.Context) error {
	return schema.Alter(ctx, "posts", func(table *schema.Blueprint) {
		table.Index("published_at", "id")
		table.Index("created_at", "id")
	})
}
