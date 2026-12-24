-- Étape 4 : une requête par question de la direction commerciale.
-- Montants en dollars américains. 2016 commence le 18 mai : elle n'entre dans aucune comparaison annuelle.

-- nom: q1_ca_par_annee
SELECT
    annee,
    COUNT(DISTINCT commande)                                    AS commandes,
    ROUND(SUM(ca_usd) / 1e6, 2)                                 AS ca_musd,
    ROUND(SUM(marge_usd) / 1e6, 2)                              AS marge_musd,
    ROUND(SUM(marge_usd) / SUM(ca_usd), 3)                      AS taux_marge,
    CASE WHEN annee >= 2018 THEN
        ROUND(SUM(ca_usd) / LAG(SUM(ca_usd)) OVER (ORDER BY annee) - 1, 3)
    END                                                         AS evolution_ca
FROM ventes_detail
GROUP BY annee
ORDER BY annee;

-- nom: q2a_volume_et_panier
-- La baisse de 2023 à 2025 se découpe en deux effets : moins de commandes, et des commandes plus petites.
WITH an AS (
    SELECT annee, COUNT(DISTINCT commande) AS commandes, SUM(ca_usd) AS ca,
           SUM(ca_usd) / COUNT(DISTINCT commande) AS panier
    FROM ventes_detail WHERE annee IN (2023, 2025) GROUP BY annee
), d AS (
    SELECT MAX(commandes) FILTER (annee = 2023) AS cmd_23, MAX(commandes) FILTER (annee = 2025) AS cmd_25,
           MAX(panier) FILTER (annee = 2023) AS panier_23, MAX(panier) FILTER (annee = 2025) AS panier_25,
           MAX(ca) FILTER (annee = 2023) AS ca_23, MAX(ca) FILTER (annee = 2025) AS ca_25
    FROM an
)
SELECT
    cmd_23, cmd_25, ROUND(panier_23) AS panier_23_usd, ROUND(panier_25) AS panier_25_usd,
    ROUND((ca_25 - ca_23) / 1e6, 2)                       AS ecart_ca_musd,
    ROUND((cmd_25 - cmd_23) * panier_23 / 1e6, 2)         AS effet_volume_musd,   -- moins de commandes, au panier de 2023
    ROUND((panier_25 - panier_23) * cmd_25 / 1e6, 2)      AS effet_panier_musd    -- panier plus petit, sur les commandes de 2025
FROM d;

-- nom: q2b_par_canal
SELECT
    annee, canal,
    COUNT(DISTINCT commande)                               AS commandes,
    ROUND(SUM(ca_usd) / COUNT(DISTINCT commande))          AS panier_usd,
    ROUND(SUM(ca_usd) / 1e6, 2)                            AS ca_musd
FROM ventes_detail
WHERE annee >= 2022
GROUP BY annee, canal
ORDER BY canal, annee;

-- nom: q2c_par_pays
WITH p AS (
    SELECT pays_client,
           SUM(ca_usd) FILTER (annee = 2023) AS ca_23,
           SUM(ca_usd) FILTER (annee = 2025) AS ca_25
    FROM ventes_detail GROUP BY pays_client
)
SELECT
    pays_client,
    ROUND(ca_23 / 1e6, 2)                                       AS ca_2023_musd,
    ROUND(ca_25 / 1e6, 2)                                       AS ca_2025_musd,
    ROUND(ca_25 / ca_23 - 1, 3)                                 AS evolution,
    ROUND((ca_25 - ca_23) / SUM(ca_25 - ca_23) OVER (), 3)      AS part_de_la_baisse
FROM p
ORDER BY ca_25 - ca_23;

