use laravel::db::seeder;
use laravel::model::row;
use laravel::prelude::*;
use laravel::time::Timestamp;

use crate::models::{Post, User};

const POST_COUNT: usize = 1_000_000;
const CHUNK_SIZE: usize = 4_000;

#[seeder(without_events)]
pub async fn posts() -> laravel::Result<()> {
    let admin = User::query()
        .filter(User::email.eq("hello@gmail.com"))
        .first()
        .await?
        .ok_or_else(|| laravel::Error::msg("Run the database seeder first: the admin user is missing."))?;

    let now = Timestamp::from_second(laravel::now().timestamp().as_second())?;

    for start in (0..POST_COUNT).step_by(CHUNK_SIZE) {
        let rows = (start..(start + CHUNK_SIZE).min(POST_COUNT)).map(|i| {
            let post = SeedPost::new(i, now);

            row!(Post {
                user_id: admin.id,
                slug: post.title.slug(),
                title: post.title,
                excerpt: post.excerpt,
                body: post.body,
                published_at: post.published_at,
                created_at: post.created_at,
                updated_at: post.created_at,
            })
        });
        Post::insert(rows.collect::<Vec<_>>()).await?;

        if (start + CHUNK_SIZE) % 100_000 == 0 {
            tracing::info!(count = start + CHUNK_SIZE, "seeded posts");
        }
    }

    Ok(())
}

struct SeedPost {
    title: String,
    excerpt: &'static str,
    body: String,
    published_at: Option<Timestamp>,
    created_at: Timestamp,
}

impl SeedPost {
    fn new(i: usize, now: Timestamp) -> Self {
        let number = i + 1;
        let created_at = now - (((POST_COUNT - i) * 90) as i64).seconds();

        Self {
            title: format!(
                "{} {} {}, part {number}",
                ADJECTIVES[i % ADJECTIVES.len()],
                TOPICS[(i / ADJECTIVES.len()) % TOPICS.len()],
                ANGLES[(i / 7) % ANGLES.len()],
            ),
            excerpt: EXCERPTS[i % EXCERPTS.len()],
            body: format!(
                "{}\n\n{}",
                PARAGRAPHS[i % PARAGRAPHS.len()],
                PARAGRAPHS[(i * 7 + 3) % PARAGRAPHS.len()]
            ),
            published_at: (number % 20 != 0).then_some(created_at),
            created_at,
        }
    }
}

const ADJECTIVES: [&str; 12] = [
    "Practical",
    "Quiet",
    "Honest",
    "Small",
    "Fast",
    "Boring",
    "Careful",
    "Modern",
    "Simple",
    "Patient",
    "Curious",
    "Pragmatic",
];

const TOPICS: [&str; 12] = [
    "notes on routing",
    "lessons from SQLite",
    "thoughts on Inertia",
    "a guide to migrations",
    "ideas about caching",
    "notes on testing",
    "lessons from deploys",
    "thoughts on pagination",
    "a guide to sessions",
    "ideas about validation",
    "notes on queues",
    "lessons from refactoring",
];

const ANGLES: [&str; 8] = [
    "for beginners",
    "in production",
    "at scale",
    "on a budget",
    "for small teams",
    "the hard way",
    "revisited",
    "in one afternoon",
];

const EXCERPTS: [&str; 5] = [
    "A short field report from building and shipping a small web application.",
    "What worked, what didn't, and what we would do differently next time.",
    "Plain advice for developers who want fewer surprises in production.",
    "An unhurried look at a topic that usually gets rushed.",
    "Notes written after the bugs were fixed and the coffee went cold.",
];

const PARAGRAPHS: [&str; 7] = [
    "Most of the work happened in small steps. Each change was tested, reviewed and shipped before the next one started, which kept the risk low and the feedback fast.",
    "The database turned out to be the easy part. Clear migrations and a few good indexes did more for performance than any clever caching layer.",
    "Readers rarely notice the framework. They notice when a page is slow, when a link breaks, or when the text is hard to read on a phone.",
    "We kept the admin area separate from the public pages. Editors get a fast single-page app, while readers get plain HTML that search engines understand.",
    "Validation rules live next to the form they protect. When a rule changes, the error message and the test change in the same commit.",
    "Pagination looks trivial until the table has a million rows. Ordering by an indexed column and avoiding needless work keeps every page quick.",
    "Good defaults matter more than options. The fewer decisions a new teammate has to make on day one, the sooner they can ship something useful.",
];
