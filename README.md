> **Données générées.** Ce projet utilise Contoso Data Generator V2 (SQLBI, licence MIT) : des ventes réalistes, produites par un programme, d'une entreprise fictive. C'est une étude personnelle, menée comme une mission de conseil fictive.

# Tableau de bord des ventes d'un distributeur : de la donnée brute à la formation des utilisateurs

La direction commerciale d'un distributeur d'électronique (magasins en Amérique du Nord, en Europe et en Australie, et boutique en ligne) veut un tableau de bord commun, des indicateurs définis une fois pour toutes et une prise en main rapide pour ses directions régionales. Le projet couvre toute la chaîne : collecte, contrôles en Python, modèle et requêtes en SQL, tableau de bord Power BI, documentation et formation.

**Livrables :**
- [note d'une page](livrables/Note_ventes_Contoso.pdf), la version courte pour un décideur ; script : `scripts/07_note_une_page.py` ;
- [tableau de bord Power BI](powerbi/Pilotage_Ventes_Contoso.pbix) (4 pages, s'ouvre avec ses données) ;
- [support de formation PowerPoint](livrables/Formation_tableau_de_bord_ventes.pptx), aussi en [version PDF](livrables/Formation_tableau_de_bord_ventes.pdf) ;
- [recueil des besoins](docs/recueil_des_besoins.md) (exercice), [dictionnaire des indicateurs](docs/dictionnaire_kpi.md), [guide utilisateur](docs/guide_utilisateur.md) ;
- [journal de bord](docs/journal_de_bord.md).

![Tableau de bord Power BI, vue d'ensemble](powerbi/captures/page1_vue_ensemble.png)

## Ce que montre l'analyse

| Constat | Chiffre |
|---|---|
| Le chiffre d'affaires a culminé en 2023, puis reculé d'un tiers | 43,8 millions de dollars en 2023, 29,3 millions en 2025 (-33 %) ; 2023 est un sommet, 2025 reste 20 % au-dessus de 2022 |
| Plus de la moitié de la baisse vient d'articles vendus en moins | Volume -8,1 millions, prix -3,4, choix de produits moins chers -3,1 ; les clients actifs passent de 16 532 à 13 834 |
| Les prix ont changé d'un coup, le 3 juillet 2023 | Ordinateurs -33 %, téléphones -29 %, électroménager +11 %. C'est un réglage du programme qui fabrique les données, pas une décision d'entreprise |
| La baisse est d'abord américaine, sur le site comme en magasin | Les États-Unis font 79 % de la baisse : le site y perd 6,0 millions (-47 %) et les magasins 5,4 millions (-50 %) ; clients américains : 8 654 puis 5 843 ; en 2025, l'Europe (+5,8 %) et l'Australie (+6,6 %) repartent à la hausse |
| Un quart des produits fait 80 % de la marge | 637 produits en classe A ; 1 180 produits (48 %) ne font que 5 % de la marge |

**En une phrase.** Ce distributeur fictif perd un tiers de ses ventes entre 2023 et 2025 : aux États-Unis et au Royaume-Uni parce que les clients sont moins nombreux ; ailleurs, on vend à peu près autant ou plus d'articles, mais moins chers.

Chaque chiffre sort d'une requête du dossier `sql/` ; les résultats sont dans `data/04_resultats/`.

**In brief (English).** Contoso is fictional and its data are computer generated. Sales fell by a third from 2023 to 2025: fewer customers in the United States and the United Kingdom; elsewhere, about as many items or more, but at lower prices. The July 2023 price change is a setting of the data generator, not a business decision.

## Les étapes du projet

| Étape | Ce qui est fait | Fichier |
|---|---|---|
| 1. Collecte | Téléchargement des 8 tables Contoso (environ 100 000 commandes), empreinte SHA-256 vérifiée | `scripts/01_telecharger.py` |
| 2. Exploration brute | Lecture sans correction ; 5 points relevés (année 2016 incomplète, boutique en ligne rangée dans un faux pays, données personnelles, magasin fermé sans statut...) | `notebooks/02_exploration_brute.ipynb` |
| 3. Nettoyage et contrôles | 18 contrôles écrits comme des tests ; un défaut trouvé et corrigé ; 6 tables Parquet en sortie | `notebooks/03_nettoyage_controles.ipynb`, `data/03_propre/` |
| 4. Modèle et réponses en SQL | Modèle en étoile (DuckDB), une requête par question, totaux de référence pour le tableau de bord | `sql/`, `notebooks/04_analyse_sql.ipynb` |
| 5. Tableau de bord | Power Query paramétré, mesures DAX, 4 pages, devise au choix, sécurité par continent (RLS) ; chiffres recoupés avec le SQL | `scripts/05_powerbi.py`, `powerbi/` |
| 6. Documentation et formation | Recueil des besoins, dictionnaire des indicateurs, guide utilisateur, support de formation de 45 minutes avec exercices | `docs/`, `livrables/`, `scripts/06_support_formation.py` |

## Le tableau de bord

| Page | Contenu |
|---|---|
| [Vue d'ensemble](powerbi/captures/page1_vue_ensemble.png) | Cinq indicateurs 2025, chiffre d'affaires par année et par canal, prix moyen de l'unité vendue, clients actifs par mois |
| [D'où vient la baisse](powerbi/captures/page2_origine_baisse.png) | Écart 2025 sur 2023 : volume, prix, choix de produits ; puis par pays, par catégorie et par canal |
| [Produits (ABC)](powerbi/captures/page3_produits_abc.png) | Classement ABC sur la marge 2025 et liste des produits |
| [Devises et livraison](powerbi/captures/page4_devises_livraison.png) | Chiffre d'affaires dans la devise choisie (taux du jour), délai de livraison en ligne |

Trois rôles de sécurité filtrent les clients par continent (le classement ABC, lui, reste mondial) : [vue avec le rôle Direction Europe](powerbi/captures/securite_vue_direction_europe.png).

## Outils

- **Python** (pandas) pour la collecte, l'exploration et les contrôles.
- **SQL** (DuckDB, directement sur les fichiers Parquet) pour le modèle en étoile et les réponses aux questions.
- **Power BI** (Power Query, DAX, RLS) pour le tableau de bord.
- **PowerPoint** pour la formation.

## Ouvrir et refaire le projet

- **Tableau de bord.** `powerbi/Pilotage_Ventes_Contoso.pbix` contient ses données et s'ouvre directement dans Power BI Desktop. Le dossier `powerbi/Pilotage_Ventes_Contoso.pbip` en est la version texte, générée par `scripts/05_powerbi.py`. Pour actualiser sur un autre poste, changer le paramètre `DossierDonnees` (voir le [guide utilisateur](docs/guide_utilisateur.md)).
- **Tout refaire depuis les données brutes :**

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python scripts/01_telecharger.py
cd notebooks
jupyter nbconvert --to notebook --execute --inplace 02_exploration_brute.ipynb 03_nettoyage_controles.ipynb 04_analyse_sql.ipynb
cd ..
python scripts/05_powerbi.py
cd scripts/support && npm install && cd ../..
python scripts/06_support_formation.py
python scripts/07_note_une_page.py
```

## Limites

- **Données générées.** Elles sont propres : un seul défaut trouvé sur 18 contrôles. Les contrôles montrent la méthode ; sur des données réelles, ils trouveraient davantage.
- **Causes non observables.** Les données montrent que des clients américains partent, pas pourquoi. Le taux de marge stable (56 %) ne dit rien non plus : le programme change les prix et les coûts ensemble. Ces questions sont listées dans le [recueil des besoins](docs/recueil_des_besoins.md) comme questions à poser au client.
- **Année 2016 incomplète** (à partir du 18 mai) : exclue des comparaisons annuelles.

## Source et licence

- **Données :** SQLBI, [Contoso Data Generator V2](https://github.com/sql-bi/Contoso-Data-Generator-V2-Data), version « Ready to use data », licence MIT.
- **Code et documents :** licence MIT.

Ronald Oladé Dossou-Kohi, ingénieur statisticien économiste (ISE), décembre 2026.
