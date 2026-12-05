package adminposts

import (
	"go.laravel.com/date"
	"go.laravel.com/db"
	"go.laravel.com/head"
	"go.laravel.com/inertia"
	"go.laravel.com/model"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"

	"app/actions"
	"app/models"
)

type PostForm struct {
	Title     string  `json:"title"`
	Excerpt   *string `json:"excerpt"`
	Body      string  `json:"body"`
	Published bool    `json:"published"`
}

func (f *PostForm) Rules() validation.Rules {
	return validation.For(f,
		rule.Field(&f.Title, rule.Required, rule.Max(255)),
		rule.Field(&f.Excerpt, rule.Max(500)),
		rule.Field(&f.Body, rule.Required),
	)
}

func Index(r *web.Request) *web.Response {
	posts, err := model.Query[models.Post]().
		With("user").
		Latest("created_at").
		OrderByDesc("id").
		Paginate(r, r.Page(1000))
	if err != nil {
		return web.Fail(err)
	}

	published, err := model.Query[models.Post]().WhereNotNull("published_at").Count(r)
	if err != nil {
		return web.Fail(err)
	}

	head.Merge(r, head.Head{Title: "Posts", Robots: "noindex, nofollow"})

	return inertia.Render("Admin/Posts/Index", inertia.Props{
		"posts": posts,
		"stats": map[string]int{"total": posts.Total(), "published": published, "drafts": posts.Total() - published},
	})
}

func Create(r *web.Request) *web.Response {
	head.Merge(r, head.Head{Title: "New post", Robots: "noindex, nofollow"})

	return inertia.Render("Admin/Posts/Create")
}

func Store(r *web.Request) *web.Response {
	form, err := r.Validate[PostForm]()
	if err != nil {
		return web.Fail(err)
	}

	slug, err := actions.UniqueSlug(r, form.Title)
	if err != nil {
		return web.Fail(err)
	}

	post := models.Post{
		UserID:  models.CurrentUser(r).ID,
		Title:   form.Title,
		Slug:    slug,
		Excerpt: form.Excerpt,
		Body:    form.Body,
	}
	if form.Published {
		post.PublishedAt = new(date.Now(r))
	}
	if err := model.Create(r, &post); err != nil {
		return web.Fail(err)
	}

	inertia.Flash(r, "success", "Post created.")

	return web.RedirectRoute("dashboard")
}

func Edit(r *web.Request) *web.Response {
	post, err := model.Find[models.Post](r, r.PathValue("post"))
	if err != nil {
		return web.Fail(err)
	}

	head.Merge(r, head.Head{Title: "Edit post", Robots: "noindex, nofollow"})

	return inertia.Render("Admin/Posts/Edit", inertia.Props{"post": post})
}

func Update(r *web.Request) *web.Response {
	post, err := model.Find[models.Post](r, r.PathValue("post"))
	if err != nil {
		return web.Fail(err)
	}

	form, err := r.Validate[PostForm]()
	if err != nil {
		return web.Fail(err)
	}

	publishedAt := post.PublishedAt
	switch {
	case !form.Published:
		publishedAt = nil
	case publishedAt == nil:
		publishedAt = new(date.Now(r))
	}

	err = model.Update(r, &post, db.Values{
		"title":        form.Title,
		"excerpt":      form.Excerpt,
		"body":         form.Body,
		"published_at": publishedAt,
	})
	if err != nil {
		return web.Fail(err)
	}

	inertia.Flash(r, "success", "Post updated.")

	return web.RedirectRoute("dashboard")
}

func Destroy(r *web.Request) *web.Response {
	post, err := model.Find[models.Post](r, r.PathValue("post"))
	if err != nil {
		return web.Fail(err)
	}

	if err := model.Delete(r, &post); err != nil {
		return web.Fail(err)
	}

	inertia.Flash(r, "success", "Post deleted.")

	return web.RedirectRoute("dashboard")
}
