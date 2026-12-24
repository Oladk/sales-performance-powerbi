"""Étape 6 : écrit le contenu du support de formation (JSON) à partir des résultats SQL, puis construit le .pptx.

Aucun chiffre n'est saisi à la main : tout vient de data/04_resultats/ (sortie du notebook 04)
et de data/03_propre/bilan_controles.csv (sortie du notebook 03).
Prérequis : Node.js et `npm install` dans scripts/support/.
"""
import json
import subprocess
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
R = RACINE / "data" / "04_resultats"


def lire(nom):
    return pd.read_csv(R / f"{nom}.csv")


q1 = lire("q1_ca_par_annee").set_index("annee")
q2c = lire("q2c_par_pays").set_index("pays_client")
q2e = lire("q2e_composition_du_panier").set_index("annee")
q2g = lire("q2g_effet_prix_et_effet_mix").iloc[0]
q2i = lire("q2i_continents_2025").set_index("continent")
q3 = lire("q3_abc").set_index("classe")
r2 = lire("r2_ca_2025_par_continent").set_index("continent")
r4 = lire("r4_ca_2025_en_livres").iloc[0]
r5 = lire("r5_baisse_royaume_uni_par_categorie")
controles = pd.read_csv(RACINE / "data" / "03_propre" / "bilan_controles.csv")


def pct(x, d=0, signe=False):
    s = f"{x * 100:+.{d}f}" if signe else f"{x * 100:.{d}f}"
    return s.replace(".", ",") + " %"


def num(x, d=1):
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


pic = q1.ca_musd.idxmax()
baisse_2_ans = q1.loc[2025, "ca_musd"] / q1.loc[pic, "ca_musd"] - 1
var_prix = q2e.loc[2025, "prix_moyen_unite_usd"] / q2e.loc[2023, "prix_moyen_unite_usd"] - 1
uk = r5.iloc[0]
c = q3.loc["C"]

