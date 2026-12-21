"""Catalog schema validation, stable IDs, icon storage, and GitHub Pages generation.

Conforms strictly to PS5 Payload Manager (`itsPLK/ps5-payload-manager`) C backend
limits in `include/repository.h`, `src/slot.c`, and `CUSTOM_REPOSITORIES.md`.
"""

from __future__ import annotations

import base64
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
SOURCES_FILE = ROOT_DIR / "sources.json"
CATALOG_FILE = ROOT_DIR / "payloads.json"
ICONS_FILE = ROOT_DIR / "icons.json"
README_FILE = ROOT_DIR / "README.md"
PAYLOADS_DOC_FILE = ROOT_DIR / "PAYLOADS.md"
SITE_DIR = ROOT_DIR / "site"

# Exact RepoPayload buffer capacities (max UTF-8 bytes = capacity - 1) from include/repository.h
FIELD_BYTE_LIMITS: dict[str, int] = {
    "id": 127,
    "name": 127,
    "filename": 255,
    "url": 1023,
    "source": 1023,
    "source_direct": 1023,
    "description": 1023,
    "last_update": 63,
    "version": 63,
    "category": 127,
    "icon_key": 127,
    "author": 127,
    "details_url": 1023,
}

CHECKSUM_RE = re.compile(r"^[0-9a-f]{64}$")
ICON_PREFIXES = (
    "data:image/png;base64,",
    "data:image/jpeg;base64,",
    "data:image/svg+xml;base64,",
)
ICON_MAX_CHARS = 12288
ICONS_MAX_BYTES = 4 * 1024 * 1024
ICONS_MAX_KEYS = 4096

PUBLIC_FIELD_ORDER = [
    "id",
    "name",
    "filename",
    "url",
    "version",
    "last_update",
    "checksum",
    "category",
    "description",
    "author",
    "source",
    "source_direct",
    "details_url",
    "icon_key",
]


def atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
        os.replace(tmp_name, path)
    finally:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)


