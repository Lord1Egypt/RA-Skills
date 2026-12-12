# Recipes: the jobs people put on autopilot

Defaults for the recurring jobs Orshot users run most. Start from the recipe that matches, fill the job spec (`job-spec.md`), and change only what the user asks for. The format skill named in each recipe holds the design craft for the run.

| Recipe | Format | Where | Cadence | Topic source | Look | Road |
| --- | --- | --- | --- | --- | --- | --- |
| Daily brand feed | 4:5 post or 5-slide carousel | Instagram, Facebook, Threads | Daily | Ideas from the niche | Same style | Routine |
| Tips carousel series | 5 to 7 slides, 4:5 | Instagram, LinkedIn | 2 to 5 a week | Ideas, or a list | Same style | Routine |
| News or market recap | 4:5 card or 4-slide carousel | X, LinkedIn, Instagram | Weekdays or weekly | News on a subject, or a feed | Same design | Routine |
| From the blog | Carousel plus a 1:1 post | LinkedIn, Instagram | Each new post, or weekly | The blog's RSS feed | Same style | Routine, or a workflow on the feed |
| Product promo | 4:5 post and 9:16 story | Instagram, Facebook | Weekly, or each new product | Product URL or catalog | Same style | Workflow on a Shopify trigger; routine for a weekly pick |
| Seasonal pack | 4:5 post, story | Instagram, Facebook, LinkedIn | Daily in the run-up | A dated list (the 12 days before Christmas, a launch countdown) | Same style | Routine, or a batch scheduled now |
| Listing posts | 4:5 post, carousel | Instagram, Facebook | Each new listing | A sheet, CRM or feed of listings | Same design | Workflow |
| Faceless shorts | 9:16 reel, 15 to 30 s | TikTok, YouTube Shorts, Instagram Reels | Daily | Ideas or a list of hooks | Same style | Routine |

## Daily brand feed

The most common job. One post a day that sounds like the brand and never looks the same twice.

- Format skill: `orshot-social-media-content` (single posts), `orshot-carousel` when the user picks carousels.
- Angles to rotate in the spec: a quick tip, a behind-the-scenes moment, a customer question answered, a myth vs fact, a product in use. Five angles keep a week from repeating.
- Same style: keep the frame (logo spot, margins, label) and change the layout family each run: big type, photo-led, split, list.
- Pictures: the brand kit's photos first. Stock fills the gaps; never the same stock photo twice in a week.

## Tips carousel series

Saves and follows come from a series people recognise.

- Format skill: `orshot-carousel` (hook on slide 1, one idea per slide, CTA last).
- Series device: a number on the cover ("Tip 14") that the run takes from the count of posts so far.
- LinkedIn wants plain, specific hooks; Instagram tolerates a bolder cover. Same idea, two captions.

## News or market recap

A daily card people check for the numbers.

- Format skill: `orshot-social-media-content` (one big number, row tables).
- Same design: the frame never changes, only the numbers and the headline. This is the one recipe where a fixed template wins.
- Facts only from the source the run read. Name the source on the card. If the source cannot be read, save a draft and report; never invent a figure.
- Prices and figures that change during the day: say "as of <time, timezone>" on the card.

## From the blog

Every new article becomes a carousel and a post.

- Format skill: `orshot-carousel`; `orshot-blog-images` for the cover if the blog needs one too.
- Topic source: the RSS feed. The run takes the newest item not yet posted (compare titles with the last 20 posts). Nothing new: skip the run and report "no new article".
- Keep the article's real points. Link it in the caption (LinkedIn) or say "link in bio" (Instagram).

## Product promo

- Format skill: `orshot-ad-creative` for the sizes, `orshot-social-media-content` for the organic post.
- On every new product: an Orshot Workflow with the Shopify trigger, a render step and a social destination. No agent per run.
- A weekly "product of the week" picked and written by the agent: a routine.
- Prices and discounts only from the store or the user. Never a made-up offer.

## Seasonal pack

- Dated topics in the spec ("Dec 13: gift guide under 20, Dec 14: last shipping day, ..."). The run posts the topic for today's date and skips days with none.
- Seven days or fewer: batch it now (design all, schedule each) instead of a routine. The user sees the whole set once.

## Listing posts

- Data-driven, same design: an Orshot Workflow from the listings sheet, CRM or feed, `render` with the photo, price, address and rooms mapped, then a social destination. No routine.
- Run once per listing: gate on a status column and write the post id back (`orshot` skill, recurring automation page).

## Faceless shorts

Most volume, least likely to bring sales. Worth it for reach.

- Format skill: `orshot-video-generator` (beat sheet, captions, sound).
- 15 to 30 seconds: one hook, three beats, a payoff. Keep the caption style and the music bed the same across the series.
- Check the plan's video length limit before scheduling a daily video job.
