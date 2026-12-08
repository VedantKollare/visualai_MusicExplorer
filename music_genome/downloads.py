"""Resume verified archive downloads with a small number of HTTP ranges."""
import hashlib
import json
import shutil
from threading import Event
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen


def sha1(path):
    """Match the checksums published by FMA, using bounded memory."""
    digest = hashlib.sha1()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024**2), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch_range(job, url, total, etag, stop=None):
    """Append only the remaining bytes of one fixed segment."""
    start, end, path = job
    expected = end - start + 1
    for attempt in range(5):
        if stop is not None and stop.is_set():
            raise InterruptedError("Download stopped; partial bytes were retained.")
        received = path.stat().st_size if path.exists() else 0
        if received == expected:
            return path
        if received > expected:
            raise ValueError(f"Invalid partial download size: {path}")
        headers = {"Range": f"bytes={start + received}-{end}", "Accept-Encoding": "identity"}
        if etag:
            headers["If-Match"] = etag
        try:
            with urlopen(Request(url, headers=headers), timeout=90) as response:
                wanted = f"bytes {start + received}-{end}/{total}"
                if response.status != 206 or response.headers.get("Content-Range") != wanted:
                    raise ValueError("Server returned the wrong download range; saved bytes were preserved.")
                progress = received + 128 * 1024**2
                with path.open("ab") as stream:
                    while chunk := response.read(min(1024**2, expected - received)):
                        stream.write(chunk)
                        received += len(chunk)
                        if received >= progress:
                            print(f"{path.parent.name}/{path.name}: {received / 1024**2:.0f}/{expected / 1024**2:.0f} MiB", flush=True)
                            progress += 128 * 1024**2
                        if received == expected:
                            break
                        if stop is not None and stop.is_set():
                            raise InterruptedError("Download stopped; partial bytes were retained.")
            if received != expected:
                raise OSError("Download ended early.")
            return path
        except (URLError, OSError):
            if attempt == 4 or (stop is not None and stop.is_set()):
                raise
            print(f"Retrying {path.name} from saved bytes ({attempt + 1}/5)", flush=True)


def download_archive(url, destination, checksum, workers=None):
    """Verify a complete archive before publishing it; retain resumable segments."""
    if workers is not None and not 1 <= workers <= 8:
        raise ValueError("Use 1–8 download workers.")
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        if sha1(destination) != checksum:
            raise ValueError(f"Archive checksum mismatch: {destination}")
        print(f"Already verified: {destination.name}", flush=True)
        return destination
    parts = destination.with_suffix(destination.suffix + ".parts")
    parts.mkdir(exist_ok=True)
    plan_path = parts / "plan.json"
    if workers is None:
        workers = json.loads(plan_path.read_text())["workers"] if plan_path.exists() else 4
    with urlopen(Request(url, method="HEAD"), timeout=60) as response:
        total, etag = int(response.headers["Content-Length"]), response.headers.get("ETag", "")
    plan = {"url": url, "sha1": checksum, "bytes": total, "etag": etag, "workers": workers}
    if plan_path.exists() and json.loads(plan_path.read_text()) != plan:
        raise ValueError(f"Download settings or remote archive changed: {plan_path}. Keep the same --workers to resume.")
    plan_path.write_text(json.dumps(plan, indent=2) + "\n")
    segment_size = (total + workers - 1) // workers
    jobs = [(start, min(total, start + segment_size) - 1, parts / f"part_{index}")
            for index, start in enumerate(range(0, total, segment_size))]
    print(f"Downloading {destination.name}: {total / 1024**3:.2f} GiB, {len(jobs)} resumable segments", flush=True)
    stop = Event()
    pool = ThreadPoolExecutor(max_workers=workers)
    try:
        paths = list(pool.map(lambda job: fetch_range(job, url, total, etag, stop), jobs))
    except BaseException:
        stop.set()
        raise
    finally:
        pool.shutdown(wait=True, cancel_futures=True)
    # Assembly can be repeated after interruption without modifying the segments.
    temporary = destination.with_suffix(destination.suffix + ".assembling")
    with temporary.open("wb") as target:
        for path in paths:
            with path.open("rb") as source:
                shutil.copyfileobj(source, target)
    if temporary.stat().st_size != total or sha1(temporary) != checksum:
        raise ValueError(f"Archive checksum failed; saved segments retained: {parts}")
    temporary.replace(destination)
    for path in paths:
        path.unlink()
    plan_path.unlink()
    parts.rmdir()
    print(f"Verified published SHA-1: {destination.name} {checksum}", flush=True)
    return destination
