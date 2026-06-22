"""Configuración API Atlas Urbis."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql://postgres:postgres@localhost:5432/atlas_urbis"
    use_geojson_fallback: bool = True
    redis_url: str = "redis://localhost:6379/0"
    api_cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    city_slug: str = "cartagena"
    city_crs: str = "EPSG:9377"
    city_center_lat: float = 10.3910
    city_center_lon: float = -75.5144

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.api_cors_origins.split(",") if o.strip()]


settings = Settings()
