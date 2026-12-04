#!/usr/bin/env python3
"""Import Statistics Canada's Open Database of Sports and Recreational Facilities."""
import argparse
from locations import read_points, pack
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
URL = "https://www150.statcan.gc.ca/n1/pub/21-26-0002/2021001/zip/odsrf_v2_gpkg.zip"
SOURCE = "https://www150.statcan.gc.ca/n1/pub/21-26-0002/212600022021001-eng.htm"


def import_file(path):
    points = read_points(path)
    connection = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    query = 'SELECT fid, id, source_id, provider, name, category, "group", type, address, prov_terr, csdname, amenities, ownership, status, accessible FROM odsrf_v2'
    groups = defaultdict(list)
    try:
        for row in connection.execute(query):
            province = (row["prov_terr"] or "").strip()
            if not province:
                continue
            name = row["name"] or row["type"] or "Unnamed facility"
            place = row["csdname"] or "Community not supplied"
            details = [[label, str(value)] for label, value in [("Facility type", row["type"]), ("Category", row["category"]), ("Address", row["address"]), ("Municipality", row["csdname"]), ("Source provider", row["provider"]), ("Source identifier", row["source_id"]), ("Accessibility", row["accessible"]), ("Amenities", row["amenities"]), ("Status", row["status"])] if value]
            groups[(province, place)].append({"_point": points.pop(row["fid"]), "t": name, "s": f'{row["type"] or "Facility"} · {place}', "a": place, "d": details, "k": ' '.join(str(row[k] or '') for k in ("type", "category", "group", "address", "provider")), "l": SOURCE})
    finally:
        connection.close()
    if sum(map(len, groups.values())) < 200000 or not any(p == "BC" for p, _ in groups) or not any(p == "ON" for p, _ in groups):
        raise ValueError("The recreation inventory is unexpectedly small; previous data was kept")
    dest = ROOT / "web/data"
    dest.mkdir(parents=True, exist_ok=True)
    locations = {}
    entries = []
    for (province, place), records in sorted(groups.items()):
        records.sort(key=lambda r: (r["a"], r["t"]))
        code = f"{province}:{place}"
        filename = hashlib.sha256(code.encode()).hexdigest()[:16] + ".json"
        locations[filename] = [row.pop("_point") for row in records]
        atomic_json(dest / filename, records)
        entries.append({"code": code, "name": f"{place}, {province}", "file": filename, "count": len(records)})
    pack(dest, locations)
    atomic_json(dest / "index.json", {"groups": entries, "count": sum(map(len, groups.values())), "retrieved": datetime.now(timezone.utc).date().isoformat(), "edition": "Statistics Canada Open Database of Sports and Recreational Facilities, version 2 (2026)", "source": SOURCE})
    print(f'Saved {sum(map(len, groups.values())):,} facility records')


def atomic_json(path, value):
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        json.dump(value, handle, ensure_ascii=False, separators=(",", ":"))
        temporary = Path(handle.name)
    temporary.replace(path)


def refresh(path=None):
    if path:
        return import_file(path)
    with tempfile.TemporaryDirectory(prefix="recreation-atlas-") as directory:
        archive = Path(directory) / "facilities.zip"
        request = urllib.request.Request(URL, headers={"User-Agent": "CoolCode.ca recreation data"})
        with urllib.request.urlopen(request, timeout=300) as response, archive.open("wb") as output:
            shutil.copyfileobj(response, output)
        with zipfile.ZipFile(archive) as bundle:
            with bundle.open("odsrf_v2.gpkg") as source, (Path(directory) / "facilities.gpkg").open("wb") as target:
                shutil.copyfileobj(source, target)
        import_file(Path(directory) / "facilities.gpkg")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", help="Use a previously downloaded official GeoPackage")
    refresh(parser.parse_args().file)
