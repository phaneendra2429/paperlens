from dataclasses import dataclass

from ai.providers import get_llm_provider
from ai.providers.base import LLMProvider
from services.api.app.config import Settings, get_settings
from services.api.app.db.database import Database
from services.api.app.storage.local import LocalStorage, StorageBackend


@dataclass
class AppContainer:
    settings: Settings
    db: Database
    storage: StorageBackend

    def get_provider(self) -> LLMProvider:
        return get_llm_provider(
            provider_mode=self.settings.llm_provider,
            openai_api_key=self.settings.openai_api_key,
            fast_model=self.settings.openai_model_fast,
            strong_model=self.settings.openai_model_strong,
        )


_container: AppContainer | None = None


def get_container() -> AppContainer:
    global _container
    if _container is None:
        settings = get_settings()
        _container = AppContainer(
            settings=settings,
            db=Database(settings.db_path),
            storage=LocalStorage(settings.local_storage_dir),
        )
    return _container


def set_container(container: AppContainer) -> None:
    global _container
    _container = container
