"""Build the Recreation.gov place finder from RIDB public listings and API dictionaries."""
from collections import Counter, defaultdict
import csv
from datetime import date, datetime, timezone
import io
import json
import os
from pathlib import Path
import tempfile
from urllib.error import HTTPError
from urllib.request import build_opener, HTTPRedirectHandler, Request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "web/us-data"
EXPORT = "https://ridb.recreation.gov/downloads/RIDBFullExport_V1_CSV.zip"
BASE = "https://ridb.recreation.gov/api/v1/"
STATES = dict(pair.split("=", 1) for pair in (
    "AL=Alabama|AK=Alaska|AZ=Arizona|AR=Arkansas|CA=California|CO=Colorado|CT=Connecticut|"
    "DE=Delaware|DC=District of Columbia|FL=Florida|GA=Georgia|HI=Hawaii|ID=Idaho|IL=Illinois|"
    "IN=Indiana|IA=Iowa|KS=Kansas|KY=Kentucky|LA=Louisiana|ME=Maine|MD=Maryland|MA=Massachusetts|"
    "MI=Michigan|MN=Minnesota|MS=Mississippi|MO=Missouri|MT=Montana|NE=Nebraska|NV=Nevada|"
    "NH=New Hampshire|NJ=New Jersey|NM=New Mexico|NY=New York|NC=North Carolina|ND=North Dakota|"
    "OH=Ohio|OK=Oklahoma|OR=Oregon|PA=Pennsylvania|RI=Rhode Island|SC=South Carolina|"
    "SD=South Dakota|TN=Tennessee|TX=Texas|UT=Utah|VT=Vermont|VA=Virginia|WA=Washington|"
    "WV=West Virginia|WI=Wisconsin|WY=Wyoming|AS=American Samoa|GU=Guam|MP=Northern Mariana Islands|"
    "PR=Puerto Rico|VI=US Virgin Islands|FM=Federated States of Micronesia"
).split("|"))
CODES = {name.upper(): code for code, name in STATES.items()}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def dictionary(endpoint, field, key):
    if endpoint not in ("activities", "organizations") or not key:
        raise ValueError("Missing RIDB configuration")
    result = {}
    for offset in range(0, 1500, 50):
        request = Request(f"{BASE}{endpoint}?limit=50&offset={offset}",
                          headers={"apikey": key, "Accept": "application/json"})
        with build_opener(NoRedirect()).open(request, timeout=45) as stream:
            page = json.loads(stream.read(2_000_000))["RECDATA"]
        for row in page:
            result[str(row[field + "ID"])] = row[field + "Name"].strip()
        if len(page) < 50:
            return result
    raise ValueError("Unexpected RIDB pagination")


def read(archive, name):
    with archive.open(name + "_API_v1.csv") as data:
        yield from csv.DictReader(io.TextIOWrapper(data, encoding="utf-8-sig", newline=""))


def state(row, scope):
    code = row["AddressStateCode"].strip().upper()
    # RIDB RecAreaAddresses sometimes has ZIP and state in each other's columns.
    if scope == "RecArea" and code not in STATES and code not in CODES:
        code = row["PostalCode"].strip().upper()
    return code if code in STATES else CODES.get(code, "")


def coordinates(lat, lon):
    try:
        y, x = float(lat), float(lon)
        if 0 < abs(y) <= 85 and 0 < abs(x) <= 180:
            return round(y, 5), round(x, 5)
    except (TypeError, ValueError):
        pass
    return None, None


