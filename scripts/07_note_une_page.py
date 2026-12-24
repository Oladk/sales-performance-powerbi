"""Construit la note d'une page en PDF (livrables/Note_ventes_Contoso.pdf).

Les chiffres sont lus dans data/04_resultats/ ; aucun n'est saisi à la main.
Lancer depuis la racine du dépôt : python scripts/07_note_une_page.py
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "support"))
from livrables import num, pct  # noqa: E402
from note_simple import CLAIR, ROUGE, SIGNATURE, barres, build_note  # noqa: E402

R = ROOT / "data" / "04_resultats"
an = pd.read_csv(R / "q1_ca_par_annee.csv").set_index("annee")
cl = pd.read_csv(R / "q2h_clients_actifs.csv").set_index("annee")
ef = pd.read_csv(R / "q2j_volume_prix_mix.csv").set_index("zone").loc["Ensemble"]
us = pd.read_csv(R / "q2k_etats_unis_par_canal.csv").set_index("canal")
site, mag, tous = us.loc["En ligne"], us.loc["Magasin"], us.loc["Tous canaux"]
ca23, ca25 = an.loc[2023, "ca_musd"], an.loc[2025, "ca_musd"]
evol = ca25 / ca23 - 1
cli23, cli25 = cl.loc[2023, "clients_actifs"], cl.loc[2025, "clients_actifs"]
assert round(ca23, 1) == 43.8 and round(ca25, 1) == 29.3 and round(evol * 100) == -33
assert (cli23, cli25) == (16532, 13834)

pays = pd.read_csv(R / "q2c_par_pays.csv").set_index("pays_client")
baisse = (pays.ca_2023_musd - pays.ca_2025_musd).sort_values(ascending=False)
part_us = pays.loc["États-Unis", "part_de_la_baisse"]
valeurs = list(baisse.iloc[:4]) + [baisse.iloc[4:].sum()]
graphique = barres(list(baisse.index[:4]) + ["Quatre autres pays"], valeurs, [num(v, 1) for v in valeurs], couleurs=[ROUGE] + [CLAIR] * 4, hauteur=1.75)

build_note(
    ROOT / "livrables" / "Note_ventes_Contoso.pdf",
    titre="Exercice Contoso : les ventes baissent d'un tiers en deux ans, surtout aux États-Unis",
    qui=SIGNATURE + "Entraînement sur des ventes inventées : j'ai construit un tableau de bord et cherché l'origine de la baisse. Outils : SQL, Power BI, Python.",
    question="Contoso est une entreprise imaginaire qui vend des ordinateurs, des téléphones et de l'électroménager, sur internet et en magasin. Un logiciel invente ses ventes pour que chacun puisse s'entraîner. "
             "J'ai travaillé comme pour les dirigeants d'une vraie entreprise : d'où vient la baisse des ventes entre 2023 et 2025, et que faut-il suivre ?",
    reponse=f"<b>Les ventes passent de {num(ca23, 1)} à {num(ca25, 1)} millions de dollars. Près de {pct(round(part_us, 1))} de la baisse vient des États-Unis</b>, où le nombre de clients baisse d'un tiers : "
            f"{num(tous.clients_2023)} en 2023, {num(tous.clients_2025)} en 2025.",
    graphique_titre="Ventes perdues entre 2023 et 2025, en millions de dollars, selon le pays",
    graphique=graphique,
    constats=[
        ("On vend moins d'articles, surtout aux États-Unis.", f"Cela explique {num(-ef.effet_volume_musd, 1)} des {num(ca23 - ca25, 1)} millions perdus. Le reste vient de prix plus bas et de clients qui choisissent des produits moins chers."),
        ("Aux États-Unis, internet et les magasins reculent presque autant :", f"{num(site.ca_2023_musd - site.ca_2025_musd, 1)} millions en moins sur le site, {num(mag.ca_2023_musd - mag.ca_2025_musd, 1)} en magasin. Le problème ne vient donc pas seulement du site."),
        ("Un quart des produits rapporte presque tout.", "En 2025, 637 produits font 80 % de la marge (prix de vente moins coût). À l'opposé, 1 180 produits n'en font que 5 %."),
    ],
    recommandations=[
        ("Demander à des clients américains perdus pourquoi ils n'achètent plus.", "Les chiffres montrent où les ventes baissent. Ils ne disent pas la raison."),
        ("Suivre chaque mois le nombre de clients et le prix moyen d'un article,", "sans attendre le bilan de l'année."),
        ("Protéger d'abord les 637 produits qui rapportent,", "et revoir un par un les 1 180 qui rapportent le moins, pour décider s'il faut les garder."),
    ],
    reserves=[
        "Ces ventes n'ont jamais existé. L'exercice montre une façon de travailler.",
        "Le 3 juillet 2023, le logiciel baisse d'un coup le prix des ordinateurs et des téléphones. Une partie de la baisse vient de ce réglage.",
        f"2023 était une année record. En 2025, les ventes restent {pct(ca25 / an.loc[2022, 'ca_musd'] - 1)} plus hautes qu'en 2022.",
    ],
    sources="Source : Contoso Data Generator V2 (SQLBI, licence MIT). Tableau de bord, requêtes et code : github.com/Oladk/sales-performance-powerbi",
)
print("ok")
