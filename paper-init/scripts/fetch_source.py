#!/usr/bin/env python3
"""Capture one user-selected policy source. Does not extract or enable rules."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib import error, parse, request, robotparser

AGENT = "AcademicWritingCopilot/0.1"
LIMIT = 10 * 1024 * 1024


class FetchError(Exception):
    pass


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def validate_url(url, hosts):
    parts = parse.urlsplit(url)
    if (parts.scheme != "https" or not parts.hostname or parts.username
            or parts.password or parts.port not in (None, 443)
            or parts.hostname.lower() not in hosts):
        raise FetchError("URL must use HTTPS and an explicitly allowed host")
    return parts


def download(url, hosts, limit):
    opener = request.build_opener(NoRedirect())
    for _ in range(6):
        validate_url(url, hosts)
        req = request.Request(url, headers={"User-Agent": AGENT,
                                           "Accept-Encoding": "identity"})
        try:
            response = opener.open(req, timeout=30)
        except error.HTTPError as exc:
            if exc.code in (301, 302, 303, 307, 308):
                location = exc.headers.get("Location")
                exc.close()
                if not location:
                    raise FetchError("Redirect has no Location")
                url = parse.urljoin(url, location)
                continue
            raise
        with response:
            if response.status != 200:
                raise FetchError(f"Unexpected HTTP status {response.status}")
            data = response.read(limit + 1)
            if len(data) > limit:
                raise FetchError(f"Response exceeds {limit} bytes")
            if response.headers.get("Content-Encoding", "identity").lower() != "identity":
                raise FetchError("Unexpected compressed response")
            return data, response.headers.get_content_type(), url
    raise FetchError("Too many redirects")


def check_robots(url, hosts):
    parts = validate_url(url, hosts)
    robots_url = parse.urlunsplit((parts.scheme, parts.netloc, "/robots.txt", "", ""))
    try:
        data, _, _ = download(robots_url, hosts, 1024 * 1024)
    except error.HTTPError as exc:
        status = exc.code
        exc.close()
        if status == 404:
            return "robots.txt returned 404; no published rules found"
        raise FetchError(f"Cannot check robots.txt: HTTP {status}") from exc
    robots = robotparser.RobotFileParser()
    robots.parse(data.decode("utf-8-sig", errors="replace").splitlines())
    if not robots.can_fetch(AGENT, url):
        raise FetchError("robots.txt disallows this URL")
    delay = robots.crawl_delay(AGENT)
    rate = robots.request_rate(AGENT)
    if delay or rate:
        raise FetchError("robots.txt specifies pacing; this minimal client does not implement it")
    return "robots.txt checked and allowed for this URL"


def capture(url, hosts, kind):
    # Check every material redirect destination before requesting that destination.
    # download() permits redirects for robots only; material redirects are handled here.
    opener = request.build_opener(NoRedirect())
    notes = []
    for _ in range(6):
        notes.append(check_robots(url, hosts))
        req = request.Request(url, headers={"User-Agent": AGENT,
                                           "Accept-Encoding": "identity"})
        try:
            response = opener.open(req, timeout=30)
        except error.HTTPError as exc:
            if exc.code in (301, 302, 303, 307, 308):
                location = exc.headers.get("Location")
                exc.close()
                if not location:
                    raise FetchError("Redirect has no Location")
                url = parse.urljoin(url, location)
                continue
            raise
        with response:
            if response.status != 200:
                raise FetchError(f"Unexpected HTTP status {response.status}")
            content_type = response.headers.get_content_type()
            data = response.read(LIMIT + 1)
            if len(data) > LIMIT or not data:
                raise FetchError("Empty response or response exceeds 10 MiB")
            if response.headers.get("Content-Encoding", "identity").lower() != "identity":
                raise FetchError("Unexpected compressed response")
            if kind == "pdf" and not data.startswith(b"%PDF-"):
                raise FetchError("Response does not have a PDF header")
            if kind == "web" and content_type not in ("text/html", "application/xhtml+xml"):
                raise FetchError(f"Expected HTML; received {content_type}")
            return data, url, content_type, notes
    raise FetchError("Too many material redirects")


def atomic_write(path, data):
    descriptor, temporary = tempfile.mkstemp(prefix=".fetch-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def run(args):
    hosts = {parse.urlsplit(args.url).hostname or ""}
    hosts.update(args.allow_host)
    hosts = {host.lower() for host in hosts}
    validate_url(args.url, hosts)
    root = Path(args.output).resolve()
    root.mkdir(parents=True, exist_ok=True)
    lock = root / ".fetch.lock"
    # Refuse concurrent writes; never remove another process's lock.
    descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(descriptor)
    try:
        manifest = root / "sources.json"
        document = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else {
            "schema_version": "0.1", "sources": []}
        if (document.get("schema_version") != "0.1"
                or not isinstance(document.get("sources"), list)
                or any(not isinstance(row, dict) for row in document["sources"])):
            raise ValueError("Unsupported or invalid sources.json")
        if not args.refresh:
            for row in reversed(document["sources"]):
                if (row.get("url") == args.url and row.get("kind") == args.kind
                        and row.get("venue") == args.venue and row.get("year") == args.year
                        and row.get("track") == args.track and row.get("capture_status") == "captured"):
                    saved = (root / row["raw_path"]).resolve()
                    saved.relative_to(root)
                    if hashlib.sha256(saved.read_bytes()).hexdigest() != row["sha256"]:
                        raise ValueError("Cached source digest mismatch; old evidence was not changed")
                    return {"status": "CACHED", "source_id": row["source_id"],
                            "manifest": str(manifest), "raw_file": str(saved)}, 0
        now = datetime.now(timezone.utc)
        source_id = "SRC-" + now.strftime("%Y%m%dT%H%M%SZ-") + uuid.uuid4().hex
        row = {"source_id": source_id, "venue": args.venue, "year": args.year,
               "track": args.track, "kind": args.kind, "url": args.url,
               "final_url": None, "discovered_at": now.date().isoformat(),
               "retrieved_at": None, "capture_status": "failed", "raw_path": None,
               "sha256": None, "official_basis": args.official_basis,
               "declared_version": None, "parent_source_id": None, "member_path": None,
               "extraction": None, "error": None, "notes": "No text extraction or rule validation performed."}
        try:
            data, final_url, content_type, notes = capture(args.url, hosts, args.kind)
        except (FetchError, error.URLError, TimeoutError, OSError, ValueError) as exc:
            row["error"] = f"{type(exc).__name__}: {exc}"
            code = 1
        else:
            raw = root / "raw"
            raw.mkdir(exist_ok=True)
            raw_path = raw / (source_id + (".pdf" if args.kind == "pdf" else ".html"))
            atomic_write(raw_path, data)
            row.update(final_url=final_url, retrieved_at=datetime.now(timezone.utc).isoformat(),
                       capture_status="captured", raw_path=raw_path.relative_to(root).as_posix(),
                       sha256=hashlib.sha256(data).hexdigest(),
                       notes=f"Content-Type: {content_type}. {'; '.join(notes)}. "
                             "Official basis is user-supplied, not independently verified. "
                             "Raw response only; no rule extraction or PDF validity check.")
            code = 0
        document["sources"].append(row)
        atomic_write(manifest, (json.dumps(document, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        return {"status": "CAPTURED" if code == 0 else "FETCH_FAILED",
                "source_id": source_id, "manifest": str(manifest),
                "raw_path": row["raw_path"], "error": row["error"]}, code
    finally:
        lock.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--venue", required=True)
    parser.add_argument("--year", required=True, type=int)
    parser.add_argument("--track", required=True)
    parser.add_argument("--kind", required=True, choices=("web", "pdf"))
    parser.add_argument("--official-basis", required=True)
    parser.add_argument("--allow-host", action="append", default=[])
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    try:
        report, code = run(args)
    except (OSError, ValueError, KeyError, TypeError, FetchError) as exc:
        report, code = {"status": "ERROR", "error": f"{type(exc).__name__}: {exc}"}, 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
