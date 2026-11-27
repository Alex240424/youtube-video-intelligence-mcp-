
---
title: MCP Server Architecture and Communication
type: research
status: inbox
date: 2026-11-25
author: Boyina Saketh
source:
  - Software Requirements Specification
  - Official Model Context Protocol Documentation
requirement_ids:
  - FR-1
  - FR-2
  - FR-3
  - FR-4
  - FR-5
  - SE-6
  - SE-7
tags:
  - MCP
  - architecture
  - integration
  - research
---

# MCP Server Architecture and Communication

## 1. Introduction

The Model Context Protocol (MCP) is an open protocol that enables AI applications to communicate with external tools and data sources through a standardised interface.

In this project, the YouTube Video Intelligence MCP Server acts as an intermediary between an AI client and the official YouTube Data API v3.

Instead of allowing the AI client to communicate directly with YouTube, the MCP server handles requests, validates inputs, retrieves information, performs analysis and returns structured results.

The main objective is to allow an AI assistant to discover similar videos, recommend educational content, analyse engagement and prepare playlists.

## 2. Understanding the MCP Architecture

MCP follows a client-server architecture consisting of three important participants.

### 2.1 MCP Host

The host is the AI application used by the end user.

Examples include:
- Claude Desktop
- ChatGPT (when using a compatible MCP integration)
- Other MCP-compatible AI applications

Responsibilities:
- Provides the user interface.
- Coordinates the AI model and MCP clients.
- Determines when an available tool may be needed.
- Presents results to the user.
- Manages user interaction and confirmation.

### 2.2 MCP Client

The MCP client is the component inside the host application that communicates with an MCP server.

Responsibilities:
- Establishes communication with the MCP server.
- Discovers the tools and resources exposed by the server.
- Sends tool execution requests.
- Receives responses and errors.
- Maintains the connection with the server.

An MCP host can manage multiple MCP clients, with each client communicating with its corresponding server.

### 2.3 MCP Server

The MCP server provides functionality to the AI client.

In our project, it exposes YouTube-related tools and resources.

Responsibilities:
- Receives requests from the MCP client.
- Validates the supplied parameters.
- Calls the appropriate application service.
- Retrieves YouTube information through the provider interface.
- Performs analysis and prepares results.
- Returns structured responses to the MCP client.

## 3. Proposed Architecture for Our Project

The following diagram represents the conceptual architecture derived from our SRS. It is not yet the final implementation architecture.

```text
+--------------------------------------+
|              END USER                |
|       Natural-language request       |
+------------------+-------------------+
                   |
                   v
+--------------------------------------+
|              MCP HOST                |
|       AI application / AI model      |
+------------------+-------------------+
                   |
                   v
+--------------------------------------+
|              MCP CLIENT              |
|     Tool discovery and invocation    |
+------------------+-------------------+
                   |
             MCP Protocol
                   |
                   v
+--------------------------------------+
|              MCP SERVER              |
|                                      |
|  +--------------------------------+  |
|  | MCP Interface                  |  |
|  | Tools, Resources and Skills    |  |
|  +--------------------------------+  |
|                 |                    |
|  +--------------v-----------------+  |
|  | Input Validation and           |  |
|  | Sanitisation                   |  |
|  +--------------+-----------------+  |
|                 |                    |
|  +--------------v-----------------+  |
|  | Application Services           |  |
|  |                                |  |
|  | Similarity Engine              |  |
|  | Recommendation Engine          |  |
|  | Engagement Analyser            |  |
|  | Playlist Builder               |  |
|  +--------------+-----------------+  |
|                 |                    |
|  +--------------v-----------------+  |
|  | Core Supporting Components     |  |
|  |                                |  |
|  | Authentication Manager         |  |
|  | Quota Tracker                  |  |
|  | Cache                          |  |
|  | Error Handling                 |  |
|  +--------------+-----------------+  |
|                 |                    |
|  +--------------v-----------------+  |
|  | YouTube Provider Interface     |  |
|  +--------------+-----------------+  |
+-----------------+--------------------+
                  |
                  v
+--------------------------------------+
|       YOUTUBE DATA API V3            |
|                                      |
| Videos | Channels | Search           |
| Playlists | Playlist Items           |
| Subscriptions                        |
+--------------------------------------+
```

## 4. Request and Response Flow

Consider the following user request:

"Find videos similar to this YouTube video."

The request passes through the following steps.

### Step 1: User Request

The user provides a YouTube video URL through the AI application.

### Step 2: AI Client

The AI model understands the request and identifies that the `find_similar_videos` tool is appropriate.

### Step 3: MCP Client

The MCP client sends a tool-call request to the MCP server containing the tool name and its arguments.

Example:

```json
{
  "name": "find_similar_videos",
  "arguments": {
    "video_id": "abcdefghijk",
    "limit": 10
  }
}
```

This is an illustrative request payload, not a final project schema.

### Step 4: MCP Server

The server receives the request and performs the following operations:

1. Validates the video ID and input parameters.
2. Checks the quota budget.
3. Calls the appropriate application service.
4. Retrieves the source video's metadata through the provider interface.
5. Generates candidate videos using YouTube search.
6. Computes similarity scores.
7. Sorts the candidates by their similarity scores.

### Step 5: Provider Interface

The application service communicates with YouTube through the provider interface.

The live implementation uses `YouTubeProvider`, which communicates with the official YouTube Data API v3.

### Step 6: Result Processing

The application service prepares the results in a consistent format.

The results should contain:
- Video title
- Channel name
- Duration
- Video URL
- Similarity score
- Similarity signal breakdown

### Step 7: Response to AI Client

The MCP server returns the result to the MCP client.

The AI application uses the returned information to prepare a human-readable response for the user.

