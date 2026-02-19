import yaml
from pydantic import BaseModel, Field

# ---------------------------------------------------------
# YAML CONFIG
# ---------------------------------------------------------


class AgentConfig(BaseModel):
    name: str
    description: str


class LoggingConfig(BaseModel):
    enabled: bool
    table: str


class YamlConfig(BaseModel):
    agent: AgentConfig
    system_prompt: str
    logging: LoggingConfig


# ---------------------------------------------------------
# ENV CONFIGS
# ---------------------------------------------------------

class RagConfig(BaseModel):
    embedding_model: str = Field(..., alias="RAG__EMBEDDING_MODEL")
    embedding_dim: int = Field(..., alias="RAG__EMBEDDING_DIM")
    top_k: int = Field(..., alias="RAG__TOP_K")
    qdrant_host: str = Field("localhost", alias="RAG__QDRANT_HOST")
    qdrant_port: int = Field(6333, alias="RAG__QDRANT_PORT")
    qdrant_grpc: int = Field(6334, alias="RAG__QDRANT_GRPC_PORT")
    qdrant_collection: str = Field("support_kb", alias="RAG__QDRANT_COLLECTION")
    qdrant_ps: int = Field(5, alias="RAG__QDRANT_POOL_SIZE")
    knowledge_path: str = Field(
        "./data/knowledge_base", 
        alias="RAG__ROW_KNOWLEDGE_PATH"
    )


class RabbitMQConfig(BaseModel):
    host: str = Field(alias="RABBITMQ_HOST")
    port: int = Field(alias="RABBITMQ_PORT")
    login: str = Field(alias="RABBITMQ_USER")
    password: str = Field(alias="RABBITMQ_PASSWORD")
    vhost: str = Field(alias="RABBITMQ_VHOST")


class RedisConfig(BaseModel):
    host: str = Field(alias="REDIS_HOST")
    port: int = Field(alias="REDIS_PORT")
    db: int = Field(alias="REDIS_ACCOUNT_EVENTS_DB")
    password: str = Field(alias="REDIS_PASSWORD")


class LLMConfig(BaseModel):
    model_id: str = Field(..., alias="LLM__MODEL_ID")
    host: str = Field("http://localhost:11434", alias="LLM__HOST")
    temperature: float = Field(0.7, alias="LLM__TEMPERATURE")
    max_tokens: int = Field(1024, alias="LLM__MAX_TOKENS")


class DatabaseConfig(BaseModel):
    login: str = Field(alias="POSTGRES_USER")
    host: str = Field(alias="POSTGRES_HOST")
    port: int = Field(alias="POSTGRES_PORT")
    user: str = Field(alias="POSTGRES_USER")
    password: str = Field(alias="POSTGRES_PASSWORD")
    db: str = Field(alias="POSTGRES_DB")

    @property
    def url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.user}:{self.password}"
            f"@{self.host}:{self.port}/{self.db}"
        )


# ---------------------------------------------------------
# MAIN SETTINGS
# ---------------------------------------------------------

class Settings(BaseModel):
    llm: LLMConfig
    rag: RagConfig
    database: DatabaseConfig
    rabbitmq: RabbitMQConfig
    redis: RedisConfig

    yaml: YamlConfig

    class Config:
        env_file = ".env"
        env_nested_delimiter = "__"
        case_sensitive = True

    @classmethod
    def load(cls, yaml_path: str = "agent.yaml") -> "Settings":
        """Загружает YAML + ENV в единый Settings"""
        with open(yaml_path, "r", encoding="utf-8") as f:
            yaml_data = yaml.safe_load(f)
        yaml_config = YamlConfig(**yaml_data)
        env_settings = cls.model_validate({})
        env_settings.yaml = yaml_config
        return env_settings
