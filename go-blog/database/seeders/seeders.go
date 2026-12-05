package seeders

import (
	"context"
	"time"

	laravel "go.laravel.com"
	"go.laravel.com/date"
	"go.laravel.com/model"
	"go.laravel.com/str"

	"app/database/factories"
	"app/models"
)

var All = []laravel.Seeder{
	{Name: "database", Run: database},
	{Name: "posts", Run: posts},
}

func database(ctx context.Context) error {
	admin, err := factories.User.State(factories.Admin).Create(ctx, func(user *models.User) {
		user.Name = "Hello Admin"
		user.Email = "hello@gmail.com"
	})
	if err != nil {
		return err
	}

	now := date.Now(ctx)
	for i, sample := range samplePosts {
		published := now.Add(-time.Duration(len(samplePosts)-i) * 26 * time.Hour)
		post := models.Post{
			UserID:      admin.ID,
			Title:       sample.title,
			Slug:        str.Slug(sample.title),
			Excerpt:     &sample.excerpt,
			Body:        sample.body,
			PublishedAt: &published,
		}
		if err := model.Create(ctx, &post); err != nil {
			return err
		}
	}

	return nil
}

var samplePosts = []struct{ title, excerpt, body string }{
	{
		title:   "Hello, Laravel for Go",
		excerpt: "A first look at building a small blog with the new Go flavour of Laravel.",
		body: "Laravel now speaks Go. The same ideas we know from PHP are here: routes, handlers, models, migrations, validation and Inertia.\n\n" +
			"This blog is a tiny experiment. The public pages are rendered on the server with Go's html/template, so search engines see real HTML. The admin area is an Inertia + React app.\n\n" +
			"Everything is stored in a single SQLite file, which keeps the setup to almost nothing.",
	},
	{
		title:   "Why the public side skips Inertia",
		excerpt: "Server-rendered HTML for readers, a single-page app for the editor.",
		body: "Readers arrive from search engines and shared links. They need fast, complete HTML on the very first request, with a proper title and description.\n\n" +
			"Editors are different. They stay logged in, move between screens and submit forms. That is where Inertia shines: no full page reloads, inline validation errors and a snappy interface.\n\n" +
			"Splitting the two keeps each side simple.",
	},
	{
		title:   "Roles without a roles table",
		excerpt: "One role column on the users table is all a small blog needs.",
		body: "For this project a user is either an admin or a regular user. A single role column on the users table covers that.\n\n" +
			"A policy checks the role, and a small middleware guards every admin route. Non-admins cannot even sign in to the dashboard.\n\n" +
			"If the rules ever grow, the column can become a proper relation later.",
	},
	{
		title:   "Writing your first post",
		excerpt: "Sign in, open the dashboard, write, publish. That's the whole workflow.",
		body: "Open /login and sign in with the admin account. You land on the posts dashboard.\n\n" +
			"Click New post, give it a title, an optional excerpt and a body. Leave Publish checked to make it visible right away, or uncheck it to keep a draft.\n\n" +
			"Published posts appear on the home page immediately, newest first.",
	},
}
