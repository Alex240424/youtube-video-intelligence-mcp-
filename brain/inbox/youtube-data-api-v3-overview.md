
# YouTube Data API v3 — Project Research Note

## 1. Research Objective

Understand how the official YouTube Data API v3 can support the YouTube Video Intelligence MCP Server.

The project aims to discover similar educational videos, identify similar channels, generate recommendations, analyse engagement and create playlists based on user constraints.

The API is the external data source. Similarity calculations, recommendation logic and playlist planning are responsibilities of our application.

## 2. API Resources Relevant to Our Project

| API Resource | Purpose in Our Project |
|---|---|
| Videos | Retrieve video metadata and statistics |
| Channels | Retrieve channel information and channel metadata |
| Search | Discover candidate videos and channels |
| Playlists | Retrieve and create playlists |
| Playlist Items | Retrieve playlist contents and add videos |
| Subscriptions | Retrieve the authenticated user's subscriptions |

## 3. Important API Methods

### 3.1 Video Retrieval

**Method:** `videos.list`

Purpose:
- Retrieve details about one or more videos using their IDs.
- Obtain metadata such as title, description, channel ID, category and tags when available.
- Retrieve content details such as video duration.
- Retrieve statistics such as views, likes and comments when available.

Project relevance:
- Supports FR-1.2, which requires fetching seed-video metadata.
- Provides information used by the Similarity Engine.
- Provides statistics that may support engagement analysis.

### 3.2 Candidate Discovery

**Method:** `search.list`

Purpose:
- Search for videos, channels or playlists using query parameters.
- Filter results by resource type.
- Retrieve candidate resources for further processing.

Project relevance:
- Supports FR-1.3 by helping retrieve candidate videos using keywords derived from seed-video metadata.
- Can help discover candidate channels for FR-2.3.

Important limitation:
- Search results identify matching resources; they are not themselves complete video or channel records.
- Additional API requests may be needed to retrieve detailed metadata.

### 3.3 Channel Retrieval

**Method:** `channels.list`

Purpose:
- Retrieve channel details using channel IDs or supported filters.
- Retrieve channel metadata and selected channel resource parts.
- Retrieve the uploads playlist ID through `contentDetails` when available.

Project relevance:
- Supports FR-2.2 by providing channel metadata.
- Helps identify a channel's uploaded videos for building a channel profile.

### 3.4 Playlist Retrieval

**Methods:**
- `playlists.list`
- `playlistItems.list`

Purpose:
- Retrieve playlist information.
- Retrieve the videos contained in a playlist.
- Inspect playlist contents for analysis.

Project relevance:
- Supports FR-3.2 for building a user taste profile from playlist contents.
- Supports FR-4 for analysing playlist activity and contents.
- Supports playlist analysis after creation.

### 3.5 Playlist Creation

**Methods:**
- `playlists.insert`
- `playlistItems.insert`

Purpose:
- Create a playlist.
- Add selected videos to the created playlist.

Project relevance:
- Supports FR-5 playlist creation.

Important safety requirement:
- The application must first generate a playlist proposal.
- The proposal must be shown to the user.
- The user must explicitly confirm the stored, unexpired and unmodified proposal.
- Only then may the application perform YouTube write operations.

This follows FR-5.6 to FR-5.10.

## 4. Authentication

The YouTube Data API supports two main credential types.

### API Key

Suitable for requests that retrieve publicly available information.

Examples:
- Public video metadata.
- Public channel metadata.
- Public search results.

### OAuth 2.0

Required for:
- Retrieving private user information.
- Accessing the authenticated user's likes and subscriptions.
- Creating playlists or modifying user resources.

Project relevance:
- FR-3 requires authorised access to likes, subscriptions and playlists.
- FR-5 requires authorisation for playlist creation.
- NFR-SEC-1 requires minimum OAuth scopes and safe token storage.

Credentials and tokens must never be committed to GitHub.

## 5. Quota Management

YouTube API requests consume quota units.

Important observations:
- API methods have different quota costs.
- `search.list` has a separate daily quota bucket.
- Additional paginated requests consume additional quota.
- Invalid requests can also consume quota.

Project implications:
- Track quota consumption for every request.
- Cache results to avoid unnecessary repeated calls.
- Estimate the cost of a workflow before making API calls.
- Reject a workflow before execution if its estimated cost exceeds the remaining budget.
- Keep API method costs in one configuration table and verify them against Google's current documentation.

Related requirements:
- FR-0.3
- FR-0.4
- NFR-QUO-1 to NFR-QUO-5
- TQ-6
- TR-3

## 6. Important API Limitations

1. The API does not provide watch history for this project.
2. There is no dedicated endpoint that directly returns related videos or similar channels.
3. Similarity must therefore be calculated by our application using available metadata.
4. Some metadata fields may be unavailable, hidden or empty.
5. Private user data and write operations require appropriate authorisation.

Project implications:
- Implement similarity using TF-IDF, cosine similarity and weighted metadata signals as specified in FR-1 and FR-2.
- Handle missing tags and other incomplete metadata.
- Never claim that recommendations are based on watch history.

## 7. Connection to Project Architecture

The intended request flow is:

AI Client
    |
    v
MCP Server
    |
    v
MCP Tools
    |
    v
Application Services
    |
    v
Provider Interface
    |
    v
YouTube Data API v3

All YouTube API access must go through the provider interface.

The SRS identifies three provider implementations:

- YouTubeProvider: Live API access.
- RecordedProvider: Recorded and sanitised fixtures.
- FakeProvider: Mock responses and errors.

This allows ordinary tests to run without depending on the live YouTube API.

## 8. Requirements Supported

| Requirement | How this research supports it |
|---|---|
| FR-1 | Video metadata and candidate discovery |
| FR-2 | Channel metadata and candidate discovery |
| FR-3 | User likes, subscriptions and playlists |
| FR-4 | Video, channel and playlist information |
| FR-5 | Playlist retrieval and creation |
| FR-0.3 | Quota usage reporting |
| NFR-SEC | Authentication and credential protection |
| NFR-QUO | Quota tracking and caching |
| NFR-MNT | Provider interface and test isolation |
| TQ-5 | Fixture-based CI testing |

## 9. Official References

1. YouTube Data API Overview:
   https://developers.google.com/youtube/data/getting-started

2. YouTube Data API Reference:
   https://developers.google.com/youtube/data/reference/rest

3. Authentication:
   https://developers.google.com/youtube/data/guides/authentication

4. Quota Costs:
   https://developers.google.com/youtube/data/determine_quota_cost

5. Videos List:
   https://developers.google.com/youtube/data/reference/rest/v3/videos/list

6. Search List:
   https://developers.google.com/youtube/data/reference/rest/v3/search/list

## 10. Related Notes

- [[youtube-oauth-authentication]]
- [[youtube-api-quota-management]]
- [[similarity-techniques]]
- [[provider-interface]]
- [[mcp-server-architecture]]

## 11. Research Status

- Research topic: YouTube Data API v3
- Category: API and technical research
- PARA status: Inbox — awaiting review and refinement
- Related project: YouTube Video Intelligence MCP Server
- Requirements: FR-1, FR-2, FR-3, FR-4, FR-5, NFR-SEC, NFR-QUO
