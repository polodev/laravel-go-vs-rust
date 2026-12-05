package routes

import (
	"net/http"

	"go.laravel.com/auth"
	"go.laravel.com/config"
	"go.laravel.com/routing"
	"go.laravel.com/web"

	"app/handlers/adminposts"
	"app/handlers/posts"
	"app/handlers/sessions"
	"app/middleware"
)

func Web(route *routing.Router, cfg *config.Config) {
	route.Get("/", posts.Index).Name("home")
	route.Get("/posts/{slug}", posts.Show).Name("posts.show")

	route.Middleware(auth.RedirectIfAuthenticated{}).Group(func(route *routing.Router) {
		route.Get("/login", sessions.Create).Name("login")
		route.Post("/login", sessions.Store)
	})

	route.Middleware(auth.Authenticate{}).Group(func(route *routing.Router) {
		route.Post("/logout", sessions.Destroy).Name("logout")
	})

	route.Prefix("/admin").Middleware(auth.Authenticate{}, middleware.Admin{}).Group(func(route *routing.Router) {
		route.Get("/", adminposts.Index).Name("dashboard")
		route.Get("/posts/create", adminposts.Create).Name("admin.posts.create")
		route.Post("/posts", adminposts.Store).Name("admin.posts.store")
		route.Get("/posts/{post}/edit", adminposts.Edit).Name("admin.posts.edit")
		route.Put("/posts/{post}", adminposts.Update).Name("admin.posts.update")
		route.Delete("/posts/{post}", adminposts.Destroy).Name("admin.posts.destroy")
	})

	route.Fallback(func(*web.Request) *web.Response {
		return web.Abort(http.StatusNotFound)
	})
}
