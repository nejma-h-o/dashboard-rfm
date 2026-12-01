# Tableau de bord clients : segmentation RFM, clustering et recommandation

Une vue SQL calcule la segmentation RFM des clients, un pipeline Python la lit, applique des algorithmes marketing et écrit ses résultats dans MySQL puis un tableau de bord Dash les présente.

## La question métier

On veut un Dashboard à ouvrir chaque semaine pour savoir où concentrer notre action (sur quels clients, et avec quels produts) :

| Élément du tableau de bord                           | Problématique                                                    |
| ---------------------------------------------------- | ---------------------------------------------------------------- |
| La ligne des indicateurs                             | Combien de clients, quel chiffre d'affaires, quel panier moyen ? |
| Le tableau des meilleurs clients, avec filtre et tri | Qui traiter en priorité dans tel segment ?                       |
| Le CA par segment                                    | Quel segment pèse le plus dans le chiffre d'affaires ?           |
| Le nuage des groupes K-means                         | Les segments RFM correspondent-ils à de vrais comportements ?    |
| Les paires de produits                               | Quels produits proposer ensemble ?                               |

## Les données

Base publique `ecommerce` du dépôt [harryho/db-samples](https://github.com/harryho/db-samples) : données fictives adaptées de Northwind, 89 clients, 830 commandes, 2 155 lignes de commande, 77 produits, montants en dollars, commandes de 2006 à 2008.

Le schéma physique de la base (seulement les table sutilisées en cours):

![Schéma physique de la base ecommerce](docs/ecommerce_mpd.png)

## Structure du dépôt

```text
.
├── README.md
├── requirements.txt          les bibliothèques Python à installer
├── .env.example              le nom de la variable du .env, sans la valeur
├── .gitignore                ce qui ne part pas sur GitHub (.env, .venv)
├── src/
│   ├── config.py             lit le .env et crée la connexion à MySQL
│   ├── pipeline.py           lit la vue, applique les algorithmes, écrit clients_segments et paires_produits
│   └── dashboard.py          le tableau de bord Dash
└── docs/
    ├── *.png                 le schéma de la base et les captures du tableau de bord
    └── schema-ecommerce.dbml le schéma de la base en dbml pour dbdiagram.io
```

Pour que le prjet fonctionne :

1. la base `ecommerce` est chargée dans MySQL ;
2. la vue `rfm_clients` est créée;
3. `src/pipeline.py` lit cette vue, applique les algorithmes et écrit deux tables de résultats : `clients_segments` et `paires_produits` ;
4. `src/dashboard.py` relit ces deux tables et les affiche.

Le pipeline se lance une fois pour préparer les résultats. Le tableau de bord se lance ensuite autant de fois qu'on veut car il ne recalcule rien.

## Prérequis

- **MySQL 8.0**, serveur démarré, avec le mot de passe de l'utilisateur `root`.
- **Python 3.12 ou plus récent.** Vérifier dans un terminal avec `python --version` (sur Mac : `python3 --version`).
- **VS Code**, avec les extensions **Python** (Microsoft) et **Database Client** (Weijan Chen).
- **Git**, pour cloner le dépôt.

## Installation

### 1. Récupérer le projet

Dans VS Code : Ctrl+Shift+P, **« Git: Clone »**, coller l'adresse de ce dépôt, choisir un dossier, puis **« Ouvrir »**.

Ou dans un terminal :

```powershell
git clone <adresse de ce dépôt>
cd dashboard-rfm
```

Le dépôt est cloné dans le répertoire dans lequel on se trouve. Par exemple :

```powershell
cd C:\cours
git clone <adresse de ce dépôt>
```

crée le dossier `C:\cours\dashboard-rfm`, avec tout le projet dedans.

### 2. Charger la base `ecommerce` dans MySQL

Télécharger [ecommerce.sql](https://raw.githubusercontent.com/harryho/db-samples/master/mysql/ecommerce.sql) : clic droit sur le lien, « Enregistrer sous ». Le ranger dans un dossier au chemin simple, sans espace ni accent, par exemple `C:\cours`.

Puis, dans un terminal, depuis ce dossier :

```powershell
mysql -u root -p -e "source ecommerce.sql"
```

Taper le mot de passe MySQL quand il est demandé. Sous PowerShell, la forme `mysql -u root -p < ecommerce.sql` ne marche pas : le `<` y est réservé, d'où le `-e "source ..."`.

Le fichier crée lui-même la base. Il la supprime si elle existe déjà, puis la recrée. Pour vérifier, dans Database Client ou dans `mysql` :

```sql
USE ecommerce;
SELECT COUNT(*) FROM orders;   -- 830
```

### 3. Créer les vues

Récupérer le sql tapé ensemble disponible sur Discord, le coller dans un fichier `.sql` ouvert dans VS Code et l'exécuter avec Database Client, sur la connexion à MySQL.

Pour vérifier que la vue `rfm_clients` existe :

```sql
SELECT COUNT(*) FROM rfm_clients;   -- 89
```

### 4. Créer l'environnement Python

Dans VS Code : Ctrl+Shift+P, **« Python: Create Environment »**, **« Venv »**, choisir l'interpréteur Python, puis cocher `requirements.txt` pour instller les bilbliothèques en même temps. Un dossier `.venv` apparaît à la racine.

Ou dans le terminal de VS Code :

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Sur Mac : `python3 -m venv .venv`, puis `source .venv/bin/activate`, puis la même commande `pip3`.

### 5. Créer le fichier `.env`

Copier `.env.example` en `.env`, à la racine du projet, et y écrire son mot de passe MySQL :

```text
MYSQL_PASSWORD=votre_mot_de_passe
```

Le `.env` reste sur votre ordinateur, le `.gitignore` l'empêche de se retrouver sur GitHub.

### 6. Lancer le pipeline

Ouvrir `src/pipeline.py`, puis le triangle ▶ en haut à droite, **« Run Python File »**. Ou dans le terminal :

```powershell
python src/pipeline.py
```

Le terminal affiche les résultats de chaque partie et se termine par :

```text
Pipeline terminé, tables clients_segments et paires_produits écrites dans MySQL.
```

### 7. Lancer le tableau de bord

Ouvrir `src/dashboard.py` et le lancer de la même façon, ou :

```powershell
python src/dashboard.py
```

Le terminal affiche `Dash is running on http://127.0.0.1:8050/`, ouvrir cette adresse dans le navigateur. Le terminal reste occupé tant que le serveur tourne. Ctrl+C pour l'arrêter.

## Le tableau de bord

![Vue d'ensemble du tableau de bord](docs/dashboard-vue.png)

### Le callback

Le tableau des meilleurs clients est le seul élément qui bouge. Il est recalculé par un callback, la fonction `mettre_a_jour()` de `src/dashboard.py`.

Le schéma ci-dessous vient des outils de debug de Dash (bouton **Callbacks** en bas à droite de la page, visible avec `debug=True`). Les deux entrées, la liste déroulante `choix_segment` et les boutons `choix_tri`, alimentent le callback (la pastille verte). Sa sortie remplace la `figure` du composant `tableau_clients`.

![Schéma du callback](docs/callback-schema.png)

Au chargement de la page, Dash appelle le callback avec les valeurs par défaut, tous les segments triés par montant.

![Le tableau au chargement](docs/callback-avant.png)

Après avoir choisi le segment « A risque » et le tri par récence, le callback est rappelé et le tableau se redessine avec les 5 clients du segment, du plus récent au plus ancien.

![Le tableau après un changement de filtre et de tri](docs/callback-apres.png)

## Les algorithmes

- **Tri et recherche** : les 10 meilleurs clients (`sort_values`), un tri sur plusieurs colonnes, la fiche d'un client retrouvée par son identifiant.
- **Segmentation par règles** : le RFM, calculé en SQL dans la vue (`NTILE`), et une requête paramétrée qui sort la liste des clients à relancer.
- **Clustering** : K-means (scikit-learn) sur la récence, la fréquence et le montant, comparé aux segments RFM.
- **Recommandation** : l'analyse de panier. Une auto-jointure de `order_items` compte les paires de produits achetées dans la même commande, et la fonction `recommander()` propose les produits le plus souvent achetés avec un produit donné.
- **Graphe** : le degré de chaque produit, c'est-à-dire son nombre de liens forts avec d'autres produits.

## Quelques résultats

- 20 Champions font à eux seuls 602 608 $ de chiffre d'affaires, près de la moitié du total.
- 5 clients sont « A risque » : ils achetaient souvent mais n'ont rien commandé depuis longtemps. Le client 51 est en tête, avec 30 266 $.
- La paire la plus fréquente est Product VJZZH et Product XYZPE, achetés ensemble dans 8 commandes.
- Les produits PAFRH, XWOXC et RECZE sont les plus connectés : 4 liens forts chacun.

## Dépannage

| Message                                            | Cause                                          | Solution                                                               |
| -------------------------------------------------- | ---------------------------------------------- | ---------------------------------------------------------------------- |
| `MYSQL_PASSWORD introuvable`                       | ps de fichier `.env` ou mal nommé              | créer `.env` à la racine du projet (étape 5)                           |
| `Access denied for user 'root'`                    | mauvais mot de passe dans `.env`               | corriger la ligne `MYSQL_PASSWORD=`                                    |
| `Can't connect to MySQL server`                    | le serveur MySQL n'est pas démarré             | le démarrer (services Windows, ou réglages système sur Mac)            |
| `Table 'ecommerce.rfm_clients' doesn't exist`      | les vues nont pas été créées                   | exécuter le SQL tapé ensemble disponible sur Discord                   |
| `Table 'ecommerce.clients_segments' doesn't exist` | le pipeline n'a pas tourné                     | lancer `src/pipeline.py` avant dashboard.py                            |
| `ModuleNotFoundError`                              | bibliothèques absentes ou mauvais interpréteur | Ctrl+Shift+P, « Python: Select Interpreter », choisir celui du `.venv` |
