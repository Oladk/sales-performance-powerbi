# Note de recueil des besoins (exercice)

**Statut : exercice.** Il n'y a pas de client. Cette note montre comment je cadre une mission de tableau de bord avant de construire quoi que ce soit : ce que demande le métier, ce que je livre en réponse, et ce qui reste à décider. Les interlocuteurs sont des rôles, pas des personnes.

## Contexte

Un distributeur d'électronique (Contoso, entreprise fictive) vend en magasin en Amérique du Nord, en Europe et en Australie, et en ligne. Sa direction commerciale suit ses ventes dans des extractions Excel préparées à la main chaque mois. Elle veut un tableau de bord commun, des indicateurs définis une fois pour toutes, et une prise en main rapide pour ses directions régionales.

## Interlocuteurs (rôles)

| Rôle | Ce qu'il attend |
|---|---|
| Directeur commercial | Savoir si le chiffre d'affaires progresse, et sinon pourquoi |
| Directions régionales (Europe, Amérique du Nord, Australie) | Voir leurs ventes, dans leur devise, sans voir celles des autres |
| Responsable de l'offre produits | Savoir quels produits font la marge |
| Responsable logistique en ligne | Suivre les délais de livraison |
| Équipe data | Un modèle documenté, des chiffres vérifiables, une actualisation simple |

## Besoins exprimés et réponse apportée

| # | Besoin | Réponse dans le livrable |
|---|---|---|
| B1 | « Le chiffre d'affaires et la marge progressent-ils ? » | Page 1 du tableau de bord ; requête `q1_ca_par_annee` |
| B2 | « D'où vient l'écart : pays, magasins, produits ? » | Page 2 ; requêtes `q2a` à `q2l` (volume, prix et choix de produits, canal, pays, catégorie, magasins, prix et mix, clients, continents) |
| B3 | « Quels produits font la marge ? » | Page 3, classement ABC ; requête `q3_abc` |
| B4 | « Combien nous coûtent les remises ? » | Mesure « Taux de remise » ; requête `q4_remises` |
| B5 | « Les délais de livraison se dégradent-ils ? » | Page 4 ; requête `q5_delais_en_ligne` |
| B6 | « Chaque direction lit ses chiffres dans sa devise » | Page 4, choix de la devise, conversion au taux du jour |
| B7 | « Chaque direction ne voit que son continent » | Trois rôles de sécurité (RLS) sur le continent du client |
| B8 | « Tout le monde doit parler des mêmes chiffres » | [Dictionnaire des indicateurs](dictionnaire_kpi.md) |
| B9 | « Les équipes doivent être autonomes » | [Guide utilisateur](guide_utilisateur.md) et support de formation de 45 minutes |

## Besoin reformulé après l'exploration des données

Le besoin de départ comprenait : « Quelle part de l'écart vient du taux de change ? ». L'exploration a montré que les prix sont fixés en dollars : le chiffre d'affaires en dollars ne bouge pas avec le change. J'aurais reformulé le besoin avec le client en deux parties :
- expliquer l'écart par le volume et par le panier (B2) ;
- afficher les montants dans la devise de chaque direction (B6).

## Contraintes retenues

- **Données personnelles.** Les noms, adresses et dates de naissance des clients n'entrent pas dans le tableau de bord. Le client n'y garde que pays, continent, genre et tranche d'âge.
- **Pays.** Pour une vente en ligne, le magasin ne dit rien du pays : le pays est donc celui du client, pour toutes les ventes.
- **Années comparables.** 2016 commence le 18 mai : elle est exclue des comparaisons annuelles.
- **Montants.** En dollars à la source ; les autres devises sont des conversions au taux du jour de la commande.

## Hors périmètre

- Prévisions de ventes.
- Données de stock, de trafic en magasin ou de campagnes marketing (absentes des données).
- Publication dans le service Power BI et rattachement des personnes aux rôles : à faire avec l'équipe informatique du client.

## Critères d'acceptation

- Chaque total du tableau de bord retombe sur la requête SQL correspondante (vérifié : voir le [journal de bord](journal_de_bord.md), étape 5).
- Les contrôles qualité sont relançables et documentés.
- Un directeur régional formé sait répondre seul aux trois exercices du support de formation.

## Questions ouvertes pour le client

1. Pourquoi les prix catalogue ont-ils changé le 3 juillet 2023, le même jour pour tous les produits : concurrence, politique de prix, nouveau fournisseur ?
2. Quels clients américains sont partis depuis 2023, sur le site et en magasin, et vers quoi ?
3. Quel seuil de délai de livraison en ligne la direction juge-t-elle acceptable ?
4. Le classement ABC doit-il se faire sur la marge (choix actuel) ou sur le chiffre d'affaires ?
