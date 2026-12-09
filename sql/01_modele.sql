-- Étape 4 : modèle en étoile sur les fichiers Parquet de l'étape 3 (DuckDB).
-- Une table des faits (une ligne par ligne de commande) et cinq dimensions.

CREATE OR REPLACE VIEW dim_calendrier AS SELECT * FROM 'data/03_propre/calendrier.parquet';
CREATE OR REPLACE VIEW dim_client     AS SELECT * FROM 'data/03_propre/clients.parquet';
CREATE OR REPLACE VIEW dim_produit    AS SELECT * FROM 'data/03_propre/produits.parquet';
CREATE OR REPLACE VIEW dim_magasin    AS SELECT * FROM 'data/03_propre/magasins.parquet';
CREATE OR REPLACE VIEW taux_change    AS SELECT * FROM 'data/03_propre/change.parquet';

CREATE OR REPLACE VIEW fait_ventes AS
SELECT
    v.*,
    v.ca_usd - v.cout_usd           AS marge_usd,
    v.ca_catalogue_usd - v.ca_usd   AS remise_usd
FROM 'data/03_propre/ventes.parquet' AS v;

-- Vue de travail : les faits avec les attributs dont les questions ont besoin.
CREATE OR REPLACE VIEW ventes_detail AS
SELECT
    f.*,
    c.annee, c.annee_complete,
    cl.pays AS pays_client, cl.continent,
    p.categorie, p.sous_categorie
FROM fait_ventes f
JOIN dim_calendrier c ON c.date = f.date_commande
JOIN dim_client cl    ON cl.client = f.client
JOIN dim_produit p    ON p.produit = f.produit;
