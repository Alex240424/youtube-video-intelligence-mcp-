# Canonical data models and local persistence — v1.3.1

Source: `src/yt_mcp/models/*.py`, `services/persistent_proposals.py`, `services/persistent_quota.py`, `auth/token_store.py`. Pydantic frozen models are not raw API payloads; nested proposal lists/dicts are copied for approval and integrity rechecked.

| Model | Actual fields and semantics |
|---|---|
| Video | `id` (11 chars), untrusted `title`, `description`, `tags`, `category_id`, `channel_id`, `channel_title`, nullable `published_at`, `duration_seconds`, `language`, `language_basis`, `privacy` |
| Channel | `id`, untrusted `title`, `description`, nullable `handle`, `topic_keywords`, `country`, `subscriber_count`, `video_count`, `uploads_playlist_id` |
| UserItem | `kind` (liked/subscription/playlist_item), optional normalized `video`/`channel`, `added_at`, `source_playlist_id` |
| PlaylistEntry | `video_id`, `title`, `channel_id`, `channel_title`, `duration_seconds`, `position`, `added_at` |
| PlaylistSummary / PlaylistRef | summary: `id`, `title`, `item_count`, `privacy`; ref: `id`, `url` |
| Proposal | UUID `id`, `user_ns`, UTC `created_at`/`expires_at`, `constraints`, ordered `videos`, `total_seconds`, `constraint_report`, `content_hash`, `status`, receipt fields below |
| ToolResponse | `ok`, `data`, `text`, `error`, `quota` (`spent`, `remaining`, `cache_hits`) |
| DomainError | `code`, `message`, `retryable`, `field`, `next_step`, `details` |

Unknown durations are represented by None; duration parsing in `core/duration.py`. Language is metadata only. Proposal hash is SHA-256 of canonical JSON over `user_ns`, `constraints`, ordered `video_ids`. Default expiry 1800 seconds. Receipt: `playlist_id`, `playlist_url`, `created_items`, `failed_items`, `unknown_items`, `not_attempted_items`, `playlist_creation_unknown`, `playlist_creation_error`, `outcome_schema_version`; analysis adds reconciliation indicators. Legacy partial receipts do not pretend to know individual outcomes.

## Logical model / ER diagram

```mermaid
erDiagram
 CHANNEL ||--o{ VIDEO : publishes
 USER_ITEM }o--o| VIDEO : references
 USER_ITEM }o--o| CHANNEL : references
 PROPOSAL ||--o{ PROPOSED_VIDEO : orders
 PROPOSAL ||--o| WRITE_RECEIPT : records
 NAMESPACE ||--o{ PROPOSAL : owns
 NAMESPACE ||--o{ RESERVATION : reserves
 NAMESPACE ||--o{ CHARGE : incurs
 PROPOSAL {
   string id PK
   string user_ns
   string payload_JSON
   int claimed
 }
 RESERVATION {
   string id PK
   string day
   string user_ns
   int units
   int charged
 }
 CHARGE {
   int id PK
   string day
   string timestamp
   string tool
   int units
   string user_ns
 }
```

The diagram is logical: videos/channels/user items are transient normalized models, not separate SQLite tables; ordered IDs and receipt fields live inside proposal JSON. `charges` additionally has migrated request-action classification; older rows may be unclassified. `BEGIN IMMEDIATE` transactions coordinate reservations/charges and write claims. Default live storage under `~/.config/yt_mcp/`: `tokens.json`, `quota.sqlite3`, `proposals/<credential-session-hash>.sqlite3`; no repo storage. The token file is plaintext with restrictive POSIX permissions; Windows ACL screening is limited, not encryption proof. Inactive expired plans are purged on activity; completed receipts retained until expiry plus 30 days, quota history 30 days, unresolved claims preserved until manual reconciliation. The local maintenance `forget_reconciled` is not an MCP tool; requires inspected outcome, stopped servers, and expiry plus 24 hours. Never publish these files.
