from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    hibp_api_key: str = ""
    google_cse_api_key: str = ""
    google_cse_id: str = ""
    cors_origins: str = "http://localhost:5173,https://nordicosint.app"
    account_probe_concurrency: int = 6
    account_probe_timeout: float = 12.0
    username_probe_concurrency: int = 8
    log_dir: str = "logs/investigations"
    session_file: str = "data/sessions.json"
    media_upload_dir: str = "data/uploads"
    max_upload_size_mb: int = 50
    proff_api_key: str = ""

    # Sky / Firebase
    firebase_project_id: str = "nordicosint-6fa12"
    require_firebase_auth: bool = False
    google_application_credentials: str = ""

    # Maigret (soxoj/maigret) — brukernavn på 3000+ nettsteder
    maigret_enabled: bool = True
    maigret_top_sites: int = 200
    maigret_all_sites: bool = False
    maigret_max_candidates: int = 5
    maigret_timeout: float = 12.0
    maigret_max_connections: int = 30
    maigret_parsing_enabled: bool = True
    maigret_retries: int = 0
    maigret_tags: list[str] = Field(default_factory=list)
    maigret_excluded_tags: list[str] = Field(
        default_factory=lambda: [
            "nsfw", "porn", "adult", "erotic", "dating", "escort",
        ]
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