-- nom: q2d_par_categorie
WITH c AS (
    SELECT categorie,
           SUM(ca_usd) FILTER (annee = 2023) AS ca_23,
           SUM(ca_usd) FILTER (annee = 2025) AS ca_25
    FROM ventes_detail GROUP BY categorie
)
SELECT
    categorie,
    ROUND(ca_23 / 1e6, 2)                                       AS ca_2023_musd,
    ROUND(ca_25 / 1e6, 2)                                       AS ca_2025_musd,
    ROUND(ca_25 / ca_23 - 1, 3)                                 AS evolution,
    ROUND((ca_25 - ca_23) / SUM(ca_25 - ca_23) OVER (), 3)      AS part_de_la_baisse
FROM c
ORDER BY ca_25 - ca_23;

-- nom: q2e_composition_du_panier
-- Le panier = lignes par commande x quantité par ligne x prix moyen de l'unité vendue.
SELECT
    annee,
    ROUND(COUNT(*) / COUNT(DISTINCT commande), 2)     AS lignes_par_commande,
    ROUND(SUM(quantite) / COUNT(*), 2)                AS quantite_par_ligne,
    ROUND(SUM(ca_usd) / SUM(quantite), 1)             AS prix_moyen_unite_usd,
    ROUND(SUM(ca_usd) FILTER (categorie = 'Ordinateurs') / SUM(ca_usd), 3) AS part_ordinateurs
FROM ventes_detail
WHERE annee >= 2021
GROUP BY annee
ORDER BY annee;

-- nom: q2f_magasins_etats_unis
-- Évolution 2023-2025 de chaque magasin américain ouvert sur les deux années.
SELECT m.nom AS magasin,
       ROUND(SUM(ca_usd) FILTER (annee = 2023) / 1e6, 3) AS ca_2023_musd,
       ROUND(SUM(ca_usd) FILTER (annee = 2025) / 1e6, 3) AS ca_2025_musd,
       ROUND(SUM(ca_usd) FILTER (annee = 2025) / SUM(ca_usd) FILTER (annee = 2023) - 1, 3) AS evolution
FROM ventes_detail v JOIN dim_magasin m USING (magasin)
WHERE m.pays = 'États-Unis'
GROUP BY m.nom
HAVING SUM(ca_usd) FILTER (annee = 2023) > 0 AND SUM(ca_usd) FILTER (annee = 2025) > 0
ORDER BY evolution, magasin;

-- nom: q2g_effet_prix_et_effet_mix
-- Le prix moyen de l'unité vendue baisse de 2023 à 2025. Deux causes possibles :
-- les mêmes produits coûtent moins cher (effet prix), ou les clients achètent des produits moins chers (effet mix).
-- Effet prix : variation du prix des mêmes produits, pondérée par les quantités 2025 (indice de Laspeyres inversé).
WITH par_produit AS (
    SELECT produit, annee,
           SUM(quantite) AS qte, SUM(ca_usd) AS ca, SUM(ca_catalogue_usd) AS ca_catalogue
    FROM ventes_detail
    WHERE annee IN (2023, 2025)
    GROUP BY produit, annee
),
deux_annees AS (
    SELECT a.produit,
           a.ca / a.qte AS prix_23, b.ca / b.qte AS prix_25,
           a.ca_catalogue / a.qte AS catalogue_23, b.ca_catalogue / b.qte AS catalogue_25,
           b.qte AS qte_25
    FROM par_produit a JOIN par_produit b ON a.produit = b.produit AND a.annee = 2023 AND b.annee = 2025
),
moyennes AS (
    SELECT SUM(ca_usd) FILTER (annee = 2023) / SUM(quantite) FILTER (annee = 2023) AS prix_moyen_23,
           SUM(ca_usd) FILTER (annee = 2025) / SUM(quantite) FILTER (annee = 2025) AS prix_moyen_25
    FROM ventes_detail
)
SELECT
    ROUND(m.prix_moyen_25 / m.prix_moyen_23 - 1, 4)                                       AS variation_prix_moyen,
    ROUND(SUM(prix_25 * qte_25) / SUM(prix_23 * qte_25) - 1, 4)                           AS effet_prix,
    ROUND(SUM(catalogue_25 * qte_25) / SUM(catalogue_23 * qte_25) - 1, 4)                 AS dont_prix_catalogue,
    ROUND((m.prix_moyen_25 / m.prix_moyen_23) / (SUM(prix_25 * qte_25) / SUM(prix_23 * qte_25)) - 1, 4) AS effet_mix,
    COUNT(*)                                                                               AS produits_vendus_les_deux_annees
