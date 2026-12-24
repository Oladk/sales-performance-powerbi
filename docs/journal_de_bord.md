# Journal de bord

Ce journal suit le projet dans l'ordre où il s'est déroulé : ce que j'ai cherché, ce que j'ai trouvé, les problèmes rencontrés et les décisions prises. Les fichiers cités sont dans le dépôt.

## Étape 0 : cadrer la mission (9 décembre 2026)

- Mission fictive : la direction commerciale d'un distributeur d'électronique veut un tableau de bord des ventes, des indicateurs définis une fois pour toutes, et une courte formation pour ses équipes.
- Le recueil des besoins est écrit comme un exercice, sans faux client : [recueil_des_besoins.md](recueil_des_besoins.md).
- Cinq questions de départ :
  1. Le chiffre d'affaires progresse-t-il ?
  2. Quels produits font la marge ?
  3. Quels pays et quels magasins sont en retard ?
  4. Quelle part de l'écart vient du taux de change ?
  5. Les délais de livraison se dégradent-ils ?
- Deux questions ont changé en cours de route (voir l'étape 4).

## Étape 1 : collecte (`scripts/01_telecharger.py`)

- Source : Contoso Data Generator V2 de SQLBI, version « Ready to use data », licence MIT. Contoso est l'entreprise fictive d'exemple de Microsoft. **Les données sont générées par un programme** : réalistes, mais pas réelles. Je le dis en première ligne du README.
- Taille retenue : environ 100 000 commandes. Assez pour que les analyses aient du sens, assez léger pour que le fichier Power BI s'ouvre vite.
- Le script télécharge l'archive (7z), vérifie son empreinte SHA-256 et l'extrait. Si le fichier publié change un jour, le script s'arrête au lieu de continuer avec d'autres données.
- Premier essai en échec : l'adresse du dépôt est `sql-bi`, et non `sqlbi`. Corrigé.
- Les fichiers bruts (66 Mo) ne sont pas dans le dépôt Git : le script les retrouve.

## Étape 2 : exploration brute (`notebooks/02_exploration_brute.ipynb`)

- 8 fichiers, lus **sans rien corriger** : 223 974 lignes de vente, 93 470 commandes, 104 990 clients, 2 517 produits, 74 magasins.
- La clé (commande, ligne) est unique. Les ventes vont du 18 mai 2016 au 31 décembre 2025.
- Cinq points relevés :

| # | Point | Décision |
|---|---|---|
| 1 | 2016 commence le 18 mai | Comparaisons annuelles à partir de 2017 |
| 2 | La boutique en ligne est un « magasin » du pays « Online », soit 42 % des lignes | Canal à part (en ligne ou magasin) ; pays pris chez le client |
| 3 | Montants en dollars, avec un taux de change par ligne | Recouper ces taux avec la table des taux du jour |
| 4 | La table des clients contient noms, adresses, dates de naissance, coordonnées GPS (fictifs) | Ne garder que pays, continent, genre et tranche d'âge |
| 5 | Le magasin de l'Utah a une date de fermeture (3 novembre 2019) mais pas de statut ; deux magasins s'appellent « Delaware » | Statut déduit de la date de fermeture ; numéro ajouté aux noms en double |

## Étape 3 : nettoyage et contrôles (`notebooks/03_nettoyage_controles.ipynb`)

- Chaque contrôle est écrit comme un test qui compte les lignes en défaut. Le bilan est dans `data/03_propre/bilan_controles.csv` : 18 contrôles.
- **Résultat : un seul défaut**, le statut manquant du magasin de l'Utah, corrigé. Tous les autres contrôles sont à zéro : pas de doublon, pas de clé orpheline, pas de livraison avant la commande, pas de vente après la fermeture d'un magasin, taux de change identiques à la table des taux.
- Je le dis tel quel : des données générées par un programme sont propres. Je n'ai pas inventé de problèmes pour remplir l'étape. Sur des données réelles, ces mêmes contrôles sont ceux que je lancerais en premier.
- Les vrais traitements portent sur les points de l'étape 2 : canal, pays du client, données personnelles retirées, année 2016 signalée, catégories traduites en français.
- Seuls les clients qui ont acheté au moins une fois sont gardés : 52 189 sur 104 990.
- Dernier contrôle : le chiffre d'affaires total est identique avant et après nettoyage.
- Sortie : six tables Parquet dans `data/03_propre/` (une table des faits, cinq dimensions), noms de colonnes en français.

## Étape 4 : modèle et réponses en SQL (`sql/`, `notebooks/04_analyse_sql.ipynb`)

- `sql/01_modele.sql` : un modèle en étoile en vues DuckDB, lues directement sur les fichiers Parquet.
- `sql/02_questions.sql` : une requête nommée par question. `sql/03_recoupements.sql` : les totaux de référence pour le tableau de bord.
- **Question 4 abandonnée.** Je voulais mesurer l'effet du taux de change sur l'écart. Mais l'exploration montre que les prix sont fixés en dollars : le chiffre d'affaires en dollars ne dépend pas du change. La question n'avait pas de sens sur ces données. Je l'ai remplacée par une décomposition de la baisse en effet volume et effet panier. Le change reste utile pour un autre besoin : afficher les montants dans la devise de chaque direction (page 4 du tableau de bord).
- **Question 3 intégrée à la question 2.** L'analyse par pays et par magasin sert à expliquer la baisse ; elle est traitée avec elle.
- Le fil des « pourquoi », chaque étape étant une requête :
  1. Le chiffre d'affaires culmine en 2023 (43,8 millions de dollars) et recule à 29,3 millions en 2025 : -33 %. Le taux de marge reste à 56 %.
  2. Pourquoi ? D'abord des articles vendus en moins (-8,1 millions), puis les prix (-3,4) et des produits moins chers (-3,1).
  3. Moins de commandes, pourquoi ? Moins de clients actifs (16 532 puis 13 834), pas des clients qui commandent moins souvent.
  4. Paniers plus petits, pourquoi ? Le nombre d'articles par commande ne bouge pas ; c'est le prix moyen de l'unité vendue qui baisse (302,7 puis 248,0 dollars).
  5. Ce prix baisse, pourquoi ? Le tarif change d'un coup le 3 juillet 2023, avec un taux par famille (ordinateurs -33 %, électroménager +11 %) ; le reste vient d'achats tournés vers des produits moins chers. Les remises, elles, restent à 5,9 %.
  6. Où ? Les États-Unis font 79 % de la baisse, sur le site (-6,0 millions) autant que dans les magasins (-5,4 millions). En 2025, l'Europe et l'Australie repartent déjà à la hausse.
  7. Je m'arrête là : le changement de tarif est un réglage du générateur de données : même jour et même taux pour toute une famille, et les coûts bougent avec les prix. Dans une vraie mission, c'est la question que je poserais à la direction commerciale.
- Figures : `figures/01_ca_par_annee.png` et `figures/02_delais_en_ligne.png`.

## Étape 5 : tableau de bord Power BI (`scripts/05_powerbi.py`, `powerbi/`)

- Le script écrit le projet Power BI au format texte (PBIP) : Power Query, modèle, mesures DAX, rôles de sécurité et mise en page des quatre pages. Je l'ai ensuite ouvert dans Power BI Desktop pour charger les données, vérifier chaque page et l'enregistrer en `.pbix`.
- Power Query lit les fichiers Parquet de l'étape 3 dans un dossier défini par un paramètre (`DossierDonnees`). Sur un autre poste, il suffit de changer ce paramètre puis d'actualiser.
- Mesures DAX : chiffre d'affaires, marge, panier, prix moyen de l'unité, évolution sur l'année précédente, cumul annuel, remises, délai de livraison, conversion dans la devise choisie au taux du jour. Classement ABC en colonne calculée. Détail dans [dictionnaire_kpi.md](dictionnaire_kpi.md).
- Sécurité : trois rôles (Direction Europe, Amérique du Nord, Australie) filtrent les clients par continent.
- **Erreurs relevées à l'ouverture et corrigées dans le script :**
  - un sous-titre automatique en anglais (« by pays ») s'affichait sous les graphiques sans sous-titre ;
  - le titre de la carte en devise affichait « d''affaires » (apostrophe doublée) ;
  - les courbes restaient dans la couleur par défaut ;
  - la dernière colonne du tableau des produits était coupée ;
  - pour que la page 2 se lise pays par pays, un clic filtre désormais les autres graphiques au lieu de les surligner.
- **Corrigé après une relecture critique (décembre 2026) :** la note envoyait interroger les magasins américains sans dire que le site y perd plus encore ; le changement de prix du 3 juillet 2023 était vu comme une baisse lente de 10 % ; une colonne masquée montrait la marge mondiale à toutes les directions ; les titres fixes devenaient faux sous un rôle. La page 2 montre maintenant les trois causes de l'écart et le canal, la page 1 les clients actifs par mois.
- **Recoupements avec le SQL**, faits dans Power BI Desktop :

| Chiffre | SQL | Power BI |
|---|---|---|
| Chiffre d'affaires 2025 | 29 277 490 $ (somme des continents, r2) | 29,3 M |
| Chiffre d'affaires 2025, rôle Direction Europe | 10 828 436 $ (r2) | 10,8 M |
| Chiffre d'affaires 2025 en euros | 27 254 835 € (r3) | 27,3 M |
| Produits de classe A, B, C | 637, 631, 1 180 (q3) | 637, 631, 1 180 |

## Étape 6 : documents et formation

- [Recueil des besoins](recueil_des_besoins.md), [dictionnaire des indicateurs](dictionnaire_kpi.md), [guide utilisateur](guide_utilisateur.md).
- Support de formation de 12 pages (`livrables/Formation_tableau_de_bord_ventes.pptx`), écrit par `scripts/06_support_formation.py` à partir des résultats SQL : aucun chiffre n'est saisi à la main. Il contient trois exercices ; leurs réponses sont dans les notes de l'animateur et sortent de `sql/03_recoupements.sql`.

## Ce que je ferais avec de vraies données

- Relancer les 18 contrôles à chaque actualisation et alerter si l'un d'eux n'est plus à zéro.
- Demander à la direction commerciale pourquoi les prix catalogue ont changé en juillet 2023, et suivre les clients américains perdus (qui sont-ils, vers quoi sont-ils partis).
- Publier le rapport dans le service Power BI, rattacher chaque directeur à son rôle et planifier l'actualisation.
