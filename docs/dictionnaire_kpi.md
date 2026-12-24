# Dictionnaire des indicateurs

Chaque indicateur a une définition, sa formule DAX telle qu'elle est dans le modèle Power BI, et la requête SQL qui permet de le vérifier. Les mesures sont rangées dans la table `Ventes`, par dossier.

Conventions :
- **Chiffre d'affaires** = quantité x prix net, c'est-à-dire après remise. En dollars américains.
- **Années complètes** : 2017 à 2025. L'année 2016 commence le 18 mai et n'est pas comparée.
- **Pays** : celui du client, pour toutes les ventes (y compris en ligne).

## 1. Chiffre d'affaires

| Mesure | Définition | DAX | Vérification SQL |
|---|---|---|---|
| CA (USD) | Somme du chiffre d'affaires net | `SUM(Ventes[ca_usd])` | `q1_ca_par_annee` |
| Commandes | Nombre de commandes distinctes | `DISTINCTCOUNT(Ventes[commande])` | `q1_ca_par_annee` |
| Clients actifs | Clients ayant passé au moins une commande | `DISTINCTCOUNT(Ventes[client])` | `q2h_clients_actifs` |
| Panier moyen (USD) | Chiffre d'affaires par commande | `DIVIDE([CA (USD)], [Commandes])` | `q2a_volume_et_panier` |
| Prix moyen par unité (USD) | Chiffre d'affaires par article vendu | `DIVIDE([CA (USD)], SUM(Ventes[quantite]))` | `q2e_composition_du_panier` |
| CA années complètes | Chiffre d'affaires, 2016 exclue | `CALCULATE([CA (USD)], Calendrier[annee_complete] = TRUE())` | `q1_ca_par_annee` |

**À ne pas confondre.** Une commande compte souvent plusieurs lignes (2,4 en moyenne) : le panier moyen n'est pas le prix d'une ligne. Le prix moyen par unité baisse si les prix baissent, mais aussi si l'on vend davantage de produits bon marché (voir `q2g_effet_prix_et_effet_mix`).

## 2. Comparaisons dans le temps

| Mesure | Définition | DAX |
|---|---|---|
| CA année précédente | Même période, un an plus tôt | `CALCULATE([CA (USD)], SAMEPERIODLASTYEAR(Calendrier[date]))` |
| Évolution du CA | Variation sur l'année précédente ; vide pour 2016 et 2017 | `VAR a = MAX(Calendrier[annee]) RETURN IF(a <= 2017, BLANK(), DIVIDE([CA (USD)] - [CA année précédente], [CA année précédente]))` |
| CA cumul annuel | Cumul depuis le 1er janvier | `TOTALYTD([CA (USD)], Calendrier[date])` |
| Écart 2025 sur 2023 | Écart entre le pic de 2023 et 2025 | `[CA 2025] - [CA 2023]` |
| Effet volume | Écart d'articles vendus x prix moyen 2023 | vérifié par `q2j_volume_prix_mix` |
| Effet prix | Changement de prix des mêmes produits, sur les quantités 2025 | vérifié par `q2j_volume_prix_mix` |
| Effet choix de produits | Le reste : achats tournés vers des produits moins chers ou plus chers | `[Écart 2025 sur 2023] - [Effet volume] - [Effet prix]` |
| Évolution 2025 sur 2024 | Variation de la dernière année | `DIVIDE([CA 2025] - [CA 2024], [CA 2024])` |

L'évolution est vide pour 2017 parce que 2016 est incomplète : une hausse calculée sur une demi-année serait trompeuse.

## 3. Marge et remises

