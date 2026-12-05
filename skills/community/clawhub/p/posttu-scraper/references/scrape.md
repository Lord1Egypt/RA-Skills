# Scraper Reference

This reference guide provides detailed instructions and tool mappings for public social media scraping across multiple platforms without requiring user authentication.

All scraper operations support both **MCP Tool Execution** (e.g. `scrape_tiktok_profile`) and direct **HTTP REST Execution** under `GET` or `POST` `/api/v1/scrape/...` endpoints (e.g. `GET /api/v1/scrape/tiktok/profile?handle=username`).

## Authentication & Base URL for REST
- **Base URL**: `https://posttu.com/api/v1`
- **Headers**: `Authorization: Bearer <POSTTU_API_KEY>`

---

## Available Scraper Tools

### TikTok Scraper

- **`scrape_tiktok_profile`** (`GET /api/v1/scrape/tiktok/profile`): Profile
  - `handle` (string, Optional): TikTok handle. You can pass handle or user_id.
  - `user_id` (string, Optional): TikTok user id.

- **`scrape_tiktok_profile_region`** (`GET /api/v1/scrape/tiktok/profile/region`): Profile Region
  - `handle` (string, Required): TikTok handle

- **`scrape_tiktok_user_audience`** (`GET /api/v1/scrape/tiktok/user/audience`): User's Audience Demographics
  - `handle` (string, Required): TikTok handle

- **`scrape_tiktok_profile_videos`** (`GET /api/v1/scrape/tiktok/profile/videos`): Profile Videos
  - `handle` (string, Required): TikTok handle
  - `user_id` (string, Optional): TikTok user id. Use this for faster responses.
  - `sort_by` (string, Optional): What to sort by
  - `max_cursor` (string, Optional): Cursor to get more videos. Get 'max_cursor' from previous response.
  - `region` (string, Optional): Region (country) for the proxy. Defaults to GB. If a profile should have videos but returns none, try US or another relevant two-letter country code.
  - `trim` (boolean, Optional): Set to true for a trimmed down version of the response

- **`scrape_tiktok_video`** (`GET /api/v1/scrape/tiktok/video`): Video Info
  - `url` (string, Required): TikTok video URL
  - `get_transcript` (boolean, Optional): Get transcript of the video
  - `region` (string, Optional): Region of the proxy. Sometimes you'll need to specify the region if you're not getting a response. Commonly for videos from the Phillipines, in which case you'd use 'PH'. Use 2 letter country codes like US, GB, FR, etc
  - `trim` (boolean, Optional): Set to true to get a trimmed response
  - `download_media` (boolean, Optional): Set to true to download the video/images and get back permanent Supabase URLs.

- **`scrape_tiktok_video_transcript`** (`GET /api/v1/scrape/tiktok/video/transcript`): Transcript
  - `url` (string, Required): TikTok video URL
  - `language` (string, Optional): Language of the transcript. 2 letter language code, ie 'en', 'es', 'fr', 'de', 'it', 'ja', 'ko', 'zh'
  - `use_ai_as_fallback` (string, Optional): Set to 'true' to use AI as a fallback to get the transcript if the transcript is not found. And only if the video is under 2 minutes.

- **`scrape_tiktok_user_live`** (`GET /api/v1/scrape/tiktok/user/live`): Live
  - `handle` (string, Required): TikTok handle

- **`scrape_tiktok_live`** (`GET /api/v1/scrape/tiktok/live`): Live Info
  - `room_id` (string, Required): TikTok live room id. Get this from `/v1/tiktok/user/live` in `liveRoomUserInfo.roomId` or `liveRoom.id` when the user is live.
  - `user_id` (string, Required): TikTok numeric user id for the live owner. Get this from `/v1/tiktok/profile` in `user.id`.

- **`scrape_tiktok_video_comments`** (`GET /api/v1/scrape/tiktok/video/comments`): Comments
  - `url` (string, Required): TikTok video URL
  - `cursor` (number, Optional): Cursor to get more comments. Get 'cursor' from previous response.
  - `trim` (boolean, Optional): Set to true to get a trimmed response

- **`scrape_tiktok_video_comment_replies`** (`GET /api/v1/scrape/tiktok/video/comment/replies`): Comment Replies
  - `comment_id` (string, Required): TikTok comment ID. This is the cid from the comments endpoint.
  - `url` (string, Required): TikTok video URL. This is the url from the comments endpoint.
  - `cursor` (number, Optional): Cursor to get more replies. Get 'cursor' from previous response.

- **`scrape_tiktok_user_following`** (`GET /api/v1/scrape/tiktok/user/following`): Following
  - `handle` (string, Required): TikTok handle
  - `min_time` (number, Optional): Used to paginate. Get 'min_time' from previous response.
  - `trim` (boolean, Optional): Set to true to get a trimmed response

- **`scrape_tiktok_user_followers`** (`GET /api/v1/scrape/tiktok/user/followers`): Followers
  - `handle` (string, Optional): TikTok handle
  - `user_id` (string, Optional): User id. Use this for faster response times.
  - `min_time` (number, Optional): Used to paginate. Get 'min_time' from previous response.
  - `trim` (boolean, Optional): Set to true to get a trimmed response

- **`scrape_tiktok_search_users`** (`GET /api/v1/scrape/tiktok/search/users`): Search Users
  - `query` (string, Required): Search query for users
  - `cursor` (number, Optional): Cursor to get more users. Get 'cursor' from previous response.
  - `trim` (boolean, Optional): Set to true to get a trimmed response

- **`scrape_tiktok_search_suggestions`** (`GET /api/v1/scrape/tiktok/search/suggestions`): Search Suggestions
  - `query` (string, Required): Search query to get suggestions for
  - `region` (string, Optional): Region code for suggestions

