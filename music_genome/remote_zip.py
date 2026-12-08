"""Read selected ZIP entries over HTTP without downloading the whole archive."""
import io
from urllib.request import Request, urlopen
from zipfile import ZipFile


class RangeReader(io.RawIOBase):
    """Give ZipFile a bounded, seekable HTTP file; reject full-body responses."""

    def __init__(self, url):
        super().__init__()
        self.url, self.position, self.bytes_received = url, 0, 0
        with urlopen(Request(url, method="HEAD"), timeout=60) as response:
            self.size = int(response.headers["Content-Length"])
            self.etag = response.headers.get("ETag", "")

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.position

    def seek(self, offset, whence=io.SEEK_SET):
        origin = {io.SEEK_SET: 0, io.SEEK_CUR: self.position, io.SEEK_END: self.size}[whence]
        self.position = origin + offset
        if self.position < 0:
            raise ValueError("Cannot seek before the archive.")
        return self.position

    def read(self, size=-1):
        size = min(self.size - self.position, size if size >= 0 else self.size)
        if size <= 0:
            return b""
        if size > 32 * 1024**2:
            raise ValueError("A pilot request cannot exceed 32 MiB.")
        start, end = self.position, self.position + size - 1
        headers = {"Range": f"bytes={start}-{end}", "Accept-Encoding": "identity"}
        if self.etag:
            headers["If-Match"] = self.etag
        with urlopen(Request(self.url, headers=headers), timeout=120) as response:
            content_range = response.headers.get("Content-Range", "")
            expected = f"bytes {start}-{end}/{self.size}"
            if response.status != 206 or content_range != expected:
                raise ValueError(f"Server refused a precise partial download: {content_range!r}")
            data = response.read(size + 1)
        if len(data) != size:
            raise ValueError("Incomplete archive range; rerun preparation.")
        self.position += size
        self.bytes_received += size
        return data


class RemoteZip:
    """Keep the archive identity and ZIP CRC checks with each selected member."""

    def __init__(self, url):
        self.reader = RangeReader(url)
        self.archive = ZipFile(self.reader)

    def read(self, name):
        # ZipFile checks the member CRC when it reaches the end.
        return self.archive.read(name)

    def identity(self):
        return {"url": self.reader.url, "archive_bytes": self.reader.size,
                "etag": self.reader.etag, "downloaded_bytes": self.reader.bytes_received}

    def close(self):
        self.archive.close()
        self.reader.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
