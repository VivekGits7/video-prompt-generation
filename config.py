from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    # ==================== SERVER CONFIGURATION ====================
    APP_NAME: str = Field(default="Video Prompt Generation", description="Application name")
    HOST: str = Field(default="0.0.0.0", description="Server host")
    PORT: int = Field(default=8000, description="Server port")
    ENVIRONMENT: str = Field(default="development", description="Environment")
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")

    # ==================== DATABASE CONFIGURATION ====================
    POSTGRES_DB_HOST: str = Field(default="localhost", description="DB host")
    POSTGRES_DB_PORT: int = Field(default=5432, description="DB port")
    POSTGRES_DB_NAME: str = Field(default="video_prompt_generation", description="DB name")
    POSTGRES_DB_USER: str = Field(default="postgres", description="DB user")
    POSTGRES_DB_PASSWORD: str = Field(default="", description="DB password")

    # ==================== JWT CONFIGURATION ====================
    JWT_SECRET_KEY: str = Field(default="change-me", description="JWT signing secret")
    JWT_ALGORITHM: str = Field(default="HS256", description="JWT algorithm")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=1440, description="Token expiry (24h)")
    OTP_EXPIRE_MINUTES: int = Field(default=10, description="OTP validity duration")

    # ==================== AWS S3 CONFIGURATION ====================
    AWS_REGION: str = Field(default="", description="AWS region")
    AWS_ACCESS_KEY_ID: str = Field(default="", description="AWS access key ID")
    AWS_SECRET_ACCESS_KEY: str = Field(default="", description="AWS secret access key")
    AWS_BUCKET_NAME: str = Field(default="", description="S3 bucket name")
    S3_PRESIGNED_URL_EXPIRY: int = Field(default=3600, description="Presigned URL expiry in seconds")
    S3_ATTACHMENT_FOLDER: str = Field(default="uploads/attachments", description="S3 attachment folder")
    S3_AVATAR_FOLDER: str = Field(default="uploads/avatars", description="S3 avatar folder")
    S3_BOT_LOGO_FOLDER: str = Field(default="uploads/bot_logos", description="S3 bot logo folder")
    S3_RAG_DOCS_FOLDER: str = Field(default="uploads/rag_docs", description="S3 RAG docs folder")

    # ==================== EXTERNAL SERVICES ====================
    FRONTEND_URL: str = Field(default="http://localhost:3000", description="Frontend URL")
    EMAIL_N8N_WEBHOOK_URL: str = Field(default="", description="n8n webhook for OTP emails")

    # Helper properties
    @property
    def database_url(self) -> str:
        return f"postgresql://{self.POSTGRES_DB_USER}:{self.POSTGRES_DB_PASSWORD}@{self.POSTGRES_DB_HOST}:{self.POSTGRES_DB_PORT}/{self.POSTGRES_DB_NAME}"

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() == "production"

    @property
    def is_development(self) -> bool:
        return self.ENVIRONMENT.lower() == "development"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


# Global settings instance - import this everywhere
settings = Settings()