| Mesure | Définition | DAX | Vérification SQL |
|---|---|---|---|
| Marge (USD) | Chiffre d'affaires moins coût | `SUM(Ventes[ca_usd]) - SUM(Ventes[cout_usd])` | `r1_totaux_generaux` |
| Taux de marge | Marge / chiffre d'affaires | `DIVIDE([Marge (USD)], [CA (USD)])` | `q1_ca_par_annee` |
| Part de la marge 2025 | Part d'un produit ou d'une classe dans la marge totale 2025 | `DIVIDE([Marge 2025 (USD)], CALCULATE([Marge 2025 (USD)], ALL(Produits)))` | `q3_abc` |
| Remises (USD) | Chiffre d'affaires au prix catalogue moins chiffre d'affaires net | `SUM(Ventes[ca_catalogue_usd]) - SUM(Ventes[ca_usd])` | `r1_totaux_generaux` |
| Taux de remise | Remises / chiffre d'affaires au prix catalogue | `DIVIDE([Remises (USD)], SUM(Ventes[ca_catalogue_usd]))` | `q4_remises` |

**Classe ABC** (colonne calculée de la table `Produits`). Les produits sont rangés du plus au moins rentable en 2025. Un produit est en classe A tant que la marge cumulée jusqu'à lui ne dépasse pas 80 % du total, en B jusqu'à 95 %, en C au-delà. Les produits sans vente en 2025 ont leur propre catégorie. En cas d'égalité de marge, le numéro de produit départage, pour que le classement soit stable. La classe est calculée sur le monde entier : elle est la même pour toutes les directions. La marge de chaque produit n'est pas gardée en colonne, car la sécurité par continent ne protège pas une colonne calculée.

```
Classe ABC =
VAR t = GROUPBY(
    SELECTCOLUMNS(FILTER(Ventes, YEAR(Ventes[date_commande]) = 2025), "p", Ventes[produit], "v", Ventes[ca_usd] - Ventes[cout_usd]),
    [p], "mp", SUMX(CURRENTGROUP(), [v]))
VAR code_produit = Produits[produit]
VAR x = MAXX(FILTER(t, [p] = code_produit), [mp])
VAR part_cumulee = DIVIDE(SUMX(FILTER(t, [mp] > x || ([mp] = x && [p] <= code_produit)), [mp]), SUMX(t, [mp]))
RETURN IF(ISBLANK(x), "Sans vente en 2025", IF(part_cumulee <= 0.8, "A", IF(part_cumulee <= 0.95, "B", "C")))
```

## 4. Livraison

| Mesure | Définition | DAX | Vérification SQL |
|---|---|---|---|
| Délai moyen en ligne (jours) | Jours entre la commande et la livraison, commandes en ligne seulement | `CALCULATE(AVERAGE(Ventes[delai_livraison_j]), Ventes[canal] = "En ligne")` | `q5_delais_en_ligne` |

En magasin, le client repart avec son produit : le délai y est toujours nul et fausserait la moyenne.

## 5. Devises

| Mesure | Définition | DAX | Vérification SQL |
|---|---|---|---|
| Devise affichée | Devise choisie dans le segment ; dollar si aucun choix | `SELECTEDVALUE(Devises[devise], "USD")` | |
| CA (devise choisie) | Chiffre d'affaires converti jour par jour, au taux du jour de la commande | voir ci-dessous | `r3_ca_2025_en_euros`, `r4_ca_2025_en_livres` |

```
CA (devise choisie) =
VAR dev = [Devise affichée]
RETURN SUMX(
    VALUES(Ventes[date_commande]),
    CALCULATE(SUM(Ventes[ca_usd])) * LOOKUPVALUE(Change[taux_usd_vers_devise], Change[date], Ventes[date_commande], Change[devise], dev)
)
```

La conversion se fait jour par jour, et non avec un taux moyen de l'année : c'est ce qui permet de retomber exactement sur le calcul SQL.

## 6. Sécurité par continent

| Rôle | Filtre |
|---|---|
| Direction Europe | `Clients[continent] == "Europe"` |
| Direction Amérique du Nord | `Clients[continent] == "Amérique du Nord"` |
| Direction Australie | `Clients[continent] == "Australie"` |

Le filtre porte sur le client, et suit la relation jusqu'aux ventes : une direction voit toutes les ventes faites à ses clients, en magasin comme en ligne.