def places(archive, activities, agencies):
    tags, owners = defaultdict(set), defaultdict(set)
    for table, key, valid, target in (("EntityActivities", "ActivityID", activities, tags),
                                      ("OrgEntities", "OrgID", agencies, owners)):
        for row in read(archive, table):
            if row[key] in valid:
                target[row["EntityType"], row["EntityID"]].add(row[key])
    units = Counter(r["FacilityID"] for r in read(archive, "Campsites")
                    if r["CampsiteType"] != "MANAGEMENT")
    results = []
    for scope, table in (("RecArea", "RecAreas"), ("Facility", "Facilities")):
        addresses = {}
        for row in read(archive, scope + "Addresses"):
            kind = row[scope + "AddressType"]
            code = row[scope + "ID"]
            if kind == "Physical" or (kind == "Default" and code not in addresses):
                addresses[code] = (row["City"].strip(), state(row, scope))
        for row in read(archive, table):
            code, name = row[scope + "ID"], row[scope + "Name"].strip()
            if not code or not name or row["Enabled"].lower() != "true":
                continue
            kind = row.get("FacilityTypeDescription", "Rec Area") or "Facility"
            lat, lon = coordinates(row[scope + "Latitude"], row[scope + "Longitude"])
            city, region = addresses.get(code, ("", ""))
            results.append([code, name, kind, lat, lon, city, region, sorted(tags[kind, code]),
                            sorted(owners[kind, code]), row["Reservable"].lower() == "true",
                            row.get("ParentRecAreaID", ""), units[code] if kind == "Campground" else 0,
                            row["LastUpdatedDate"]])
    return sorted(results, key=lambda row: (row[1].casefold(), row[2], row[0]))


def build(archive, activities, agencies, directory=OUT):
    rows = places(archive, activities, agencies)
    stamp = date(*archive.getinfo("Facilities_API_v1.csv").date_time[:3]).isoformat()
    areas = sum(r[2] == "Rec Area" for r in rows)
    checked = datetime.now(timezone.utc).isoformat(timespec="seconds")
    status = {"checked": checked, "exportDate": stamp, "facilities": len(rows) - areas, "areas": areas,
              "withMap": sum(r[3] is not None for r in rows), "withState": sum(bool(r[6]) for r in rows),
              "withActivity": sum(bool(r[7]) for r in rows), "withAgency": sum(bool(r[8]) for r in rows)}
    if (len(activities) < 80 or len(agencies) < 15 or areas < 2700 or status["facilities"] < 12000
            or min(status["withMap"], status["withState"], status["withAgency"]) < 12500
            or status["withActivity"] < 8000):
        raise ValueError("Incomplete export or dictionaries")
    target = directory / "status.json"
    if target.exists():
        previous = json.loads(target.read_text())
        if previous["exportDate"] > stamp or any(status[k] < 0.85 * previous[k]
                                                  for k in ("areas", "facilities", "withActivity", "withMap")):
            raise ValueError("Stale or unexpectedly smaller export")
    directory.mkdir(parents=True, exist_ok=True)
    payload = dict(status=status, activities=activities, agencies=agencies, states=STATES, rows=rows)
    (directory / "places.json").write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n")
    target.write_text(json.dumps(status, indent=2) + "\n")
    print(json.dumps(status))


def refresh():
    key = os.environ.get("RIDB_API_KEY", "").strip()
    activities = dictionary("activities", "Activity", key)
    agencies = dictionary("organizations", "Org", key)
    print(f"Got {len(activities)} activities and {len(agencies)} organizations from RIDB")
    with tempfile.TemporaryFile() as file:
        with build_opener().open(EXPORT, timeout=180) as stream:
            while chunk := stream.read(1024 * 1024):
                file.write(chunk)
                if file.tell() > 800_000_000:
                    raise ValueError("Unexpected archive size")
        with zipfile.ZipFile(file) as archive:
            if sum(i.file_size for i in archive.infolist()) > 3_000_000_000:
                raise ValueError("Unexpected uncompressed size")
            build(archive, activities, agencies)


if __name__ == "__main__":
    try:
        refresh()
    except HTTPError as error:
        raise SystemExit(f"RIDB request failed (HTTP {error.code}). Keeping previous snapshot.") from None
    except Exception as error:
        raise SystemExit(f"RIDB refresh failed ({type(error).__name__}). Keeping previous snapshot.") from None
