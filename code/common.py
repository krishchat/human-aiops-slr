"""Shared paths and HTTP helpers for the SLR pipeline."""
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "00_raw"
NORMALIZED = ROOT / "data" / "01_normalized"
DEDUP = ROOT / "data" / "02_deduplicated"
SCREENING = ROOT / "data" / "03_title_abstract_screening"
FULLTEXT = ROOT / "data" / "04_full_text"
SNOWBALL = ROOT / "data" / "05_snowballing"
EXTRACTION = ROOT / "data" / "06_extraction"
OUTPUTS = ROOT / "outputs"

USER_AGENT = "human-aiops-slr/1.0 (academic systematic literature review)"


def http_get(url, accept=None, retries=5, timeout=60, binary=False):
    """GET with exponential backoff on 429/5xx. Raises on other HTTP errors."""
    headers = {"User-Agent": USER_AGENT}
    if accept:
        headers["Accept"] = accept
    delay = 5
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = resp.read()
                return data if binary else data.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or attempt == retries - 1:
                raise
        except (urllib.error.URLError, TimeoutError):
            if attempt == retries - 1:
                raise
        time.sleep(delay)
        delay *= 2


def get_json(url, **kwargs):
    return json.loads(http_get(url, accept="application/json", **kwargs))


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, ensure_ascii=False), encoding="utf-8")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def openalex_abstract(inverted):
    """OpenAlex stores abstracts as an inverted index; rebuild the plain text."""
    if not inverted:
        return ""
    positions = [(p, word) for word, ps in inverted.items() for p in ps]
    return " ".join(word for _, word in sorted(positions))


def quote(value):
    return urllib.parse.quote(value, safe="")
