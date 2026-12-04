"""Configuration models and loader conforming to SPEC-L0-06 and Appendix B."""

from __future__ import annotations

import math
import os
from pathlib import Path
import tomllib
from typing import Any, List, Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator


class QuotaCostsConfig(BaseModel):
    model_config = ConfigDict(frozen=True)
    list: int = Field(default=1, ge=0)
    search: int = Field(default=100, ge=0)
    insert: int = Field(default=50, ge=0)


class GoogleQuotaReference(BaseModel):
    """Documented default bucket costs, distinct from the local guard weights."""
    model_config = ConfigDict(frozen=True)
    general_daily_units: int = Field(default=10000, ge=1, le=10000)
    search_calls_daily: int = Field(default=100, ge=1, le=100)
    list: int = Field(default=1, ge=1)
    search: int = Field(default=1, ge=1)
    insert: int = Field(default=50, ge=50)
    verified_on: str = "2026-11-26"
    source: str = "https://developers.google.com/youtube/data/determine_quota_cost"


class QuotaConfig(BaseModel):
    model_config = ConfigDict(frozen=True)
    daily_budget: int = Field(default=10000, le=10000, ge=0)
    timezone: str = Field(default="America/Los_Angeles")
    costs: QuotaCostsConfig = Field(default_factory=QuotaCostsConfig)
    google_reference: GoogleQuotaReference = Field(default_factory=GoogleQuotaReference)

    @model_validator(mode="after")
    def check_conservative_weights(self):
        r = self.google_reference
        if (self.daily_budget > r.general_daily_units or
            self.costs.list < r.list or self.costs.insert < r.insert or
            self.costs.search < max(r.search, math.ceil(self.daily_budget / r.search_calls_daily))):
            raise ValueError("Local guard weights must conservatively protect both documented quota buckets")
        return self