SRC = "Source : Contoso Data Generator V2 (SQLBI, licence MIT), données générées ; calculs de l'auteur."
spec = {
    "meta": {"title": "Tableau de bord des ventes : prise en main", "author": "Ronald Oladé Dossou-Kohi",
             "footer": "Pilotage des ventes Contoso | support de formation | données générées | décembre 2026"},
    "slides": [
        {"type": "title",
         "title": "Tableau de bord des ventes : prise en main",
         "subtitle": "Support de formation pour la direction commerciale et les directions régionales (séance de 45 minutes)",
         "note": "Étude personnelle, mission fictive sur données générées (Contoso Data Generator V2, SQLBI). Ronald Oladé Dossou-Kohi, décembre 2026."},
        {"type": "twocol", "title": "Objectif de la séance : que chacun trouve seul la réponse à ses questions",
         "left": {"heading": "À la fin de la séance, vous saurez", "bullets": [
             "Lire les quatre pages et leurs indicateurs",
             "Filtrer en cliquant sur une barre : année, pays, catégorie ou canal",
             "Afficher les montants dans votre devise",
             "Dire d'où vient un chiffre, et quoi faire s'il paraît faux"]},
         "right": {"heading": "Déroulé (45 minutes)", "bullets": [
             "Les chiffres à connaître (5 minutes)",
             "Visite guidée des quatre pages (20 minutes)",
             "Trois exercices sur le tableau de bord (15 minutes)",
             "Questions et limites (5 minutes)"]},
         "notes": "Chaque participant a le fichier .pbix ouvert dans Power BI Desktop, ou le rapport publié dans le service Power BI."},
        {"type": "stats", "title": "Quatre chiffres à connaître avant d'ouvrir le tableau de bord",
         "stats": [
             {"value": num(q1.loc[2025, "ca_musd"]) + " M$", "label": f"de chiffre d'affaires en 2025, {pct(baisse_2_ans, 0, True)} depuis le pic de {pic} ({num(q1.loc[pic, 'ca_musd'])} M$)", "tone": "focus"},
             {"value": pct(q2c.loc["États-Unis", "part_de_la_baisse"]), "label": "de cette baisse vient des clients américains", "tone": "focus"},
             {"value": pct(var_prix, 0, True), "label": f"pour le prix moyen de l'unité vendue ({num(q2e.loc[2023, 'prix_moyen_unite_usd'])} $ en 2023, {num(q2e.loc[2025, 'prix_moyen_unite_usd'])} $ en 2025)", "tone": "nuit"},
             {"value": pct(q1.loc[2025, "taux_marge"]), "label": "de taux de marge en 2025 : stable, car le programme qui fabrique les données change prix et coûts ensemble", "tone": "nuit"},
         ],
         "takeaway": "Le tableau de bord sert d'abord à suivre cette baisse : où elle se produit, sur quels produits, et si elle s'arrête. "
                     f"En 2025, l'Europe ({pct(q2i.loc['Europe', 'evolution'], 1, True)}) et l'Australie ({pct(q2i.loc['Australie', 'evolution'], 1, True)}) repartent déjà à la hausse.",
         "notes": "Tous les chiffres viennent des requêtes SQL du dépôt (dossier data/04_resultats) et retombent sur ceux du tableau de bord."},
        {"type": "process", "title": "Chaque chiffre suit le même chemin, de la vente au tableau de bord",
         "steps": [
             {"h": "Données", "t": "8 tables publiques Contoso (ventes, clients, produits, magasins, taux de change), téléchargées avec une empreinte vérifiée."},
             {"h": "Contrôles", "t": f"{len(controles)} contrôles en Python : doublons, clés, dates, montants. Un seul défaut trouvé et corrigé."},
             {"h": "Modèle SQL", "t": "Un modèle en étoile et une requête par question. Les totaux servent de référence au tableau de bord."},
             {"h": "Power BI", "t": "Mesures DAX, quatre pages, une devise au choix et une vue par continent."},
             {"h": "Vous", "t": "Lecture, questions, et signalement de tout chiffre qui vous paraît faux."}],
         "source": "Le détail de chaque étape est dans le journal de bord du projet."},
        {"type": "image", "title": "Page 1 : la vue d'ensemble répond à « où en est-on ? »",
         "image": "../../powerbi/captures/page1_vue_ensemble.png", "alt": "Page Vue d'ensemble du tableau de bord",
         "heading": "Comment la lire", "bullets": [
             "Les cinq cartes du haut donnent l'année 2025.",
             "Les barres : chiffre d'affaires par année, en ligne (bleu nuit) et en magasin (gris).",
             "Les courbes : prix moyen de l'unité vendue, et clients actifs par mois.",
             "Cliquer sur une barre filtre toute la page ; cliquer à nouveau annule le filtre."],
         "source": "2016 n'apparaît pas : les ventes commencent le 18 mai 2016, l'année n'est pas comparable."},
        {"type": "image", "title": "Page 2 : « d'où vient la baisse ? » se lit en deux temps",
         "image": "../../powerbi/captures/page2_origine_baisse.png", "alt": "Page D'où vient la baisse",
         "heading": "Comment la lire", "bullets": [
             "En haut, l'écart total entre 2025 et 2023, puis ses trois causes : articles vendus, prix, choix de produits.",
             "En bas, le même écart par pays du client, par catégorie et par canal.",
             "Cliquer sur un pays recalcule toute la page pour ce seul pays."],
         "source": "Pour une vente en ligne, le pays est celui du client : le « magasin » en ligne n'a pas de pays."},
        {"type": "image", "title": "Page 3 : le classement ABC dit où concentrer le stock et la mise en avant",
         "image": "../../powerbi/captures/page3_produits_abc.png", "alt": "Page Produits ABC",
         "heading": "Comment la lire", "bullets": [
             f"A : {num(q3.loc['A', 'produits'], 0)} produits font {pct(q3.loc['A', 'part_marge'])} de la marge 2025. Ils ne doivent jamais manquer.",
             f"B : {num(q3.loc['B', 'produits'], 0)} produits, {pct(q3.loc['B', 'part_marge'])} de la marge.",
             f"C : {num(c.produits, 0)} produits, {pct(c.part_marge)} de la marge. Ils sont à revoir.",
             "Cliquer sur une classe filtre la liste de droite."],
         "source": "Classement calculé sur la marge 2025 du monde entier, du produit le plus rentable au moins rentable. Il ne change pas selon la direction."},
        {"type": "image", "title": "Page 4 : chaque direction lit les ventes dans sa devise",
         "image": "../../powerbi/captures/page4_devises_livraison.png", "alt": "Page Devises et livraison",
         "heading": "Comment la lire", "bullets": [
             "Choisir une devise à gauche : la carte et les barres se convertissent.",
             "Conversion au taux du jour de chaque commande, pas à un taux moyen.",
             "Sans choix, les montants restent en dollars.",
             "En bas : délai moyen de livraison des commandes en ligne."],
         "source": "Taux de change quotidiens fournis avec les données Contoso (dollar, euro, livre, dollars canadien et australien)."},
        {"type": "image", "title": "Chaque direction régionale ne voit que les clients de son continent",
         "image": "../../powerbi/captures/securite_vue_direction_europe.png", "ratio": 2.7, "alt": "Vue du tableau de bord avec le rôle Direction Europe",
         "heading": "Ce qu'il faut savoir", "bullets": [
             "Trois rôles : Direction Europe, Direction Amérique du Nord, Direction Australie.",
             f"Avec le rôle Europe, le chiffre d'affaires 2025 affiché est {num(r2.loc['Europe', 'ca_2025_usd'] / 1e6)} M$.",
             "Les personnes sont rattachées aux rôles au moment de la publication.",
             "Pour tester : Modélisation, puis « Afficher en tant que »."],
         "source": "La vue ci-contre est celle du rôle Direction Europe, d'où le bandeau en haut."},
        {"type": "table", "title": "Sept indicateurs, une définition commune",
         "header": ["Indicateur", "Définition", "À ne pas confondre"],
         "colW": [2.0, 3.6, 3.4], "fontSize": 10,
         "rows": [
             ["Chiffre d'affaires", "Quantité x prix net (après remise), en dollars", "Le chiffre d'affaires au prix catalogue, avant remise"],
             ["Marge et taux de marge", "Chiffre d'affaires moins coût ; taux = marge / chiffre d'affaires", "Une marge en valeur qui baisse avec un taux stable"],
             ["Panier moyen", "Chiffre d'affaires / nombre de commandes", "Une commande compte souvent plusieurs lignes"],
             ["Prix moyen de l'unité", "Chiffre d'affaires / quantités vendues", "Il baisse si les prix baissent, ou si l'on vend des produits moins chers"],
             ["Taux de remise", "Remises / chiffre d'affaires au prix catalogue", "La part des lignes qui ont une remise"],
             ["Délai de livraison en ligne", "Jours entre commande et livraison, commandes en ligne seulement", "Le magasin : le client repart avec le produit"],
             ["Classe ABC", "Rang du produit dans la marge 2025 cumulée (80 %, 95 %, reste)", "Un classement sur le chiffre d'affaires"]],
         "source": "Définitions complètes, avec la formule DAX de chaque mesure : docs/dictionnaire_kpi.md."},
        {"type": "bullets", "title": "Trois exercices pour vérifier la prise en main",
         "bullets": [
             {"text": "Exercice 1 (page 4)", "bold": True},
             "Quel est le chiffre d'affaires 2025 en livres sterling ?",
             {"text": "Exercice 2 (page 2)", "bold": True},
             "Au Royaume-Uni, quelle catégorie pèse le plus dans la baisse depuis 2023, et de combien ?",
             {"text": "Exercice 3 (page 3)", "bold": True},
             "Combien de produits sont en classe C, et quelle part de la marge font-ils ?"],
         "source": "Les réponses sont dans les notes de l'animateur de cette page.",
         "notes": (f"Réponses. 1 : {num(r4.ca_2025_gbp / 1e6)} millions de livres. "
                   f"2 : {uk.categorie}, {num(uk.ecart_2025_sur_2023_musd, 2)} million de dollars (cliquer sur Royaume-Uni). "
                   f"3 : {num(c.produits, 0)} produits, {pct(c.part_marge)} de la marge 2025.")},
        {"type": "bullets", "title": "Questions fréquentes et limites à connaître",
         "bullets": [
             {"text": "Un chiffre me paraît faux : que faire ?", "bold": True},
             "Noter la page, les filtres actifs et la valeur, puis l'envoyer à l'équipe data. Chaque total a un équivalent SQL pour vérifier.",
             {"text": "Comment mettre les données à jour ?", "bold": True},
             "Transformer les données, puis Modifier les paramètres : indiquer le dossier des fichiers, puis Actualiser.",
             {"text": "Limites", "bold": True},
             "Données générées par un programme (Contoso) : elles servent à montrer la méthode, pas à décrire une vraie entreprise.",
             "Montants en dollars à la source ; les autres devises sont des conversions."],
         "source": SRC},
    ],
}
sortie_json = RACINE / "scripts" / "support" / "contenu_support.json"
sortie_json.write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
pptx = RACINE / "livrables" / "Formation_tableau_de_bord_ventes.pptx"
subprocess.run(["node", str(RACINE / "scripts" / "support" / "build_deck.js"), str(sortie_json), str(pptx)], check=True)
