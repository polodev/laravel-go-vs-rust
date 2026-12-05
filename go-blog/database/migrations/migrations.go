package migrations

import "go.laravel.com/db"

var All = []db.Migration{
	{Name: "0001_01_01_000000_create_users_table", Run: createUsersTable},
	{Name: "0001_01_01_000001_create_cache_table", Run: createCacheTable},
	{Name: "0001_01_01_000002_create_jobs_table", Run: createJobsTable},
	{Name: "2026_12_05_151354_add_role_to_users_table", Run: addRoleToUsersTable},
	{Name: "2026_12_05_151357_create_posts_table", Run: createPostsTable},
	{Name: "2026_12_05_154810_add_listing_indexes_to_posts_table", Run: addListingIndexesToPostsTable},
}