- **`scrape_tiktok_search_hashtag`** (`GET /api/v1/scrape/tiktok/search/hashtag`): Search by Hashtag
  - `hashtag` (string, Required): Hashtag to search for (without #)
  - `region` (string, Optional): Region the proxy will be set to. Note: this isn't going to grab you all tiktoks from this region, you're just setting the proxy there.
  - `cursor` (number, Optional): Cursor to get more videos. Get 'cursor' from previous response.
  - `trim` (boolean, Optional): Set to true to get a trimmed response

- **`scrape_tiktok_search_keyword`** (`GET /api/v1/scrape/tiktok/search/keyword`): Search by Keyword
  - `query` (string, Required): Keyword to search for
  - `date_posted` (string, Optional): Time Frame
  - `sort_by` (string, Optional): Sort by
  - `region` (string, Optional): Note, this doesn't filter the tiktoks only in a specfic region, it puts the proxy there. Use it in case you want to scrape posts only available for some country. Use 2 letter country codes like US, GB, FR, etc
  - `cursor` (number, Optional): Cursor to get more videos. Get 'cursor' from previous response.
  - `trim` (boolean, Optional): Set to true to get a trimmed response

- **`scrape_tiktok_search_top`** (`GET /api/v1/scrape/tiktok/search/top`): Top Search
  - `query` (string, Required): Keyword to search for
  - `publish_time` (string, Optional): Time Frame TikTok was posted
  - `sort_by` (string, Optional): Sort by
  - `region` (string, Optional): Note, this doesn't filter the tiktoks only in a specfic region, it puts the proxy there. Use it in case you want to scrape posts only available for some country. Use 2 letter country codes like US, GB, FR, etc
  - `cursor` (number, Optional): Cursor to get more videos. Get 'cursor' from previous response.

- **`scrape_tiktok_creators_popular`** (`GET /api/v1/scrape/tiktok/creators/popular`): Get popular creators
  - `page` (number, Optional): Page number
  - `sortBy` (string, Optional): Sort creators by engagement, follower count, or average views
  - `followerCount` (string, Optional): Filter by follower count range
  - `creatorCountry` (string, Optional): Country code of the creator
  - `audienceCountry` (string, Optional): Country code of the audience/follower

- **`scrape_tiktok_song`** (`GET /api/v1/scrape/tiktok/song`): Get Song Details
  - `clipId` (string, Required): This is a little confusing because this isn't songId like you'd think. It is the clipId. I guess because you can clip different portions of a song 🤷‍♂️

- **`scrape_tiktok_song_videos`** (`GET /api/v1/scrape/tiktok/song/videos`): TikToks using Song
  - `clipId` (string, Optional): This is clipId. Can be found on a url like so: https://www.tiktok.com/music/That%27s-Who-I-Praise-7370375686554782506, where 7370375686554782506 is the clipId
  - `cursor` (number, Optional): The cursor to get the next page of results.

- **`scrape_tiktok_get_trending_feed`** (`GET /api/v1/scrape/tiktok/get-trending-feed`): Trending Feed
  - `region` (string, Required): Where you want the proxy to be. This doesn't mean that you will only see TikToks from this region, you will just see the content that isn't banned in that region.
  - `trim` (boolean, Optional): Set to true to get a trimmed response.


### TikTok Shop Scraper

- **`scrape_tiktok_shop_search`** (`GET /api/v1/scrape/tiktok/shop/search`): Shop Search
  - `query` (string, Required): Term you want to search for
  - `page` (number, Optional): Page number to retrieve
  - `region` (string, Optional): Region to search shop products in. Non-US TikTok Shop regions are not reliable right now and may return limited or inconsistent results. Sorry for the inconvenience.

- **`scrape_tiktok_shop_products`** (`GET /api/v1/scrape/tiktok/shop/products`): Shop Products
  - `url` (string, Required): The TikTok Shop store URL.
  - `cursor` (string, Optional): Cursor parameter from the previous response to retrieve the next page of products. Omit for the first page.
  - `sort_by` (string, Optional): Sort products by best-selling items (`top`) or newest products (`new_releases`). Defaults to `top`.
  - `region` (string, Optional): Region to get shop products from. Defaults to US if not provided. Non-US regions are not reliable right now and may return `not_found` or limited catalog data even when the shop appears in search. Sorry for the inconvenience.

- **`scrape_tiktok_shop_tiktok_product`** (`GET /api/v1/scrape/tiktok/product`): Product Details
  - `url` (string, Required): The URL of the product to get details for.
  - `region` (string, Optional): Region for the product details request. US is the reliable region right now; non-US regions should not be considered reliable and may return `bad_request` or missing product data. Sorry for the inconvenience.

- **`scrape_tiktok_shop_product_reviews`** (`GET /api/v1/scrape/tiktok/shop/product/reviews`): Product Reviews
  - `url` (string, Optional): The URL of the product (required if product_id is not provided)
  - `product_id` (string, Optional): The ID of the product (required if url is not provided)
  - `region` (string, Optional): The region of the product. US is the reliable region right now; non-US regions should not be considered reliable and may return limited or inconsistent review data. Sorry for the inconvenience.
  - `page` (number, Optional): The page number of the reviews

- **`scrape_tiktok_shop_tiktok_user_showcase`** (`GET /api/v1/scrape/tiktok/user/showcase`): User Showcase
  - `handle` (string, Required): The handle of the user
  - `region` (string, Optional): Region to put the proxy in. Non-US TikTok Shop regions are not reliable right now and may return limited or inconsistent showcase data. Sorry for the inconvenience.
  - `cursor` (string, Optional): The cursor to the next page of products


### Instagram Scraper

- **`scrape_instagram_profile`** (`GET /api/v1/scrape/instagram/profile`): Profile
  - `handle` (string, Required): Instagram handle
  - `trim` (boolean, Optional): Set to true to get a trimmed response

- **`scrape_instagram_basic_profile`** (`GET /api/v1/scrape/instagram/basic-profile`): Basic Profile
  - `userId` (string, Optional): Instagram user id

- **`scrape_instagram_user_posts`** (`GET /api/v1/scrape/instagram/user/posts`): Posts
  - `handle` (string, Required): Instagram handle
  - `next_max_id` (string, Optional): Cursor to get next page of results.
  - `trim` (boolean, Optional): Set to true to get a trimmed response

- **`scrape_instagram_user_reels`** (`GET /api/v1/scrape/instagram/user/reels`): Reels
  - `user_id` (string, Optional): Instagram user id. Use this for faster response times.
  - `handle` (string, Optional): Instagram handle. Use user_id for faster response times.
  - `max_id` (string, Optional): Max id to get more reels. Get 'max_id' from previous response.
  - `trim` (boolean, Optional): Set to true for a trimmed down version of the response

- **`scrape_instagram_post`** (`GET /api/v1/scrape/instagram/post`): Post/Reel Info
  - `url` (string, Required): Instagram post or reel URL
  - `region` (string, Optional): 2 letter country code to set the proxy in
  - `trim` (boolean, Optional): Set to true to get a trimmed response
  - `download_media` (boolean, Optional): Set to true to download the video/images and get back permanent Supabase URLs.

- **`scrape_instagram_media_transcript`** (`GET /api/v1/scrape/instagram/media/transcript`): Transcript
  - `url` (string, Required): Instagram post or reel URL

- **`scrape_instagram_search_hashtag`** (`GET /api/v1/scrape/instagram/search/hashtag`): Search Hashtag Posts
  - `hashtag` (string, Required): The hashtag to search for. Include or omit the #.
  - `date_posted` (string, Optional): Only return Google-indexed posts found in this relative window.
  - `media_type` (string, Optional): Use all to search public posts and reels, or reels to only return reels. Defaults to all.
  - `cursor` (string, Optional): The cursor returned by the previous response. In this version, it is the next Google results page number.

- **`scrape_instagram_search_profiles`** (`GET /api/v1/scrape/instagram/search/profiles`): Search Instagram Profiles
  - `query` (string, Required): Bio or caption keyword/phrase to search for.
  - `cursor` (string, Optional): The cursor returned by the previous response. In this version, it is the next Google results page number.

- **`scrape_instagram_reels_search`** (`GET /api/v1/scrape/instagram/reels/search`): Search Reels
  - `query` (string, Required): The keyword to search for
  - `date_posted` (string, Optional): Date posted
  - `page` (number, Optional): The page number to return.

- **`scrape_instagram_audio_reels`** (`GET /api/v1/scrape/instagram/audio/reels`): Get Reels By Audio Id
  - `audio_id` (string, Required): The audio id from the Instagram audio page URL.
  - `cursor` (string, Optional): Pagination cursor returned by Instagram from the previous response.

- **`scrape_instagram_reels_trending`** (`GET /api/v1/scrape/instagram/reels/trending`): Trending Reels
- **`scrape_instagram_post_comments`** (`GET /api/v1/scrape/instagram/post/comments`): Comments
  - `url` (string, Required): The URL of the post or reel to get comments from
  - `cursor` (string, Optional): The cursor to get more comments. Get 'cursor' from previous response.

- **`scrape_instagram_user_highlights`** (`GET /api/v1/scrape/instagram/user/highlights`): Story Highlights
  - `user_id` (string, Optional): Instagram user id. Use for faster response times.
  - `handle` (string, Optional): Instagram handle. Use user_id for faster response times.

- **`scrape_instagram_user_highlight_detail`** (`GET /api/v1/scrape/instagram/user/highlight/detail`): Highlights Details
  - `id` (string, Optional): The ID of the highlight to get details for

- **`scrape_instagram_user_embed`** (`GET /api/v1/scrape/instagram/user/embed`): Embed HTML
  - `handle` (string, Required): Instagram handle


### YouTube Scraper

- **`scrape_youtube_channel`** (`GET /api/v1/scrape/youtube/channel`): Channel Details
  - `channelId` (string, Optional): YouTube channel ID. Can pass a channelId, handle or url
  - `handle` (string, Optional): YouTube channel handle. Can pass a channelId, handle or url
  - `url` (string, Optional): YouTube channel URL. Can pass a channelId, handle or url

- **`scrape_youtube_channel_videos`** (`GET /api/v1/scrape/youtube/channel-videos`): Channel Videos
  - `channelId` (string, Optional): YouTube channel ID
  - `handle` (string, Optional): YouTube channel handle
  - `sort` (string, Optional): Sort by latest or popular
  - `continuationToken` (string, Optional): Continuation token to get more videos. Get 'continuationToken' from previous response.
  - `is_paid_promotions` (string, Optional): Set to 'true' to search YouTube's public paid product placement / sponsorship / endorsement search surface. This returns normal YouTube videos where the creator declared paid promotion. Cannot be combined with filter, uploadDate, sortBy, type, duration, or includeExtras.
  - `includeExtras` (string, Optional): This will get you the like + comment count and the description. To get the full details of the video, use the /v1/youtube/video endpoint. Honestly, if you use this param, the error rate is higher. We might deprecate this param in the future.

- **`scrape_youtube_channel_playlists`** (`GET /api/v1/scrape/youtube/channel/playlists`): Channel Playlists
  - `channelId` (string, Optional): YouTube channel ID
  - `handle` (string, Optional): YouTube channel handle
  - `continuationToken` (string, Optional): Continuation token to get more playlists. Get 'continuationToken' from previous response.

- **`scrape_youtube_channel_lives`** (`GET /api/v1/scrape/youtube/channel/lives`): Channel Lives
  - `channelId` (string, Optional): YouTube channel ID
  - `handle` (string, Optional): YouTube channel handle
  - `continuationToken` (string, Optional): Continuation token to get more lives. Get 'continuationToken' from previous response.

- **`scrape_youtube_channel_community_posts`** (`GET /api/v1/scrape/youtube/channel/community-posts`): Channel Community Posts
  - `channelId` (string, Optional): YouTube channel ID
  - `handle` (string, Optional): YouTube channel handle
  - `continuationToken` (string, Optional): Continuation token to get more community posts. Get 'continuationToken' from previous response.

- **`scrape_youtube_channel_shorts`** (`GET /api/v1/scrape/youtube/channel/shorts`): Channel Shorts
  - `handle` (string, Optional): Can pass channelId or handle
  - `channelId` (string, Optional): Can pass channelId or handle
  - `sort` (string, Optional): Sort by newest or popular
  - `continuationToken` (string, Optional): Continuation token to get more videos. Get 'continuationToken' from previous response.

- **`scrape_youtube_video`** (`GET /api/v1/scrape/youtube/video`): Video/Short Details
  - `url` (string, Required): YouTube video or short URL
  - `language` (string, Optional): Preferred response language (mapped to Accept-Language header; not guaranteed due to YouTube localization behavior). 2 letter language code, ie 'en', 'es', 'fr' etc.

- **`scrape_youtube_video_transcript`** (`GET /api/v1/scrape/youtube/video/transcript`): Transcript
  - `url` (string, Required): YouTube video or short URL
  - `language` (string, Optional): 2 letter language code, ie 'en', 'es', 'fr' etc. If the transcript is not available in the language you specify, the transcript will be null.

- **`scrape_youtube_video_sponsors`** (`GET /api/v1/scrape/youtube/video/sponsors`): Video Sponsors
  - `url` (string, Required): YouTube video or short URL
  - `language` (string, Optional): 2 letter language code used for transcript lookup, ie 'en', 'es', 'fr' etc.

- **`scrape_youtube_search`** (`GET /api/v1/scrape/youtube/search`): Search
  - `query` (string, Required): Search query
  - `uploadDate` (string, Optional): Upload date
  - `sortBy` (string, Optional): Sort by
  - `type` (string, Optional): Type of content to search for
  - `duration` (string, Optional): Duration of the video. Only applies to videos (not shorts).
  - `region` (string, Optional): 2 letter country code of the country to put the proxy in.
  - `continuationToken` (string, Optional): Continuation token to get more videos. Get 'continuationToken' from previous response.
  - `includeExtras` (string, Optional): This will get you the like + comment count and the description. To get the full details of the video, use the /v1/youtube/video endpoint. *This will slow down the response slightly.*

- **`scrape_youtube_search_hashtag`** (`GET /api/v1/scrape/youtube/search/hashtag`): Search by Hashtag
  - `hashtag` (string, Required): Hashtag to search for
  - `continuationToken` (string, Optional): Continuation token to get more videos. Get 'continuationToken' from previous response.
  - `type` (string, Optional): Search for all types of content or only shorts

- **`scrape_youtube_video_comments`** (`GET /api/v1/scrape/youtube/video/comments`): Comments
  - `url` (string, Required): YouTube video URL
  - `continuationToken` (string, Optional): Continuation token to get more comments. Get 'continuationToken' from previous response.
  - `order` (string, Optional): Order of comments

- **`scrape_youtube_video_comment_replies`** (`GET /api/v1/scrape/youtube/video/comment/replies`): Comment Replies
  - `continuationToken` (string, Required): Continuation token for the comment replies. Use 'repliesContinuationToken' from the Comments endpoint, or 'continuationToken' from a previous replies response to paginate.

- **`scrape_youtube_shorts_trending`** (`GET /api/v1/scrape/youtube/shorts/trending`): Trending Shorts
- **`scrape_youtube_playlist`** (`GET /api/v1/scrape/youtube/playlist`): Playlist
  - `playlist_id` (string, Required): The ID of the YouTube playlist. In the YouTube URL it will be the 'list' parameter.

- **`scrape_youtube_community_post`** (`GET /api/v1/scrape/youtube/community-post`): Community Post Details
  - `url` (string, Required): The URL of the YouTube community post to get


### Rumble Scraper

- **`scrape_rumble_search`** (`GET /api/v1/scrape/rumble/search`): Search
  - `query` (string, Required): Search query.
  - `cursor` (string, Optional): Cursor from the previous response. This is the next page number, like 2 or 3.

- **`scrape_rumble_channel_videos`** (`GET /api/v1/scrape/rumble/channel/videos`): Channel Videos
  - `handle` (string, Optional): Rumble channel handle. If you'd prefer to use the URL instead, use the url parameter.
  - `url` (string, Optional): Rumble channel URL. If you'd prefer to use the handle instead, use the handle parameter.
  - `cursor` (string, Optional): Cursor from the previous response. This is the next page number, like 2 or 3.

- **`scrape_rumble_video`** (`GET /api/v1/scrape/rumble/video`): Video
  - `url` (string, Required): Rumble video URL.

- **`scrape_rumble_video_transcript`** (`GET /api/v1/scrape/rumble/video/transcript`): Transcript
  - `url` (string, Required): Rumble video URL.

- **`scrape_rumble_video_comments`** (`GET /api/v1/scrape/rumble/video/comments`): Comments
  - `url` (string, Required): Rumble video URL.


### LinkedIn Scraper

- **`scrape_linkedin_profile`** (`GET /api/v1/scrape/linkedin/profile`): Person's Profile
  - `url` (string, Required): The URL of the LinkedIn profile to get

- **`scrape_linkedin_company`** (`GET /api/v1/scrape/linkedin/company`): Company Page
  - `url` (string, Required): The URL of the LinkedIn company page to get

- **`scrape_linkedin_company_posts`** (`GET /api/v1/scrape/linkedin/company/posts`): Company Posts
  - `url` (string, Required): The URL of the LinkedIn company page to get
  - `page` (number, Optional): The page number to get

- **`scrape_linkedin_search_posts`** (`GET /api/v1/scrape/linkedin/search/posts`): Search Posts
  - `query` (string, Required): Keyword or phrase to search for in public LinkedIn posts
  - `date_posted` (string, Optional): Date posted filter based on Google-indexed results
  - `cursor` (string, Optional): The cursor returned from the previous response

- **`scrape_linkedin_post`** (`GET /api/v1/scrape/linkedin/post`): Post
  - `url` (string, Required): The URL of the LinkedIn post to get

- **`scrape_linkedin_post_transcript`** (`GET /api/v1/scrape/linkedin/post/transcript`): Post Transcript
  - `url` (string, Required): The URL of the LinkedIn post to get the transcript from


### Facebook Scraper

- **`scrape_facebook_profile`** (`GET /api/v1/scrape/facebook/profile`): Profile
  - `url` (string, Required): Facebook profile URL
  - `get_business_hours` (string, Optional): Get the business's hours

- **`scrape_facebook_profile_reels`** (`GET /api/v1/scrape/facebook/profile/reels`): Profile Reels
  - `url` (string, Required): Facebook page URL
  - `next_page_id` (string, Optional): To paginate through to the next page
  - `cursor` (string, Optional): To paginate through to the next page

- **`scrape_facebook_profile_photos`** (`GET /api/v1/scrape/facebook/profile/photos`): Profile Photos
  - `url` (string, Required): Facebook page URL
  - `next_page_id` (string, Optional): To paginate through to the next page
  - `cursor` (string, Optional): To paginate through to the next page

- **`scrape_facebook_profile_posts`** (`GET /api/v1/scrape/facebook/profile/posts`): Profile Posts
  - `url` (string, Optional): Facebook profile URL
  - `pageId` (string, Optional): Facebook profile page id
  - `cursor` (string, Optional): To paginate through the posts

- **`scrape_facebook_profile_events`** (`GET /api/v1/scrape/facebook/profile/events`): Profile Events
  - `url` (string, Required): The URL of the public Facebook page
  - `cursor` (string, Optional): The cursor to paginate to get more events

- **`scrape_facebook_post`** (`GET /api/v1/scrape/facebook/post`): Post
  - `url` (string, Required): The URL of the post to get

- **`scrape_facebook_post_transcript`** (`GET /api/v1/scrape/facebook/post/transcript`): Transcript
  - `url` (string, Required): Facebook post URL

- **`scrape_facebook_post_comments`** (`GET /api/v1/scrape/facebook/post/comments`): Comments
  - `url` (string, Optional): Facebook post URL (or reel URL)
  - `feedback_id` (string, Optional): Using feedback_id (instead of url) will *really* speed up the request. You can get the feedback_id when you make a request to /v1/facebook/post.
  - `cursor` (string, Optional): Cursor to get more comments. Get 'cursor' from previous response.

- **`scrape_facebook_post_comment_replies`** (`GET /api/v1/scrape/facebook/post/comment/replies`): Comment Replies
  - `feedback_id` (string, Required): The *feedback_id* of the comment. Be careful, this is not the comment id. You can get the feedback_id from the /v1/facebook/post/comments endpoint.
  - `expansion_token` (string, Required): The expansion_token of the comment. You can get the expansion_token from the /v1/facebook/post/comments endpoint.
  - `cursor` (string, Optional): The cursor to paginate to the next page

- **`scrape_facebook_group_posts`** (`GET /api/v1/scrape/facebook/group/posts`): Facebook Group Posts
  - `url` (string, Optional): The URL of the group
  - `group_id` (string, Optional): The ID of the group
  - `sort_by` (string, Optional): How to sort the posts
  - `cursor` (string, Optional): The cursor to paginate to the next page


### GitHub Scraper

- **`scrape_github_user`** (`GET /api/v1/scrape/github/user`): User
  - `handle` (string, Optional): GitHub username/handle of the user you want the details for
  - `url` (string, Optional): GitHub user URL, e.g. https://github.com/torvalds.

- **`scrape_github_user_repositories`** (`GET /api/v1/scrape/github/user/repositories`): Repositories
  - `handle` (string, Optional): GitHub username/handle of the user you want the repositories for
  - `url` (string, Optional): GitHub user URL, e.g. https://github.com/kentcdodds.
  - `type` (string, Optional): Repository type. Defaults to owner. GitHub also supports all and member.
  - `sort` (string, Optional): Sort by created, updated, pushed, or full_name. Defaults to updated.
  - `direction` (string, Optional): Sort direction: ascending or descending.
  - `cursor` (number, Optional): Cursor from the previous response. Defaults to 1.

- **`scrape_github_user_pull_requests`** (`GET /api/v1/scrape/github/user/pull-requests`): Pull Requests
  - `handle` (string, Required): GitHub username/handle of the user you want pull requests for
  - `since` (string, Optional): Only return pull requests created on or after this date. Use YYYY-MM-DD.
  - `until` (string, Optional): Only return pull requests created on or before this date. Use YYYY-MM-DD.
  - `cursor` (number, Optional): Cursor from the previous response. Defaults to 1.

- **`scrape_github_user_activity`** (`GET /api/v1/scrape/github/user/activity`): Activity
  - `handle` (string, Optional): GitHub handle
  - `url` (string, Optional): GitHub user URL, e.g. https://github.com/kentcdodds.
  - `year` (number, Optional): When provided, returns profile contribution activity for that year. Defaults to the current year.
  - `cursor` (number, Optional): Cursor from the previous response. Pages backward by month through the selected year.

- **`scrape_github_user_followers`** (`GET /api/v1/scrape/github/user/followers`): Followers
  - `handle` (string, Optional): GitHub username/handle of the user you want the followers for
  - `url` (string, Optional): GitHub user URL, e.g. https://github.com/torvalds.
  - `cursor` (number, Optional): Cursor from the previous response. Defaults to 1.

- **`scrape_github_user_following`** (`GET /api/v1/scrape/github/user/following`): Following
  - `handle` (string, Optional): GitHub handle
  - `url` (string, Optional): GitHub profile URL
  - `cursor` (number, Optional): Cursor from the previous response. Defaults to 1.

- **`scrape_github_user_contributions`** (`GET /api/v1/scrape/github/user/contributions`): Contributions
  - `handle` (string, Optional): GitHub handle
  - `url` (string, Optional): GitHub profile URL
  - `year` (number, Optional): Contribution graph year. Defaults to the current year.

- **`scrape_github_repository`** (`GET /api/v1/scrape/github/repository`): Repository
  - `url` (string, Required): GitHub repository URL

- **`scrape_github_trending_repositories`** (`GET /api/v1/scrape/github/trending/repositories`): Trending Repositories
  - `language` (string, Optional): Optional coding language, e.g. javascript, python, or go.
  - `since` (string, Optional): Trending range: daily, weekly, or monthly. Defaults to daily.
  - `spoken_language_code` (string, Optional): Optional spoken language code filter, e.g. en.

- **`scrape_github_trending_developers`** (`GET /api/v1/scrape/github/trending/developers`): Trending Developers
  - `language` (string, Optional): Optional trending coding language, e.g. javascript, python, or go.
  - `since` (string, Optional): Trending range: daily, weekly, or monthly. Defaults to daily.


### Facebook Marketplace Scraper

- **`scrape_facebook_marketplace_location_search`** (`GET /api/v1/scrape/facebook/marketplace/location/search`): Marketplace Location Search
  - `query` (string, Required): Location search query

- **`scrape_facebook_marketplace_search`** (`GET /api/v1/scrape/facebook/marketplace/search`): Marketplace Search
  - `query` (string, Required): Search keyword
  - `lat` (number, Required): Latitude for the search location
  - `lng` (number, Required): Longitude for the search location
  - `radius_km` (number, Optional): Search radius in kilometers
  - `min_price` (number, Optional): Minimum listing price
  - `max_price` (number, Optional): Maximum listing price
  - `count` (number, Optional): Number of listings to return
  - `sort_by` (string, Optional): Sort order
  - `delivery_method` (string, Optional): Delivery filter
  - `condition` (string, Optional): Condition filter
  - `date_listed` (string, Optional): Date listed filter
  - `availability` (string, Optional): Availability filter
  - `cursor` (string, Optional): Opaque pagination cursor returned from the previous response. Pass it back as-is.

- **`scrape_facebook_marketplace_item`** (`GET /api/v1/scrape/facebook/marketplace/item`): Marketplace Item
  - `id` (string, Optional): Facebook Marketplace item id
  - `url` (string, Optional): Facebook Marketplace item URL


### Facebook Events Scraper

- **`scrape_facebook_events_search`** (`GET /api/v1/scrape/facebook/events/search`): Search Events
  - `query` (string, Required): The query to search for
  - `cursor` (string, Optional): The cursor to paginate to the next page

- **`scrape_facebook_events_`** (`GET /api/v1/scrape/facebook/events`): Events
  - `url` (string, Required): The URL of the city's Facebook Events page
  - `time` (string, Optional): The time frame to search for. Defaults to all time
  - `cursor` (string, Optional): The cursor to paginate to the next page

- **`scrape_facebook_events_facebook_event_details`** (`GET /api/v1/scrape/facebook/event/details`): Event Details
  - `id` (string, Optional): The ID of the event
  - `url` (string, Optional): The URL of the event


### Facebook Ad Library Scraper

- **`scrape_facebook_ad_library_facebook_adLibrary_ad`** (`GET /api/v1/scrape/facebook/adLibrary/ad`): Ad Details
  - `id` (string, Optional): Facebook Ad Id
  - `url` (string, Optional): Facebook Ad URL
  - `trim` (boolean, Optional): Set to true for a trimmed down version of the response

- **`scrape_facebook_ad_library_facebook_adLibrary_ad_transcript`** (`GET /api/v1/scrape/facebook/adLibrary/ad/transcript`): Ad Transcript
  - `id` (string, Optional): Facebook Ad Id
  - `url` (string, Optional): Facebook Ad URL

- **`scrape_facebook_ad_library_facebook_adLibrary_search_ads`** (`GET /api/v1/scrape/facebook/adLibrary/search/ads`): Search
  - `query` (string, Required): Keyword to search for
  - `sort_by` (string, Optional): Sort by impressions (high to low), or Most Recent (relevancy_monthly_grouped). Defaults to impressions.
  - `search_type` (string, Optional): If you want to search by exact phrase or not
  - `ad_type` (string, Optional): Search for all ads or only political and issue ads
  - `country` (string, Optional): This can only be one country. It has to be the 2 letter code for the country. It defaults to ALL.
  - `status` (string, Optional): Status of the ad. Defaults to ACTIVE.
  - `media_type` (string, Optional): Media type of the ad. Defaults to ALL. Meme just means the ad has text and an image. No clue why they call it meme.
  - `start_date` (string, Optional): Impressions start date. Needs to be in YYYY-MM-DD format.
  - `end_date` (string, Optional): Impressions end date. Needs to be in YYYY-MM-DD format.
  - `cursor` (string, Optional): Cursor to paginate through results
  - `trim` (boolean, Optional): Set to true for a trimmed down version of the response

- **`scrape_facebook_ad_library_facebook_adLibrary_company_ads`** (`GET /api/v1/scrape/facebook/adLibrary/company/ads`): Company Ads
  - `pageId` (string, Optional): The companies ad library page id. You can get this with my Search For Companies Endpoint. Can either use this or companyName
  - `companyName` (string, Optional): The name of the company. Can either use this or pageId
  - `country` (string, Optional): This can only be one country. It has to be the 2 letter code for the country. It defaults to ALL.
  - `status` (string, Optional): Status of the ad. Defaults to ACTIVE.
  - `media_type` (string, Optional): Media type of the ad. Defaults to ALL. Meme refers to ads with image and text. Not sure why they call it meme.
  - `language` (string, Optional): Language to filter ads on. Needs to be 2 letter language code, ie EN, ES, FR, etc
  - `sort_by` (string, Optional): Sort by impressions (high to low), or Most Recent (relevancy_monthly_grouped). Defaults to impressions.
  - `start_date` (string, Optional): Start date to search for. Format: YYYY-MM-DD
  - `end_date` (string, Optional): End date to search for. Format: YYYY-MM-DD
  - `cursor` (string, Optional): Cursor to paginate through results
  - `trim` (boolean, Optional): Set to true for a trimmed down version of the response

- **`scrape_facebook_ad_library_facebook_adLibrary_search_companies`** (`GET /api/v1/scrape/facebook/adLibrary/search/companies`): Search for Companies
  - `query` (string, Required): Keyword to search for


### TikTok Ad Library Scraper

- **`scrape_tiktok_ad_library_search`** (`GET /api/v1/scrape/tiktok/ad-library/search`): Ad Library Search
  - `region` (string, Optional): Country code. Defaults to US.
  - `period` (string, Optional): Time window for Top Ads.
  - `query` (string, Optional): Optional keyword to search ad titles/content.
  - `advertiser_name` (string, Optional): Search the public TikTok Ads Library by advertiser name. When this is passed, the endpoint uses library.tiktok.com/ads instead of Creative Center Top Ads.
  - `order_by` (string, Optional): Sort metric. Defaults to for_you.
  - `industry` (string, Optional): Industry filter.
  - `objective` (string, Optional): Campaign objective filter.
  - `duration` (string, Optional): Video duration filter.
  - `likes` (string, Optional): Likes percentile filter.
  - `ad_format` (string, Optional): Ad format filter.
  - `ad_language` (string, Optional): Ad language filter.
  - `cursor` (number, Optional): Page number to fetch. Use the cursor returned from the previous response, like 3 for page 3.

- **`scrape_tiktok_ad_library_ad`** (`GET /api/v1/scrape/tiktok/ad-library/ad`): Ad Library Ad
  - `ad_id` (string, Required): Creative Center Top Ads material ID or URL, or a public Ads Library ad ID or library.tiktok.com detail URL.


### Google Ad Library Scraper

- **`scrape_google_ad_library_google_company_ads`** (`GET /api/v1/scrape/google/company/ads`): Company Ads
  - `domain` (string, Optional): The domain of the company
  - `advertiser_id` (string, Optional): The advertiser id of the company
  - `topic` (string, Optional): The topic to search for. If you search for 'political', you will also need to pass a 'region', like 'US' or 'AU'
  - `region` (string, Optional): The region to search for. Defaults to anywhere
  - `start_date` (string, Optional): Start date to search for. Format: YYYY-MM-DD
  - `end_date` (string, Optional): End date to search for. Format: YYYY-MM-DD
  - `platform` (string, Optional): Platform to search for.
  - `format` (string, Optional): Ad format to search for.
  - `get_ad_details` (string, Optional): Set to true to get the ad details.
  - `cursor` (string, Optional): Cursor to paginate through results

- **`scrape_google_ad_library_google_ad`** (`GET /api/v1/scrape/google/ad`): Ad Details
  - `url` (string, Required): The url of the ad

- **`scrape_google_ad_library_google_adLibrary_advertisers_search`** (`GET /api/v1/scrape/google/adLibrary/advertisers/search`): Advertiser Search
  - `query` (string, Required): The query to search for
  - `region` (string, Optional): 2-letter country code to search in. Defaults to US when omitted.


### LinkedIn Ad Library Scraper

- **`scrape_linkedin_ad_library_linkedin_ads_search`** (`GET /api/v1/scrape/linkedin/ads/search`): Search Ads
  - `company` (string, Optional): The company name to search for. 'Microsoft' for example
  - `keyword` (string, Optional): The keyword to search for
  - `companyId` (string, Optional): The company id to search for
  - `countries` (string, Optional): Comma separated list of countries. Example: US,CA,MX
  - `startDate` (string, Optional): Start date to search for. Format: YYYY-MM-DD
  - `endDate` (string, Optional): End date to search for. Format: YYYY-MM-DD
  - `paginationToken` (string, Optional): Pagination token to paginate through results

- **`scrape_linkedin_ad_library_linkedin_ad`** (`GET /api/v1/scrape/linkedin/ad`): Ad Details
  - `url` (string, Required): The url of the ad


### Twitter Scraper

- **`scrape_twitter_profile`** (`GET /api/v1/scrape/twitter/profile`): Profile
  - `handle` (string, Required): Twitter handle

- **`scrape_twitter_user_tweets`** (`GET /api/v1/scrape/twitter/user-tweets`): User Tweets
  - `handle` (string, Required): Twitter handle
  - `trim` (boolean, Optional): Set to true for a trimmed down version of the response

- **`scrape_twitter_tweet`** (`GET /api/v1/scrape/twitter/tweet`): Tweet Details
  - `url` (string, Required): Tweet URL
  - `trim` (boolean, Optional): Set to true for a trimmed down version of the response

- **`scrape_twitter_tweet_transcript`** (`GET /api/v1/scrape/twitter/tweet/transcript`): Transcript
  - `url` (string, Required): Tweet URL

- **`scrape_twitter_community`** (`GET /api/v1/scrape/twitter/community`): Community
  - `url` (string, Required): Community URL

- **`scrape_twitter_community_tweets`** (`GET /api/v1/scrape/twitter/community/tweets`): Community Tweets
  - `url` (string, Required): Community URL


### Reddit Scraper

- **`scrape_reddit_subreddit_details`** (`GET /api/v1/scrape/reddit/subreddit/details`): Subreddit Details
  - `subreddit` (string, Optional): Subreddit name. MUST be case sensitive. So 'AskReddit' not 'askreddit'.
  - `url` (string, Optional): Subreddit URL

- **`scrape_reddit_subreddit`** (`GET /api/v1/scrape/reddit/subreddit`): Subreddit Posts
  - `subreddit` (string, Required): Subreddit name
  - `timeframe` (string, Optional): Timeframe to get posts from
  - `sort` (string, Optional): Sort order
  - `after` (string, Optional): After to get more posts. Get 'after' from previous response.
  - `trim` (boolean, Optional): Set to true for a trimmed down version of the response

- **`scrape_reddit_subreddit_search`** (`GET /api/v1/scrape/reddit/subreddit/search`): Subreddit Search
  - `subreddit` (string, Required): Subreddit name (e.g. 'Fitness', not 'r/Fitness' or a full URL)
  - `query` (string, Optional): Search query to find matching content
  - `sort` (string, Optional): Sort order. For posts/media: relevance, hot, top, new, comments. For comments: relevance, top, new
  - `timeframe` (string, Optional): Timeframe to filter results
  - `cursor` (string, Optional): Cursor to get more results. Get 'cursor' from previous response.

- **`scrape_reddit_post_comments`** (`GET /api/v1/scrape/reddit/post/comments`): Post Comments
  - `url` (string, Required): Reddit post URL
  - `cursor` (string, Optional): Cursor to get more comments, or replies.
  - `trim` (boolean, Optional): Set to true for a trimmed down version of the response

- **`scrape_reddit_post_transcript`** (`GET /api/v1/scrape/reddit/post/transcript`): Post Transcript
  - `url` (string, Required): Reddit post URL or direct v.redd.it video URL
  - `language` (string, Optional): 2 letter language code. Defaults to en.

- **`scrape_reddit_search`** (`GET /api/v1/scrape/reddit/search`): Search
  - `query` (string, Required): Search query
  - `sort` (string, Optional): Sort by
  - `timeframe` (string, Optional): Timeframe
  - `after` (string, Optional): Used to paginate to next page
  - `trim` (boolean, Optional): Set to true for a trimmed down version of the response


### Truth Social Scraper

- **`scrape_truth_social_truthsocial_profile`** (`GET /api/v1/scrape/truthsocial/profile`): Profile
  - `handle` (string, Required): Truth Social username

- **`scrape_truth_social_truthsocial_user_posts`** (`GET /api/v1/scrape/truthsocial/user/posts`): User Posts
  - `handle` (string, Optional): Truth Social username
  - `user_id` (string, Optional): Truth Social user id. Use this for faster response times. Trumps is 107780257626128497. It is the 'id' field in the profile endpoint.
  - `next_max_id` (string, Optional): Used to paginate to next page
  - `trim` (boolean, Optional): Set to true for a trimmed down version of the response

- **`scrape_truth_social_truthsocial_post`** (`GET /api/v1/scrape/truthsocial/post`): Post
  - `url` (string, Required): Truth Social post URL


### Threads Scraper

- **`scrape_threads_profile`** (`GET /api/v1/scrape/threads/profile`): Profile
  - `handle` (string, Required): Threads username

- **`scrape_threads_user_posts`** (`GET /api/v1/scrape/threads/user/posts`): Posts
  - `handle` (string, Required): Threads username
  - `trim` (boolean, Optional): Set to true for a trimmed down version of the response

- **`scrape_threads_post`** (`GET /api/v1/scrape/threads/post`): Post
  - `url` (string, Required): The URL of the post to get
  - `trim` (boolean, Optional): Set to true for a trimmed down version of the response

- **`scrape_threads_search`** (`GET /api/v1/scrape/threads/search`): Search by Keyword
  - `query` (string, Required): Keyword to search for
  - `start_date` (string, Optional): Start date to search for
  - `end_date` (string, Optional): End date to search for
  - `trim` (boolean, Optional): Set to true for a trimmed down version of the response

- **`scrape_threads_search_users`** (`GET /api/v1/scrape/threads/search/users`): Search Users
  - `query` (string, Required): Username to search for


### Bluesky Scraper

- **`scrape_bluesky_profile`** (`GET /api/v1/scrape/bluesky/profile`): Profile
  - `handle` (string, Required): Bluesky handle

- **`scrape_bluesky_user_posts`** (`GET /api/v1/scrape/bluesky/user/posts`): Posts
  - `handle` (string, Optional): Bluesky handle
  - `user_id` (string, Optional): Bluesky 'did'. (For some reason Bluesky calls their user ids, 'did' for whatever reason)

- **`scrape_bluesky_post`** (`GET /api/v1/scrape/bluesky/post`): Post
  - `url` (string, Required): Bluesky post URL


### Pinterest Scraper

- **`scrape_pinterest_search`** (`GET /api/v1/scrape/pinterest/search`): Search
  - `query` (string, Required): Search query
  - `cursor` (string, Optional): Cursor
  - `trim` (boolean, Optional): Set to true for a trimmed down version of the response

- **`scrape_pinterest_pin`** (`GET /api/v1/scrape/pinterest/pin`): Pin
  - `url` (string, Required): Pinterest pin URL
  - `trim` (boolean, Optional): Set to true for a trimmed down version of the response

- **`scrape_pinterest_user_boards`** (`GET /api/v1/scrape/pinterest/user/boards`): User Boards
  - `handle` (string, Required): The username of the user to get boards for. (e.g. broadstbullycom from https://www.pinterest.com/broadstbullycom/)
  - `trim` (boolean, Optional): Set to true for a trimmed down version of the response

- **`scrape_pinterest_board`** (`GET /api/v1/scrape/pinterest/board`): Board
  - `url` (string, Required): The URL of the board to get
  - `cursor` (string, Optional): The cursor to get the next page of results
  - `trim` (boolean, Optional): Set to true for a trimmed down version of the response


### Google Scraper

- **`scrape_google_search`** (`GET /api/v1/scrape/google/search`): Search
  - `query` (string, Required): Search query
  - `region` (string, Optional): 2 letter country code, ie US, UK, CA, etc This will show results from that country
  - `date_posted` (string, Optional): Date posted
  - `page` (number, Optional): Page number to retrieve


### Twitch Scraper

- **`scrape_twitch_profile`** (`GET /api/v1/scrape/twitch/profile`): Profile
  - `handle` (string, Required): Twitch handle

- **`scrape_twitch_user_videos`** (`GET /api/v1/scrape/twitch/user/videos`): User Videos
  - `handle` (string, Required): Twitch handle
  - `filter_by` (string, Optional): Filter by
  - `sort_by` (string, Optional): Sort by

- **`scrape_twitch_user_schedule`** (`GET /api/v1/scrape/twitch/user/schedule`): User Schedule
  - `handle` (string, Required): Twitch handle

- **`scrape_twitch_clip`** (`GET /api/v1/scrape/twitch/clip`): Clip
  - `url` (string, Required): Twitch clip URL


### Apple Music Scraper

- **`scrape_apple_music_artist`** (`GET /api/v1/scrape/apple-music/artist`): Artist
  - `id` (string, Optional): Apple Music artist id. If you'd prefer to use the URL instead, you can use the url parameter instead.
  - `url` (string, Optional): Apple Music artist URL. If you'd prefer to use the id instead, you can use the id parameter instead.

- **`scrape_apple_music_album`** (`GET /api/v1/scrape/apple-music/album`): Album
  - `id` (string, Optional): Apple Music album id. If you'd prefer to use the URL instead, you can use the url parameter instead.
  - `url` (string, Optional): Apple Music album URL. If you'd prefer to use the id instead, you can use the id parameter instead.

- **`scrape_apple_music_track`** (`GET /api/v1/scrape/apple-music/track`): Track
  - `id` (string, Optional): Apple Music song id. Some songs have standalone song URLs; for album tracks, use the url parameter.
  - `url` (string, Optional): Apple Music song URL or album track URL.

- **`scrape_apple_music_search`** (`GET /api/v1/scrape/apple-music/search`): Search
  - `query` (string, Required): Search query
  - `type` (string, Optional): Result type to return. Use all, song, album, artist, playlist, station, music_video, or radio_episode.


### Spotify Scraper

- **`scrape_spotify_artist`** (`GET /api/v1/scrape/spotify/artist`): Artist
  - `id` (string, Optional): Spotify artist id. If you'd prefer to use the URL instead, you can use the url parameter instead.
  - `url` (string, Optional): Spotify artist URL. If you'd prefer to use the id instead, you can use the id parameter instead.

- **`scrape_spotify_track`** (`GET /api/v1/scrape/spotify/track`): Track
  - `id` (string, Optional): Spotify track id. If you'd prefer to use the URL instead, you can use the url parameter instead.
  - `url` (string, Optional): Spotify song URL. If you'd prefer to use the id instead, you can use the id parameter instead.

- **`scrape_spotify_album`** (`GET /api/v1/scrape/spotify/album`): Album
  - `id` (string, Optional): Spotify album id. If you'd prefer to use the URL instead, you can use the url parameter instead.
  - `url` (string, Optional): Spotify album URL. If you'd prefer to use the id instead, you can use the id parameter instead.

- **`scrape_spotify_search`** (`GET /api/v1/scrape/spotify/search`): Search
  - `query` (string, Required): Search query

- **`scrape_spotify_podcast`** (`GET /api/v1/scrape/spotify/podcast`): Podcast
  - `id` (string, Optional): Spotify podcast id. If you'd prefer to use the URL instead, you can use the url parameter instead.
  - `url` (string, Optional): Spotify podcast URL. If you'd prefer to use the id instead, you can use the id parameter instead.

- **`scrape_spotify_podcast_episodes`** (`GET /api/v1/scrape/spotify/podcast/episodes`): Podcast Episodes
  - `id` (string, Optional): Spotify podcast id. If you'd prefer to use the URL instead, you can use the url parameter instead.
  - `url` (string, Optional): Spotify podcast URL. If you'd prefer to use the id instead, you can use the id parameter instead.
  - `cursor` (number, Optional): Cursor returned by the previous response. Omit for the first page.


### SoundCloud Scraper

- **`scrape_soundcloud_artist`** (`GET /api/v1/scrape/soundcloud/artist`): Artist
  - `handle` (string, Optional): SoundCloud artist handle. If you'd prefer to use the URL instead, you can use the url parameter instead.
  - `url` (string, Optional): SoundCloud artist URL. If you'd prefer to use the handle instead, you can use the handle parameter instead.

- **`scrape_soundcloud_artist_tracks`** (`GET /api/v1/scrape/soundcloud/artist/tracks`): Artist Tracks
  - `handle` (string, Optional): SoundCloud artist handle. If you'd prefer to use the URL instead, you can use the url parameter instead.
  - `url` (string, Optional): SoundCloud artist tracks URL. If you'd prefer to use the handle instead, you can use the handle parameter instead.
  - `cursor` (string, Optional): Cursor to get more tracks. Get 'cursor' from previous response.

- **`scrape_soundcloud_track`** (`GET /api/v1/scrape/soundcloud/track`): Track
  - `url` (string, Required): SoundCloud track URL.


### Kwai Scraper

- **`scrape_kwai_profile`** (`GET /api/v1/scrape/kwai/profile`): Profile
  - `handle` (string, Optional): Kwai profile handle. Use this or url.
  - `url` (string, Optional): Kwai profile URL. Use this or handle.

- **`scrape_kwai_user_posts`** (`GET /api/v1/scrape/kwai/user/posts`): User Posts
  - `handle` (string, Optional): Kwai profile handle. Use this or url.
  - `url` (string, Optional): Kwai profile URL. Use this or handle.
  - `cursor` (string, Optional): Cursor from the previous response for the next page
  - `count` (number, Optional): Number of posts to return, max 50

- **`scrape_kwai_post`** (`GET /api/v1/scrape/kwai/post`): Post
  - `url` (string, Optional): Kwai post URL


### Kick Scraper

- **`scrape_kick_clip`** (`GET /api/v1/scrape/kick/clip`): Clip
  - `url` (string, Required): Kick clip URL


### Snapchat Scraper

- **`scrape_snapchat_profile`** (`GET /api/v1/scrape/snapchat/profile`): User Profile
  - `handle` (string, Required): Snapchat username

- **`scrape_snapchat_spotlight`** (`GET /api/v1/scrape/snapchat/spotlight`): Spotlight by Link
  - `url` (string, Required): Snapchat Spotlight URL.

- **`scrape_snapchat_spotlight_comments`** (`GET /api/v1/scrape/snapchat/spotlight/comments`): Spotlight Comments by Link
  - `url` (string, Required): Snapchat Spotlight URL.
  - `cursor` (string, Optional): Pagination cursor from the previous response.


### Linktree Scraper

- **`scrape_linktree_`** (`GET /api/v1/scrape/linktree`): Linktree page
  - `url` (string, Required): URL to Linktree page


### Komi Scraper

- **`scrape_komi_`** (`GET /api/v1/scrape/komi`): Komi page
  - `url` (string, Required): URL to Komi page


### Pillar Scraper

- **`scrape_pillar_`** (`GET /api/v1/scrape/pillar`): Pillar page
  - `url` (string, Required): URL to Pillar page


### Linkbio Scraper

- **`scrape_linkbio_`** (`GET /api/v1/scrape/linkbio`): Linkbio page
  - `url` (string, Required): URL to Linkbio (lnk.bio) page


### Amazon Shop Scraper

- **`scrape_amazon_shop_`** (`GET /api/v1/scrape/amazon/shop`): Amazon Shop page
  - `url` (string, Required): URL to Amazon Shop page


### Linkme Scraper

- **`scrape_linkme_`** (`GET /api/v1/scrape/linkme`): Profile
  - `url` (string, Required): Linkme profile URL