class SimilarityWeightsConfig(BaseModel):
    model_config = ConfigDict(frozen=True)
    text: float = Field(default=0.75, ge=0.0, le=1.0)
    category: float = Field(default=0.075, ge=0.0, le=1.0)
    channel: float = Field(default=0.025, ge=0.0, le=1.0)
    duration: float = Field(default=0.075, ge=0.0, le=1.0)
    language: float = Field(default=0.075, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def check_sum(self) -> SimilarityWeightsConfig:
        s = self.text + self.category + self.channel + self.duration + self.language
        if not math.isclose(s, 1.0, rel_tol=1e-5, abs_tol=1e-5):
            raise ValueError(f"Similarity weights must sum to 1.0 (got {s:.4f})")
        return self


class SimilarityConfig(BaseModel):
    model_config = ConfigDict(frozen=True)
    duration_cap: float = Field(default=1.3862943611198906, gt=0)
    max_searches: int = Field(default=2, ge=0, le=4)
    max_candidates: int = Field(default=100, ge=1, le=200)
    min_text_similarity: float = Field(default=0.12, ge=0.0, le=1.0)
    weights: SimilarityWeightsConfig = Field(default_factory=SimilarityWeightsConfig)


class ChannelsWeightsConfig(BaseModel):
    model_config = ConfigDict(frozen=True)
    text: float = Field(default=0.75, ge=0.0, le=1.0)
    topics: float = Field(default=0.10, ge=0.0, le=1.0)
    duration: float = Field(default=0.025, ge=0.0, le=1.0)
    language: float = Field(default=0.05, ge=0.0, le=1.0)
    country: float = Field(default=0.025, ge=0.0, le=1.0)
    size: float = Field(default=0.05, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def check_sum(self) -> ChannelsWeightsConfig:
        s = self.text + self.topics + self.duration + self.language + self.country + self.size
        if not math.isclose(s, 1.0, rel_tol=1e-5, abs_tol=1e-5):
            raise ValueError(f"Channel weights must sum to 1.0 (got {s:.4f})")
        return self


class ChannelsConfig(BaseModel):
    model_config = ConfigDict(frozen=True)
    sample_uploads: int = Field(default=15, ge=5, le=50)
    seed_upload_window: int = Field(default=150, ge=50, le=250)
    seed_sample_uploads: int = Field(default=45, ge=5, le=50)
    candidate_upload_window: int = Field(default=50, ge=5, le=100)
    max_searches: int = Field(default=4, ge=2, le=4)
    min_text_similarity: float = Field(default=0.12, ge=0.0, le=1.0)
    candidate_sampling: int = Field(default=20, ge=0, le=20)
    min_upload_overlap: float = Field(default=0.25, ge=0.0, le=1.0)
    weights: ChannelsWeightsConfig = Field(default_factory=ChannelsWeightsConfig)


class RecommendWeightsConfig(BaseModel):
    model_config = ConfigDict(frozen=True)
    text: float = Field(default=0.60, ge=0.0, le=1.0)
    channel: float = Field(default=0.15, ge=0.0, le=1.0)
    category: float = Field(default=0.10, ge=0.0, le=1.0)
    duration: float = Field(default=0.15, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def check_sum(self) -> RecommendWeightsConfig:
        s = self.text + self.channel + self.category + self.duration
        if not math.isclose(s, 1.0, rel_tol=1e-5, abs_tol=1e-5):
            raise ValueError(f"Recommend weights must sum to 1.0 (got {s:.4f})")
        return self


class RecommendConfig(BaseModel):
    model_config = ConfigDict(frozen=True)
    min_items: int = Field(default=10, ge=1)
    weights: RecommendWeightsConfig = Field(default_factory=RecommendWeightsConfig)


class LibraryConfig(BaseModel):
    model_config = ConfigDict(frozen=True)
    max_likes: int = Field(default=100, ge=1, le=500)
    max_subscriptions: int = Field(default=100, ge=1, le=500)
    max_playlists: int = Field(default=10, ge=1, le=50)
    max_playlist_items: int = Field(default=100, ge=1, le=500)


class EngagementConfig(BaseModel):
    model_config = ConfigDict(frozen=True)
    top_n: int = Field(default=10, ge=1, le=50)
    duration_buckets_minutes: List[int] = Field(default_factory=lambda: [4, 10, 20, 40, 60])

    @model_validator(mode="after")
    def check_ascending(self) -> EngagementConfig:
        b = self.duration_buckets_minutes
        if b != sorted(b) or len(b) != len(set(b)):
            raise ValueError("Engagement duration buckets must be strictly ascending")
        return self


class PlannerConfig(BaseModel):
    model_config = ConfigDict(frozen=True)
    total_tolerance: float = Field(default=0.10, ge=0.0, le=0.50)
    max_candidates: int = Field(default=60, ge=10, le=100)
    min_relevance: float = Field(default=0.25, ge=0.0, le=1.0)
    min_topic_coverage: float = Field(default=2/3, ge=0.0, le=1.0)
    min_video_seconds: int = Field(default=60, ge=1)
    proposal_ttl_seconds: int = Field(default=1800, ge=60, le=86400)
    default_privacy: str = Field(default="private")
    unknown_language_policy: str = Field(default="exclude")


class ResultsConfig(BaseModel):
    model_config = ConfigDict(frozen=True)
    default: int = Field(default=10, ge=1)
    max: int = Field(default=25, ge=1)

    @model_validator(mode="after")
    def check_default_le_max(self) -> ResultsConfig:
        if self.default > self.max:
            raise ValueError("results.default cannot exceed results.max")
        return self


class RetryConfig(BaseModel):
    model_config = ConfigDict(frozen=True)
    max_attempts: int = Field(default=3, ge=1, le=6)
    base_delay_ms: int = Field(default=500, ge=100)
    max_total_seconds: int = Field(default=20, ge=1)


class BreakerConfig(BaseModel):
    model_config = ConfigDict(frozen=True)
    failures: int = Field(default=3, ge=1)
    open_seconds: int = Field(default=30, ge=1)


class HttpConfig(BaseModel):
    model_config = ConfigDict(frozen=True)
    connect_timeout_s: int = Field(default=5, ge=1)
    read_timeout_s: int = Field(default=15, ge=1)


class CacheConfig(BaseModel):
    model_config = ConfigDict(frozen=True)
    public_ttl_seconds: int = Field(default=86400, ge=0)
    private_ttl_seconds: int = Field(default=900, ge=0, le=3600)
    search_ttl_seconds: int = Field(default=21600, ge=0)


class AuthConfig(BaseModel):
    model_config = ConfigDict(frozen=True)
    testing_mode: bool = True
    testing_expiry_warning_days: int = Field(default=6, ge=1, le=7)


class ServerConfig(BaseModel):
    model_config = ConfigDict(frozen=True)
    provider: Literal["recorded", "live"] = "recorded"


class Config(BaseModel):
    model_config = ConfigDict(frozen=True)
    quota: QuotaConfig = Field(default_factory=QuotaConfig)
    similarity: SimilarityConfig = Field(default_factory=SimilarityConfig)
    channels: ChannelsConfig = Field(default_factory=ChannelsConfig)
    recommend: RecommendConfig = Field(default_factory=RecommendConfig)
    engagement: EngagementConfig = Field(default_factory=EngagementConfig)
    library: LibraryConfig = Field(default_factory=LibraryConfig)
    planner: PlannerConfig = Field(default_factory=PlannerConfig)
    results: ResultsConfig = Field(default_factory=ResultsConfig)
    retry: RetryConfig = Field(default_factory=RetryConfig)
    breaker: BreakerConfig = Field(default_factory=BreakerConfig)
    http: HttpConfig = Field(default_factory=HttpConfig)
    cache: CacheConfig = Field(default_factory=CacheConfig)
    auth: AuthConfig = Field(default_factory=AuthConfig)
    server: ServerConfig = Field(default_factory=ServerConfig)


_GLOBAL_CONFIG: Config | None = None


def load_config(config_path: Path | str | None = None) -> Config:
    """Load and validate configuration from TOML file and environment overrides."""
    global _GLOBAL_CONFIG
    data: dict[str, Any] = {}

    if config_path is None:
        env_path = os.environ.get("YT_CONFIG_PATH")
        if env_path:
            config_path = Path(env_path)
        else:
            candidates = [
                Path("config.toml"),
                Path(__file__).resolve().parent.parent.parent.parent / "config.toml",
            ]
            for c in candidates:
                if c.is_file():
                    config_path = c
                    break

    if config_path:
        p = Path(config_path)
        if p.is_file():
            with open(p, "rb") as f:
                data = tomllib.load(f)

    # Provider override from env
    env_provider = os.environ.get("YT_PROVIDER")
    if env_provider:
        if "server" not in data:
            data["server"] = {}
        data["server"]["provider"] = env_provider

    config = Config(**data)
    _GLOBAL_CONFIG = config
    return config


def get_config() -> Config:
    """Return the cached active configuration, loading default if needed."""
    global _GLOBAL_CONFIG
    if _GLOBAL_CONFIG is None:
        _GLOBAL_CONFIG = load_config()
    return _GLOBAL_CONFIG
