from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Ayarlar ortam değişkenlerinden veya .env dosyasından okunur."""

    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    database_url: str
    sync_interval_minutes: int = Field(15, ge=5, le=1440)
    cors_origins: str = "http://localhost:5173"
    kev_cisa_url: str = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
    kev_github_url: str = "https://raw.githubusercontent.com/cisagov/kev-data/develop/known_exploited_vulnerabilities.json"

    @property
    def sources(self) -> list[tuple[str, str]]:
        """Öncelik sırasıyla: resmî CISA adresi, sonra resmî GitHub aynası."""
        return [("cisa", self.kev_cisa_url), ("github", self.kev_github_url)]


@lru_cache
def get_settings() -> Settings:
    return Settings()