FROM deux_annees, moyennes m
GROUP BY m.prix_moyen_23, m.prix_moyen_25;

-- nom: q2h_clients_actifs
SELECT annee,
       COUNT(DISTINCT client)                                   AS clients_actifs,
       ROUND(COUNT(DISTINCT commande) / COUNT(DISTINCT client), 2) AS commandes_par_client
FROM ventes_detail
WHERE annee >= 2021
GROUP BY annee
ORDER BY annee;

-- nom: q2i_continents_2025
-- La baisse de 2025 est-elle générale ? Évolution 2025 sur 2024 par continent du client.
SELECT continent,
       ROUND(SUM(ca_usd) FILTER (annee = 2024) / 1e6, 2) AS ca_2024_musd,
       ROUND(SUM(ca_usd) FILTER (annee = 2025) / 1e6, 2) AS ca_2025_musd,
       ROUND(SUM(ca_usd) FILTER (annee = 2025) / SUM(ca_usd) FILTER (annee = 2024) - 1, 3) AS evolution
FROM ventes_detail
GROUP BY continent
ORDER BY evolution, magasin;

-- nom: q2j_volume_prix_mix
-- L'écart de 2023 à 2025 en trois effets, pour l'ensemble, les États-Unis et les autres pays.
-- Volume : écart d'unités x prix moyen 2023. Prix : mêmes produits, unités 2025. Choix de produits : le reste.
WITH base AS (
    SELECT 'Ensemble' AS zone, * FROM ventes_detail WHERE annee IN (2023, 2025)
    UNION ALL
    SELECT CASE WHEN pays_client = 'États-Unis' THEN 'États-Unis' ELSE 'Autres pays' END AS zone, *
    FROM ventes_detail WHERE annee IN (2023, 2025)
),
par_produit AS (
    SELECT zone, produit,
           COALESCE(SUM(ca_usd) FILTER (annee = 2023), 0)   AS ca_23, COALESCE(SUM(ca_usd) FILTER (annee = 2025), 0)   AS ca_25,
           COALESCE(SUM(quantite) FILTER (annee = 2023), 0) AS q_23,  COALESCE(SUM(quantite) FILTER (annee = 2025), 0) AS q_25
    FROM base GROUP BY zone, produit
),
effets AS (
    SELECT zone, SUM(q_23) AS unites_2023, SUM(q_25) AS unites_2025,
           SUM(ca_25) - SUM(ca_23)                                                   AS ecart,
           (SUM(q_25) - SUM(q_23)) * SUM(ca_23) / SUM(q_23)                          AS volume,
           SUM(CASE WHEN q_23 > 0 AND q_25 > 0 THEN ca_25 - q_25 * ca_23 / q_23 END) AS prix
    FROM par_produit GROUP BY zone
)
SELECT zone, unites_2023, unites_2025,
       ROUND(ecart / 1e6, 2)                   AS ecart_musd,
       ROUND(volume / 1e6, 2)                  AS effet_volume_musd,
       ROUND(prix / 1e6, 2)                    AS effet_prix_musd,
       ROUND((ecart - volume - prix) / 1e6, 2) AS effet_choix_produits_musd
FROM effets
ORDER BY zone = 'Ensemble' DESC, ecart;

