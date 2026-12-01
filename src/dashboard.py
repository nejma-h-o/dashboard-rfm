# Tableau de bord Dashqui relit les tables écrites par pipeline.py
# Lancer pipeline.py avant

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, html, dcc, Input, Output

from config import engine


clients = pd.read_sql("SELECT * FROM clients_segments", engine)
paires = pd.read_sql("SELECT * FROM paires_produits ORDER BY commandes_communes DESC", engine)


# CA par segment, un GROUP BY en pandas
ca_segments = (clients.groupby("segment", as_index=False)
               .agg(nb_clients=("user_id", "count"), ca=("montant", "sum"))
               .sort_values("ca", ascending=False))
figure_segments = px.bar(
    ca_segments, x="segment", y="ca", hover_data=["nb_clients"],
    title="Chiffre d'affaires par segment RFM",
)

# Groupes K-means, récence dans l'infobulle car le graphqiue n'a que 2 axes
figure_clusters = px.scatter(
    clients, x="frequence", y="montant", color="cluster",
    hover_data=["user_id", "recence", "segment"],
    title="Les groupes trouvés par K-means",
)

# Les 10 paires les plus fréquntes en barres horizontales
paires["paire"] = paires["produit_a"] + " + " + paires["produit_b"]
figure_paires = px.bar(
    paires.head(10), x="commandes_communes", y="paire", orientation="h",
    title="Les produits le plus souvent achetés ensemble",
)
figure_paires.update_layout(yaxis={"categoryorder": "total ascending"})  # la plus lngue en haut


app = Dash(__name__)

nb_clients = len(clients)
ca_total = clients["montant"].sum()
panier_moyen = ca_total / clients["frequence"].sum()

app.layout = html.Div([
    html.H1("Tableau de bord clients"),
    html.P(f"{nb_clients} clients, CA {ca_total:,.0f}, panier moyen {panier_moyen:,.0f}"),

    html.H2("Les meilleurs clients"),
    dcc.Dropdown(
        id="choix_segment",
        options=["Tous"] + sorted(clients["segment"].unique()),
        value="Tous",
        clearable=False,
    ),
    dcc.RadioItems(
        id="choix_tri",
        options=["montant", "frequence", "recence"],
        value="montant",
        inline=True,
    ),
    dcc.Graph(id="tableau_clients"),  # rempli par le callback

    html.H2("Analyses"),
    dcc.Graph(figure=figure_segments),
    dcc.Graph(figure=figure_clusters),
    dcc.Graph(figure=figure_paires),
])


# Le callback recalcule le tableau à chaque changement du filtre ou du tri
@app.callback(
    Output("tableau_clients", "figure"),
    Input("choix_segment", "value"),
    Input("choix_tri", "value"),
)
def mettre_a_jour(segment, colonne_tri):
    selection = clients
    if segment != "Tous":
        selection = selection[selection["segment"] == segment]
    #Pour la récence tri croissant
    croissant = colonne_tri == "recence"
    top = selection.sort_values(colonne_tri, ascending=croissant).head(10)
    return go.Figure(go.Table(
        header=dict(values=["Client", "Montant", "Commandes", "Récence (jours)", "Segment"]),
        cells=dict(values=[top["user_id"], top["montant"].round(2), top["frequence"],
                           top["recence"], top["segment"]]),
    ))


# use_reloader=False évite que le fichier soit lancé 2 fois
app.run(debug=True, use_reloader=False)
