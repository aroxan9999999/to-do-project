import json, os
from typing import Optional

class TokenStore:
    def __init__(self, path: str = "tokens.json"):
        self.path = path
        self._data = {}
        self._load()

    def _load(self):
        if os.path.exists(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    self._data = json.load(f)
            except Exception:
                self._data = {}
        else:
            self._data = {}

    def _save(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self._data, f, ensure_ascii=False, indent=2)

    def set_token(self, tg_user_id: int, token: str):
        self._data[str(tg_user_id)] = token
        self._save()

    def get_token(self, tg_user_id: int) -> Optional[str]:
        return self._data.get(str(tg_user_id))

    def del_token(self, tg_user_id: int):
        if str(tg_user_id) in self._data:
            del self._data[str(tg_user_id)]
            self._save()
