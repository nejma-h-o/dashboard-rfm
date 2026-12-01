# Lit la vue RFM, applique les algorithmes et écrit les résultats dans MySQL
# A relancer quand les données changent, il remplace ses tables

import pandas as pd
from sqlalchemy import text
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans

from config import engine


# 1. Lire la vue RFM
rfm = pd.read_sql("SELECT * FROM rfm_clients", engine)
print(rfm.head())
print(rfm.shape)


# 2. Trier et chercher
# Les 10 meilleurs clients
top10 = rfm.sort_values("montant", ascending=False).head(10)
print(top10[["user_id", "montant", "segment"]])

# Tri sur 2 colonnes, segment puis montant decroissant
par_segment = rfm.sort_values(["segment", "montant"], ascending=[True, False])
print(par_segment[["segment", "user_id", "montant"]].head(10))

# La fiche du client 51
print(rfm[rfm["user_id"] == 51])


# 3. Segmenter par règles
# Le CA de chaque segment
ca_segments = pd.read_sql(
    "SELECT segment, COUNT(*) AS nb_clients, SUM(montant) AS ca "
    "FROM rfm_clients GROUP BY segment ORDER BY ca DESC",
    engine,
)
print(ca_segments)

# Requete paramétree, la valeur voyage à part (protège de l'injection SQL)
# COLLATE évite l'erreur "Illegal mix of collations"
requete = text(
    "SELECT user_id, recence, frequence, montant FROM rfm_clients "
    "WHERE segment = :segment COLLATE utf8mb4_0900_ai_ci "
    "ORDER BY montant DESC"
)
a_relancer = pd.read_sql(requete, engine, params={"segment": "A risque"})
print(a_relancer)


# 4. Clustering avec K-means
colonnes = ["recence", "frequence", "montant"]

#Même échelle pour les 3 colonnes sinon le montant écrase tout
donnees = StandardScaler().fit_transform(rfm[colonnes])

# 4 groupes, random_state fixe pour avoir les mêmes groupes à chaque fois
modele = KMeans(n_clusters=4, n_init=10, random_state=42)
rfm["cluster"] = modele.fit_predict(donnees)

# En texte pour que Plotly affiche 4 couleurs et pas un dégradé
rfm["cluster"] = "Groupe " + rfm["cluster"].astype(str)

# Moyennes de chaque groupe, puis croisement avec les segments RFM
print(rfm.groupby("cluster")[colonnes].mean().round(0))
print(pd.crosstab(rfm["cluster"], rfm["segment"]))


# 5.Ecrire les clients et leurs segments dans MySQL
# replace écrase la table à chaque passage, index=False ignore l'index pandas
rfm.to_sql("clients_segments", engine, if_exists="replace", index=False)


# 6. Recommandation par analyse de panier (co-achat)
# Auto-jointure de order_items sur la même commande
# Le < garde chaque paire une seule fois et jamais un produit avec lui-même
paires = pd.read_sql(
    "SELECT a.product_name AS produit_a, b.product_name AS produit_b, "
    "       COUNT(*) AS commandes_communes "
    "FROM order_items AS a "
    "INNER JOIN order_items AS b "
    "        ON a.order_id = b.order_id AND a.product_name < b.product_name "
    "GROUP BY a.product_name, b.product_name "
    "ORDER BY commandes_communes DESC",
    engine,
)
print(len(paires))
print(paires.head(10))
paires.to_sql("paires_produits", engine, if_exists="replace", index=False)

# Les paires qui contiennent le produit, les plus fréquentes d'abord
def recommander(produit, paires, nombre=3):
    lignes = paires[(paires["produit_a"] == produit) | (paires["produit_b"] == produit)]
    return lignes.sort_values("commandes_communes", ascending=False).head(nombre)

print(recommander("Product VJZZH", paires))


# 7. Graphe des produits
# On garde les liens forts, 5 commandes communes ou plus
liens_forts = paires[paires["commandes_communes"] >= 5]

# Le degré d'un produit est son nombre de lins forts
degre = pd.concat([liens_forts["produit_a"], liens_forts["produit_b"]]).value_counts()
print(degre.head(5))


print("Pipeline terminé, tables clients_segments et paires_produits écrites dans MySQL.")
