# Guide utilisateur du tableau de bord des ventes

Ce guide s'adresse aux personnes qui lisent le tableau de bord, pas à celles qui le construisent. Il se lit en dix minutes.

## Ouvrir le tableau de bord

- Installer **Power BI Desktop** (gratuit, depuis le Microsoft Store). Aucun compte n'est nécessaire pour ouvrir le fichier.
- Ouvrir `powerbi/Pilotage_Ventes_Contoso.pbix`. Le fichier contient ses données : il s'ouvre plein, sans autre fichier.
- Les pages sont en bas de l'écran. Les volets de droite (Filtres, Visualisations, Données) peuvent être repliés avec les doubles flèches pour agrandir le rapport.

## Les quatre pages

| Page | La question à laquelle elle répond |
|---|---|
| Vue d'ensemble | Où en sont les ventes cette année, et depuis 2017 ? |
| D'où vient la baisse | L'écart entre 2023 et 2025 vient-il des quantités, des prix ou du choix de produits ? De quels pays, catégories et canaux ? |
| Produits (ABC) | Quels produits font la marge, et lesquels revoir ? |
| Devises et livraison | Combien vend-on dans ma devise ? Les commandes en ligne arrivent-elles vite ? |

Les titres ne donnent pas de chiffre, car chaque direction voit les siens. Une ligne de source est en bas de chaque page.

## Filtrer d'un clic

- Cliquer sur une barre, un pays, une catégorie ou une classe filtre les autres graphiques de la page.
- Les cartes « 2025 » et « écart » gardent leurs années, même si vous cliquez sur une autre année.
- Cliquer à nouveau au même endroit, ou dans un espace vide du graphique, annule le filtre.
- Pour sélectionner plusieurs éléments : maintenir la touche Ctrl en cliquant.

## Choisir sa devise (page 4)

- Cocher une devise dans « Devise d'affichage ». La carte et les barres se convertissent.
- La conversion se fait au taux du jour de chaque commande, comme le ferait la comptabilité.
- Sans choix, les montants restent en dollars américains, la devise des données d'origine.

## Ne voir que son continent

- Le fichier contient trois rôles : Direction Europe, Direction Amérique du Nord, Direction Australie.
- Une fois le rapport publié, chaque directeur est rattaché à son rôle et ne voit que les ventes faites aux clients de son continent. Le classement ABC, lui, est calculé sur le monde entier.
- Pour voir le rapport comme une direction : onglet Modélisation, puis « Afficher en tant que », puis choisir le rôle. « Arrêter l'affichage » revient à la vue complète.

## Mettre les données à jour

1. Placer les nouveaux fichiers Parquet (produits par `notebooks/03_nettoyage_controles.ipynb`) dans un dossier.
2. Accueil, puis Transformer les données, puis Modifier les paramètres : indiquer ce dossier dans `DossierDonnees` (le chemin se termine par une barre oblique inverse `\`).
3. Cliquer sur Actualiser.

## Un chiffre vous paraît faux

1. Noter la page, les filtres actifs (y compris la devise) et la valeur affichée.
2. Vérifier la définition dans le [dictionnaire des indicateurs](dictionnaire_kpi.md) : beaucoup d'écarts viennent d'une définition différente (chiffre d'affaires avant ou après remise, année 2016 incluse ou non).
3. Si l'écart persiste, l'envoyer à l'équipe data avec ces informations. Chaque total a une requête SQL de référence dans le dossier `sql/`.

## Limites à garder en tête

- Les données sont générées par un programme (Contoso, SQLBI). Elles servent à montrer la méthode, pas à décrire une entreprise réelle.
- L'année 2016 commence le 18 mai : elle n'apparaît pas dans les comparaisons annuelles.
- Pour une vente en ligne, le pays est celui du client.
