import json
import os


import httpx
import psycopg2
from dotenv import load_dotenv

from config import LAYER_PREFIX, WFS_URL, SRID, get_pg_password

load_dotenv()


def fetch_features(client: httpx.Client, layer: str) -> list[dict]:
    resp = client.get(
        WFS_URL,
        params={
            "SERVICE": "WFS",
            "VERSION": "2.0.0",
            "REQUEST": "GetFeature",
            "TYPENAMES": f"{LAYER_PREFIX}:{layer}",
            "OUTPUTFORMAT": "application/json",
            "SRSNAME": f"EPSG:{SRID}",
        },
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["features"]


def download_geography() -> None:
    with httpx.Client() as client:
        regions = fetch_features(client, "region")
        departements = fetch_features(client, "departement")

    with psycopg2.connect(
        host=os.getenv("PGHOST", "localhost"),
        port=int(os.getenv("PGPORT", "5432")),
        dbname=os.getenv("PGDATABASE", "atmodock"),
        user=os.getenv("PGUSER", "atmo"),
        password=get_pg_password(),
    ) as conn:
        
        with conn.cursor() as cursor:
            for dept in regions:
                properties = dept["properties"]
                cursor.execute(
                    """
                    INSERT INTO regions (code_insee, nom, nom_m, cleabs, geom)
                    VALUES (%s, %s, %s, %s, ST_Multi(ST_MakeValid(ST_SetSRID(ST_GeomFromGeoJSON(%s), %s))))
                    ON CONFLICT (code_insee) DO UPDATE SET
                        nom = EXCLUDED.nom,
                        nom_m = EXCLUDED.nom_m,
                        cleabs = EXCLUDED.cleabs,
                        geom = EXCLUDED.geom
                    """,
                    (
                        properties["code_insee"],
                        properties.get("nom") or properties.get("nom_officiel"),
                        properties.get("nom_m") or properties.get("nom_officiel_en_majuscules"),
                        properties.get("cleabs"),
                        json.dumps(dept["geometry"]),
                        SRID,
                    ),
                )

            for dept in departements:
                properties = dept["properties"]
                cursor.execute(
                    """
                    INSERT INTO departements (code_insee, code_region, nom, nom_m, cleabs, geom)
                    VALUES (%s, %s, %s, %s, %s, ST_Multi(ST_MakeValid(ST_SetSRID(ST_GeomFromGeoJSON(%s), %s))))
                    ON CONFLICT (code_insee) DO UPDATE SET
                        code_region = EXCLUDED.code_region,
                        nom = EXCLUDED.nom,
                        nom_m = EXCLUDED.nom_m,
                        cleabs = EXCLUDED.cleabs,
                        geom = EXCLUDED.geom
                    """,
                    (
                        properties["code_insee"],
                        properties["code_insee_de_la_region"],
                        properties.get("nom") or properties.get("nom_officiel"),
                        properties.get("nom_m") or properties.get("nom_officiel_en_majuscules"),
                        properties.get("cleabs"),
                        json.dumps(dept["geometry"]),
                        SRID,
                    ),
                )
