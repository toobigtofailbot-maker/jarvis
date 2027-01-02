# Meta Business Discovery: assessment
Read from Meta's developer documentation on 2027-01-01. No account, app or token was created, and no call was made.

## What it can do
[Business Discovery](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-facebook-login/business-discovery) reads another **professional** account by **username** and pages through its published media. [IG Media](https://developers.facebook.com/documentation/instagram-platform/reference/instagram-media) marks `caption`, `permalink`, `shortcode`, `timestamp`, `media_type`, `media_url` and `view_count` as public fields. So with the creator's username, a saved Reel can be found by paging and matching its shortcode. There is no lookup by link.

## Limits
- Professional accounts only; age-gated accounts return nothing.
- `media_url` is omitted for video with licensed or copyrighted audio, and for Reels whose owner turned downloads off. A Reel with no Download button is likely one of these, so this is no way around it.
- The caption field is documented as "Available for Instagram API with Facebook Login only". The page says Business Discovery also works with [Unified Login](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-unified-login) but not whether captions come with it.

## What it needs
- A professional (Business or Creator) Instagram account of the owner's, and a Meta developer app.
- Facebook Login: a linked Facebook Page and the permissions `instagram_basic`, `instagram_manage_insights`, `pages_read_engagement`. Unified Login: no Page, but a business portfolio.
- An app used only for the owner's own business needs no App Review, per Meta's app review table.
- No price is stated on the pages read. Rate limits were not checked.

## Data rules
[Platform Terms](https://developers.facebook.com/terms/) section 3.d: delete Platform Data once it is no longer needed for a legitimate purpose, on Meta's request, or on the user's request. Anything kept from this API would need to be marked as such so it can be deleted.

## Recommendation
Do not set it up yet. It costs an account change and an app, and gains mostly the caption. Run the [pilot](PILOT.md) first; revisit if missing captions are what most often blocks research.
