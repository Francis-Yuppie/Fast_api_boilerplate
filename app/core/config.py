# from pydantic import BaseSettings
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str
    ENVIRONMENT: str

    # PostgreSQL
    DB_DRIVER: str
    DB_HOST: str
    DB_PORT: str
    DB_NAME: str
    DB_USER: str
    DB_PASSWORD: str
    DATABASE_URL: str

    # RabbitMQ
    BROKER_HOST: str
    BROKER_PORT: str
    BROKER_VHOST: str
    BROKER_USERNAME: str
    BROKER_PASSWORD: str
    BROKER_URL: str

    # Redis
    CACHE_DRIVER: str
    CACHE_HOST: str
    CACHE_PORT: str
    CACHE_PASSWORD: str
    CACHE_DB: str
    REDIS_URL: str

    # MongoDB Logging
    LOG_DB_DRIVER: str
    LOG_DB_HOST: str
    LOG_DB_PORT: str
    LOG_DB_NAME: str
    LOG_DB_USER: str
    LOG_DB_PASSWORD: str
    MONGO_URL: str

    # JWT
    JWT_SECRET_KEY: str = "supersecretkey123"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    class Config:
        env_file = ".env"

settings = Settings()
