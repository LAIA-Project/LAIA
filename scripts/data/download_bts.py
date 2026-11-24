"""Download full-column BTS reporting-carrier archives from discovered links.

No guessed URL pattern. Reuse requires a matching checksum in the local manifest.
Archives remain compressed and outside Git; no archive members are extracted.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import csv
import hashlib
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import re
import shutil
import time
from urllib.parse import urljoin, urlparse
from urllib.request import urlopen
import zipfile

INDEX = "https://www.transtats.bts.gov/PREZIP/"
# Match links discovered in the official index, including its two historical
# filename spellings. This pattern filters links; it does not invent URLs.
PATTERN = re.compile(
    r"On_Time_Reporting_Carrier_On_Time_Performance_\(?1987_present\)?_(2022|2023)_(\d{1,2})\.zip$",
    re.IGNORECASE)


class ArchiveLinks(HTMLParser):
    """Collect one official reporting-carrier archive URL per development month."""
    def __init__(self):
        super().__init__()
        self.links = {}

    def handle_starttag(self, tag, attrs):
        """Ignore unrelated tables and links pointing outside the official host."""
        if tag != "a":
            return
        href = dict(attrs).get("href", "")
        url = urljoin(INDEX, href)
        parsed = urlparse(url)
        match = PATTERN.search(parsed.path)
        if match and parsed.scheme == "https" and parsed.hostname == "www.transtats.bts.gov":
            key = f"{match[1]}-{int(match[2]):02d}"
            # Prefer the standard spelling if both legacy archive names exist.
            if key not in self.links or "(" not in parsed.path:
                self.links[key] = url


def sha256(path):
    """Hash exact stored bytes in bounded chunks, without loading the whole file."""
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def inspect_archive(path):
    """Check archive integrity and snapshot identity without extracting files.

    CRC verifies member bytes; headers and the first date check table/partition
    identity. These checks do not establish full-row quality or flight uniqueness.
    """
    with zipfile.ZipFile(path) as archive:
        bad = archive.testzip()
        if bad:
            raise ValueError(f"Archive CRC failed: {bad}")
        files = [i for i in archive.infolist() if i.filename.lower().endswith('.csv')]
        if len(files) != 1:
            raise ValueError("Expected one full-data CSV")
        with archive.open(files[0]) as stream:
            reader = csv.reader(io.TextIOWrapper(stream, encoding="utf-8-sig"))
            header = next(reader)
            first = next(reader)
        # Audit broad snapshot identity; never project away outcome/diagnostic fields.
        required = {"FlightDate", "Tail_Number", "Flights", "ArrDelay", "Cancelled", "Diverted"}
        if not required <= set(header):
            raise ValueError("Unexpected full reporting-carrier archive schema")
        return {"csv_member": files[0].filename, "uncompressed_bytes": files[0].file_size,
                "columns": header, "column_count": len([h for h in header if h]),
                "first_flight_date": first[header.index("FlightDate")]}


def acquire(partition, url, output, previous):
    """Reuse a verified archive or download/verify it before publishing its name."""
    destination = output / urlparse(url).path.rsplit('/', 1)[1]
    if destination.exists():
        if not previous or previous.get("url") != url or sha256(destination) != previous.get("sha256"):
            raise ValueError(f"Unverified existing archive, refusing overwrite: {destination}")
        return previous
    temporary = destination.with_suffix('.zip.part')
    # A partial transfer must never appear under the final .zip filename.
    # Each retry restarts the temporary file; failed partials remain identifiable.
    for attempt in range(3):
        try:
            with urlopen(url, timeout=90) as response, temporary.open('wb') as stream:
                shutil.copyfileobj(response, stream, length=1024 * 1024)
            metadata = inspect_archive(temporary)
            if not metadata["first_flight_date"].startswith(partition):
                raise ValueError("Archive date does not match partition")
            entry = dict(partition=partition, url=url, filename=destination.name,
                         acquired_at=datetime.now(timezone.utc).isoformat(),
                         bytes=temporary.stat().st_size, sha256=sha256(temporary), **metadata)
            temporary.replace(destination)
            return entry
        except (OSError, ValueError, zipfile.BadZipFile):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def download(output, partitions=None, workers=2):
    """Acquire selected/all development months and save portable source evidence.

    Workers fetch distinct archives. The main thread serializes manifest writes,
    replacing its temporary JSON only after a completed entry has been recorded.
    """
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    with urlopen(INDEX, timeout=60) as response:
        html = response.read().decode('utf-8')
    links = ArchiveLinks()
    links.feed(html)
    expected = partitions or [f"{year}-{month:02d}" for year in (2022, 2023)
                              for month in range(1, 13 if year == 2022 else 10)]
    # Missing months are a hard error: a partial official index must not silently
    # produce a supposedly complete pre-Q4 development snapshot.
    if not set(expected) <= links.links.keys():
        raise ValueError("Official index is missing expected monthly archives")
    manifest_path = output / 'manifest.json'
    manifest = (json.loads(manifest_path.read_text()) if manifest_path.exists() else
                dict(table="Reporting Carrier On-Time Performance (1987-present)",
                     geography="All", columns="all", index_url=INDEX, archives={}))
    def task(partition):
        return acquire(partition, links.links[partition], output, manifest['archives'].get(partition))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for entry in pool.map(task, expected):
            manifest['archives'][entry['partition']] = entry
            temp = manifest_path.with_suffix('.json.part')
            temp.write_text(json.dumps(manifest, indent=2) + '\n')
            temp.replace(manifest_path)
            print(f"Verified {entry['partition']}: {entry['bytes']} bytes, "
                  f"{entry['column_count']} columns", flush=True)
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('data/raw/bts'))
    parser.add_argument('--partition', action='append', help='YYYY-MM; default January 2022 through September 2023')
    parser.add_argument('--workers', type=int, choices=(1, 2), default=2)
    args = parser.parse_args()
    download(args.output, args.partition, args.workers)
