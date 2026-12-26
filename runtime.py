from __future__ import annotations

import csv
import json
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

REPO_ROOT = Path(__file__).resolve().parent
STATE_DIR = REPO_ROOT / 'state'
OUTPUT_DIR = REPO_ROOT / 'output'
DATA_DIR = REPO_ROOT / 'data'


def ensure_dir(path: str | Path) -> Path:
    directory = Path(path)
    directory.mkdir(parents=True, exist_ok=True)
    return directory



def normalize_whitespace(text: str) -> str:
    return re.sub(r'\s+', ' ', str(text or '')).strip()



def clamp_text(text: str, max_length: int) -> str:
    value = normalize_whitespace(text)
    if len(value) <= max_length:
        return value
    if max_length <= 1:
        return value[:max_length]
    return value[: max_length - 1].rstrip() + '…'



def slugify(text: str) -> str:
    value = normalize_whitespace(str(text or '')).lower()
    value = unicodedata.normalize('NFKD', value)
    value = ''.join(ch for ch in value if not unicodedata.combining(ch))
    value = re.sub(r'[^a-z0-9]+', '-', value)
    value = re.sub(r'-+', '-', value).strip('-')
    return value or 'item'



def utc_today() -> str:
    return datetime.now(timezone.utc).date().isoformat()



def read_json(path: str | Path, default: Any | None = None) -> Any:
    file_path = Path(path)
    if not file_path.exists():
        return default if default is not None else {}
    try:
        return json.loads(file_path.read_text(encoding='utf-8'))
    except Exception:
        return default if default is not None else {}



def write_json(path: str | Path, payload: Any) -> Path:
    file_path = Path(path)
    ensure_dir(file_path.parent)
    file_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding='utf-8')
    return file_path



def write_text(path: str | Path, text: str) -> Path:
    file_path = Path(path)
    ensure_dir(file_path.parent)
    file_path.write_text(text, encoding='utf-8')
    return file_path



def read_text(path: str | Path, default: str = '') -> str:
    file_path = Path(path)
    if not file_path.exists():
        return default
    return file_path.read_text(encoding='utf-8')



def append_jsonl(path: str | Path, payload: Any) -> Path:
    file_path = Path(path)
    ensure_dir(file_path.parent)
    with file_path.open('a', encoding='utf-8') as handle:
        handle.write(json.dumps(payload, ensure_ascii=False, default=str) + '\n')
    return file_path



def read_csv_rows(path: str | Path) -> list[dict[str, str]]:
    file_path = Path(path)
    if not file_path.exists():
        return []
    rows: list[dict[str, str]] = []
    with file_path.open('r', encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            rows.append({k: str(v or '').strip() for k, v in row.items()})
    return rows



def write_csv_rows(path: str | Path, rows: Iterable[dict[str, Any]], fieldnames: list[str]) -> Path:
    file_path = Path(path)
    ensure_dir(file_path.parent)
    with file_path.open('w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({name: row.get(name, '') for name in fieldnames})
    return file_path
