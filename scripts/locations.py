"""Project original facility geometry once at import, then join it during offline builds."""
import csv
import gzip
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path


def read_points(path):
    # Let GDAL read the CRS from the GeoPackage. A point on the source geometry
    # also works for non-convex polygons, trails and multipart sites.
    query = ('SELECT fid+0 AS rowkey, GeometryType(geom) AS kind, '
             'ST_Transform(ST_PointOnSurface(geom),4326) AS location FROM odsrf_v2')
    with tempfile.TemporaryDirectory() as tmp:
        csv_path = Path(tmp) / 'points.csv'
        subprocess.run(['ogr2ogr', '-f', 'CSV', str(csv_path), str(path), '-dialect', 'SQLite',
                        '-sql', query, '-lco', 'GEOMETRY=AS_XY'], check=True)
        points = {}
        with csv_path.open(newline='', encoding='utf-8') as handle:
            for row in csv.DictReader(handle):
                key = int(row['rowkey'])
                if key in points:
                    raise ValueError('Repeated geometry identifier')
                point = None
                if row['X'] and row['Y']:
                    lat, lon = float(row['Y']), float(row['X'])
                    if 41 <= lat <= 84 and -142 <= lon <= -52:
                        point = [round(lat, 6), round(lon, 6), row['kind'].split()[0].upper()]
                points[key] = point
    if not points or sum(bool(p) for p in points.values()) < len(points) * .95:
        raise ValueError('Too few usable facility locations')
    return points


def pack(folder, locations):
    # The first hex digit partitions by community. Hash the original ordered
    # records to rule out pairing pins with a different inventory or sort order.
    chunks = {}
    for name, points in locations.items():
        digest = hashlib.sha256((folder / name).read_bytes()).hexdigest()
        chunks.setdefault(name[0], {})[name] = [digest, points]
    dest = folder / 'locations'
    dest.mkdir(exist_ok=True)
    for prefix, chunk in chunks.items():
        raw = json.dumps(chunk, separators=(',', ':')).encode()
        (dest / (prefix + '.json.gz')).write_bytes(gzip.compress(raw, mtime=0))
    for stale in dest.glob('*.json.gz'):
        if stale.name[0] not in chunks:
            stale.unlink()


def attach(folder):
    index = folder / 'index.json'
    if not index.exists():
        return
    expected = {g['file'] for g in json.loads(index.read_text())['groups']}
    archive = folder / 'locations'
    for path in archive.glob('*.json.gz'):
        for name, (digest, points) in json.loads(gzip.decompress(path.read_bytes())).items():
            if name not in expected or Path(name).name != name:
                raise ValueError('Unexpected location group')
            expected.remove(name)
            target = folder / name
            raw = target.read_bytes()
            records = json.loads(raw)
            if hashlib.sha256(raw).hexdigest() != digest or len(records) != len(points):
                raise ValueError('Location data does not match ' + name)
            for row, point in zip(records, points):
                if point:
                    lat, lon, kind = point
                    if not (41 <= lat <= 84 and -142 <= lon <= -52):
                        raise ValueError('Invalid map point')
                    row['point'] = [lat, lon]
                    row['geometry'] = kind
            target.write_text(json.dumps(records, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    if expected:
        raise ValueError('Missing location group')
    shutil.rmtree(archive)