def atomic_write_json(path: Path, value: Any) -> None:
    atomic_write_text(path, json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def utf8_truncate(value: str, max_bytes: int, ellipsis: str = "...") -> str:
    """Truncate a string cleanly on UTF-8 codepoint boundaries within max_bytes."""
    raw = value.encode("utf-8")
    if len(raw) <= max_bytes:
        return value
    suffix = ellipsis.encode("utf-8")
    if max_bytes <= len(suffix):
        return raw[:max_bytes].decode("utf-8", errors="ignore")
    trimmed = raw[: max_bytes - len(suffix)].decode("utf-8", errors="ignore")
    return trimmed.rstrip() + ellipsis


def payload_id(text: str) -> str:
    """Exact port of Payload Manager's `slot_slug()` (`src/slot.c`).

    ASCII lowercase [a-z0-9], '.' and '_' preserved unless leading or following '.',
    runs of other bytes collapse to '-', trailing '-._' stripped, max 127 bytes.
    """
    out: list[str] = []
    last_dash = True
    for byte in (text or "").encode("utf-8"):
        if len(out) >= FIELD_BYTE_LIMITS["id"]:
            break
        ch = chr(byte)
        if byte < 128 and ch.isalnum():
            out.append(ch.lower())
            last_dash = False
        elif ch in "._" and out and out[-1] != ".":
            out.append(ch)
            last_dash = False
        elif not last_dash:
            out.append("-")
            last_dash = True
    while out and out[-1] in "-._":
        out.pop()
    return "".join(out) or "payload"


def validate_id(value: str) -> str:
    if not isinstance(value, str) or not value or payload_id(value) != value:
        suggestion = payload_id(value if isinstance(value, str) else "")
        raise ValueError(
            f"Invalid payload id {value!r}: must match normalized slot_slug form (e.g. {suggestion!r})"
        )
    if value == "pldmgr":
        raise ValueError(
            "Payload id 'pldmgr' is reserved by Payload Manager and ignored in custom repositories"
        )
    return value


def sanitize_filename_stem(stem: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", stem.strip()).strip("-._")
    return cleaned or "payload"


def sanitize_version_for_filename(version: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", (version or "").strip()).strip("-._")
    return cleaned or "latest"


def normalize_and_validate_entry(raw_entry: dict[str, Any]) -> dict[str, Any]:
    """Normalize optional fields, truncate safe display fields, and validate strict requirements."""
    entry = dict(raw_entry)

    name = (entry.get("name") or "").strip()
    if not name:
        raise ValueError("Payload entry missing required 'name'")
    name = utf8_truncate(name, FIELD_BYTE_LIMITS["name"], "")
    entry["name"] = name

    raw_id = entry.get("id") or payload_id(name)
    entry["id"] = validate_id(raw_id)

    filename = (entry.get("filename") or "").strip()
    if not filename or "/" in filename or "\\" in filename or filename in {".", ".."}:
        raise ValueError(f"Invalid filename {filename!r} for payload {entry['id']!r}")
    if len(filename.encode("utf-8")) > FIELD_BYTE_LIMITS["filename"]:
        raise ValueError(f"Filename exceeds {FIELD_BYTE_LIMITS['filename']} bytes: {filename!r}")
    entry["filename"] = filename

    url = (entry.get("url") or "").strip()
    if not url.startswith(("https://", "http://")):
        raise ValueError(f"Payload {entry['id']!r} URL must start with https:// or http://: {url!r}")
    if len(url.encode("utf-8")) > FIELD_BYTE_LIMITS["url"]:
        raise ValueError(f"Payload {entry['id']!r} URL exceeds {FIELD_BYTE_LIMITS['url']} bytes")
    entry["url"] = url

    checksum = (entry.get("checksum") or "").strip().lower()
    if checksum:
        if not CHECKSUM_RE.match(checksum):
            raise ValueError(
                f"Payload {entry['id']!r} checksum must be 64 lowercase hex characters: {checksum!r}"
            )
        entry["checksum"] = checksum
    else:
        entry.pop("checksum", None)

    # Truncate descriptive/metadata strings safely to C buffer capacities
    for field in ("description", "category", "author", "version", "last_update"):
        if field in entry and entry[field] is not None:
            val = str(entry[field]).strip()
            if val:
                limit = FIELD_BYTE_LIMITS[field]
                ellipsis = "..." if field == "description" else ""
                entry[field] = utf8_truncate(val, limit, ellipsis)
            else:
                entry.pop(field, None)

    # Strict validation for optional URLs and icon keys
    for url_field in ("source", "source_direct", "details_url"):
        if url_field in entry and entry[url_field] is not None:
            val = str(entry[url_field]).strip()
            if not val:
                entry.pop(url_field, None)
                continue
            if not val.startswith(("https://", "http://")):
                raise ValueError(f"Field {url_field!r} must be an HTTP(S) URL: {val!r}")
            if len(val.encode("utf-8")) > FIELD_BYTE_LIMITS[url_field]:
                raise ValueError(f"Field {url_field!r} exceeds {FIELD_BYTE_LIMITS[url_field]} bytes")
            entry[url_field] = val

    if "icon_key" in entry and entry["icon_key"] is not None:
        icon_key = str(entry["icon_key"]).strip()
        if icon_key:
            if len(icon_key.encode("utf-8")) > FIELD_BYTE_LIMITS["icon_key"]:
                raise ValueError(f"icon_key exceeds {FIELD_BYTE_LIMITS['icon_key']} bytes")
            entry["icon_key"] = icon_key
        else:
            entry.pop("icon_key", None)

    ordered: dict[str, Any] = {}
    for key in PUBLIC_FIELD_ORDER:
        if key in entry and entry[key] is not None:
            ordered[key] = entry[key]
    return ordered


def validate_catalog_entries(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if len(entries) > 4096:
        raise ValueError("Payload Manager allows at most 4,096 items per catalog")
    normalized: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for raw in entries:
        item = normalize_and_validate_entry(raw)
        if item["id"] in seen_ids:
            raise ValueError(f"Duplicate payload id {item['id']!r} in catalog")
        seen_ids.add(item["id"])
        normalized.append(item)
    return normalized


def validate_icons_map(icons: dict[str, str]) -> dict[str, str]:
    if not isinstance(icons, dict):
        raise ValueError("icons.json top-level 'icons' field must be an object")
    if len(icons) > ICONS_MAX_KEYS:
        raise ValueError(f"icons.json exceeds {ICONS_MAX_KEYS} unique keys")
    validated: dict[str, str] = {}
    for key, data_uri in icons.items():
        if not isinstance(key, str) or not key or len(key.encode("utf-8")) > FIELD_BYTE_LIMITS["icon_key"]:
            raise ValueError(f"Invalid icon key: {key!r}")
        if not isinstance(data_uri, str) or not data_uri.startswith(ICON_PREFIXES):
            raise ValueError(
                f"Icon {key!r} must be a PNG, JPEG, or SVG base64 data URI (WebP/URLs unsupported)"
            )
        if len(data_uri) > ICON_MAX_CHARS:
            raise ValueError(f"Icon {key!r} exceeds {ICON_MAX_CHARS} characters ({len(data_uri)})")
        encoded_part = data_uri.split(",", 1)[1]
        raw_bytes = base64.b64decode(encoded_part, validate=True)
        if not raw_bytes:
            raise ValueError(f"Icon {key!r} contains empty image data")
        validated[key] = data_uri

    serialized = json.dumps({"icons": validated}, ensure_ascii=False).encode("utf-8")
    if len(serialized) >= ICONS_MAX_BYTES:
        raise ValueError("icons.json exceeds Payload Manager's 4 MiB catalog limit")
    return validated


def assign_icon_data_uri(icons: dict[str, str], data_uri: str) -> str:
    """Validate and insert a base64 data URI into icons map, returning its content-addressed key."""
    candidate = dict(icons)
    key = hashlib.sha256(data_uri.encode("ascii")).hexdigest()
    candidate[key] = data_uri
    validate_icons_map(candidate)
    icons[key] = data_uri
    return key


def load_sources_config(path: Path = SOURCES_FILE) -> dict[str, Any]:
    if not path.exists():
        return {"catalog_name": "PS5 Payloads", "release_tag": "payloads-mirror", "sources": []}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a JSON object")
    data.setdefault("catalog_name", "PS5 Payloads")
    data.setdefault("release_tag", "payloads-mirror")
    data.setdefault("sources", [])
    if not isinstance(data["sources"], list):
        raise ValueError(f"{path} 'sources' must be a list")
    return data


def load_existing_catalog(path: Path = CATALOG_FILE) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        return list(data.get("payloads", []))
    if isinstance(data, list):
        return data
    return []


def load_icons(path: Path = ICONS_FILE) -> dict[str, str]:
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return validate_icons_map(data.get("icons", {}))


def detect_github_repo(config: dict[str, Any] | None = None) -> tuple[str, str] | tuple[None, None]:
    """Resolve (owner, repo) from config, GITHUB_REPOSITORY env var, or git remote origin."""
    if config and config.get("github_repo"):
        parts = str(config["github_repo"]).strip("/").split("/")
        if len(parts) == 2 and all(parts):
            return parts[0], parts[1]

    env_repo = os.environ.get("GITHUB_REPOSITORY", "").strip("/")
    if "/" in env_repo:
        owner, repo = env_repo.split("/", 1)
        if owner and repo:
            return owner, repo

    try:
        res = subprocess.run(
            ["git", "-C", str(ROOT_DIR), "remote", "get-url", "origin"],
            capture_output=True,
            text=True,
            check=True,
        )
        remote = res.stdout.strip()
        match = re.search(r"github\.com[:/]([^/]+)/([^/\s]+?)(?:\.git)?$", remote)
        if match:
            return match.group(1), match.group(2)
    except Exception:
        pass

    return None, None


def compute_pages_catalog_url(owner: str | None, repo: str | None) -> str:
    if owner and repo:
        if repo.lower() == f"{owner.lower()}.github.io":
            return f"https://{owner.lower()}.github.io/payloads.json"
        return f"https://{owner.lower()}.github.io/{repo}/payloads.json"
    return "https://<your-github-username>.github.io/<your-repo-name>/payloads.json"


def save_catalog_files(
    entries: list[dict[str, Any]],
    catalog_name: str = "PS5 Payloads",
    icons: dict[str, str] | None = None,
    catalog_path: Path = CATALOG_FILE,
    icons_path: Path = ICONS_FILE,
) -> list[dict[str, Any]]:
    """Validate and atomically write icons.json and payloads.json."""
    validated_entries = validate_catalog_entries(entries)
    validated_icons = validate_icons_map(icons if icons is not None else load_icons(icons_path))

    # Publish icons before catalog references
    atomic_write_json(icons_path, {"icons": validated_icons})

    doc = {
        "name": utf8_truncate(catalog_name.strip() or "PS5 Payloads", 255, ""),
        "icons_url": "icons.json",
        "payloads": validated_entries,
    }
    encoded = json.dumps(doc, ensure_ascii=False).encode("utf-8")
    if len(encoded) >= 16 * 1024 * 1024:
        raise ValueError("Catalog exceeds Payload Manager's 16 MiB manifest limit")

    atomic_write_json(catalog_path, doc)
    return validated_entries


def _escape_md_cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\r", " ").replace("\n", " ").strip()


def render_payloads_summary_table(entries: list[dict[str, Any]]) -> str:
    if not entries:
        return "_No payloads mirrored yet. Add repositories to `sources.json` and run a sync._"

    rows = [
        "| Payload | Version | Description | Last Updated | Source | Direct Download |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for item in entries:
        name = _escape_md_cell(item.get("name", item["id"]))
        ver = _escape_md_cell(item.get("version", "—"))
        desc = _escape_md_cell(item.get("description", "No description provided."))
        updated = _escape_md_cell(item.get("last_update", "—"))
        source_cell = f"[Source]({item['source']})" if item.get("source") else "—"
        dl_cell = f"[Download `.elf`]({item['url']})"
        rows.append(
            f"| **{name}** | `{ver}` | {desc} | `{updated}` | {source_cell} | {dl_cell} |"
        )
    return "\n".join(rows)


def update_readme_table(
    entries: list[dict[str, Any]],
    readme_path: Path = README_FILE,
) -> None:
    if not readme_path.exists():
        return

    start_marker = "<!-- PAYLOADS_START -->"
    end_marker = "<!-- PAYLOADS_END -->"
    content = readme_path.read_text(encoding="utf-8")
    if start_marker not in content or end_marker not in content:
        return

    body = render_payloads_summary_table(entries)
    replacement = f"{start_marker}\n{body}\n{end_marker}"
    updated_content = re.sub(
        f"{re.escape(start_marker)}.*?{re.escape(end_marker)}",
        lambda _: replacement,
        content,
        flags=re.DOTALL,
    )
    if updated_content != content:
        atomic_write_text(readme_path, updated_content)


def render_payloads_documentation(
    entries: list[dict[str, Any]],
    catalog_name: str = "PS5 Payloads",
) -> str:
    lines: list[str] = [
        f"# {catalog_name} — Watched Payloads Documentation",
        "",
        "> **Auto-generated file:** Maintained automatically by `scripts/sync_payloads.py` and `.github/workflows/sync.yml`.",
        "> Stays strictly in sync with [`sources.json`](./sources.json) and [`payloads.json`](./payloads.json) whenever upstream releases update or watched sources change.",
        "",
        f"**Total Watched Payloads:** {len(entries)}",
        "",
        "## Summary Table",
        "",
        render_payloads_summary_table(entries),
        "",
    ]

    if not entries:
        return "\n".join(lines).rstrip() + "\n"

    lines.extend(["---", "", "## Detailed Payload Reference", ""])

    # Group by category in stable display order while preserving last_update sort within each category
    by_category: dict[str, list[dict[str, Any]]] = {}
    for item in entries:
        cat = item.get("category", "Uncategorized")
        by_category.setdefault(cat, []).append(item)

    preferred_category_order = [
        "System & Jailbreak",
        "Loaders",
        "Games",
        "Networking & Servers",
        "Files & Saves",
        "Monitoring & Debugging",
        "Utilities & Tools",
        "Uncategorized",
    ]
    ordered_categories = [c for c in preferred_category_order if c in by_category] + sorted(
        c for c in by_category if c not in preferred_category_order
    )

    for cat in ordered_categories:
        lines.extend([f"### {cat}", ""])
        for item in by_category[cat]:
            name = item.get("name", item["id"])
            ver = item.get("version", "—")
            desc = item.get("description", "No description provided.")
            updated = item.get("last_update", "—")
            author = item.get("author", "Unknown")
            filename = item["filename"]
            checksum = item.get("checksum", "—")
            source = item.get("source")
            url = item["url"]
            source_direct = item.get("source_direct")

            lines.append(f"#### {name} (`{ver}`)")
            lines.append("")
            lines.append(f"{desc}")
            lines.append("")
            lines.append(f"- **Payload ID:** `{item['id']}`")
            lines.append(f"- **Author:** `{author}`")
            lines.append(f"- **Version:** `{ver}`")
            lines.append(f"- **Last Updated:** `{updated}`")
            lines.append(f"- **Mirrored Filename:** `{filename}`")
            lines.append(f"- **SHA-256 Checksum:** `{checksum}`")
            if source:
                lines.append(f"- **Source Repository:** {source}")
            lines.append(f"- **Direct Download (Mirror):** {url}")
            if source_direct and source_direct != url:
                lines.append(f"- **Upstream Release Asset:** {source_direct}")
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def update_payloads_doc(
    entries: list[dict[str, Any]],
    catalog_name: str = "PS5 Payloads",
    doc_path: Path = PAYLOADS_DOC_FILE,
) -> None:
    rendered = render_payloads_documentation(entries=entries, catalog_name=catalog_name)
    existing = doc_path.read_text(encoding="utf-8") if doc_path.exists() else None
    if existing != rendered:
        atomic_write_text(doc_path, rendered)


def render_index_html(
    catalog_name: str,
    entries: list[dict[str, Any]],
    catalog_url: str,
    icons: dict[str, str] | None = None,
    ga_measurement_id: str = "",
) -> str:
    escaped_title = html.escape(catalog_name)
    escaped_url = html.escape(catalog_url)
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    icons_map = icons or {}
    clean_ga_id = ga_measurement_id.strip()
    ga_snippet = (
        f"""  <script async src="https://www.googletagmanager.com/gtag/js?id={html.escape(clean_ga_id)}" fetchpriority="low"></script>
  <script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){{dataLayer.push(arguments);}}
    gtag('js', new Date());
    gtag('config', '{html.escape(clean_ga_id)}');
  </script>\n"""
        if clean_ga_id
        else ""
    )

    payload_records: list[dict[str, Any]] = []
    categories_set: set[str] = set()
    for item in entries:
        cat = str(item.get("category") or "Uncategorized").strip() or "Uncategorized"
        categories_set.add(cat)
        icon_uri = icons_map.get(item.get("icon_key", ""), "")
        payload_records.append(
            {
                "id": item["id"],
                "name": item.get("name", item["id"]),
                "filename": item.get("filename", ""),
                "url": item["url"],
                "version": item.get("version", ""),
                "last_update": item.get("last_update", ""),
                "checksum": item.get("checksum", ""),
                "category": cat,
                "description": item.get("description", ""),
                "author": item.get("author", ""),
                "source": item.get("source", ""),
                "source_direct": item.get("source_direct", ""),
                "icon": icon_uri,
            }
        )

    embedded_data = json.dumps(
        {
            "catalogUrl": catalog_url,
            "generatedAt": generated_at,
            "payloads": payload_records,
            "categories": sorted(categories_set, key=lambda c: c.lower()),
        },
        separators=(",", ":"),
    ).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <script>
    try {{
      var stored = localStorage.getItem('pspf_payloads_theme');
      var prefersDark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
      var useDark = stored === 'dark' ? true : stored === 'light' ? false : prefersDark;
      document.documentElement.classList.toggle('dark', useDark);
    }} catch (e) {{
      document.documentElement.classList.add('dark');
    }}
  </script>
  <title>{escaped_title} — PSPackForge</title>
  <meta name="description" content="Search, filter, and download curated PS5 homebrew payloads and add {escaped_url} directly to PS5 Payload Manager.">
  <link rel="icon" type="image/svg+xml" href="favicon.svg">
  <meta name="theme-color" content="#0F172A">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600&family=Plus+Jakarta+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet">
{ga_snippet}  <style>
    :root {{
      --bg: #f8fafc;
      --surface: #ffffff;
      --surface-alt: #f1f5f9;
      --border: #e2e8f0;
      --text: #0f172a;
      --text-muted: #475569;
      --accent: #4f46e5;
      --accent-2: #0e7490;
      --accent-2-text: #ffffff;
      --badge-bg: rgba(79, 70, 229, 0.1);
      --badge-text: #3730a3;
      --badge-border: rgba(79, 70, 229, 0.25);
      --shadow: 0 10px 30px -12px rgba(15, 23, 42, 0.12);
    }}
    html.dark {{
      color-scheme: dark;
      --bg: #0b1120;
      --surface: #0f172a;
      --surface-alt: #131f38;
      --border: #1e293b;
      --text: #f8fafc;
      --text-muted: #94a3b8;
      --accent: #6366f1;
      --accent-2: #06b6d4;
      --accent-2-text: #020617;
      --badge-bg: rgba(6, 182, 212, 0.12);
      --badge-text: #67e8f9;
      --badge-border: rgba(6, 182, 212, 0.32);
      --shadow: 0 18px 40px -18px rgba(0, 0, 0, 0.65);
    }}
    * {{ box-sizing: border-box; }}
    html, body {{ overflow-x: clip; }}
    body {{
      margin: 0;
      font-family: "Plus Jakarta Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background:
        radial-gradient(900px 420px at 15% -10%, rgba(79, 70, 229, 0.18), transparent 60%),
        radial-gradient(800px 380px at 85% -10%, rgba(6, 182, 212, 0.14), transparent 60%),
        var(--bg);
      color: var(--text);
      line-height: 1.55;
      min-height: 100vh;
    }}
    .font-heading {{ font-family: "Space Grotesk", "Plus Jakarta Sans", sans-serif; }}
    .font-mono {{ font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace; }}
    a {{ color: inherit; text-decoration: none; }}
    button {{ font-family: inherit; cursor: pointer; }}

    .nav {{
      position: sticky;
      top: 0;
      z-index: 30;
      backdrop-filter: blur(14px);
      background: color-mix(in srgb, var(--bg) 82%, transparent);
      border-bottom: 1px solid var(--border);
    }}
    .nav-inner {{
      max-width: 1180px;
      margin: 0 auto;
      padding: 0.85rem 1.25rem;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 1rem;
      flex-wrap: wrap;
    }}
    .brand {{
      display: flex;
      align-items: center;
      gap: 0.75rem;
    }}
    .brand-title {{ font-size: 1.05rem; font-weight: 700; letter-spacing: -0.02em; }}
    .brand-sub {{ font-size: 0.72rem; color: var(--text-muted); }}
    .nav-links {{
      display: flex;
      align-items: center;
      gap: 0.6rem;
      flex-wrap: wrap;
    }}
    .nav-link {{
      padding: 0.42rem 0.75rem;
      border-radius: 8px;
      font-size: 0.82rem;
      font-weight: 600;
      color: var(--text-muted);
      border: 1px solid transparent;
      transition: all 0.15s ease;
    }}
    .nav-link:hover {{
      color: var(--text);
      background: var(--surface);
      border-color: var(--border);
    }}
    .theme-group {{
      display: inline-flex;
      align-items: center;
      gap: 2px;
      padding: 2px;
      border-radius: 9px;
      border: 1px solid var(--border);
      background: var(--surface);
    }}
    .theme-btn {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 28px;
      height: 28px;
      padding: 0;
      border-radius: 7px;
      border: none;
      background: transparent;
      color: var(--text-muted);
      transition: all 0.15s ease;
    }}
    .theme-btn:hover {{ color: var(--text); }}
    .theme-btn.active {{
      background: var(--accent-2);
      color: var(--accent-2-text);
    }}

    .container {{
      max-width: 1180px;
      margin: 0 auto;
      padding: 2rem 1.25rem 4rem;
    }}
    .hero {{
      display: grid;
      gap: 1.25rem;
      grid-template-columns: minmax(0, 1.3fr) minmax(0, 1fr);
      align-items: stretch;
      margin-bottom: 1.75rem;
    }}
    @media (max-width: 900px) {{
      .hero {{ grid-template-columns: minmax(0, 1fr); }}
    }}
    .panel {{
      min-width: 0;
      max-width: 100%;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 1.35rem;
      box-shadow: var(--shadow);
    }}
    .eyebrow {{
      display: inline-flex;
      align-items: center;
      gap: 0.45rem;
      font-size: 0.74rem;
      font-weight: 700;
      letter-spacing: 0.04em;
      text-transform: uppercase;
      color: var(--accent-2);
    }}
    h1 {{
      margin: 0.45rem 0 0.5rem;
      font-size: clamp(1.65rem, 3vw, 2.3rem);
      line-height: 1.15;
      letter-spacing: -0.025em;
    }}
    .hero-copy {{
      margin: 0;
      color: var(--text-muted);
      font-size: 0.94rem;
    }}
    .stats-row {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.6rem;
      margin-top: 1rem;
    }}
    .stat-pill {{
      font-size: 0.76rem;
      font-weight: 600;
      padding: 0.3rem 0.68rem;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--surface-alt);
      color: var(--text-muted);
    }}
    .stat-pill strong {{ color: var(--text); }}

    .url-row {{
      display: flex;
      gap: 0.55rem;
      margin-top: 0.65rem;
      flex-wrap: wrap;
      align-items: stretch;
    }}
    .url-box {{
      flex: 1 1 200px;
      min-width: 0;
      max-width: 100%;
      background: var(--surface-alt);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 0.58rem 0.8rem;
      font-size: 0.82rem;
      color: var(--accent-2);
      overflow-x: auto;
      white-space: nowrap;
    }}
    .btn-primary {{
      background: var(--accent-2);
      color: var(--accent-2-text);
      border: none;
      border-radius: 10px;
      padding: 0.58rem 1rem;
      font-size: 0.82rem;
      font-weight: 700;
      transition: opacity 0.15s ease;
    }}
    .btn-primary:hover {{ opacity: 0.92; }}
    .btn-secondary {{
      background: var(--surface-alt);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 0.52rem 0.85rem;
      font-size: 0.8rem;
      font-weight: 600;
    }}
    .btn-secondary:hover {{ border-color: var(--accent-2); }}
    .steps {{
      margin: 0.75rem 0 0;
      padding-left: 1.15rem;
      font-size: 0.82rem;
      color: var(--text-muted);
    }}
    .steps li + li {{ margin-top: 0.2rem; }}

    .toolbar {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 1rem 1.15rem;
      margin-bottom: 1.25rem;
      display: flex;
      flex-direction: column;
      gap: 0.85rem;
    }}
    .toolbar-top {{
      display: flex;
      gap: 0.75rem;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
    }}
    .search-wrap {{
      position: relative;
      flex: 1;
      min-width: 240px;
    }}
    .search-input {{
      width: 100%;
      padding: 0.62rem 4.2rem 0.62rem 0.9rem;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: var(--surface-alt);
      color: var(--text);
      font-size: 0.88rem;
      outline: none;
    }}
    .search-input:focus {{ border-color: var(--accent-2); }}
    .search-kbd {{
      position: absolute;
      right: 0.65rem;
      top: 50%;
      transform: translateY(-50%);
      font-size: 0.72rem;
      color: var(--text-muted);
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 0.1rem 0.42rem;
      pointer-events: none;
    }}
    .select-group {{
      display: flex;
      gap: 0.55rem;
      flex-wrap: wrap;
      align-items: center;
    }}
    select {{
      padding: 0.58rem 0.75rem;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: var(--surface-alt);
      color: var(--text);
      font-size: 0.82rem;
      font-weight: 600;
      outline: none;
    }}
    .cat-pills {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.45rem;
    }}
    .cat-pill {{
      padding: 0.36rem 0.72rem;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--surface-alt);
      color: var(--text-muted);
      font-size: 0.78rem;
      font-weight: 600;
      transition: all 0.15s ease;
    }}
    .cat-pill:hover {{ color: var(--text); border-color: var(--accent-2); }}
    .cat-pill.active {{
      background: var(--accent-2);
      color: var(--accent-2-text);
      border-color: var(--accent-2);
    }}

    .results-meta {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 0.75rem;
      flex-wrap: wrap;
      margin-bottom: 0.9rem;
      font-size: 0.82rem;
      color: var(--text-muted);
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 1rem;
    }}
    @media (max-width: 1024px) {{
      .grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
    }}
    @media (max-width: 640px) {{
      .grid {{ grid-template-columns: minmax(0, 1fr); }}
      .nav-inner {{ padding: 0.75rem 1rem; gap: 0.6rem; }}
      .nav-links {{ width: 100%; justify-content: space-between; gap: 0.35rem; }}
      .nav-link {{ padding: 0.38rem 0.55rem; font-size: 0.78rem; }}
      .container {{ padding: 1.25rem 0.9rem 3rem; }}
      .panel {{ padding: 1.05rem; }}
      .url-row {{ flex-direction: column; }}
      .url-box {{ flex: none; width: 100%; }}
      .url-row .btn-primary {{ width: 100%; }}
      .search-wrap {{ min-width: 0; width: 100%; flex: 1 1 100%; }}
      .select-group {{ width: 100%; }}
      .select-group select {{ flex: 1; min-width: 0; }}
    }}
    .payload-card {{
      min-width: 0;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 1.05rem;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: 0.85rem;
      transition: transform 0.15s ease, border-color 0.15s ease;
    }}
    .payload-card:hover {{
      transform: translateY(-2px);
      border-color: color-mix(in srgb, var(--accent-2) 55%, var(--border));
    }}
    .card-head {{
      display: flex;
      gap: 0.75rem;
      align-items: flex-start;
    }}
    .payload-icon {{
      width: 48px;
      height: 48px;
      border-radius: 12px;
      object-fit: cover;
      flex-shrink: 0;
      border: 1px solid var(--border);
      background: var(--surface-alt);
      display: flex;
      align-items: center;
      justify-content: center;
      font-weight: 700;
      font-size: 1rem;
      color: var(--accent-2);
    }}
    .payload-title {{
      margin: 0;
      font-size: 1rem;
      font-weight: 700;
      line-height: 1.25;
      word-break: break-word;
    }}
    .payload-sub {{
      font-size: 0.74rem;
      color: var(--text-muted);
      margin-top: 0.18rem;
    }}
    .badge-row {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.4rem;
      margin-top: 0.55rem;
    }}
    .badge {{
      display: inline-flex;
      align-items: center;
      padding: 0.16rem 0.55rem;
      border-radius: 999px;
      font-size: 0.72rem;
      font-weight: 600;
      background: var(--badge-bg);
      color: var(--badge-text);
      border: 1px solid var(--badge-border);
    }}
    .badge-neutral {{
      background: var(--surface-alt);
      color: var(--text-muted);
      border-color: var(--border);
    }}
    .payload-desc {{
      font-size: 0.84rem;
      color: var(--text-muted);
      margin: 0.6rem 0 0;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }}
    .card-actions {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.5rem;
      align-items: center;
      justify-content: space-between;
      border-top: 1px solid var(--border);
      padding-top: 0.75rem;
    }}
    .action-left {{ display: flex; flex-wrap: wrap; gap: 0.45rem; }}

    .pagination {{
      display: flex;
      justify-content: center;
      align-items: center;
      gap: 0.4rem;
      flex-wrap: wrap;
      margin-top: 1.6rem;
    }}
    .page-btn {{
      min-width: 36px;
      height: 36px;
      padding: 0 0.7rem;
      border-radius: 9px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      font-size: 0.82rem;
      font-weight: 600;
    }}
    .page-btn.active {{
      background: var(--accent-2);
      color: var(--accent-2-text);
      border-color: var(--accent-2);
    }}
    .page-btn:disabled {{ opacity: 0.45; cursor: not-allowed; }}

    .empty {{
      text-align: center;
      padding: 3rem 1rem;
      color: var(--text-muted);
      background: var(--surface);
      border: 1px dashed var(--border);
      border-radius: 16px;
    }}

    .modal-backdrop {{
      position: fixed;
      inset: 0;
      z-index: 50;
      background: rgba(2, 6, 23, 0.72);
      backdrop-filter: blur(4px);
      display: none;
      align-items: center;
      justify-content: center;
      padding: 1rem;
    }}
    .modal-backdrop.open {{ display: flex; }}
    .modal {{
      width: 100%;
      max-width: 580px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 18px;
      padding: 1.35rem;
      box-shadow: var(--shadow);
      max-height: 90vh;
      overflow-y: auto;
    }}
    .modal-meta {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 0.65rem;
      margin: 1rem 0;
    }}
    @media (max-width: 520px) {{
      .modal-meta {{ grid-template-columns: 1fr; }}
    }}
    .meta-box {{
      background: var(--surface-alt);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 0.6rem 0.75rem;
      font-size: 0.78rem;
    }}
    .meta-label {{ color: var(--text-muted); font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.04em; }}
    .meta-val {{ margin-top: 0.15rem; font-weight: 600; word-break: break-all; }}

    footer {{
      margin-top: 2.5rem;
      padding-top: 1.25rem;
      border-top: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 0.75rem;
      flex-wrap: wrap;
      font-size: 0.8rem;
      color: var(--text-muted);
    }}
  </style>
