import json
import os
from contextlib import closing
from pathlib import Path

import httpx
import psycopg2
from httpx import Client
from psycopg2.extras import execute_values

from ingestion.config import STATIONS_URL, get_pg_password

DATA_DIR = Path(__file__).resolve().parent / "data"

def fetch_data(client: Client, url: str, name: str, data_dir: Path = DATA_DIR) -> Path:
    data_dir.mkdir(parents=True, exist_ok=True)
    data_path = data_dir / name
    try:
        resp = client.get(url)
        resp.raise_for_status()
        data_path.write_bytes(resp.content)
    except httpx.HTTPStatusError as e:
        print(f"HTTP Error: {e}")
        raise
    except httpx.RequestError as e:
        print(f"Request Error: {e}")
        raise
    except OSError as e:
        print(f"OS Error: {e}")
        raise

    return data_path


def download_stations(data_dir: Path = DATA_DIR) -> Path:
    with httpx.Client(follow_redirects=True, timeout=30) as client:
        return fetch_data(client, STATIONS_URL, "stations.geojson", data_dir=data_dir)


def load_stations_to_db(data_dir: Path = DATA_DIR) -> None:
    file_path = data_dir / "stations.geojson"
    if not file_path.exists():
        raise FileNotFoundError(f"{file_path} does not exist")

    with file_path.open("r", encoding="utf-8") as f:
        stations = json.load(f)

    stations_rows = [
        (
            feature["properties"]["Id_station"],
            feature["properties"].get("Id_omm"),
            feature["properties"]["Nom_usuel"],
            feature["properties"]["Altitude"],
            feature["properties"]["Date_ouverture"],
            feature["properties"]["Pack"],
            json.dumps(feature["geometry"]),
        )
        for feature in stations["features"]
    ]

    with closing(
        psycopg2.connect(
            host=os.getenv("POSTGRES_HOST", "localhost"),
            port=os.getenv("POSTGRES_PORT", "5432"),
            dbname=os.getenv("POSTGRES_DB", "atmodock"),
            user=os.getenv("POSTGRES_USER", "atmo"),
            password=get_pg_password(),
        )
    ) as connection:
        with connection, connection.cursor() as cursor:
            execute_values(
                cursor,
                """
                INSERT INTO stations (id_station, id_omm, name, altitude, opened_on, pack, geom)
                VALUES %s
                ON CONFLICT (id_station) DO UPDATE SET
                    id_omm = EXCLUDED.id_omm,
                    name = EXCLUDED.name,
                    altitude = EXCLUDED.altitude,
                    opened_on = EXCLUDED.opened_on,
                    pack = EXCLUDED.pack,
                    geom = EXCLUDED.geom
                """,
                stations_rows,
                template="(%s, %s, %s, %s, %s, %s, ST_SetSRID(ST_GeomFromGeoJSON(%s), 4326))",
            )