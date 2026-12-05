package factories

import (
	"strconv"

	"go.laravel.com/factory"
	"go.laravel.com/str"

	"app/models"
)

var Post = factory.New(func(fake *factory.Faker) models.Post {
	title := fake.Sentence()

	return models.Post{
		Title:       title,
		Slug:        str.Slug(title) + "-" + strconv.Itoa(fake.Number(1000, 9999)),
		Body:        fake.Paragraphs(4),
		PublishedAt: new(fake.Now()),
	}
})

func Draft(_ *factory.Faker, post *models.Post) {
	post.PublishedAt = nil
}
