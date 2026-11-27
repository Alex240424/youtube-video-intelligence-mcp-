---
title: youtube-signup-required
tags: [historical]
record_status: historical-metadata-incomplete
---
# Handling `youtubeSignupRequired` (Account Without Channel)

**Requirement Trace:** CON-5, FR-5.11, TQ-4  
**Related Notes:** [[provider-interface]], [[oauth-scopes]]

## Problem
A Google account can authenticate via OAuth 2.0 and read public videos, but if the user has never created a personal YouTube channel (which establishes a YouTube identity and upload container), the YouTube Data API rejects playlist creation calls with:
```json
{
  "error": {
    "code": 403,
    "message": "The user has not completed the YouTube signup process.",
    "errors": [
      {
        "domain": "youtube.header",
        "reason": "youtubeSignupRequired"
      }
    ]
  }
}
```

## Solution Strategy
1. **Detection:** Provider intercepts HTTP 403 with reason `youtubeSignupRequired`.
2. **Domain Translation:** Provider maps this immediately to `YOUTUBE_SIGNUP_REQUIRED` domain error code.
3. **Actionable Remediation Guidance:** The returned error message must inform the user:
   > *"Playlist creation failed: Your Google Account does not have an active YouTube channel. Please visit https://www.youtube.com to create a channel, then retry."*
4. **Safety:** System aborts cleanly without partial state or retry loops.