</head>
<body>
  <nav class="nav">
    <div class="nav-inner">
      <a href="/" class="brand">
        <svg width="36" height="36" viewBox="0 0 128 128" fill="none" aria-hidden="true">
          <defs>
            <linearGradient id="pf-cf-core" x1="64" y1="16" x2="64" y2="116" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stop-color="#1E293B"/>
              <stop offset="55%" stop-color="#0F172A"/>
              <stop offset="100%" stop-color="#070B14"/>
            </linearGradient>
            <linearGradient id="pf-cf-blade-l" x1="18" y1="14" x2="42" y2="116" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stop-color="#F8FAFC"/>
              <stop offset="60%" stop-color="#E2E8F0"/>
              <stop offset="100%" stop-color="#CBD5E1"/>
            </linearGradient>
            <linearGradient id="pf-cf-blade-r" x1="110" y1="14" x2="86" y2="116" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stop-color="#F8FAFC"/>
              <stop offset="60%" stop-color="#E2E8F0"/>
              <stop offset="100%" stop-color="#CBD5E1"/>
            </linearGradient>
            <linearGradient id="pf-cf-led" x1="64" y1="18" x2="64" y2="114" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stop-color="#22D3EE"/>
              <stop offset="52%" stop-color="#06B6D4"/>
              <stop offset="100%" stop-color="#4F46E5"/>
            </linearGradient>
          </defs>
          <path d="M37 25C43 20.5 53 18.5 64 18.5C75 18.5 85 20.5 91 25L95 114C95 115.657 93.657 117 92 117H36C34.343 117 33 115.657 33 114L37 25Z" fill="url(#pf-cf-core)"/>
          <path d="M39.5 28.5C37.2 54 36.2 82 36 113.5" stroke="url(#pf-cf-led)" stroke-width="3.2" stroke-linecap="round"/>
          <path d="M88.5 28.5C90.8 54 91.8 82 92 113.5" stroke="url(#pf-cf-led)" stroke-width="3.2" stroke-linecap="round"/>
          <path d="M21 15.5C20.6 13.8 22.3 12.6 23.8 13.5L36.2 21C37.3 21.7 37.9 22.9 37.8 24.2C35.2 53.5 34.4 83.2 34.4 114.5C34.4 115.9 33.3 117 31.9 117H22.2C20.7 117 19.6 115.7 19.8 114.2C22.4 88 23.5 55.5 21 15.5Z" fill="url(#pf-cf-blade-l)"/>
          <path d="M107 15.5C107.4 13.8 105.7 12.6 104.2 13.5L91.8 21C90.7 21.7 90.1 22.9 90.2 24.2C92.8 53.5 93.6 83.2 93.6 114.5C93.6 115.9 94.7 117 96.1 117H105.8C107.3 117 108.4 115.7 108.2 114.2C105.6 88 104.5 55.5 107 15.5Z" fill="url(#pf-cf-blade-r)"/>
          <path d="M48 62L63.2 70.6V88L48 79.4V62Z" fill="#4F46E5"/>
          <path d="M80 62L64.8 70.6V88L80 79.4V62Z" fill="#06B6D4"/>
          <path d="M64 43L79 51.6L64 60L49 51.6L64 43Z" fill="#67E8F9"/>
        </svg>
        <div>
          <div class="brand-title font-heading">PSPackForge Payloads</div>
          <div class="brand-sub font-mono">payloads.pspackforge.com</div>
        </div>
      </a>
      <div class="nav-links">
        <a class="nav-link" href="https://pspackforge.com" target="_blank" rel="noopener">PSPackForge App</a>
        <a class="nav-link" href="https://github.com/PSPackForge/ps5-payload-repo" target="_blank" rel="noopener">GitHub Repo</a>
        <a class="nav-link font-mono" href="payloads.json">payloads.json</a>
        <div class="theme-group" role="group" aria-label="Color theme">
          <button type="button" class="theme-btn" data-theme-opt="system" aria-label="System theme" title="System theme">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8"/><path d="M12 17v4"/></svg>
          </button>
          <button type="button" class="theme-btn" data-theme-opt="light" aria-label="Light theme" title="Light theme">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/></svg>
          </button>
          <button type="button" class="theme-btn" data-theme-opt="dark" aria-label="Dark theme" title="Dark theme">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>
          </button>
        </div>
      </div>
    </div>
  </nav>

  <main class="container">
    <section class="hero">
      <div class="panel">
        <div class="eyebrow font-mono">PS5 Payload Manager Mirror</div>
        <h1 class="font-heading">{escaped_title}</h1>
        <p class="hero-copy">
          Search, filter, and download verified PS5 <code class="font-mono">.elf</code> payloads with SHA-256 checksums, or subscribe directly in PS5 Payload Manager.
        </p>
        <div class="stats-row">
          <span class="stat-pill"><strong id="stat-total">{len(entries)}</strong> mirrored payloads</span>
          <span class="stat-pill"><strong id="stat-cats">{len(categories_set)}</strong> categories</span>
          <span class="stat-pill">Synced <strong class="font-mono">{generated_at}</strong></span>
        </div>
      </div>

      <div class="panel">
        <strong class="font-heading" style="font-size:0.96rem;">Add to PS5 Payload Manager (<code class="font-mono">pldmgr</code>)</strong>
        <div class="url-row">
          <div class="url-box font-mono" id="repo-url">{escaped_url}</div>
          <button type="button" class="btn-primary" id="copy-url-btn">Copy URL</button>
        </div>
        <ol class="steps">
          <li>Open Payload Manager on your PS5 (or <code class="font-mono">http://&lt;PS5-IP&gt;:8084</code>).</li>
          <li>Go to <strong>Settings → Manage Sources → Add Source</strong>.</li>
          <li>Paste the <code class="font-mono">payloads.json</code> URL above and click <strong>Add</strong>.</li>
        </ol>
      </div>
    </section>

    <section id="featured-helper" class="panel" style="display:none;margin-bottom:1.25rem;border-color:color-mix(in srgb, var(--accent-2) 55%, var(--border));background:linear-gradient(135deg, color-mix(in srgb, var(--accent) 9%, var(--surface)), color-mix(in srgb, var(--accent-2) 8%, var(--surface)));"></section>

    <section class="toolbar" aria-label="Filter and sort payloads">
      <div class="toolbar-top">
        <div class="search-wrap">
          <input id="search-input" class="search-input" type="search" placeholder="Search payloads by name, ID, author, or description..." autocomplete="off">
          <span class="search-kbd font-mono">/</span>
        </div>
        <div class="select-group">
          <select id="sort-select" aria-label="Sort payloads">
            <option value="updated">Sort: Recently Updated</option>
            <option value="name-asc">Sort: Name (A → Z)</option>
            <option value="name-desc">Sort: Name (Z → A)</option>
            <option value="category">Sort: Category</option>
          </select>
          <select id="page-size-select" aria-label="Payloads per page">
            <option value="12">12 / page</option>
            <option value="24" selected>24 / page</option>
            <option value="48">48 / page</option>
            <option value="all">Show All</option>
          </select>
        </div>
      </div>
      <div class="cat-pills" id="category-pills" role="tablist" aria-label="Payload categories"></div>
    </section>

    <div class="results-meta">
      <span id="results-summary">Showing {len(entries)} payload(s)</span>
      <button type="button" class="btn-secondary" id="reset-filters-btn" style="display:none;">Reset filters</button>
    </div>

    <div id="payload-grid" class="grid"></div>
    <div id="empty-state" class="empty" style="display:none;">
      No payloads matched your current search or category filter.
    </div>
    <nav id="pagination" class="pagination" aria-label="Payload pagination"></nav>

    <footer>
      <div>
        Catalog endpoints: <a class="font-mono" href="payloads.json">payloads.json</a> · <a class="font-mono" href="payloads_v1.json">payloads_v1.json</a> · <a class="font-mono" href="icons.json">icons.json</a>
      </div>
      <div>
        Part of <a href="https://pspackforge.com" target="_blank" rel="noopener"><strong>PSPackForge</strong></a> · Enyutech LLC
      </div>
    </footer>
  </main>

  <div class="modal-backdrop" id="detail-modal" role="dialog" aria-modal="true" aria-labelledby="modal-title">
    <div class="modal">
      <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:1rem;">
        <div style="display:flex;gap:0.8rem;align-items:center;">
          <div id="modal-icon" class="payload-icon"></div>
          <div>
            <h2 id="modal-title" class="font-heading" style="margin:0;font-size:1.2rem;"></h2>
            <div id="modal-id" class="font-mono" style="font-size:0.78rem;color:var(--text-muted);"></div>
          </div>
        </div>
        <button type="button" class="btn-secondary" id="modal-close" aria-label="Close modal">Close</button>
      </div>
      <p id="modal-desc" style="margin:0.9rem 0 0;font-size:0.9rem;color:var(--text-muted);"></p>
      <div class="modal-meta">
        <div class="meta-box"><div class="meta-label">Category</div><div class="meta-val" id="modal-cat"></div></div>
        <div class="meta-box"><div class="meta-label">Version</div><div class="meta-val font-mono" id="modal-ver"></div></div>
        <div class="meta-box"><div class="meta-label">Author</div><div class="meta-val" id="modal-author"></div></div>
        <div class="meta-box"><div class="meta-label">Updated</div><div class="meta-val font-mono" id="modal-updated"></div></div>
        <div class="meta-box" style="grid-column:1/-1;"><div class="meta-label">Filename</div><div class="meta-val font-mono" id="modal-file"></div></div>
        <div class="meta-box" style="grid-column:1/-1;">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <span class="meta-label">SHA-256 Checksum</span>
            <button type="button" class="btn-secondary" id="modal-copy-sha" style="padding:0.2rem 0.55rem;font-size:0.72rem;">Copy</button>
          </div>
          <div class="meta-val font-mono" id="modal-sha" style="font-size:0.75rem;"></div>
        </div>
      </div>
      <div style="display:flex;gap:0.6rem;flex-wrap:wrap;justify-content:flex-end;">
        <a id="modal-source" class="btn-secondary" href="#" target="_blank" rel="noopener">Upstream Source</a>
        <a id="modal-download" class="btn-primary" href="#">Download .elf</a>
      </div>
    </div>
  </div>

  <script id="catalog-data" type="application/json">{embedded_data}</script>
  <script>
    (() => {{
      const data = JSON.parse(document.getElementById('catalog-data').textContent || '{{}}');
      const allPayloads = Array.isArray(data.payloads) ? data.payloads : [];
      const categories = Array.isArray(data.categories) ? data.categories : [];

      const state = {{
        query: '',
        category: 'all',
        sort: 'updated',
        pageSize: 24,
        page: 1,
      }};

      const elGrid = document.getElementById('payload-grid');
      const elEmpty = document.getElementById('empty-state');
      const elSummary = document.getElementById('results-summary');
      const elReset = document.getElementById('reset-filters-btn');
      const elPills = document.getElementById('category-pills');
      const elPagination = document.getElementById('pagination');
      const elSearch = document.getElementById('search-input');
      const elSort = document.getElementById('sort-select');
      const elPageSize = document.getElementById('page-size-select');

      const rootEl = document.documentElement;
      const themeBtns = Array.from(document.querySelectorAll('[data-theme-opt]'));
      const mediaDark = window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;
      const getPref = () => {{
        const v = localStorage.getItem('pspf_payloads_theme');
        return (v === 'light' || v === 'dark') ? v : 'system';
      }};
      const applyTheme = () => {{
        const pref = getPref();
        const isDark = pref === 'dark' || (pref === 'system' && (!mediaDark || mediaDark.matches));
        rootEl.classList.toggle('dark', isDark);
        const meta = document.querySelector('meta[name="color-scheme"]');
        if (meta) meta.content = pref === 'system' ? 'light dark' : pref;
        for (const btn of themeBtns) {{
          const active = btn.getAttribute('data-theme-opt') === pref;
          btn.classList.toggle('active', active);
          btn.setAttribute('aria-pressed', active ? 'true' : 'false');
        }}
      }};
      themeBtns.forEach((btn) => {{
        btn.addEventListener('click', () => {{
          const next = btn.getAttribute('data-theme-opt');
          if (next === 'system') localStorage.removeItem('pspf_payloads_theme');
          else localStorage.setItem('pspf_payloads_theme', next);
          applyTheme();
        }});
      }});
      if (mediaDark) mediaDark.addEventListener('change', applyTheme);
      applyTheme();

      document.getElementById('copy-url-btn').addEventListener('click', (e) => {{
        const btn = e.currentTarget;
        const originUrl = window.location.protocol.startsWith('http')
          ? window.location.href.replace(/\\/(index\\.html)?([?#].*)?$/, '') + '/payloads.json'
          : data.catalogUrl;
        navigator.clipboard.writeText(originUrl || data.catalogUrl).then(() => {{
          if (typeof window.gtag === 'function') window.gtag('event', 'copy_repo_url', {{ repo_url: originUrl || data.catalogUrl }});
          const prev = btn.textContent;
          btn.textContent = 'Copied!';
          setTimeout(() => {{ btn.textContent = prev; }}, 1800);
        }});
      }});

      function esc(str) {{
        return String(str ?? '').replace(/[&<>"']/g, (m) => ({{
          '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
        }}[m]));
      }}

      function renderCategoryPills() {{
        const counts = {{ all: allPayloads.length }};
        for (const p of allPayloads) {{
          counts[p.category] = (counts[p.category] || 0) + 1;
        }}
        const items = ['all', ...categories];
        elPills.innerHTML = items.map((cat) => {{
          const label = cat === 'all' ? 'All' : cat;
          const active = state.category === cat ? ' active' : '';
          return `<button type="button" class="cat-pill${{active}}" data-cat="${{esc(cat)}}">${{esc(label)}} (${{counts[cat] || 0}})</button>`;
        }}).join('');
      }}

      function filteredPayloads() {{
        const q = state.query.trim().toLowerCase();
        const filtered = allPayloads.filter((p) => {{
          if (state.category !== 'all' && p.category !== state.category) return false;
          if (!q) return true;
          return [p.name, p.id, p.author, p.description, p.filename, p.category]
            .some((v) => String(v || '').toLowerCase().includes(q));
        }});
        filtered.sort((a, b) => {{
          if (state.sort === 'updated') {{
            if (a.id === 'pspackforge-helper' && b.id !== 'pspackforge-helper') return -1;
            if (b.id === 'pspackforge-helper' && a.id !== 'pspackforge-helper') return 1;
            const d = String(b.last_update || '').localeCompare(String(a.last_update || ''));
            return d !== 0 ? d : String(a.name).localeCompare(String(b.name));
          }}
          if (state.sort === 'name-asc') return String(a.name).localeCompare(String(b.name));
          if (state.sort === 'name-desc') return String(b.name).localeCompare(String(a.name));
          const c = String(a.category).localeCompare(String(b.category));
          return c !== 0 ? c : String(a.name).localeCompare(String(b.name));
        }});
        return filtered;
      }}

      function renderFeaturedHelper() {{
        const elFeatured = document.getElementById('featured-helper');
        const helper = allPayloads.find((p) => p.id === 'pspackforge-helper');
        if (!helper || !elFeatured) return;
        const iconHtml = helper.icon
          ? `<img class="payload-icon" style="width:56px;height:56px;" src="${{esc(helper.icon)}}" alt="">`
          : `<div class="payload-icon" style="width:56px;height:56px;">PF</div>`;
        elFeatured.style.display = 'block';
        elFeatured.innerHTML = `
          <div style="display:flex;justify-content:space-between;align-items:center;gap:1.1rem;flex-wrap:wrap;">
            <div style="display:flex;gap:0.95rem;align-items:flex-start;flex:1;min-width:260px;">
              ${{iconHtml}}
              <div>
                <div style="display:flex;flex-wrap:wrap;gap:0.45rem;align-items:center;">
                  <span class="badge">Official PSPackForge Companion ELF</span>
                  ${{helper.version ? `<span class="badge badge-neutral font-mono">${{esc(helper.version)}}</span>` : ''}}
                  <span class="badge badge-neutral font-mono">Port 7773</span>
                </div>
                <h2 class="font-heading" style="margin:0.35rem 0 0.25rem;font-size:1.25rem;">${{esc(helper.name)}}</h2>
                <p style="margin:0;font-size:0.86rem;color:var(--text-muted);">${{esc(helper.description || '')}}</p>
              </div>
            </div>
            <div style="display:flex;gap:0.55rem;flex-wrap:wrap;align-items:center;">
              <button type="button" class="btn-secondary" data-featured-detail="pspackforge-helper">Details &amp; SHA-256</button>
              <a class="btn-secondary" href="https://pspackforge.com/downloads" target="_blank" rel="noopener">Get Desktop App</a>
              <a class="btn-primary" href="${{esc(helper.url)}}">Download .elf</a>
            </div>
          </div>`;
        elFeatured.querySelector('[data-featured-detail]')?.addEventListener('click', () => openModal('pspackforge-helper'));
      }}

      function render() {{
        renderCategoryPills();
        const items = filteredPayloads();
        const total = items.length;
        const size = state.pageSize === 'all' ? Math.max(total, 1) : Number(state.pageSize);
        const totalPages = Math.max(1, Math.ceil(total / size));
        if (state.page > totalPages) state.page = totalPages;
        const start = (state.page - 1) * size;
        const pageItems = items.slice(start, start + size);

        elReset.style.display = (state.query || state.category !== 'all') ? 'inline-block' : 'none';
        elSummary.textContent = total === 0
          ? 'Showing 0 payloads'
          : `Showing ${{start + 1}}–${{Math.min(start + pageItems.length, total)}} of ${{total}} payload(s)`;

        if (pageItems.length === 0) {{
          elGrid.innerHTML = '';
          elEmpty.style.display = 'block';
          elPagination.innerHTML = '';
          return;
        }}
        elEmpty.style.display = 'none';

        elGrid.innerHTML = pageItems.map((p) => {{
          const initials = esc((p.name || p.id || '?').slice(0, 2).toUpperCase());
          const iconHtml = p.icon
            ? `<img class="payload-icon" src="${{esc(p.icon)}}" alt="" loading="lazy">`
            : `<div class="payload-icon">${{initials}}</div>`;
          const authorText = p.author ? `by ${{esc(p.author)}}` : esc(p.id);
          return `
            <article class="payload-card">
              <div>
                <div class="card-head">
                  ${{iconHtml}}
                  <div style="min-width:0;">
                    <h2 class="payload-title font-heading">${{esc(p.name)}}</h2>
                    <div class="payload-sub font-mono">${{authorText}}</div>
                  </div>
                </div>
                <div class="badge-row">
                  <span class="badge">${{esc(p.category)}}</span>
                  ${{p.version ? `<span class="badge badge-neutral font-mono">${{esc(p.version)}}</span>` : ''}}
                  ${{p.last_update ? `<span class="badge badge-neutral font-mono">${{esc(p.last_update)}}</span>` : ''}}
                </div>
                <p class="payload-desc">${{esc(p.description || 'No description provided.')}}</p>
              </div>
              <div class="card-actions">
                <div class="action-left">
                  <button type="button" class="btn-secondary" data-detail="${{esc(p.id)}}">Details</button>
                  ${{p.source ? `<a class="btn-secondary" href="${{esc(p.source)}}" target="_blank" rel="noopener">Source</a>` : ''}}
                </div>
                <a class="btn-primary" href="${{esc(p.url)}}" data-dl-id="${{esc(p.id)}}">Download</a>
              </div>
            </article>`;
        }}).join('');

        if (totalPages <= 1) {{
          elPagination.innerHTML = '';
        }} else {{
          const btns = [];
          btns.push(`<button type="button" class="page-btn" data-page="${{state.page - 1}}" ${{state.page <= 1 ? 'disabled' : ''}}>Prev</button>`);
          for (let i = 1; i <= totalPages; i++) {{
            if (i === 1 || i === totalPages || Math.abs(i - state.page) <= 1) {{
              btns.push(`<button type="button" class="page-btn${{i === state.page ? ' active' : ''}}" data-page="${{i}}">${{i}}</button>`);
            }} else if (btns[btns.length - 1] !== '<span style="color:var(--text-muted);padding:0 0.25rem;">…</span>') {{
              btns.push('<span style="color:var(--text-muted);padding:0 0.25rem;">…</span>');
            }}
          }}
          btns.push(`<button type="button" class="page-btn" data-page="${{state.page + 1}}" ${{state.page >= totalPages ? 'disabled' : ''}}>Next</button>`);
          elPagination.innerHTML = btns.join('');
        }}
      }}

      const modal = document.getElementById('detail-modal');
      function openModal(id) {{
        const p = allPayloads.find((x) => x.id === id);
        if (!p) return;
        const modalIcon = document.getElementById('modal-icon');
        modalIcon.innerHTML = p.icon
          ? `<img src="${{esc(p.icon)}}" alt="" style="width:100%;height:100%;border-radius:12px;object-fit:cover;">`
          : esc((p.name || p.id).slice(0, 2).toUpperCase());
        document.getElementById('modal-title').textContent = p.name || p.id;
        document.getElementById('modal-id').textContent = `id: ${{p.id}}`;
        document.getElementById('modal-desc').textContent = p.description || 'No description provided.';
        document.getElementById('modal-cat').textContent = p.category || 'Uncategorized';
        document.getElementById('modal-ver').textContent = p.version || '—';
        document.getElementById('modal-author').textContent = p.author || 'Unknown';
        document.getElementById('modal-updated').textContent = p.last_update || '—';
        document.getElementById('modal-file').textContent = p.filename || '—';
        document.getElementById('modal-sha').textContent = p.checksum || '—';
        const srcBtn = document.getElementById('modal-source');
        if (p.source) {{
          srcBtn.href = p.source;
          srcBtn.style.display = 'inline-block';
        }} else {{
          srcBtn.style.display = 'none';
        }}
        document.getElementById('modal-download').href = p.url;
        modal.classList.add('open');
      }}

      document.getElementById('modal-close').addEventListener('click', () => modal.classList.remove('open'));
      modal.addEventListener('click', (e) => {{ if (e.target === modal) modal.classList.remove('open'); }});
      document.getElementById('modal-copy-sha').addEventListener('click', (e) => {{
        const btn = e.currentTarget;
        const sha = document.getElementById('modal-sha').textContent.trim();
        if (!sha || sha === '—') return;
        navigator.clipboard.writeText(sha).then(() => {{
          btn.textContent = 'Copied!';
          setTimeout(() => {{ btn.textContent = 'Copy'; }}, 1500);
        }});
      }});

      elPills.addEventListener('click', (e) => {{
        const btn = e.target.closest('[data-cat]');
        if (!btn) return;
        state.category = btn.getAttribute('data-cat');
        state.page = 1;
        renderFeaturedHelper();
      render();
      }});
      elGrid.addEventListener('click', (e) => {{
        const btn = e.target.closest('[data-detail]');
        if (btn) openModal(btn.getAttribute('data-detail'));
        const dl = e.target.closest('[data-dl-id]');
        if (dl && typeof window.gtag === 'function') {{
          window.gtag('event', 'download_payload', {{ payload_id: dl.getAttribute('data-dl-id') }});
        }}
      }});
      elPagination.addEventListener('click', (e) => {{
        const btn = e.target.closest('[data-page]');
        if (!btn || btn.disabled) return;
        state.page = Number(btn.getAttribute('data-page'));
        renderFeaturedHelper();
      render();
        window.scrollTo({{ top: 0, behavior: 'smooth' }});
      }});
      elSearch.addEventListener('input', () => {{
        state.query = elSearch.value;
        state.page = 1;
        renderFeaturedHelper();
      render();
      }});
      elSort.addEventListener('change', () => {{
        state.sort = elSort.value;
        state.page = 1;
        renderFeaturedHelper();
      render();
      }});
      elPageSize.addEventListener('change', () => {{
        state.pageSize = elPageSize.value;
        state.page = 1;
        renderFeaturedHelper();
      render();
      }});
      elReset.addEventListener('click', () => {{
        state.query = '';
        state.category = 'all';
        state.page = 1;
        elSearch.value = '';
        renderFeaturedHelper();
      render();
      }});
      window.addEventListener('keydown', (e) => {{
        if (e.key === '/' && document.activeElement !== elSearch && !modal.classList.contains('open')) {{
          e.preventDefault();
          elSearch.focus();
        }} else if (e.key === 'Escape' && modal.classList.contains('open')) {{
          modal.classList.remove('open');
        }}
      }});

      renderFeaturedHelper();
      render();
    }})();
  </script>
</body>
</html>
"""


def build_pages_site(
    site_dir: Path = SITE_DIR,
    catalog_path: Path = CATALOG_FILE,
    icons_path: Path = ICONS_FILE,
    sources_path: Path = SOURCES_FILE,
) -> Path:
    """Assemble the static GitHub Pages output directory (`site/`)."""
    config = load_sources_config(sources_path)
    catalog_name = config.get("catalog_name", "PS5 Payloads")
    entries = validate_catalog_entries(load_existing_catalog(catalog_path))
    icons = load_icons(icons_path)

    if site_dir.exists():
        shutil.rmtree(site_dir)
    site_dir.mkdir(parents=True, exist_ok=True)

    # Save v2 object wrapper to payloads.json, plus legacy bare array payloads_v1.json
    save_catalog_files(
        entries=entries,
        catalog_name=catalog_name,
        icons=icons,
        catalog_path=site_dir / "payloads.json",
        icons_path=site_dir / "icons.json",
    )
    legacy_entries = [{k: v for k, v in item.items() if k != "id"} for item in entries]
    atomic_write_json(site_dir / "payloads_v1.json", legacy_entries)

    # Optional markdown details directory for details_url support
    details_src = ROOT_DIR / "details"
    if details_src.is_dir():
        shutil.copytree(details_src, site_dir / "details")

    favicon_src = ROOT_DIR / "assets" / "favicon.svg"
    if favicon_src.is_file():
        shutil.copy2(favicon_src, site_dir / "favicon.svg")

    owner, repo = detect_github_repo(config)
    configured_url = config.get("catalog_url")
    catalog_url = (
        configured_url.strip()
        if isinstance(configured_url, str) and configured_url.strip()
        else compute_pages_catalog_url(owner, repo)
    )
    ga_id = os.environ.get("GA_MEASUREMENT_ID", "").strip()
    atomic_write_text(
        site_dir / "index.html",
        render_index_html(
            catalog_name=catalog_name,
            entries=entries,
            catalog_url=catalog_url,
            icons=icons,
            ga_measurement_id=ga_id,
        ),
    )
    atomic_write_text(site_dir / ".nojekyll", "")
    return site_dir
