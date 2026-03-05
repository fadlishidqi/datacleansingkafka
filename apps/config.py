from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ===== Kafka =====
    kafka_bootstrap_servers: str
    kafka_topic: str
    kafka_group_id: str = "csv-processor"
    kafka_auto_offset_reset: str = "earliest"
    kafka_enable_auto_commit: bool = False

    # ===== CSV =====
    output_directory: str = "./data"
    output_file_prefix: str = "output"
    csv_delimiter: str = ","
    batch_size: int = 100

    # ===== App =====
    log_level: str = "INFO"
    environment: str = "DEV"

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False
    )
