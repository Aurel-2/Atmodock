import os
from pathlib import Path

WFS_URL = "https://data.geopf.fr/wfs/ows"
LAYER_PREFIX = "ADMINEXPRESS-COG.LATEST"
SRID = 4326

def get_pg_password() -> str:
    for path in (Path("/run/secrets/db_pass"), Path("../secrets/db_pass.txt")):
        if path.is_file():
            password = path.read_text(encoding="utf-8").strip()
            if password:
                return password
            raise RuntimeError(f"Le fichier de secret est vide : {path}")
    raise RuntimeError("Aucun secret PostgreSQL trouvé (/run/secrets/db_pass ou /secrets/db_pass.txt)")