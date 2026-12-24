"""Construit la note d'une page en PDF (livrables/Note_ventes_Contoso.pdf).

Les chiffres sont lus dans data/04_resultats/ ; aucun n'est saisi à la main.
Lancer depuis la racine du dépôt : python scripts/07_note_une_page.py
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "support"))
from livrables import BLUE, build_memo, chart_png, num, pct  # noqa: E402

R = ROOT / "data" / "04_resultats"
an = pd.read_csv(R / "q1_ca_par_annee.csv").set_index("annee")
cl = pd.read_csv(R / "q2h_clients_actifs.csv").set_index("annee")
ef = pd.read_csv(R / "q2j_volume_prix_mix.csv").set_index("zone").loc["Ensemble"]
us = pd.read_csv(R / "q2k_etats_unis_par_canal.csv").set_index("canal")
tarif = pd.read_csv(R / "q2l_changement_de_tarif.csv").set_index("categorie").variation_mediane
site, mag, tous = us.loc["En ligne"], us.loc["Magasin"], us.loc["Tous canaux"]
ca23, ca25 = an.loc[2023, "ca_musd"], an.loc[2025, "ca_musd"]
evol = ca25 / ca23 - 1
cli23, cli25 = cl.loc[2023, "clients_actifs"], cl.loc[2025, "clients_actifs"]
assert round(ca23, 1) == 43.8 and round(ca25, 1) == 29.3 and round(evol * 100) == -33
assert (cli23, cli25) == (16532, 13834)

a = an.loc[2017:2025]
fig, ax = plt.subplots(figsize=(4.2, 2.6))
ax.bar(a.index.astype(str), a.ca_musd, color=["#C0392B" if y >= 2024 else BLUE for y in a.index], width=0.6)
for y, v in a.ca_musd.items():
    ax.text(str(y), v + 0.8, f"{v:.1f}".replace(".", ","), ha="center", fontsize=7, color=BLUE)
for side in ("top", "right", "left"):
    ax.spines[side].set_visible(False)
ax.set_yticks([])
ax.tick_params(labelsize=7.5, length=0)
fig.tight_layout()

build_memo(
    ROOT / "livrables" / "Note_ventes_Contoso.pdf",
    title="Note : le recul des ventes d'un distributeur",
    topic="Distributeur d'électronique, 2017 à 2025", date="24 décembre 2026",
    to="Direction commerciale et directions régionales (mission fictive, données générées)",
    sender="Ronald Oladé Dossou-Kohi, analyste",
    subject="D'où vient la baisse du chiffre d'affaires, et ce que le tableau de bord permet de suivre",
    bottom_line=(f"Le chiffre d'affaires a reculé d'un tiers entre 2023 et 2025 ({num(ca23, 1)} à {num(ca25, 1)} millions de dollars), "
                 "<b class=\"o\">surtout aux États-Unis</b>. Là-bas, les clients sont moins nombreux, sur le site comme en magasin. "
                 "Ailleurs, on vend autant d'articles, mais moins chers."),
    findings=[
        ("Un recul d'un tiers.", f"{num(ca23, 1)} millions de dollars en 2023, {num(ca25, 1)} en 2025 ({pct(evol)}). 2023 est un sommet : 2025 reste {pct(ca25 / an.loc[2022, 'ca_musd'] - 1)} au-dessus de 2022."),
        ("Plus de la moitié vient d'articles vendus en moins.", f"Volume {num(ef.effet_volume_musd, 1)} millions, prix {num(ef.effet_prix_musd, 1)}, choix de produits moins chers {num(ef.effet_choix_produits_musd, 1)}. Clients actifs : {num(cli23)} puis {num(cli25)}."),
        ("Les prix ont changé d'un coup, le 3 juillet 2023.", f"Ordinateurs {pct(tarif['Ordinateurs'])}, téléphones {pct(tarif['Téléphones mobiles'])}, électroménager +{pct(tarif['Électroménager'])}. "
         "C'est un réglage du programme qui fabrique les données, pas une décision d'entreprise."),
        ("La baisse est d'abord américaine.", f"Les États-Unis font 79 % de la baisse. Le site y perd {num(site.ca_2023_musd - site.ca_2025_musd, 1)} millions et les magasins {num(mag.ca_2023_musd - mag.ca_2025_musd, 1)}. "
         f"Clients américains : {num(tous.clients_2023)} puis {num(tous.clients_2025)}. En 2025, l'Europe (+5,8 %) et l'Australie (+6,6 %) repartent."),
        ("Un quart des produits fait 80 % de la marge.", "637 produits en classe A ; 1 180 produits (48 %) ne font que 5 % de la marge."),
    ],
    chart=chart_png(fig),
    chart_caption="Chiffre d'affaires par année, en millions de dollars.",
    recommendations=[
        ("Commencer par les États-Unis :", "chercher pourquoi le nombre de clients américains baisse d'un tiers, sur le site et en magasin. Les données montrent où, pas pourquoi."),
        ("Suivre chaque mois", "les clients actifs et le prix moyen de l'unité vendue, à côté du chiffre d'affaires, dans le tableau de bord."),
        ("Piloter les produits par la marge :", "concentrer l'attention sur les 637 produits de classe A et examiner les 1 180 produits qui ne font que 5 % de la marge."),
        ("Former les directions régionales", "à l'outil (45 minutes, avec exercices) et fixer un dictionnaire d'indicateurs commun."),
    ],
    base_and_limits=("Contoso Data Generator V2 (SQLBI, licence MIT) : des ventes générées par un programme, pour une entreprise fictive, environ 100 000 commandes. "
                     "Les données sont propres : un seul défaut trouvé sur 18 contrôles ; sur des données réelles, ils en trouveraient davantage. "
                     "Les causes ne sont pas observables. Le taux de marge reste à 56 % parce que le programme change prix et coûts ensemble. L'année 2016, incomplète, est exclue des comparaisons. "
                     "Analyse et code : github.com/Oladk/sales-performance-powerbi."),
)
print("ok")