## 5. MCP Server Features

MCP servers can expose different types of capabilities.

### 5.1 Tools

Tools are executable functions that an AI application can invoke.

Our project exposes tools for:

| Tool | Purpose |
|---|---|
| `get_video_details` | Retrieve video metadata |
| `find_similar_videos` | Find and rank similar videos |
| `find_similar_channels` | Find similar channels |
| `recommend_videos` | Recommend videos using user data |
| `analyse_engagement` | Analyse engagement and viewing patterns |
| `propose_playlist` | Prepare a playlist proposal |
| `create_playlist` | Create a confirmed playlist |
| `auth_status` | Check authentication status |
| `authorise` | Start OAuth authorisation |

The final tool names and schemas must follow the project's API documentation.

### 5.2 Resources

Resources provide read-only information to an AI client.

The SRS identifies the following resources:

| Resource URI | Purpose |
|---|---|
| `quota://status` | Displays used and remaining API quota |
| `proposal://{id}` | Provides a stored playlist proposal |

Resources are useful when the AI client needs to inspect information without performing a write operation.

### 5.3 Agent Skills

Agent Skills provide instructions that guide an AI agent through a workflow.

The project includes:
- `video-to-playlist`
- `local-check`
- `brain-ingest`
- `brain-refine`
- `brain-query`

A skill describes how an agent should use the available capabilities. It is not itself the same thing as an MCP tool.

## 6. Communication Between MCP Client and Server

MCP uses JSON-RPC-based messages for communication.

The protocol supports:
- Requests
- Successful responses
- Errors
- Notifications

The SRS specifies the following communication approach.

### 6.1 stdio Transport

The project uses stdio as the default MCP transport.

In stdio:
- The MCP client launches the local MCP server as a process.
- The client sends messages through standard input.
- The server sends protocol messages through standard output.
- Both processes communicate locally without opening a network port.

### 6.2 HTTP Transport

The SRS also identifies local HTTP as an optional transport.

If it is implemented, it must bind to `127.0.0.1` only.

The final transport and its implementation details should follow the project design decisions.

## 7. Provider Interface and Separation of Responsibilities

An important architectural requirement is that all YouTube API access must happen through a provider interface.

This avoids making the application services directly dependent on the live YouTube API.

The project requires three provider implementations:

| Provider | Responsibility |
|---|---|
| `YouTubeProvider` | Communicates with the official YouTube Data API v3 |
| `RecordedProvider` | Replays sanitised recorded API responses |
| `FakeProvider` | Allows tests to simulate responses and errors |

### Why is this separation important?

1. It allows application logic to be tested without internet access.
2. It prevents direct dependencies on the YouTube API throughout the codebase.
3. It allows recorded API responses to be reused in tests.
4. It makes it easier to replace or extend the provider implementation.
5. It supports reliable CI testing without real credentials.

## 8. Important Security and Validation Considerations

The MCP server must not blindly trust the inputs received from the AI client.

Important requirements include:

- Validate all tool parameters before using them.
- Reject malformed IDs and URLs.
- Treat YouTube video titles, descriptions and tags as untrusted data.
- Never expose API keys, OAuth tokens or client secrets.
- Use the minimum OAuth scopes required.
- Do not execute playlist creation without explicit user confirmation.
- Never allow video metadata or AI-generated text to bypass the confirmation mechanism.

## 9. Error Handling

The server should return consistent errors that are understandable to both the AI client and the user.

The SRS defines the following response structure:

```json
{
  "code": "INVALID_ID",
  "message": "The supplied video ID is invalid.",
  "next_step": "Provide a valid YouTube video URL or ID."
}
```

Examples of project error codes:

| Error code | Meaning |
|---|---|
| `INVALID_ID` | Invalid video or channel ID |
| `INVALID_PARAMETER` | Invalid input parameter |
| `VIDEO_NOT_FOUND` | Video is unavailable |
| `QUOTA_EXCEEDED` | YouTube quota has been exhausted |
| `AUTH_REQUIRED` | User must authorise |
| `AUTH_EXPIRED` | Authentication has expired |
| `RATE_LIMITED` | Too many requests |
| `UPSTREAM_ERROR` | External API or network failure |

Every error should contain a code, a plain-language message and a suggested next step.

## 10. Architectural Decisions Still Pending

The following decisions should not be treated as final until the team records them during the design stage.

| Decision | Current SRS position |
|---|---|
| Programming language | Python 3.11+ or Node.js 20+ |
| MCP transport | stdio by default; local HTTP optional |
| Database | SQLite with WAL mode |
| Token storage | OS credential store or encrypted file outside repository |
| Final tool schemas | To be fixed during design |
| Architecture diagrams | To be completed in Stage 2 |

Significant decisions should be recorded as Architecture Decision Records (ADRs).

## 11. Conclusion

The MCP server acts as a bridge between the AI application and YouTube.

The MCP client handles communication with the server, while the server handles validation, application logic, authentication, quota management and YouTube API integration.

Separating the MCP interface, application services and provider interface makes the system easier to maintain, test and extend.

For this project, the most important architectural principle is that all YouTube access must pass through the provider interface, allowing the same application logic to work with live API access, recorded responses and test mocks.

## 12. References

### Project Sources

1. Software Requirements Specification – YouTube Video Intelligence MCP Server, Sections 2–6.
2. Project requirements: FR-1 to FR-5.
3. Software engineering requirements: SE-6 and SE-7.

### External Technical References

1. Model Context Protocol – Architecture:
   https://modelcontextprotocol.io/docs/learn/architecture

2. Model Context Protocol – Introduction:
   https://modelcontextprotocol.io/introduction

3. Model Context Protocol – Specification:
   https://modelcontextprotocol.io/specification/
