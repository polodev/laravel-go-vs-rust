package actions

import (
	"context"
	"fmt"

	"go.laravel.com/model"
	"go.laravel.com/str"

	"app/models"
)

func UniqueSlug(ctx context.Context, title string) (string, error) {
	base := str.Slug(title)
	if base == "" {
		base = "post"
	}

	slug := base
	for i := 2; ; i++ {
		taken, err := model.Query[models.Post]().WhereEq("slug", slug).Exists(ctx)
		if err != nil {
			return "", fmt.Errorf("checking slug %q: %w", slug, err)
		}
		if !taken {
			return slug, nil
		}

		slug = fmt.Sprintf("%s-%d", base, i)
	}
}
