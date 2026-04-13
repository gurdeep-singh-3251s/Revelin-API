from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database
    database_url: str

    # Firebase Admin
    firebase_project_id: str
    firebase_client_email: str
    firebase_private_key: str

    # Google Maps
    google_maps_api_key: str

    # AI
    gemini_api_key: str
    perplexity_api_key: str

    # Email
    email_user: str
    email_pass: str

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