-- nom: q2k_etats_unis_par_canal
-- La baisse américaine, sur le site et en magasin.
SELECT COALESCE(canal, 'Tous canaux')                                                       AS canal,
       ROUND(SUM(ca_usd) FILTER (annee = 2023) / 1e6, 2)                                    AS ca_2023_musd,
       ROUND(SUM(ca_usd) FILTER (annee = 2025) / 1e6, 2)                                    AS ca_2025_musd,
       ROUND(SUM(ca_usd) FILTER (annee = 2025) / SUM(ca_usd) FILTER (annee = 2023) - 1, 3)  AS evolution,
       COUNT(DISTINCT client) FILTER (annee = 2023)                                         AS clients_2023,
       COUNT(DISTINCT client) FILTER (annee = 2025)                                         AS clients_2025
FROM ventes_detail
WHERE pays_client = 'États-Unis'
GROUP BY ROLLUP (canal)
ORDER BY canal NULLS LAST;

-- nom: q2l_changement_de_tarif
-- Prix catalogue des mêmes produits, avant et après le 3 juillet 2023 (ventes des six mois de chaque côté).
WITH p AS (
    SELECT categorie, produit,
           AVG(ca_catalogue_usd / quantite) FILTER (date_commande BETWEEN DATE '2023-01-03' AND DATE '2023-07-02') AS avant,
           AVG(ca_catalogue_usd / quantite) FILTER (date_commande BETWEEN DATE '2023-07-03' AND DATE '2024-01-02') AS apres
    FROM ventes_detail GROUP BY categorie, produit
)
SELECT categorie, COUNT(*) AS produits_compares,
       ROUND(MEDIAN(apres / avant) - 1, 3) AS variation_mediane,
       ROUND(MIN(apres / avant) - 1, 3)    AS variation_min,
       ROUND(MAX(apres / avant) - 1, 3)    AS variation_max
FROM p
WHERE avant IS NOT NULL AND apres IS NOT NULL
GROUP BY categorie
ORDER BY variation_mediane;

-- nom: q3_abc
-- Classement ABC sur la marge 2025 : A = produits qui font les 80 premiers pourcents de la marge, B = 80 à 95 %, C = le reste.
WITH p AS (
    SELECT produit, SUM(marge_usd) AS marge
    FROM ventes_detail WHERE annee = 2025 GROUP BY produit
), cumul AS (
    SELECT produit, marge,
           SUM(marge) OVER (ORDER BY marge DESC, produit) / SUM(marge) OVER () AS part_cumulee
    FROM p
)
SELECT
    CASE WHEN part_cumulee <= 0.80 THEN 'A' WHEN part_cumulee <= 0.95 THEN 'B' ELSE 'C' END AS classe,
    COUNT(*)                                            AS produits,
    ROUND(COUNT(*) / SUM(COUNT(*)) OVER (), 3)          AS part_produits,
    ROUND(SUM(marge) / 1e6, 2)                          AS marge_musd,
    ROUND(SUM(marge) / SUM(SUM(marge)) OVER (), 3)      AS part_marge
FROM cumul
GROUP BY classe
ORDER BY classe;

-- nom: q4_remises
SELECT
    annee,
    ROUND(SUM(remise_usd) / 1e6, 2)                     AS remises_musd,
    ROUND(SUM(remise_usd) / SUM(ca_catalogue_usd), 4)   AS taux_remise,
    ROUND(AVG(CASE WHEN remise_usd > 0 THEN 1 ELSE 0 END), 3) AS part_lignes_remisees
FROM ventes_detail
GROUP BY annee
ORDER BY annee;

-- nom: q5_delais_en_ligne
-- En magasin, le client repart avec le produit : le délai est toujours de 0 jour. Seule la vente en ligne est suivie.
SELECT
    annee,
    COUNT(DISTINCT commande)                                         AS commandes_en_ligne,
    ROUND(AVG(delai_livraison_j), 2)                                 AS delai_moyen_j,
    ROUND(AVG(CASE WHEN delai_livraison_j > 5 THEN 1 ELSE 0 END), 3) AS part_plus_de_5_jours
FROM ventes_detail
WHERE canal = 'En ligne'
GROUP BY annee
ORDER BY annee;
