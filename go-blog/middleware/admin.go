package middleware

import (
	"go.laravel.com/auth"
	"go.laravel.com/web"

	"app/policies"
)

type Admin struct{}

func (Admin) Handle(r *web.Request, next web.Next) *web.Response {
	if err := auth.Authorize(r, policies.AccessAdmin()); err != nil {
		return web.Fail(err)
	}

	return next(r)
}
