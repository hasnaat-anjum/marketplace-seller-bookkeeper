"""Atomic JSON store with .bak backup."""
from __future__ import annotations
import json, os, shutil, tempfile

DEFAULT = {"version": 1, "transactions": [], "lots": [], "mileage": [],
           "settings": {"mileage_rate_cents": 70, "income_tax_rate_pct": 12.0,
                        "currency_symbol": "$", "business_name": "My Reselling Business"}}

class Store:
    def __init__(self, path: str):
        self.path = path
        self.data = self._load()
    def _load(self):
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as fh:
                data = json.load(fh)
            for k, v in DEFAULT.items():
                data.setdefault(k, json.loads(json.dumps(v)))
            return data
        return json.loads(json.dumps(DEFAULT))
    def save(self):
        d = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(d, exist_ok=True)
        if os.path.exists(self.path):
            shutil.copyfile(self.path, self.path + ".bak")
        fd, tmp = tempfile.mkstemp(dir=d, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(self.data, fh, indent=2, ensure_ascii=False)
            os.replace(tmp, self.path)
        except BaseException:
            if os.path.exists(tmp):
                os.unlink(tmp)
            raise
