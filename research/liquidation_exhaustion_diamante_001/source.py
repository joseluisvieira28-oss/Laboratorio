import hashlib, io, json, urllib.request
from pathlib import Path
import pyarrow.parquet as pq

BASE = "https://huggingface.co"
DS = "Hydromancer/hyperliquid-reservoir"
REV = "6b40203b4363771c26d4b1ecfda7dca92263e3d4"
HEADERS = {"User-Agent": "Laboratorio LED001 research/1.0"}
OUT = Path("metadata")
OUT.mkdir(exist_ok=True)


def request(url, headers=None):
    return urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS | (headers or {})), timeout=45)


def inventory(prefix):
    url = f"{BASE}/api/datasets/{DS}/tree/{REV}/{prefix}?recursive=true&expand=false&limit=1000"
    all_rows = []
    while url:
        with request(url) as response:
            all_rows.extend(json.load(response))
            link = response.headers.get("Link", "")
        url = next((piece.split(">")[0].lstrip(" <") for piece in link.split(",") if 'rel="next"' in piece), None)
    return [x for x in all_rows if x["type"] == "file" and x["path"].endswith(".parquet")]


class RangeReader(io.RawIOBase):
    def __init__(self, path, size):
        self.url = f"{BASE}/datasets/{DS}/resolve/{REV}/{path}?download=true"
        self.size, self.pos, self.read_bytes = size, 0, 0
        self.digests = []
    def readable(self):
        return True
    def seekable(self):
        return True
    def tell(self):
        return self.pos
    def seek(self, offset, whence=0):
        self.pos = (0 if whence == 0 else self.pos if whence == 1 else self.size) + offset
        return self.pos
    def read(self, size=-1):
        if size < 0:
            size = self.size - self.pos
        end = min(self.size, self.pos + size)
        if end <= self.pos:
            return b""
        with request(self.url, {"Range": f"bytes={self.pos}-{end-1}"}) as response:
            if response.status != 206 or response.headers.get("Content-Range") != f"bytes {self.pos}-{end-1}/{self.size}":
                raise RuntimeError("Content-Range mismatch")
            blob = response.read(end-self.pos+1)
        if len(blob) != end - self.pos:
            raise RuntimeError("Range length mismatch")
        self.digests.append([self.pos, end-1, hashlib.sha256(blob).hexdigest()])
        self.pos = end
        self.read_bytes += len(blob)
        return blob


def main():
    for group in ("orderbooks_perps", "candles_1m", "fills_perp/hyperliquid"):
        directory = group.replace("/", "_")
        rows = inventory(group)
        (OUT / f"{directory}.json").write_text(json.dumps(rows, indent=2))
        print(group, len(rows), [x["path"] for x in rows[:3]], flush=True)
        sample = rows[len(rows)//2]
        remote = RangeReader(sample["path"], sample["size"])
        pf = pq.ParquetFile(remote)
        print(group, "schema", str(pf.schema_arrow), "groups", pf.metadata.num_row_groups, "footer_bytes", remote.read_bytes, flush=True)
        (OUT / f"{directory}_schema.txt").write_text(str(pf.schema_arrow))


if __name__ == "__main__":
    main()
