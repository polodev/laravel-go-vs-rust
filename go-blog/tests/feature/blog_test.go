package feature_test

import (
	"net/url"
	"testing"

	"go.laravel.com/db"

	"app/database/factories"
	"app/models"
	"app/tests"
)

func TestTheHomePageListsPublishedPostsAsHTML(t *testing.T) {
	client := tests.New(t)
	author := client.Create(factories.User)
	client.Create(factories.Post.For("user", author), func(post *models.Post) { post.Title = "A published story" })
	client.Create(factories.Post.For("user", author).State(factories.Draft), func(post *models.Post) { post.Title = "A secret draft" })

	client.Get("/").
		AssertOK().
		AssertHeader("Content-Type", "text/html; charset=utf-8").
		AssertSee("A published story").
		AssertDontSee("A secret draft")
}

func TestAPublishedPostIsServerRendered(t *testing.T) {
	client := tests.New(t)
	author := client.Create(factories.User)
	post := client.Create(factories.Post.For("user", author), func(post *models.Post) {
		post.Title = "Server side"
		post.Slug = "server-side"
		post.Body = "First paragraph.\n\nSecond paragraph."
	})

	client.Get("/posts/" + post.Slug).
		AssertOK().
		AssertSee("<title>Server side · Go Blog</title>").
		AssertSee("<p>First paragraph.</p>").
		AssertSee("<p>Second paragraph.</p>")
}

func TestTheHomePagePaginates(t *testing.T) {
	client := tests.New(t)
	author := client.Create(factories.User)
	client.CreateMany(1001, factories.Post.For("user", author))

	client.Get("/").AssertOK().AssertSee("Page 1 of 2").AssertSee("Older")
	client.Get("/?page=2").AssertOK().AssertSee("Page 2 of 2").AssertSee("Newer")
}

func TestThePageSizeCanBeRaisedForLoadTests(t *testing.T) {
	client := tests.New(t)
	author := client.Create(factories.User)
	client.CreateMany(3, factories.Post.For("user", author))

	client.Get("/?per_page=2").AssertOK().AssertSee("Page 1 of 2").AssertSee("per_page=2")
	client.Get("/?per_page=999999").AssertOK().AssertDontSee("Page 1 of")
}

func TestDraftsAreNotPublic(t *testing.T) {
	client := tests.New(t)
	author := client.Create(factories.User)
	draft := client.Create(factories.Post.For("user", author).State(factories.Draft))

	client.Get("/posts/" + draft.Slug).AssertNotFound()
}

func TestAdminsCanLogInToTheInertiaDashboard(t *testing.T) {
	client := tests.New(t)
	admin := client.Create(factories.User.State(factories.Admin))

	client.Post("/login", url.Values{"email": {admin.Email}, "password": {"password"}}).
		AssertRedirect("/admin").
		AssertAuthenticatedAs(&admin)

	client.Get("/admin").AssertOK().AssertInertia("Admin/Posts/Index")
}

func TestRegularUsersCannotLogIn(t *testing.T) {
	client := tests.New(t)
	user := client.Create(factories.User)

	client.From("/login").Post("/login", url.Values{"email": {user.Email}, "password": {"password"}}).
		AssertRedirectBackWithErrors("email").
		AssertGuest()
}

func TestGuestsAreSentToTheLoginPage(t *testing.T) {
	client := tests.New(t)

	client.WithoutRedirects().Get("/admin").AssertRedirect("/login")
}

func TestNonAdminsCannotOpenTheDashboard(t *testing.T) {
	client := tests.New(t)
	user := client.Create(factories.User)

	client.ActingAs(&user).Get("/admin").AssertForbidden()
}

func TestAdminsCanCreateAPostThatAppearsOnTheBlog(t *testing.T) {
	client := tests.New(t)
	admin := client.Create(factories.User.State(factories.Admin))

	client.ActingAs(&admin).Post("/admin/posts", url.Values{
		"title":     {"Hello from the dashboard"},
		"excerpt":   {"Short summary"},
		"body":      {"Body text."},
		"published": {"1"},
	}).AssertRedirect("/admin")

	client.AssertDatabaseHas("posts", db.Values{"slug": "hello-from-the-dashboard", "user_id": admin.ID})
	client.Get("/").AssertSee("Hello from the dashboard")
	client.Get("/posts/hello-from-the-dashboard").AssertOK().AssertSee("Body text.")
}

func TestPostsNeedATitleAndBody(t *testing.T) {
	client := tests.New(t)
	admin := client.Create(factories.User.State(factories.Admin))

	client.ActingAs(&admin).From("/admin/posts/create").Post("/admin/posts", url.Values{"title": {""}, "body": {""}}).
		AssertInvalid("title", "body")
}
