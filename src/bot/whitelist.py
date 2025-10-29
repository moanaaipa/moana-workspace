"""
Управление whitelist пользователей
"""
import json
import os
from pathlib import Path
from typing import List, Optional


class WhitelistManager:
    """Менеджер whitelist пользователей"""

    def __init__(self, whitelist_file: str = None):
        if whitelist_file is None:
            # По умолчанию используем data/whitelist.json
            base_dir = Path(__file__).parent.parent.parent
            whitelist_file = base_dir / "data" / "whitelist.json"

        self.whitelist_file = Path(whitelist_file)
        self._ensure_file_exists()

    def _ensure_file_exists(self):
        """Создает файл если не существует"""
        if not self.whitelist_file.exists():
            self.whitelist_file.parent.mkdir(parents=True, exist_ok=True)
            self._save({"admin_ids": [], "allowed_users": []})

    def _load(self) -> dict:
        """Загружает whitelist из JSON"""
        try:
            with open(self.whitelist_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading whitelist: {e}")
            return {"admin_ids": [], "allowed_users": []}

    def _save(self, data: dict):
        """Сохраняет whitelist в JSON"""
        try:
            with open(self.whitelist_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving whitelist: {e}")

    def is_admin(self, user_id: int) -> bool:
        """Проверяет является ли пользователь админом"""
        data = self._load()
        return user_id in data.get("admin_ids", [])

    def is_allowed(self, user_id: int) -> bool:
        """Проверяет есть ли у пользователя доступ"""
        data = self._load()
        # Админы всегда имеют доступ
        if user_id in data.get("admin_ids", []):
            return True
        return user_id in data.get("allowed_users", [])

    def add_user(self, user_id: int, username: Optional[str] = None) -> bool:
        """Добавляет пользователя в whitelist"""
        data = self._load()
        if user_id not in data["allowed_users"]:
            data["allowed_users"].append(user_id)
            self._save(data)
            print(f"✅ Added user {user_id} ({username}) to whitelist")
            return True
        return False

    def remove_user(self, user_id: int) -> bool:
        """Удаляет пользователя из whitelist"""
        data = self._load()
        if user_id in data["allowed_users"]:
            data["allowed_users"].remove(user_id)
            self._save(data)
            print(f"✅ Removed user {user_id} from whitelist")
            return True
        return False

    def add_admin(self, user_id: int) -> bool:
        """Добавляет админа"""
        data = self._load()
        if user_id not in data["admin_ids"]:
            data["admin_ids"].append(user_id)
            self._save(data)
            print(f"✅ Added admin {user_id}")
            return True
        return False

    def get_all_users(self) -> List[int]:
        """Возвращает список всех разрешенных пользователей"""
        data = self._load()
        return data.get("allowed_users", [])

    def get_all_admins(self) -> List[int]:
        """Возвращает список всех админов"""
        data = self._load()
        return data.get("admin_ids", [])

    def get_stats(self) -> dict:
        """Возвращает статистику"""
        data = self._load()
        return {
            "admins_count": len(data.get("admin_ids", [])),
            "users_count": len(data.get("allowed_users", [])),
            "total": len(data.get("admin_ids", [])) + len(data.get("allowed_users", []))
        }
