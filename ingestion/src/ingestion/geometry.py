import asyncio
import json
import os
from contextlib import closing
from pathlib import Path

import httpx
import psycopg2
from dotenv import load_dotenv
from psycopg2.extras import execute_values

from ingestion.config import DEPTS_URL, REGIONS_URL, get_pg_password

load_dotenv()

DATA_DIR = Path(__file__).resolve().parent / "data"

async def fetch_data(
    client: httpx.AsyncClient,
    url: str,
    name: str,
    data_dir: Path = DATA_DIR,
) -> Path:

    data_dir.mkdir(parents=True, exist_ok=True)
    data_path = data_dir / name
    try:
        async with client.stream("GET", url) as resp:
            resp.raise_for_status()
            with open(data_path, "wb") as f:
                async for chunk in resp.aiter_bytes():
                    f.write(chunk)
    except httpx.HTTPStatusError as e:
        print(f"HTTP code: {e.response.status_code}")
        raise
    except httpx.RequestError as e:
        print(f"Request error: {e}")
        raise
    except OSError as e:
        print(f"OS error: {e}")
        raise

    return data_path


async def download_geography(data_dir: Path = DATA_DIR):
    urls = [REGIONS_URL, DEPTS_URL]
    names = ["regions.geojson", "departments.geojson"]

    async with httpx.AsyncClient(follow_redirects=True, timeout=60) as client:
        tasks = [
            fetch_data(client, url, name, data_dir=data_dir)
            for url, name in zip(urls, names, strict=True)
        ]
        await asyncio.gather(*tasks)


def load_geo_to_db(data_dir: Path = DATA_DIR) -> None:
    if not data_dir.exists():
        raise FileNotFoundError(f"Folder {data_dir} doesn't exist")

    with open(data_dir / "regions.geojson", "r", encoding="utf-8") as f:
        regions = json.load(f)

    with open(data_dir / "departments.geojson", "r", encoding="utf-8") as f:
        departments = json.load(f)

    region_rows = [
        (
            feature["properties"]["code"],
            feature["properties"]["nom"],
            json.dumps(feature["geometry"]),
        )
        for feature in regions["features"]
    ]

    department_rows = [
        (
            feature["properties"]["code"],
            feature["properties"]["nom"],
            feature["properties"]["region"],
            json.dumps(feature["geometry"]),
        )
        for feature in departments["features"]
    ]

    with closing(
            psycopg2.connect(
                host=os.getenv("POSTGRES_HOST", "localhost"),
                port=os.getenv("POSTGRES_PORT", "5432"),
                dbname=os.getenv("POSTGRES_DB", "atmodock"),
                user=os.getenv("POSTGRES_USER", "atmo"),
                password=get_pg_password(),
            ),
    ) as connection:
        with connection, connection.cursor() as cursor:
            execute_values(
                cursor,
                """
                insert into regions (code_insee, name, geom)
                values %s on conflict (code_insee) do
                update set
                    name = excluded.name,
                    geom = excluded.geom
                """,
                region_rows,
                template="(%s, %s, ST_Multi(ST_SetSRID(ST_GeomFromGeoJSON(%s), 4326)))",
            )

            execute_values(
                cursor,
                """
                insert into departments (code_insee, name, code_region, geom)
                values %s on conflict (code_insee) do
                update set
                    name = excluded.name,
                    code_region = excluded.code_region,
                    geom = excluded.geom
                """,
                department_rows,
                template="(%s, %s, %s, ST_Multi(ST_SetSRID(ST_GeomFromGeoJSON(%s), 4326)))",
            )
