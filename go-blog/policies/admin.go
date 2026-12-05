package policies

import (
	"context"

	"go.laravel.com/auth"

	"app/models"
)

func AccessAdmin() auth.Ability[models.User] {
	return func(_ context.Context, user *models.User) error {
		if !user.IsAdmin() {
			return auth.Deny("Only administrators can access the admin area.")
		}

		return nil
	}
}
