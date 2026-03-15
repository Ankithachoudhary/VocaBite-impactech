"""combo.py — Smart food combo suggestions."""
import json
from modules.database import fetchall

class ComboEngine:
    def get_all_combos(self):
        rows = fetchall('SELECT * FROM combos')
        for r in rows:
            r['items'] = json.loads(r['items_json'])
        return rows
