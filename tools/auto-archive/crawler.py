#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import hashlib
import heapq
import html
import json
import mimetypes
import os
import re
import shutil
import sqlite3
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, unquote, urljoin, urlsplit, urlunsplit

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

USER_AGENT = "Khangnhoem-ArchiveBot/1.0 (owner-authorized personal preservation)"
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".svg", ".avif", ".ico", ".jfif"}
ASSET_EXTS = IMAGE_EXTS | {
    ".css", ".js", ".mjs", ".map", ".woff", ".woff2", ".ttf", ".otf", ".eot",
    ".mp3", ".wav", ".ogg", ".m4a", ".flac", ".mp4", ".webm", ".mov", ".m4v",
    ".swf", ".txt", ".pdf", ".zip"
}
CSS_URL_RE = re.compile(r"""url\(\s*(['"]?)(.*?)\1\s*\)""", re.I)
CSS_IMPORT_RE = re.compile(r"""@import\s+(?:url\()?\s*(['"])(.*?)\1\s*\)?""", re.I)
TXT_URL_RE = re.compile(r"""https?://[^\s"'<>]+""", re.I)
TRACKING_KEYS = {"fbclid", "gclid", "m"}
IMAGE_HINT_RE = re.compile(r"(hinh|ảnh|anh|photo|image|gallery|album|girl-xinh|thuy-top)", re.I)
URL_ATTRS = ("src", "data-src", "data-original", "data-lazy-src", "data-url", "poster")
IMAGE_PAGE_SEEDS = (
    "/2018/09/list-hinh-anh.html",
    "/2018/09/girl-xinh-8x.html",
    "/2018/09/girl-xinh-8x-phan-2.html",
    "/2018/09/girl-xinh-8x-phan-3.html",
    "/2018/09/girl-xinh-8x-phan-4.html",
    "/2018/09/girl-xinh-8x-phan-5.html",
    "/2018/09/girl-xinh-8x-phan-6.html",
    "/2018/09/hinhgaivn.html",
    "/2018/09/girlxinh2.html",
    "/2018/09/girlxinh2_22.html",
    "/2018/09/thuy-top.html",
    "/2018/09/hinhaogiac.html",
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def normalize_url(raw: str, base: str | None = None) -> str | None:
    if not raw:
        return None
    raw = raw.strip()
    if raw.startswith(("data:", "javascript:", "mailto:", "tel:", "blob:", "#")):
        return None
    absolute = urljoin(base, raw) if base else raw
    try:
        p = urlsplit(absolute)
        if p.scheme.lower() not in {"http", "https"} or not p.hostname:
            return None
        if p.username or p.password:
            return None
        host = p.hostname.lower()
        port = p.port
        netloc = host if not port or (p.scheme.lower() == "http" and port == 80) or (p.scheme.lower() == "https" and port == 443) else f"{host}:{port}"
        query_items = []
        for key, value in parse_qsl(p.query, keep_blank_values=True):
            low = key.lower()
            if low.startswith("utm_") or low in TRACKING_KEYS:
                continue
            query_items.append((key, value))
        return urlunsplit((p.scheme.lower(), netloc, p.path or "/", urlencode(sorted(query_items)), ""))
    except ValueError:
        return None


def host_of(url: str) -> str:
    return (urlsplit(url).hostname or "").lower()


def is_internal(url: str, root_host: str) -> bool:
    host = host_of(url)
    return host == root_host or host == "www." + root_host


def suffix_of(url: str) -> str:
    return Path(unquote(urlsplit(url).path)).suffix.lower()


def looks_like_asset(url: str, content_type: str = "") -> bool:
    if suffix_of(url) in ASSET_EXTS:
        return True
    ctype = (content_type or "").lower()
    return ctype.startswith(("image/", "audio/", "video/", "font/")) or "javascript" in ctype or "text/css" in ctype


def safe_rel_path(url: str, kind: str, root_host: str, content_type: str = "") -> Path:
    p = urlsplit(url)
    host = (p.hostname or root_host).lower()
    raw_path = unquote(p.path or "/")
    segments = []
    for segment in raw_path.replace("\\", "/").split("/"):
        if not segment or segment in {".", ".."}:
            continue
        clean = re.sub(r"[^A-Za-z0-9._() -]", "_", segment).strip(" .")
        if clean:
            segments.append(clean[:120])
    if not segments:
        segments = ["index.html" if kind == "page" else "download"]
    if kind == "page" and not Path(segments[-1]).suffix:
        segments.append("index.html")
    if kind == "asset" and not Path(segments[-1]).suffix:
        ext = mimetypes.guess_extension((content_type or "").split(";")[0].strip()) or ".bin"
        segments[-1] += ext
    if p.query:
        fp = Path(segments[-1])
        qhash = hashlib.sha256(p.query.encode("utf-8")).hexdigest()[:8]
        segments[-1] = f"{fp.stem}__q_{qhash}{fp.suffix}"
    return Path(host, *segments)


class ArchiveCrawler:
    def __init__(self, args: argparse.Namespace):
        self.args = args
        self.root_url = normalize_url(args.start_url)
        if not self.root_url:
            raise ValueError("Start URL không hợp lệ.")
        self.root_host = host_of(self.root_url)
        self.out = Path(args.output).expanduser().resolve()
        self.raw_pages = self.out / "01_RAW_HTML"
        self.raw_assets = self.out / "02_RAW_ASSETS"
        self.offline = self.out / "03_OFFLINE_WEBSITE"
        self.reports = self.out / "04_REPORTS"
        for folder in (self.raw_pages, self.raw_assets, self.offline, self.reports):
            folder.mkdir(parents=True, exist_ok=True)

        self.db = sqlite3.connect(self.out / "state.sqlite3")
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS records(
                url TEXT PRIMARY KEY, kind TEXT NOT NULL, status INTEGER,
                final_url TEXT, local_path TEXT, mime TEXT, bytes INTEGER,
                sha256 TEXT, referrer TEXT, error TEXT, fetched_at TEXT
            )
        """)
        self.db.commit()

        self.session = requests.Session()
        retry = Retry(
            total=3, connect=3, read=2, status=2, backoff_factor=1.0,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=frozenset(["GET"]), raise_on_status=False
        )
        adapter = HTTPAdapter(max_retries=retry, pool_connections=2, pool_maxsize=2)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        self.session.headers.update({"User-Agent": USER_AGENT, "Accept": "*/*"})

        self.pages = []
        self.images = []
        self.other_assets = []
        self.page_seen = set()
        self.asset_seen = set()
        self.counter = 0
        self.page_count = 0
        self.asset_count = 0
        self.errors = 0

    def push_page(self, url: str, referrer: str = "", label: str = "") -> None:
        url = normalize_url(url)
        if not url or not is_internal(url, self.root_host) or url in self.page_seen:
            return
        if looks_like_asset(url):
            self.push_asset(url, referrer)
            return
        self.page_seen.add(url)
        priority = 0 if IMAGE_HINT_RE.search(url + " " + label) else 2
        self.counter += 1
        heapq.heappush(self.pages, (priority, self.counter, url, referrer))

    def push_asset(self, url: str, referrer: str = "", image_hint: bool = False) -> None:
        url = normalize_url(url)
        if not url or url in self.asset_seen:
            return
        if not looks_like_asset(url) and not image_hint:
            return
        self.asset_seen.add(url)
        self.counter += 1
        item = (self.counter, url, referrer)
        if image_hint or suffix_of(url) in IMAGE_EXTS:
            heapq.heappush(self.images, item)
        else:
            heapq.heappush(self.other_assets, item)

    def add_reference(self, raw: str, base: str, referrer: str, label: str = "",
                      force_asset: bool = False, image_hint: bool = False) -> None:
        url = normalize_url(raw, base)
        if not url:
            return
        if is_internal(url, self.root_host):
            if force_asset or looks_like_asset(url):
                self.push_asset(url, referrer, image_hint=image_hint)
            else:
                self.push_page(url, referrer, label)
        elif force_asset or looks_like_asset(url):
            # External files are fetched only when directly referenced by an archived page.
            self.push_asset(url, referrer, image_hint=image_hint)

    def seed(self) -> None:
        self.push_page(self.root_url, label="homepage")
        origin = f"{urlsplit(self.root_url).scheme}://{urlsplit(self.root_url).netloc}"
        for path, label in (
            ("/sitemap.xml", "sitemap"),
            ("/sitemap-pages.xml", "sitemap"),
            ("/feeds/posts/default?alt=atom&max-results=500", "Blogger posts feed"),
            ("/feeds/pages/default?alt=atom&max-results=500", "Blogger pages feed"),
            ("/2018/09/tranggiaitri.html", "Trang giải trí"),
            ("/2018/09/trangchu.html", "Trang chủ cũ"),
            ("/2018/09/trangchinh1.html", "Trang chính lưu trữ"),
        ):
            self.push_page(urljoin(origin, path), label=label)

        # The image-library links were recovered from the preserved CMS 2.1 source.
        for path in IMAGE_PAGE_SEEDS:
            self.push_page(urljoin(origin, path), label="Thu vien hinh anh")

        seed_files = []
        if self.args.seed_file:
            seed_files.append(Path(self.args.seed_file).expanduser())
        if self.args.seed_file_extra:
            seed_files.append(Path(self.args.seed_file_extra).expanduser())
        for seed_file in seed_files:
            if not seed_file.exists():
                continue
            try:
                raw = seed_file.read_text(encoding="utf-8", errors="replace")
                match = re.search(r"saved from url=\(\d+\)(https?://[^\s\"']+)", raw, re.I)
                seed_base = normalize_url(match.group(1)) if match else self.root_url
                soup = BeautifulSoup(raw, "html.parser")
                for tag in soup.find_all(["a", "area", "img", "source", "iframe", "script", "link"]):
                    value = tag.get("href") or tag.get("src") or tag.get("data-src")
                    if value:
                        label = tag.get_text(" ", strip=True)
                        is_img = tag.name in {"img", "source"}
                        self.add_reference(str(value), seed_base or self.root_url, str(seed_file),
                                           label, force_asset=is_img, image_hint=is_img)
            except OSError as exc:
                print(f"[WARN] Không đọc được seed file {seed_file}: {exc}")

    def existing_record(self, url: str):
        return self.db.execute(
            "SELECT kind,status,final_url,local_path,mime,bytes,sha256 FROM records WHERE url=?", (url,)
        ).fetchone()

    def already_saved(self, url: str, expected_kind: str) -> Path | None:
        row = self.existing_record(url)
        if not row or row[0] != expected_kind or row[1] != 200 or not row[3]:
            return None
        path = self.out / row[3]
        return path if path.exists() else None

    def save_record(self, url: str, kind: str, status: int, final_url: str = "",
                    local_path: str = "", mime: str = "", size: int = 0,
                    sha256: str = "", referrer: str = "", error: str = "") -> None:
        now = utc_now()
        self.db.execute("""
            INSERT INTO records(url,kind,status,final_url,local_path,mime,bytes,sha256,referrer,error,fetched_at)
            VALUES(?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(url) DO UPDATE SET
                kind=excluded.kind,status=excluded.status,final_url=excluded.final_url,
                local_path=excluded.local_path,mime=excluded.mime,bytes=excluded.bytes,
                sha256=excluded.sha256,referrer=excluded.referrer,error=excluded.error,
                fetched_at=excluded.fetched_at
        """, (url, kind, status, final_url, local_path, mime, size, sha256, referrer, error, now))
        self.db.commit()
        with (self.reports / "manifest.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps({
                "url": url, "kind": kind, "status": status, "final_url": final_url,
                "local_path": local_path, "mime": mime, "bytes": size,
                "sha256": sha256, "referrer": referrer, "error": error, "fetched_at": now
            }, ensure_ascii=False) + "\n")

    def download(self, url: str, kind: str, referrer: str = ""):
        existing = self.already_saved(url, kind)
        if existing:
            row = self.existing_record(url)
            return existing.read_bytes(), row[4] or "", str(existing.relative_to(self.out))
        temp_path = None
        try:
            time.sleep(max(0.0, self.args.delay))
            with self.session.get(url, timeout=(12, 45), stream=True, allow_redirects=True) as response:
                final_url = normalize_url(response.url)
                if not final_url:
                    raise RuntimeError("URL chuyển hướng không hợp lệ.")
                if kind == "page" and not is_internal(final_url, self.root_host):
                    raise RuntimeError("Trang HTML chuyển hướng ra ngoài domain được phép.")
                status = response.status_code
                if status != 200:
                    self.save_record(url, kind, status, final_url=final_url, referrer=referrer, error=f"HTTP {status}")
                    self.errors += 1
                    return None, "", ""
                mime = response.headers.get("Content-Type", "").split(";")[0].strip().lower()
                if kind == "page" and not ("text/html" in mime or "xml" in mime or not mime):
                    raise RuntimeError(f"Không phải HTML/XML: {mime or 'unknown'}")
                if kind == "asset" and ("text/html" in mime or "application/xhtml" in mime):
                    raise RuntimeError("URL tài nguyên trả về HTML thay vì file media/CSS/JS.")
                limit = self.args.max_file_mb * 1024 * 1024
                declared = response.headers.get("Content-Length")
                if declared and int(declared) > limit:
                    raise RuntimeError(f"File vượt giới hạn {self.args.max_file_mb} MB.")
                rel = safe_rel_path(final_url, kind, self.root_host, mime)
                target = (self.raw_pages if kind == "page" else self.raw_assets) / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                temp_path = target.with_name(target.name + ".part")
                digest = hashlib.sha256()
                total = 0
                with temp_path.open("wb") as f:
                    for chunk in response.iter_content(chunk_size=128 * 1024):
                        if not chunk:
                            continue
                        total += len(chunk)
                        if total > limit:
                            raise RuntimeError(f"File vượt giới hạn {self.args.max_file_mb} MB.")
                        digest.update(chunk)
                        f.write(chunk)
                os.replace(temp_path, target)
                local_path = str(target.relative_to(self.out))
                self.save_record(url, kind, status, final_url, local_path, mime, total, digest.hexdigest(), referrer)
                return target.read_bytes(), mime, local_path
        except Exception as exc:
            if temp_path:
                try:
                    temp_path.unlink(missing_ok=True)
                except OSError:
                    pass
            self.save_record(url, kind, 0, referrer=referrer, error=str(exc))
            self.errors += 1
            print(f"[WARN] {kind.upper()} lỗi: {url} :: {exc}")
            return None, "", ""

    def parse_css(self, text: str, base_url: str, referrer: str) -> None:
        for match in CSS_URL_RE.finditer(text):
            value = match.group(2).strip().strip("\"'")
            if value and not value.startswith("#"):
                self.add_reference(value, base_url, referrer, force_asset=True)
        for match in CSS_IMPORT_RE.finditer(text):
            self.add_reference(match.group(2).strip(), base_url, referrer, force_asset=True)

    def parse_text_manifest(self, body: bytes, base_url: str, referrer: str) -> None:
        text = body.decode("utf-8-sig", errors="replace")
        # Some old image libraries used plain TXT files containing image URLs or HTML snippets.
        soup = BeautifulSoup(text, "html.parser")
        for tag in soup.find_all(["img", "source"]):
            for attr in ("src", "data-src", "data-original", "href"):
                value = tag.get(attr)
                if value:
                    self.add_reference(str(value), base_url, referrer, force_asset=True, image_hint=True)
        for match in TXT_URL_RE.finditer(text):
            candidate = match.group(0).rstrip("),.;]")
            if suffix_of(candidate) in IMAGE_EXTS:
                self.add_reference(candidate, base_url, referrer, force_asset=True, image_hint=True)

    def parse_document(self, body: bytes, mime: str, page_url: str) -> None:
        decoded = body.decode("utf-8", errors="replace")
        if "xml" in (mime or "") or urlsplit(page_url).path.lower().endswith(".xml"):
            soup = BeautifulSoup(decoded, "xml")
            for tag in soup.find_all(["loc", "link", "entry"]):
                value = tag.get("href") or tag.find("link")
                if hasattr(value, "get"):
                    value = value.get("href")
                if not value:
                    value = tag.get_text(strip=True)
                if value:
                    self.add_reference(str(value), page_url, page_url, "Blogger feed or sitemap")
            for tag in soup.find_all("content"):
                self.parse_document(str(tag.get_text()).encode("utf-8"), "text/html", page_url)
            return

        soup = BeautifulSoup(decoded, "html.parser")
        for tag in soup.find_all(True):
            label = tag.get_text(" ", strip=True)[:100] if tag.name in {"a", "area"} else ""
            if tag.name in {"img", "source"}:
                for attr in URL_ATTRS + ("srcset", "data-srcset"):
                    value = tag.get(attr)
                    if not value:
                        continue
                    if attr in {"srcset", "data-srcset"}:
                        for candidate in str(value).split(","):
                            parts = candidate.strip().split()
                            if parts:
                                self.add_reference(parts[0], page_url, page_url, label,
                                                   force_asset=True, image_hint=True)
                    else:
                        self.add_reference(str(value), page_url, page_url, label,
                                           force_asset=True, image_hint=True)
            elif tag.name in {"video", "audio", "track", "embed", "object"}:
                for attr in ("src", "data", "poster"):
                    value = tag.get(attr)
                    if value:
                        self.add_reference(str(value), page_url, page_url, label,
                                           force_asset=True, image_hint=(attr == "poster"))
            elif tag.name == "script":
                value = tag.get("src")
                if value:
                    self.add_reference(str(value), page_url, page_url, label, force_asset=True)
            elif tag.name == "link":
                value = tag.get("href")
                rel = " ".join(tag.get("rel", [])).lower()
                if value and any(token in rel for token in ("stylesheet", "icon", "preload", "manifest")):
                    self.add_reference(str(value), page_url, page_url, label,
                                       force_asset=True, image_hint=("icon" in rel))
            elif tag.name in {"a", "area"}:
                value = tag.get("href")
                if value:
                    self.add_reference(str(value), page_url, page_url, label)
            elif tag.name == "iframe":
                value = tag.get("src")
                if value and is_internal(normalize_url(str(value), page_url) or "", self.root_host):
                    self.add_reference(str(value), page_url, page_url, label)

            for attr in ("srcset", "data-srcset"):
                value = tag.get(attr)
                if value and tag.name not in {"img", "source"}:
                    for candidate in str(value).split(","):
                        parts = candidate.strip().split()
                        if parts:
                            self.add_reference(parts[0], page_url, page_url, label)
            style = tag.get("style")
            if style:
                self.parse_css(str(style), page_url, page_url)
            if tag.name == "meta":
                prop = (tag.get("property") or tag.get("name") or "").lower()
                content = tag.get("content")
                if content and prop in {"og:image", "og:image:url", "twitter:image", "twitter:image:src"}:
                    self.add_reference(str(content), page_url, page_url, "social preview image",
                                       force_asset=True, image_hint=True)

        for style_tag in soup.find_all("style"):
            self.parse_css(style_tag.get_text(" ", strip=False), page_url, page_url)

    def crawl_page(self, url: str, referrer: str) -> None:
        existing = self.already_saved(url, "page")
        if existing:
            body = existing.read_bytes()
            row = self.existing_record(url)
            mime = row[4] or "text/html"
        else:
            body, mime, _ = self.download(url, "page", referrer)
            if body is None:
                return
            self.page_count += 1
        self.parse_document(body, mime, url)

    def crawl_asset(self, url: str, referrer: str) -> None:
        existing = self.already_saved(url, "asset")
        if existing:
            source = existing
            row = self.existing_record(url)
            mime = row[4] or ""
            base_url = row[2] or url
            if "css" in mime or suffix_of(url) == ".css":
                self.parse_css(source.read_text(encoding="utf-8", errors="replace"), base_url, url)
            elif suffix_of(url) == ".txt" or "text/plain" in mime:
                self.parse_text_manifest(source.read_bytes(), base_url, url)
            return
        body, mime, _ = self.download(url, "asset", referrer)
        if body is None:
            return
        self.asset_count += 1
        if "css" in mime or suffix_of(url) == ".css":
            self.parse_css(body.decode("utf-8", errors="replace"), url, url)
        elif suffix_of(url) == ".txt" or "text/plain" in mime:
            self.parse_text_manifest(body, url, url)

    def run(self) -> None:
        self.seed()
        print(f"[START] Domain trang HTML: {self.root_host}")
        print("[START] Ưu tiên cao nhất: trang thư viện ảnh, ảnh và GIF.")
        while self.pages or self.images or self.other_assets:
            # Visit image/gallery seed pages before downloading their discovered photos.
            if self.pages and self.pages[0][0] == 0 and self.page_count < self.args.max_pages:
                _, _, url, ref = heapq.heappop(self.pages)
                self.crawl_page(url, ref)
            elif self.images and self.asset_count < self.args.max_assets:
                _, url, ref = heapq.heappop(self.images)
                self.crawl_asset(url, ref)
            elif self.pages and self.page_count < self.args.max_pages:
                _, _, url, ref = heapq.heappop(self.pages)
                self.crawl_page(url, ref)
            elif self.other_assets and self.asset_count < self.args.max_assets:
                _, url, ref = heapq.heappop(self.other_assets)
                self.crawl_asset(url, ref)
            else:
                break
            done = self.page_count + self.asset_count
            if done and done % 25 == 0:
                print(f"[PROGRESS] Trang mới: {self.page_count} | Tài nguyên mới: {self.asset_count} | Queue trang: {len(self.pages)} | Ảnh: {len(self.images)} | Khác: {len(self.other_assets)}")
        self.build_offline_copy()
        self.write_reports()
        print(f"[DONE] Trang mới tải: {self.page_count} | Tài nguyên mới tải: {self.asset_count} | Lỗi: {self.errors}")
        print(f"[OUTPUT] {self.out}")

    def saved_rows(self):
        return self.db.execute(
            "SELECT url,kind,status,final_url,local_path,mime,bytes,sha256,referrer,error FROM records WHERE status=200 AND local_path IS NOT NULL"
        ).fetchall()

    def build_offline_copy(self) -> None:
        rows = self.saved_rows()
        page_map = {}
        asset_map = {}
        for row in rows:
            url, kind, status, final_url, local_path, mime = row[:6]
            raw = self.out / local_path
            if not raw.exists():
                continue
            if kind == "page":
                rel = Path(local_path).relative_to("01_RAW_HTML")
                page_map[url] = rel
                if final_url:
                    page_map[final_url] = rel
            else:
                host = host_of(final_url or url)
                raw_rel = Path(local_path).relative_to("02_RAW_ASSETS").relative_to(host)
                rel = Path("_assets") / host / raw_rel
                asset_map[url] = rel
                if final_url:
                    asset_map[final_url] = rel

        # Copy assets into the offline tree; rewrite CSS URLs in this separate copy only.
        for row in rows:
            url, kind, status, final_url, local_path, mime = row[:6]
            if kind != "asset":
                continue
            source = self.out / local_path
            rel = asset_map.get(url) or asset_map.get(final_url)
            if not source.exists() or not rel:
                continue
            target = self.offline / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            if "css" in (mime or "") or source.suffix.lower() == ".css":
                css = source.read_text(encoding="utf-8", errors="replace")
                css = self.rewrite_css(css, final_url or url, target.parent, asset_map)
                target.write_text(css, encoding="utf-8")
            else:
                shutil.copy2(source, target)

        # Rewrite HTML only in the offline copy. Raw source bytes remain unchanged.
        index_rows = []
        for row in rows:
            url, kind, status, final_url, local_path, mime = row[:6]
            if kind != "page":
                continue
            source = self.out / local_path
            rel = page_map.get(url) or page_map.get(final_url)
            if not source.exists() or not rel:
                continue
            target = self.offline / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            soup = BeautifulSoup(source.read_text(encoding="utf-8", errors="replace"), "html.parser")
            for base_tag in soup.find_all("base"):
                base_tag.decompose()
            for tag in soup.find_all(True):
                for attr in URL_ATTRS + ("href", "data-href"):
                    value = tag.get(attr)
                    if value:
                        mapped = self.local_reference(str(value), final_url or url, target.parent, page_map, asset_map)
                        if mapped:
                            tag[attr] = mapped
                for attr in ("srcset", "data-srcset"):
                    value = tag.get(attr)
                    if value:
                        pieces = []
                        for candidate in str(value).split(","):
                            parts = candidate.strip().split()
                            if parts:
                                mapped = self.local_reference(parts[0], final_url or url, target.parent, page_map, asset_map)
                                parts[0] = mapped or parts[0]
                                pieces.append(" ".join(parts))
                        tag[attr] = ", ".join(pieces)
                style = tag.get("style")
                if style:
                    tag["style"] = self.rewrite_css(str(style), final_url or url, target.parent, asset_map)
            for style_tag in soup.find_all("style"):
                style_tag.string = self.rewrite_css(style_tag.get_text(), final_url or url, target.parent, asset_map)
            target.write_text("<!doctype html>\n" + str(soup), encoding="utf-8")
            title = soup.title.get_text(" ", strip=True) if soup.title else str(rel)
            index_rows.append((rel.as_posix(), title))

        items = "\n".join(
            f'<li><a href="{html.escape(path, quote=True)}">{html.escape(title)}</a></li>'
            for path, title in sorted(index_rows, key=lambda item: item[0].lower())
        )
        index = (
            "<!doctype html><html lang='vi'><meta charset='utf-8'><title>Khang Archive Index</title>"
            "<h1>Khang Archive – Web Ngày Xưa</h1>"
            "<p>Bản offline từ các URL công khai tải được.</p><ul>" + items + "</ul></html>"
        )
        (self.offline / "ARCHIVE-INDEX.html").write_text(index, encoding="utf-8")

    def rewrite_css(self, css: str, base_url: str, current_dir: Path, asset_map: dict) -> str:
        def replace_url(match):
            original = match.group(2).strip().strip("\"'")
            mapped = self.local_reference(original, base_url, current_dir, {}, asset_map)
            return f"url('{mapped}')" if mapped else match.group(0)
        css = CSS_URL_RE.sub(replace_url, css)

        def replace_import(match):
            mapped = self.local_reference(match.group(2).strip(), base_url, current_dir, {}, asset_map)
            return f"@import url('{mapped}')" if mapped else match.group(0)
        return CSS_IMPORT_RE.sub(replace_import, css)

    def local_reference(self, raw: str, base_url: str, current_dir: Path,
                        page_map: dict, asset_map: dict) -> str | None:
        absolute = normalize_url(raw, base_url)
        if not absolute:
            return None
        rel = page_map.get(absolute) or asset_map.get(absolute)
        if not rel:
            return None
        try:
            return Path(os.path.relpath(self.offline / rel, current_dir)).as_posix()
        except ValueError:
            return None

    def write_reports(self) -> None:
        rows = self.db.execute(
            "SELECT url,kind,status,final_url,local_path,mime,bytes,sha256,referrer,error,fetched_at FROM records ORDER BY kind,url"
        ).fetchall()
        with (self.reports / "crawl-report.csv").open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["url", "kind", "status", "final_url", "local_path", "mime", "bytes", "sha256", "referrer", "error", "fetched_at"])
            writer.writerows(rows)
        summary = {
            "generated_at": utc_now(),
            "start_url": self.root_url,
            "allowed_page_host": self.root_host,
            "records_total": len(rows),
            "pages_saved": sum(1 for r in rows if r[1] == "page" and r[2] == 200),
            "assets_saved": sum(1 for r in rows if r[1] == "asset" and r[2] == 200),
            "failed_or_skipped": sum(1 for r in rows if r[2] != 200),
            "images_first": True,
            "output": str(self.out),
            "note": "Public URLs only. No login bypass, exploit, or privilege escalation."
        }
        (self.reports / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        self.db.close()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Khang Auto Archive Engine – image-first public-site preservation")
    parser.add_argument("--start-url", default="https://webngayxua.blogspot.com/")
    parser.add_argument("--seed-file", default="")
    parser.add_argument("--seed-file-extra", default="")
    parser.add_argument("--output", default=r"D:\KHANG-ARCHIVE\WebNgayXua")
    parser.add_argument("--delay", type=float, default=1.2)
    parser.add_argument("--max-pages", type=int, default=10000)
    parser.add_argument("--max-assets", type=int, default=30000)
    parser.add_argument("--max-file-mb", type=int, default=100)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        ArchiveCrawler(args).run()
        return 0
    except KeyboardInterrupt:
        print("\n[PAUSED] Đã dừng. Chạy lại cùng lệnh để tiếp tục từ state.sqlite3.")
        return 130
    except Exception as exc:
        print(f"[FATAL] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
