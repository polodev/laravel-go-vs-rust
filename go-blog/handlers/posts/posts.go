package posts

import (
	"go.laravel.com/head"
	"go.laravel.com/model"
	"go.laravel.com/pagination"
	"go.laravel.com/validation"
	"go.laravel.com/validation/rule"
	"go.laravel.com/web"

	"app/models"
)

type IndexPage struct {
	Posts *pagination.Paginator[models.Post]
}

type ShowPage struct {
	Post models.Post
}

// ListingQuery lets load tests ask for bigger pages, like /?per_page=5000.
type ListingQuery struct {
	PerPage int `json:"per_page"`
}

func (q *ListingQuery) Rules() validation.Rules {
	return validation.For(q, rule.Field(&q.PerPage, rule.Min(1), rule.Max(10_000)))
}

func Index(r *web.Request) *web.Response {
	query := ListingQuery{PerPage: 1000}
	if err := r.QueryInto(&query); err != nil {
		return web.Fail(err)
	}

	posts, err := model.Query[models.Post]().
		With("user").
		WhereNotNull("published_at").
		OrderByDesc("published_at").
		OrderByDesc("id").
		Paginate(r, r.Page(query.PerPage))
	if err != nil {
		return web.Fail(err)
	}

	head.Merge(r, head.Head{Description: "Notes and stories, written with Laravel for Go."})

	return web.View("blog.index", IndexPage{Posts: posts.WithQueryString()})
}

func Show(r *web.Request) *web.Response {
	post, err := model.Query[models.Post]().
		With("user").
		WhereEq("slug", r.PathValue("slug")).
		WhereNotNull("published_at").
		Sole(r)
	if err != nil {
		return web.Fail(err)
	}

	description := post.Title
	if post.Excerpt != nil {
		description = *post.Excerpt
	}
	head.Merge(r, head.Head{Title: post.Title, Description: description})

	return web.View("blog.show", ShowPage{Post: post})
}
