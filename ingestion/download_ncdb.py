"""Register one NCDB year in the raw zone: copy (or download), detect encoding, write metadata."""
import argparse, hashlib, json, logging, shutil
from datetime import datetime, timezone
from pathlib import Path

log = logging.getLogger("ingest")

def detect_encoding(path: Path) -> str:
    """UTF-8 if the whole file decodes as UTF-8, otherwise Windows-1252 (Java/Spark name)."""
    try:
        path.read_bytes().decode("utf-8")
        return "utf-8"
    except UnicodeDecodeError:
        return "windows-1252"

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", required=True)
    ap.add_argument("--out", default="data/raw")
    ap.add_argument("--url", default=None)
    ap.add_argument("--local-file", default=None)
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    dest = Path(a.out) / "ncdb" / f"year={a.year}" / f"ncdb_{a.year}.csv"
    dest.parent.mkdir(parents=True, exist_ok=True)
    source = a.local_file or a.url
    if not source:
        raise SystemExit("Pass --local-file or --url (verify URLs on the Open Canada portal).")
    if a.local_file:
        shutil.copyfile(a.local_file, dest)
    else:
        import requests
        tmp = dest.with_suffix(".part")
        with requests.get(source, stream=True, timeout=120) as r:
            r.raise_for_status()
            with open(tmp, "wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
        tmp.replace(dest)
    meta = {"year": a.year, "source": source, "file": str(dest), "bytes": dest.stat().st_size,
            "sha256": sha256(dest), "encoding": detect_encoding(dest),
            "ingested_at": datetime.now(timezone.utc).isoformat()}
    Path(str(dest) + ".meta.json").write_text(json.dumps(meta, indent=2))
    log.info("ingested %s (%d bytes, encoding %s)", dest, meta["bytes"], meta["encoding"])

if __name__ == "__main__":
    main()
