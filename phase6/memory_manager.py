import datetime
import json
import os


class MemoryManager:
    def __init__(self, memory_file=None):
        self.short_term = []   # session memory
        self.long_term = {}    # durable facts
        self.memory_file = memory_file or os.path.join(os.path.dirname(os.path.abspath(__file__)), "long_term_memory.json")
        self._load_long_term()

    def _load_long_term(self):
        if not os.path.exists(self.memory_file):
            return

        try:
            with open(self.memory_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.long_term = data.get("long_term", {})
        except (json.JSONDecodeError, OSError):
            self.long_term = {}

    def _save_long_term(self):
        payload = {
            "long_term": self.long_term,
            "persisted_at": datetime.datetime.utcnow().isoformat() + "Z"
        }
        os.makedirs(os.path.dirname(self.memory_file), exist_ok=True)
        with open(self.memory_file, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)

    def add_short_term(self, message):
        self.short_term.append(message)
        if len(self.short_term) > 10:  # safeguard: keep last 10
            self.short_term.pop(0)

        if len(self.short_term) == 10:
            self._save_long_term()

    def add_long_term(self, key, value):
        self.long_term[key] = value
        self._save_long_term()

    def reset_short_term(self):
        """Archive the session's interactions into long-term memory, then clear."""
        if self.short_term:
            archived = self.long_term.setdefault("archived_sessions", [])
            archived.append({
                "archived_at": datetime.datetime.now().isoformat(),
                "entries": list(self.short_term),
            })

        self.short_term = []
        self._save_long_term()

    def reset_long_term(self):
        self.long_term = {}
        self._save_long_term()

    def get_context(self):
        return {
            "short_term": self.short_term,
            "long_term": self.long_term
        }
