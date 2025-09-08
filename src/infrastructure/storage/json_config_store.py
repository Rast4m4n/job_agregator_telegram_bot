import json

from ...domain.repositories.config_store import ConfigStore


class JsonConfigStore(ConfigStore):
    def __init__(self, path: str):
        self._path = path

    def _load(self) -> dict:
        """Читает JSON-файл конфигурации. При ошибке возвращает пустой dict."""
        try:
            with open(self._path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _save(self, data: dict) -> None:
        """Сохраняет конфигурацию в JSON c читабельным форматированием."""
        with open(self._path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def get_title_filter(self, default: str = "") -> str:
        data = self._load()
        return (data.get("keyword") or default).strip()

    def set_title_filter(self, value: str) -> None:
        data = self._load()
        data["keyword"] = value.strip()
        self._save(data)


