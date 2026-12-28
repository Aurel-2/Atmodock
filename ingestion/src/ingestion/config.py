from pathlib import Path

REGIONS_URL = "https://www.data.gouv.fr/api/1/datasets/r/a0fdb1a8-ad6a-44b6-aa89-c9454f3a1626"
DEPTS_URL = "https://www.data.gouv.fr/api/1/datasets/r/14587662-7136-44c7-954c-3080baa1886e"

STATIONS_URL = "https://hydra.s3.rbx.io.cloud.ovh.net/geojson/4250e317-1176-425d-880c-ebe9205efc89.geojson"
PROJECT_ROOT = Path(__file__).resolve().parents[3]


def get_pg_password() -> str:
    candidate_paths = (Path("/run/secrets/db_pass"), PROJECT_ROOT / "secrets" / "db_pass.txt")
    for path in candidate_paths:
        if path.is_file():
            password = path.read_text(encoding="utf-8").strip()
            if password:
                return password
            raise RuntimeError(f"Secret file is empty: {path}")
    raise RuntimeError(f"PostgreSQL secret file not found")
