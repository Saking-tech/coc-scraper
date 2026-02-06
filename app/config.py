from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    DATABASE_URL: str
    COC_API_TOKENS: str  # Comma separated string

    @property
    def api_tokens_list(self) -> List[str]:
        return [t.strip() for t in self.COC_API_TOKENS.split(",") if t.strip()]

    class Config:
        env_file = ".env"

settings = Settings()
