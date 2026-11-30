#!/usr/bin/env python3
"""Sync assets/data/bsd-versions.json with the UltraC0re images that can really be downloaded.

An image is offered only if its download link on iso.pearos.xyz answers HEAD with 200: the Worker
(cloudflare/pearos-dl) answers that from R2 or from the `iso-latest` release of pearOS-bsd/iso, and
404 when neither has the file. The release gives version, size and the SHA-256 of the .iso.xz; an
image that is only in R2 keeps the row it already had. No image: the row is "Unavailable".
If a check cannot be made (network error, not a 404), the row is left as it was.
"""
import json, os, re, sys, urllib.error, urllib.request

REPO = "pearOS-bsd/iso"
TAG = "iso-latest"
DATA = "assets/data/bsd-versions.json"
ARCHES = ("amd64", "arm64")
DEFAULT_STATUS = "Developer Preview"
DOWNLOAD = "https://iso.pearos.xyz/iso/"


def fetch_release():
    req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/releases/tags/{TAG}",
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": "pearos-web-sync"})
    tok = os.environ.get("GITHUB_TOKEN")
    if tok:
        req.add_header("Authorization", f"Bearer {tok}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def human_size(b):
    return f"{b / 1e9:.1f} GB" if b >= 1e9 else f"{round(b / 1e6)} MB"


def servable(url):
    """True: the file can be downloaded. False: it does not exist. None: could not tell."""
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "pearos-web-sync"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status == 200
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return False
        print(f"[ WARN ]: HEAD {url}: HTTP {e.code}")
    except Exception as e:
        print(f"[ WARN ]: HEAD {url}: {e}")
    return None


def release_images():
    """Images of the release by architecture; {} when there is no release, None when unknown."""
    try:
        rel = fetch_release()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            print(f"[ WARN ]: there is no {REPO}@{TAG} release")
            return {}
        print(f"[ WARN ]: could not read {REPO}@{TAG}: {e}")
        return None
    except Exception as e:
        print(f"[ WARN ]: could not read {REPO}@{TAG}: {e}")
        return None

    found = {}
    for a in rel.get("assets", []):
        m = re.fullmatch(r"pearOS-UltraC0re-(amd64|arm64)-([0-9][0-9.]*)\.iso\.xz", a["name"])
        if not m:
            continue
        digest = a.get("digest") or ""
        if not digest.startswith("sha256:"):
            print(f"[ WARN ]: {a['name']} has no sha256 digest yet; skipped")
            continue
        found[m.group(1)] = {"version": m.group(2), "size": a["size"], "sha": digest.split(":", 1)[1], "file": a["name"]}
    return found


def version_of(row):
    m = re.search(r"[0-9]+(\.[0-9]+)+", row.get("name", ""))
    return m.group(0) if m else ""


def build_rows(old, found):
    rows, missing = [], []
    for arch in ARCHES:
        prev = old.get(arch, {})
        f = (found or {}).get(arch)
        if f:
            status = prev.get("status") if prev.get("status") not in (None, "Unavailable") else DEFAULT_STATUS
            row = {"name": f"UltraC0re {f['version']} ({arch.upper()})", "status": status, "size": human_size(f["size"]),
                   "sha256": f["sha"], "download": DOWNLOAD + f["file"]}
        else:
            row = prev
        ok = servable(row["download"]) if row.get("download") else False
        if ok:
            rows.append(row)
        elif ok is None and prev:
            rows.append(prev)
        else:
            missing.append((len(rows), arch, version_of(row)))
            rows.append(None)

    # Version to label an unavailable architecture with: its own last one, else any other.
    others = [version_of(r) for r in rows if r]
    for i, arch, version in missing:
        label = version or (others[0] if others else "")
        rows[i] = {"name": " ".join(filter(None, ["UltraC0re", label, f"({arch.upper()})"])), "status": "Unavailable", "size": "—"}
    return rows


def main():
    try:
        old = {row["name"].rsplit("(", 1)[-1].rstrip(")").lower(): row for row in json.load(open(DATA))}
    except Exception:
        old = {}

    rows = build_rows(old, release_images())
    text = json.dumps(rows, indent=2, ensure_ascii=False) + "\n"
    if os.path.exists(DATA) and json.load(open(DATA)) == rows:
        print("bsd-versions.json unchanged")
        return 0
    open(DATA, "w").write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
