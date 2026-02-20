# post-facebook

**Trigger:** `/post-facebook`
**Category:** Social Media — Facebook & Instagram
**Tier:** Gold

## What It Does
Drafts and publishes posts to a Facebook Page and/or Instagram Business account via the Facebook Graph API MCP server. Supports text posts (Facebook) and image+caption posts (Instagram).

## When to Use
- Sharing business updates, promotions, or case studies
- Posting product announcements with images to Instagram
- Weekly social media content distribution
- Responding to page insights — boost engagement on high-performing topics

## Steps Executed
1. Parse `$ARGUMENTS` for platform (facebook | instagram | both), content, and image_url
2. Read `Company_Handbook.md` for brand voice and audience guidelines
3. Draft post text optimized for the target platform:
   - Facebook: longer form, can include links
   - Instagram: caption with hashtags, requires image_url
4. If DRY_RUN=true → write to `Content_Queue/FACEBOOK_DRAFT_<date>.md`
5. If DRY_RUN=false:
   - Facebook: call MCP `create_facebook_post`
   - Instagram: call MCP `create_instagram_post` (requires public image_url)
6. Log action to `Logs/<date>.json`
7. Update `Dashboard.md`

## Usage
```
/post-facebook "Launching our new consulting package — 3 spots available this month!"
/post-facebook platform=instagram image_url="https://example.com/promo.jpg" caption="New service alert!"
/post-facebook platform=both topic="client success story"
```

## Output
- Draft in `Content_Queue/` or published post ID logged

## Completion Signal
`<promise>FACEBOOK_POST_QUEUED</promise>` or `<promise>FACEBOOK_POST_PUBLISHED</promise>`
