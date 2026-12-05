package bootstrap

import (
	"context"
	"html/template"
	"strings"

	laravel "go.laravel.com"
	"go.laravel.com/auth"
	"go.laravel.com/config"
	"go.laravel.com/db"
	"go.laravel.com/db/sqlite"
	"go.laravel.com/head"
	"go.laravel.com/inertia"
	"go.laravel.com/web"

	"app/commands"
	"app/database/migrations"
	"app/database/schema"
	"app/database/seeders"
	"app/jobs"
	"app/listeners"
	"app/models"
	"app/resources"
	"app/routes"
	"app/services"
)

func Options() laravel.Options {
	return laravel.Options{
		Routes: laravel.Routes{
			Web:      routes.Web,
			API:      routes.API,
			Channels: routes.Channels,
			Health:   "/up",
		},
		Middleware: func(m *laravel.Middleware, cfg *config.Config) {
			m.Web.Append(auth.Session[models.User]{})

			m.Web.Append(inertia.Middleware{
				Share:     share,
				ErrorPage: "Error",
			})
		},
		Views:     resources.Views,
		ViewFuncs: viewFuncs,
		Head: head.Config{
			Defaults: head.Head{
				Description: "Notes and stories, written with Laravel for Go.",
				Canonical:   head.CurrentURL("page"),
				Type:        "website",
				SiteName:    "Go Blog",
			},
		},

		Drivers:    []db.Driver{sqlite.Driver},
		Migrations: migrations.All,
		Schema:     schema.Dumps,
		Seeders:    seeders.All,

		Commands:  commands.All,
		Schedule:  commands.Schedule,
		Listeners: listeners.All,
		Jobs:      jobs.All,

		Services: laravel.BuildServices(services.New),
	}
}

func share(r *web.Request) (inertia.Props, error) {
	return inertia.Props{
		"name":      config.From(r).App.Name,
		"status":    r.Session().Get("status"),
		"auth.user": models.CurrentUser(r),
	}, nil
}

func viewFuncs(context.Context) template.FuncMap {
	return template.FuncMap{
		"paragraphs": func(body string) []string {
			var paragraphs []string
			for paragraph := range strings.SplitSeq(strings.ReplaceAll(body, "\r\n", "\n"), "\n\n") {
				if paragraph = strings.TrimSpace(paragraph); paragraph != "" {
					paragraphs = append(paragraphs, paragraph)
				}
			}

			return paragraphs
		},
		"readingTime": func(body string) int {
			return max(1, len(strings.Fields(body))/200)
		},
	}
}
