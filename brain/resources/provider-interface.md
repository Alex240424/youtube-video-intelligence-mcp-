---
title: provider-interface
tags: [historical]
record_status: historical-metadata-incomplete
---
# Provider Interface Pattern: External Dependency Isolation

**Requirement Trace:** SE-6, CON-6, CON-7, TQ-2, TQ-5  
**Related Notes:** [[quota-costs]], [[youtube-signup-required]]

## Motivation
Hard-coding direct HTTP calls to Google's YouTube Data API v3 throughout application logic creates severe friction:
- Tests require live network connectivity and API keys.
- Real API calls rapidly exhaust the 10,000 unit/day project quota.
- Injecting faults (e.g., rate limits, signup errors) is impossible or unreliable.
- Flaky external network tests break continuous integration.

## Architecture

```
                  +---------------------------+
                  |       Service Layer       |
                  +---------------------------+
                                |
                                v
                +-------------------------------+
                | <<Interface>>                 |
                | VideoDataProvider             |
                +-------------------------------+
                | + get_videos(ids)             |
                | + get_channels(ids)           |
                | + search(query, filters)      |
                | + list_playlist_items(id)     |
                | + list_likes()                |
                | + list_subscriptions()        |
                | + list_playlists()            |
                | + create_playlist(...)        |
                | + add_playlist_item(...)      |
                +-------------------------------+
                   ^            ^            ^
                   |            |            |
+---------------------+ +------------------+ +------------------+
| YouTubeProvider     | | RecordedProvider | | FakeProvider     |
| (Live HTTPS API)    | | (Offline Fixtures| | (Error Injection)|
+---------------------+ +------------------+ +------------------+
```

## Contract Guarantee
Every provider implementation returns normalized models (`Video`, `Channel`, `UserItem`, etc.) and raises standardized domain exceptions (`QuotaExceededError`, `ChannelNotFoundError`, `YouTubeSignupRequiredError`). Services never encounter raw Google API JSON.
