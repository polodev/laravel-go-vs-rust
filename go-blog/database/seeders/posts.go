package seeders

import (
	"context"
	"fmt"
	"log/slog"
	"strings"
	"time"

	"go.laravel.com/date"
	"go.laravel.com/model"
	"go.laravel.com/str"

	"app/models"
)

const (
	bulkPostCount = 1_000_000
	bulkChunkSize = 10_000
)

func posts(ctx context.Context) error {
	admin, err := model.Query[models.User]().WhereEq("email", "hello@gmail.com").First(ctx)
	if err != nil {
		return fmt.Errorf("finding the admin user (run the database seeder first): %w", err)
	}

	now := date.Now(ctx).Truncate(time.Second)
	chunk := make([]models.Post, 0, bulkChunkSize)
	for i := range bulkPostCount {
		chunk = append(chunk, bulkPost(i, admin.ID, now))
		if len(chunk) < bulkChunkSize {
			continue
		}

		if err := model.InsertMany(ctx, chunk); err != nil {
			return fmt.Errorf("inserting posts up to %d: %w", i+1, err)
		}
		chunk = chunk[:0]

		if (i+1)%100_000 == 0 {
			slog.InfoContext(ctx, "seeded posts", "count", i+1)
		}
	}

	return nil
}

func bulkPost(i int, userID int64, now time.Time) models.Post {
	number := i + 1
	title := fmt.Sprintf("%s %s %s, part %d",
		bulkAdjectives[i%len(bulkAdjectives)],
		bulkTopics[(i/len(bulkAdjectives))%len(bulkTopics)],
		bulkAngles[(i/7)%len(bulkAngles)],
		number,
	)
	excerpt := bulkExcerpts[i%len(bulkExcerpts)]
	body := strings.Join([]string{
		bulkParagraphs[i%len(bulkParagraphs)],
		bulkParagraphs[(i*7+3)%len(bulkParagraphs)],
	}, "\n\n")

	createdAt := now.Add(-time.Duration(bulkPostCount-i) * 90 * time.Second)
	post := models.Post{
		UserID:    userID,
		Title:     title,
		Slug:      str.Slug(title),
		Excerpt:   &excerpt,
		Body:      body,
		CreatedAt: createdAt,
		UpdatedAt: createdAt,
	}
	if number%20 != 0 {
		post.PublishedAt = &createdAt
	}

	return post
}

var bulkAdjectives = []string{"Practical", "Quiet", "Honest", "Small", "Fast", "Boring", "Careful", "Modern", "Simple", "Patient", "Curious", "Pragmatic"}

var bulkTopics = []string{"notes on routing", "lessons from SQLite", "thoughts on Inertia", "a guide to migrations", "ideas about caching", "notes on testing", "lessons from deploys", "thoughts on pagination", "a guide to sessions", "ideas about validation", "notes on queues", "lessons from refactoring"}

var bulkAngles = []string{"for beginners", "in production", "at scale", "on a budget", "for small teams", "the hard way", "revisited", "in one afternoon"}

var bulkExcerpts = []string{
	"A short field report from building and shipping a small web application.",
	"What worked, what didn't, and what we would do differently next time.",
	"Plain advice for developers who want fewer surprises in production.",
	"An unhurried look at a topic that usually gets rushed.",
	"Notes written after the bugs were fixed and the coffee went cold.",
}

var bulkParagraphs = []string{
	"Most of the work happened in small steps. Each change was tested, reviewed and shipped before the next one started, which kept the risk low and the feedback fast.",
	"The database turned out to be the easy part. Clear migrations and a few good indexes did more for performance than any clever caching layer.",
	"Readers rarely notice the framework. They notice when a page is slow, when a link breaks, or when the text is hard to read on a phone.",
	"We kept the admin area separate from the public pages. Editors get a fast single-page app, while readers get plain HTML that search engines understand.",
	"Validation rules live next to the form they protect. When a rule changes, the error message and the test change in the same commit.",
	"Pagination looks trivial until the table has a million rows. Ordering by an indexed column and avoiding needless work keeps every page quick.",
	"Good defaults matter more than options. The fewer decisions a new teammate has to make on day one, the sooner they can ship something useful.",
}
