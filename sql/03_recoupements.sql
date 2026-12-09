-- Étape 4 : chiffres de contrôle. Les cartes et tableaux du rapport Power BI doivent retomber exactement dessus.

-- nom: r1_totaux_generaux
SELECT
    COUNT(*)                         AS lignes,
    COUNT(DISTINCT commande)         AS commandes,
    ROUND(SUM(ca_usd), 2)            AS ca_usd,
    ROUND(SUM(marge_usd), 2)         AS marge_usd,
    ROUND(SUM(remise_usd), 2)        AS remises_usd
FROM fait_ventes;

-- nom: r2_ca_2025_par_continent
SELECT cl.continent, ROUND(SUM(f.ca_usd), 2) AS ca_2025_usd
FROM fait_ventes f JOIN dim_client cl ON cl.client = f.client
WHERE YEAR(f.date_commande) = 2025
GROUP BY cl.continent ORDER BY cl.continent;

-- nom: r3_ca_2025_en_euros
-- Conversion au taux du jour de chaque commande : même calcul que la mesure DAX « CA (devise choisie) ».
SELECT ROUND(SUM(f.ca_usd * t.taux_usd_vers_devise), 2) AS ca_2025_eur
FROM fait_ventes f
JOIN taux_change t ON t.date = f.date_commande AND t.devise = 'EUR'
WHERE YEAR(f.date_commande) = 2025;

-- nom: r4_ca_2025_en_livres
-- Réponse de l'exercice 1 du support de formation.
SELECT ROUND(SUM(f.ca_usd * t.taux_usd_vers_devise), 2) AS ca_2025_gbp
FROM fait_ventes f
JOIN taux_change t ON t.date = f.date_commande AND t.devise = 'GBP'
WHERE YEAR(f.date_commande) = 2025;

-- nom: r5_baisse_royaume_uni_par_categorie
-- Réponse de l'exercice 2 du support de formation.
SELECT p.categorie,
       ROUND((SUM(f.ca_usd) FILTER (YEAR(f.date_commande) = 2025) - SUM(f.ca_usd) FILTER (YEAR(f.date_commande) = 2023)) / 1e6, 2) AS ecart_2025_sur_2023_musd
FROM fait_ventes f
JOIN dim_client cl ON cl.client = f.client
JOIN dim_produit p ON p.produit = f.produit
WHERE cl.pays = 'Royaume-Uni'
GROUP BY p.categorie
ORDER BY ecart_2025_sur_2023_musd;

