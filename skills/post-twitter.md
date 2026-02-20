# post-twitter

**Trigger:** `/post-twitter`
**Category:** Social Media — Twitter/X
**Tier:** Gold

## What It Does
Drafts and queues a tweet for posting via the Twitter MCP server. Enforces 280-character limit, adds relevant hashtags, and writes to Content_Queue for approval or immediate posting.

## When to Use
- Sharing business updates, industry insights, or client wins on Twitter/X
- Responding to trending topics in your industry
- Cross-posting content from LinkedIn or blog posts
- Scheduled tweet batches (weekly content plan)

## Steps Executed
1. Parse `$ARGUMENTS` for topic, tone, and optional reply_to tweet ID
2. Read `Company_Handbook.md` for brand voice guidelines
3. Read `Content_Queue/README.md` for existing queue and hashtag strategy
4. Draft a tweet ≤280 characters with appropriate hashtags
5. If DRY_RUN=true → write to `Content_Queue/TWITTER_DRAFT_<date>.md` for approval
6. If DRY_RUN=false → call Twitter MCP `create_tweet` tool
7. Log result to `Logs/<date>.json`
8. Update `Dashboard.md` with latest post status

## Usage
```
/post-twitter "Excited to announce our new AI automation service! Book a free consultation today."
/post-twitter topic="AI trends in 2026" tone="thought_leadership"
/post-twitter reply_to="1234567890" message="Thanks for the mention!"
```

## Output
- Draft saved to `Content_Queue/TWITTER_DRAFT_<YYYY-MM-DD>.md`
- Or tweet published if auto-approved in settings

## Completion Signal
`<promise>TWITTER_POST_QUEUED</promise>` or `<promise>TWITTER_POST_PUBLISHED</promise>`
