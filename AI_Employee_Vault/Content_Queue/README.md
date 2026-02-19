# Content Queue — LinkedIn Post Drafts

This folder holds drafted LinkedIn posts waiting for human approval before publishing.

## File Naming Convention

```
POST_<YYYYMMDD>_<slug>.md
```

**Examples:**
- `POST_20260219_ai-employee-launch.md`
- `POST_20260220_client-win-announcement.md`

## Status Flow

```
Content_Queue/POST_*.md
        │
        ▼  (linkedin_watcher.py post mode OR /post-linkedin skill)
Pending_Approval/APPROVAL_LINKEDIN_*.md
        │
        ▼  (human moves file)
Approved/APPROVAL_LINKEDIN_*.md
        │
        ▼  (orchestrator dispatches via LinkedIn MCP → create_post)
Done/APPROVAL_LINKEDIN_*.md
```

## Post File Format

```markdown
---
type: linkedin_post
created_at: 2026-02-19T09:00:00
status: queued
estimated_reach: medium
---

[Post content here]

#hashtag1 #hashtag2 #hashtag3
```

## Guidelines

- Keep posts 150–400 words for optimal engagement
- Open with a hook (not "Excited to share...")
- Use short paragraphs (1-3 sentences)
- Include 3-5 relevant hashtags at the end
- Align with current `Business_Goals.md` priorities

## Publishing

Run `python watchers/linkedin_watcher.py post` to move the oldest queued post to `Pending_Approval/`.
Or use the `/post-linkedin` skill to draft and queue in one step.
