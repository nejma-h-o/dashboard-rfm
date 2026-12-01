# Connexion à MySQL partagée par pipeline.py et dashboard.py
# le mot de passe est lu dans le fichier .env jamais écrit dnas le code

import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

load_dotenv()
mot_de_passe = os.getenv("MYSQL_PASSWORD")

# Message + arret du script si le .env manque
if mot_de_passe is None:
    raise SystemExit("Mot de passe introuvable.")

adresse = URL.create(
    "mysql+pymysql", # les pilotes requis pour la connexion
    username="root",
    password=mot_de_passe,
    host="127.0.0.1",
    port=3306,
    database="ecommerce",
    query={"charset": "utf8mb4"},  # pour garder les accents
)

# La conexion ne s'ouvre qu'à la premiere requête
engine = create_engine(adresse)
