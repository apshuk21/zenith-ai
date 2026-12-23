"""All configuration in one place, read from environment variables / .env.

THE LOCAL <-> CLOUD TOGGLE
--------------------------
    APP_MODE=local   (default)  Runs on your laptop with ONLY a Gemini API key.
                                Vectors  -> Chroma, saved in ./.zenith/chroma
                                Files    -> ./.zenith/uploads
                                Embeddings -> Gemini API (API key)
                                No Google Cloud project, bucket or
                                service account needed.

    APP_MODE=cloud              Runs on Google Cloud, including Cloud Run.
                                Vectors  -> Vertex AI Vector Search
                                Files    -> Cloud Storage bucket
                                Embeddings -> Vertex AI (GCP credentials)

Every module that touches storage asks `settings.is_cloud` instead of guessing,
so switching mode is one line in .env.
"""

import os
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Project root = two levels above backend/config/
PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Read settings from the environment and .env, then check their types.

    BaseSettings gives us this loading behavior. Environment variables take
    priority over .env, and defaults apply when neither supplies a value.
    """

    # In "app_name: str", str means text. The value after "=" is the default.
    # Field lets us specify a different input name with validation_alias.
    # For example, ENVIRONMENT supplies app_env, a label such as "staging".
    # app_name and app_version identify the application and its release.
    app_name: str = "Zenith AI - Procurement Intelligence"
    app_env: str = Field("local", validation_alias="ENVIRONMENT")
    app_version: str = "1.1.0"

    # Literal limits the storage mode to these two choices.
    app_mode: Literal["local", "cloud"] = Field(
        "local", validation_alias="APP_MODE"
    )

    # --- Gemini (used in BOTH modes for the chat model) ---
    # The key authenticates requests. llm_model_name selects the chat model.
    GOOGLE_API_KEY: str = Field("", validation_alias="GOOGLE_API_KEY")
    llm_model_name: str = Field(
        "gemini-3.8-flash", validation_alias="VERTEX_LLM_MODEL_NAME"
    )
    # Lower temperatures generally make responses less varied.
    llm_temperature: float = Field(0.0, validation_alias="LLM_TEMPERATURE")

    # An embedding is a list of numbers representing the meaning of text.
    # embedding_dimensions counts the numbers in each list.
    # Vertex AI must output 768 dimensions to match the Vector Search index.
    embedding_model_name: str = Field(
        "text-embedding-005", validation_alias="VERTEX_EMBEDDING_MODEL_NAME"
    )
    # Use 768 dimensions for local Gemini embeddings to match cloud mode.
    local_embedding_model_name: str = Field(
        "gemini-embedding-001", validation_alias="LOCAL_EMBEDDING_MODEL_NAME"
    )
    embedding_dimensions: int = 768

    # local_data_dir holds uploads and the local Chroma database.
    # A collection groups related document embeddings inside Chroma.
    local_data_dir: str = Field(
        str(PROJECT_ROOT / ".zenith"), validation_alias="LOCAL_DATA_DIR"
    )
    chroma_collection: str = Field(
        "zenith_docs", validation_alias="CHROMA_COLLECTION"
    )

    # The project owns the cloud resources. The region selects their location.
    GCP_PROJECT: str = Field("", validation_alias="GCP_PROJECT_ID")
    GCP_REGION: str = Field("us-central1", validation_alias="GCP_REGION")
    # A bucket stores files. A prefix groups their names like a folder.
    GCS_BUCKET_NAME: str = Field("", validation_alias="GCS_BUCKET_NAME")
    GCS_PREFIX: str = Field("uploads/", validation_alias="GCS_PREFIX")
    # Optional path to a credentials file for accessing Google Cloud.
    gcp_service_account_path: str = Field(
        "", validation_alias="GCP_SERVICE_ACCOUNT_PATH"
    )
    # The index organizes embeddings for search. The endpoint receives queries.
    vector_search_index_id: str = Field(
        "", validation_alias="VECTOR_SEARCH_INDEX_ID"
    )
    vector_search_index_endpoint_id: str = Field(
        "", validation_alias="VECTOR_SEARCH_INDEX_ENDPOINT_ID"
    )

    # Limit how often the agent can ask the model, run a tool (such as
    # a document search), or retry a failed operation.
    agent_max_model_calls: int = Field(
        8, validation_alias="AGENT_MAX_MODEL_CALLS"
    )
    agent_max_tool_calls: int = Field(
        6, validation_alias="AGENT_MAX_TOOL_CALLS"
    )
    agent_max_retries: int = Field(2, validation_alias="AGENT_MAX_RETRIES")

    # Tell Pydantic where to read .env and to ignore unrelated entries.
    model_config = SettingsConfigDict(
        env_file=str(
            PROJECT_ROOT / ".env"
        ),  # found no matter which folder you start from
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Pydantic calls this method after checking the individual fields.
    @model_validator(mode="after")
    def _normalise(self) -> "Settings":
        """Turn a prefix like "uploads" into "uploads/" and return this object."""
        if self.GCS_PREFIX and not self.GCS_PREFIX.endswith("/"):
            self.GCS_PREFIX += "/"
        return self

    # self refers to the current Settings object. @property lets us read
    # a computed value as settings.is_cloud without calling it with ().
    @property
    def is_cloud(self) -> bool:
        """Return True when the app uses cloud services for storage."""
        return self.app_mode == "cloud"

    @property
    def chroma_dir(self) -> str:
        """Build the path where Chroma stores local search data."""
        return os.path.join(self.local_data_dir, "chroma")

    @property
    def local_upload_dir(self) -> str:
        """Build the path for documents uploaded in local mode."""
        return os.path.join(self.local_data_dir, "uploads")

    def missing_cloud_settings(self) -> list[str]:
        """List missing cloud settings. An empty list means all four have values."""
        required = {
            "GCP_PROJECT_ID": self.GCP_PROJECT,
            "GCS_BUCKET_NAME": self.GCS_BUCKET_NAME,
            "VECTOR_SEARCH_INDEX_ID": self.vector_search_index_id,
            "VECTOR_SEARCH_INDEX_ENDPOINT_ID": (
                self.vector_search_index_endpoint_id
            ),
        }
        return [name for name, value in required.items() if not value]


# Create one shared object when Python first imports this module.
settings = Settings()


# For local access to cloud services, use the service account key.
# (On Cloud Run nothing is set here; the service's own identity is used.)
if settings.is_cloud and settings.gcp_service_account_path:
    key_path = Path(settings.gcp_service_account_path)
    if not key_path.is_absolute():
        key_path = PROJECT_ROOT / key_path
    if key_path.exists():
        # Keep any credentials path already supplied by the environment.
        os.environ.setdefault("GOOGLE_APPLICATION_CREDENTIALS", str(key_path))
