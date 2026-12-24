"""Étape 5 : génère le tableau de bord Power BI au format projet (PBIP).

Power Query lit les fichiers Parquet de l'étape 3 dans le dossier indiqué par le paramètre « DossierDonnees ».
Pour actualiser sur un autre poste : Power BI Desktop > Transformer les données > Modifier les paramètres.
Le fichier powerbi/Pilotage_Ventes_Contoso.pbix, enregistré depuis Power BI Desktop, contient déjà les données
et s'ouvre directement, sans actualisation.
"""
import json
import shutil
import uuid
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
SORTIE = RACINE / "powerbi"
NOM = "Pilotage_Ventes_Contoso"
DONNEES = str(RACINE / "data" / "03_propre") + "\\"
THEME_SOURCE = RACINE / "scripts" / "support" / "Fluent2-CY26SU11.json"
NUIT, BLEU, GRIS, GRIS_TEXTE, FOND = "#14213D", "#1F4E79", "#C9CED6", "#4A5568", "#F2F4F7"

# ================================================================== modèle sémantique
for dossier in (SORTIE / f"{NOM}.SemanticModel", SORTIE / f"{NOM}.Report"):
    if dossier.exists():
        shutil.rmtree(dossier)
SM = SORTIE / f"{NOM}.SemanticModel"
DEFM = SM / "definition"
for d in ("tables", "cultures", "roles"):
    (DEFM / d).mkdir(parents=True)

TYPES_M = {"text": "type text", "date": "type date", "int": "Int64.Type", "bool": "type logical", "num": "type number"}
TYPES_TMDL = {"text": "string", "date": "dateTime", "int": "int64", "bool": "boolean", "num": "double"}


def m_parquet(fichier, cols, etapes=""):
    conv = ", ".join(f'{{"{c}", {TYPES_M[t]}}}' for c, t in cols.items())
    return ("let\n"
            f'    Source = Parquet.Document(File.Contents(DossierDonnees & "{fichier}")),\n'
            f"    Types = Table.TransformColumnTypes(Source, {{{conv}}}){etapes}\n"
            "in\n"
            f"    {'Resultat' if etapes else 'Types'}")


def colonne(nom, t, cache=False, extra=""):
    fmt = {"date": "\n\t\tformatString: dd/mm/yyyy", "num": "\n\t\tformatString: #,0.00", "int": "\n\t\tformatString: 0"}.get(t, "")
    return (f"\tcolumn {nom}\n\t\tdataType: {TYPES_TMDL[t]}{fmt}\n\t\tsummarizeBy: none\n\t\tsourceColumn: {nom}"
            + ("\n\t\tisHidden" if cache else "") + extra + "\n\n")


def partition(nom, m):
    corps = "\n".join("\t\t\t\t" + l for l in m.splitlines())
    return f"\tpartition {nom} = m\n\t\tmode: import\n\t\tsource =\n{corps}\n\n"


def mesure(nom, expr, fmt=None, dossier=None):
    nom = nom.replace("'", "''")
    s = f"\tmeasure '{nom}' = {expr}\n"
    if fmt:
        s += f"\t\tformatString: {fmt}\n"
    if dossier:
        s += f"\t\tdisplayFolder: {dossier}\n"
    return s + "\n"


def ecrire_table(nom, contenu):
    (DEFM / "tables" / f"{nom}.tmdl").write_text(f"table {nom}\n\n" + contenu, encoding="utf-8")


ARGENT, POURCENT = "#,0", "0.0%"

# ------------------------------------------------------------------ Ventes (faits) et mesures
cv = {"commande": "int", "ligne": "int", "date_commande": "date", "date_livraison": "date", "client": "int",
      "magasin": "int", "produit": "int", "canal": "text", "quantite": "int", "devise": "text", "taux_change": "num",
      "ca_catalogue_usd": "num", "ca_usd": "num", "cout_usd": "num", "delai_livraison_j": "int"}
M = [
    ("CA (USD)", "SUM(Ventes[ca_usd])", ARGENT, "1. Chiffre d'affaires"),
    ("Commandes", "DISTINCTCOUNT(Ventes[commande])", "#,0", "1. Chiffre d'affaires"),
    ("Clients actifs", "DISTINCTCOUNT(Ventes[client])", "#,0", "1. Chiffre d'affaires"),
    ("Clients actifs depuis 2023", "CALCULATE([Clients actifs], KEEPFILTERS(Calendrier[annee] >= 2023))", "#,0", "1. Chiffre d'affaires"),
    ("Panier moyen (USD)", "DIVIDE([CA (USD)], [Commandes])", ARGENT, "1. Chiffre d'affaires"),
    ("Prix moyen par unité (USD)", "DIVIDE([CA (USD)], SUM(Ventes[quantite]))", "#,0.0", "1. Chiffre d'affaires"),
    ("CA années complètes", "CALCULATE([CA (USD)], Calendrier[annee_complete] = TRUE())", ARGENT, "1. Chiffre d'affaires"),
    ("Prix moyen par unité, années complètes", "CALCULATE([Prix moyen par unité (USD)], Calendrier[annee_complete] = TRUE())", "#,0.0", "1. Chiffre d'affaires"),
    ("CA année précédente", "CALCULATE([CA (USD)], SAMEPERIODLASTYEAR(Calendrier[date]))", ARGENT, "2. Temps"),
    ("Évolution du CA", "VAR a = MAX(Calendrier[annee]) RETURN IF(a <= 2017, BLANK(), DIVIDE([CA (USD)] - [CA année précédente], [CA année précédente]))", POURCENT, "2. Temps"),
    ("CA cumul annuel", "TOTALYTD([CA (USD)], Calendrier[date])", ARGENT, "2. Temps"),
    ("CA 2023", "CALCULATE([CA (USD)], REMOVEFILTERS(Calendrier), Calendrier[annee] = 2023)", ARGENT, "2. Temps"),
    ("CA 2024", "CALCULATE([CA (USD)], REMOVEFILTERS(Calendrier), Calendrier[annee] = 2024)", ARGENT, "2. Temps"),
    ("CA 2025", "CALCULATE([CA (USD)], REMOVEFILTERS(Calendrier), Calendrier[annee] = 2025)", ARGENT, "2. Temps"),
    ("Évolution 2025 sur 2024", "DIVIDE([CA 2025] - [CA 2024], [CA 2024])", POURCENT, "2. Temps"),
    ("Écart 2025 sur 2023", "[CA 2025] - [CA 2023]", ARGENT, "2. Temps"),
    # L'écart 2023-2025 en trois effets (même calcul que q2j_volume_prix_mix)
    ("Effet volume", "VAR q0 = CALCULATE(SUM(Ventes[quantite]), REMOVEFILTERS(Calendrier), Calendrier[annee] = 2023) "
                     "VAR q1 = CALCULATE(SUM(Ventes[quantite]), REMOVEFILTERS(Calendrier), Calendrier[annee] = 2025) "
                     "RETURN DIVIDE((q1 - q0) * [CA 2023], q0)", ARGENT, "2. Temps"),
    ("Effet prix", "SUMX(VALUES(Produits[produit]), "
                   "VAR q0 = CALCULATE(SUM(Ventes[quantite]), REMOVEFILTERS(Calendrier), Calendrier[annee] = 2023) "
                   "VAR q1 = CALCULATE(SUM(Ventes[quantite]), REMOVEFILTERS(Calendrier), Calendrier[annee] = 2025) "
                   "RETURN IF(q0 > 0 && q1 > 0, [CA 2025] - q1 * DIVIDE([CA 2023], q0)))", ARGENT, "2. Temps"),
    ("Effet choix de produits", "[Écart 2025 sur 2023] - [Effet volume] - [Effet prix]", ARGENT, "2. Temps"),
    ("Panier moyen 2025", "CALCULATE([Panier moyen (USD)], REMOVEFILTERS(Calendrier), Calendrier[annee] = 2025)", ARGENT, "2. Temps"),
    ("Marge (USD)", "SUM(Ventes[ca_usd]) - SUM(Ventes[cout_usd])", ARGENT, "3. Marge et remises"),
    ("Taux de marge", "DIVIDE([Marge (USD)], [CA (USD)])", POURCENT, "3. Marge et remises"),
    ("Taux de marge 2025", "CALCULATE([Taux de marge], REMOVEFILTERS(Calendrier), Calendrier[annee] = 2025)", POURCENT, "3. Marge et remises"),
    ("Marge 2025 (USD)", "CALCULATE([Marge (USD)], REMOVEFILTERS(Calendrier), Calendrier[annee] = 2025)", ARGENT, "3. Marge et remises"),
    ("Part de la marge 2025", "DIVIDE([Marge 2025 (USD)], CALCULATE([Marge 2025 (USD)], ALL(Produits)))", POURCENT, "3. Marge et remises"),
    ("Nombre de produits", "COUNTROWS(Produits)", "#,0", "3. Marge et remises"),
    ("Remises (USD)", "SUM(Ventes[ca_catalogue_usd]) - SUM(Ventes[ca_usd])", ARGENT, "3. Marge et remises"),
    ("Taux de remise", "DIVIDE([Remises (USD)], SUM(Ventes[ca_catalogue_usd]))", POURCENT, "3. Marge et remises"),
    ("Délai moyen en ligne (jours)", 'CALCULATE(AVERAGE(Ventes[delai_livraison_j]), Ventes[canal] = "En ligne")', "0.0", "4. Livraison"),
    ("Délai en ligne, années complètes", "CALCULATE([Délai moyen en ligne (jours)], Calendrier[annee_complete] = TRUE())", "0.0", "4. Livraison"),
    ("Délai en ligne 2025", "CALCULATE([Délai moyen en ligne (jours)], REMOVEFILTERS(Calendrier), Calendrier[annee] = 2025)", "0.0", "4. Livraison"),
    ("Devise affichée", 'SELECTEDVALUE(Devises[devise], "USD")', None, "5. Devises"),
    ("CA (devise choisie)",
     'VAR dev = [Devise affichée] RETURN SUMX(VALUES(Ventes[date_commande]), CALCULATE(SUM(Ventes[ca_usd])) * '
     'LOOKUPVALUE(Change[taux_usd_vers_devise], Change[date], Ventes[date_commande], Change[devise], dev))', ARGENT, "5. Devises"),
    ("CA (devise choisie), années complètes", "CALCULATE([CA (devise choisie)], Calendrier[annee_complete] = TRUE())", ARGENT, "5. Devises"),
    ("CA 2025 (devise choisie)", "CALCULATE([CA (devise choisie)], REMOVEFILTERS(Calendrier), Calendrier[annee] = 2025)", ARGENT, "5. Devises"),
    ("Titre CA devise", '"Chiffre d\'affaires 2025 en " & [Devise affichée]', None, "5. Devises"),
]
t = "".join(mesure(*x) for x in M)
t += "".join(colonne(c, ty, cache=c in {"ligne", "client", "magasin", "produit", "taux_change"}) for c, ty in cv.items())
t += partition("Ventes", m_parquet("ventes.parquet", cv))
ecrire_table("Ventes", t)

# ------------------------------------------------------------------ dimensions
cc = {"client": "int", "pays": "text", "continent": "text", "genre": "text", "tranche_age": "text"}
ecrire_table("Clients", "".join(colonne(c, ty) for c, ty in cc.items()) + partition("Clients", m_parquet("clients.parquet", cc)))

cp = {"produit": "int", "nom": "text", "marque": "text", "categorie": "text", "sous_categorie": "text", "couleur": "text"}
# La marge de chaque produit est calculée dans la formule, sans colonne visible : un rôle filtre des lignes, pas des colonnes,
# et une colonne « marge 2025 » aurait montré la marge mondiale à une direction régionale. La classe, elle, reste mondiale.
abc = (
    "\tcolumn 'Classe ABC' = VAR t = GROUPBY(SELECTCOLUMNS(FILTER(Ventes, YEAR(Ventes[date_commande]) = 2025), "
    "\"p\", Ventes[produit], \"v\", Ventes[ca_usd] - Ventes[cout_usd]), [p], \"mp\", SUMX(CURRENTGROUP(), [v])) "
    "VAR code_produit = Produits[produit] VAR x = MAXX(FILTER(t, [p] = code_produit), [mp]) "
    "VAR part_cumulee = DIVIDE(SUMX(FILTER(t, [mp] > x || ([mp] = x && [p] <= code_produit)), [mp]), SUMX(t, [mp])) "
    "RETURN IF(ISBLANK(x), \"Sans vente en 2025\", IF(part_cumulee <= 0.8, \"A\", IF(part_cumulee <= 0.95, \"B\", \"C\")))\n"
    "\t\tdataType: string\n\t\tsummarizeBy: none\n\n")
ecrire_table("Produits", abc + "".join(colonne(c, ty) for c, ty in cp.items()) + partition("Produits", m_parquet("produits.parquet", cp)))

cm = {"magasin": "int", "nom": "text", "pays": "text", "statut": "text", "date_ouverture": "date", "date_fermeture": "date", "surface_m2": "num"}
ecrire_table("Magasins", "".join(colonne(c, ty) for c, ty in cm.items()) + partition("Magasins", m_parquet("magasins.parquet", cm)))

ccal = {"date": "date", "annee": "int", "trimestre": "text", "mois_num": "int", "mois": "text", "annee_mois": "text",
        "ordre_annee_mois": "int", "jour_ouvre": "bool", "annee_complete": "bool"}
etape_annee = (',\n    Resultat = Table.AddColumn(Types, "annee_texte", each Text.From([annee]), type text)')
tcal = "\tdataCategory: Time\n\n"
for c, ty in ccal.items():
    extra = {"date": "\n\t\tisKey", "mois": "\n\t\tsortByColumn: mois_num", "annee_mois": "\n\t\tsortByColumn: ordre_annee_mois"}.get(c, "")
    tcal += colonne(c, ty, extra=extra)
tcal += colonne("annee_texte", "text", extra="\n\t\tsortByColumn: annee")
# Un vrai axe de dates : les 36 mois tiennent dans le graphique, sans barre de défilement.
tcal += ("\tcolumn premier_du_mois = DATE(YEAR(Calendrier[date]), MONTH(Calendrier[date]), 1)\n"
         "\t\tdataType: dateTime\n\t\tformatString: mmm yyyy\n\t\tsummarizeBy: none\n\n")
tcal += partition("Calendrier", m_parquet("calendrier.parquet", ccal, etape_annee))
ecrire_table("Calendrier", tcal)

cch = {"date": "date", "devise": "text", "taux_usd_vers_devise": "num"}
ecrire_table("Change", "\tisHidden\n\n" + "".join(colonne(c, ty) for c, ty in cch.items()) + partition("Change", m_parquet("change.parquet", cch)))

m_devises = ('let\n    Source = #table(type table [devise = text, libelle = text, ordre = Int64.Type],\n'
             '        {{"USD", "Dollar américain", 1}, {"EUR", "Euro", 2}, {"GBP", "Livre sterling", 3},\n'
             '         {"CAD", "Dollar canadien", 4}, {"AUD", "Dollar australien", 5}})\nin\n    Source')
ecrire_table("Devises", colonne("devise", "text", extra="\n\t\tsortByColumn: ordre") + colonne("libelle", "text")
             + colonne("ordre", "int", cache=True) + partition("Devises", m_devises))

# ------------------------------------------------------------------ relations, paramètre, rôles
rel = ""
for frm, to in [("Ventes.client", "Clients.client"), ("Ventes.produit", "Produits.produit"),
                ("Ventes.magasin", "Magasins.magasin"), ("Ventes.date_commande", "Calendrier.date")]:
    rel += f"relationship {uuid.uuid5(uuid.NAMESPACE_URL, frm)}\n\tfromColumn: {frm}\n\ttoColumn: {to}\n\n"
(DEFM / "relationships.tmdl").write_text(rel, encoding="utf-8")

chemin = DONNEES.replace('"', '""')
(DEFM / "expressions.tmdl").write_text(
    f'expression DossierDonnees = "{chemin}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
    f"\tlineageTag: {uuid.uuid5(uuid.NAMESPACE_URL, 'DossierDonnees')}\n\n"
    "\tannotation PBI_ResultType = Text\n", encoding="utf-8")

for role, valeur in [("Direction Europe", "Europe"), ("Direction Amérique du Nord", "Amérique du Nord"), ("Direction Australie", "Australie")]:
    (DEFM / "roles" / f"{role}.tmdl").write_text(
        f"role '{role}'\n\tmodelPermission: read\n\n\ttablePermission Clients = [continent] == \"{valeur}\"\n", encoding="utf-8")

TABLES = ["Ventes", "Clients", "Produits", "Magasins", "Calendrier", "Change", "Devises"]
(DEFM / "model.tmdl").write_text(
    "model Model\n\tculture: fr-FR\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: en-US\n"
    "\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n"
    "annotation __PBI_TimeIntelligenceEnabled = 0\n\n" + "".join(f"ref table {x}\n" for x in TABLES)
    + "\nref cultureInfo fr-FR\n", encoding="utf-8")
(DEFM / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1606\n\n", encoding="utf-8")
(DEFM / "cultures" / "fr-FR.tmdl").write_text("cultureInfo fr-FR\n", encoding="utf-8")
(SM / "definition.pbism").write_text(json.dumps({"version": "4.2", "settings": {}}, indent=2), encoding="utf-8")


def plateforme(typ):
    return json.dumps({"$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
                       "metadata": {"type": typ, "displayName": NOM},
                       "config": {"version": "2.0", "logicalId": str(uuid.uuid5(uuid.NAMESPACE_URL, NOM + typ))}}, indent=2)


(SM / ".platform").write_text(plateforme("SemanticModel"), encoding="utf-8")

# ================================================================== rapport
RP = SORTIE / f"{NOM}.Report"
DEF = RP / "definition"
(DEF / "pages").mkdir(parents=True)
(RP / "StaticResources" / "SharedResources" / "BaseThemes").mkdir(parents=True)
shutil.copy(THEME_SOURCE, RP / "StaticResources" / "SharedResources" / "BaseThemes" / THEME_SOURCE.name)
(RP / ".platform").write_text(plateforme("Report"), encoding="utf-8")
(RP / "definition.pbir").write_text(json.dumps({"version": "4.0", "datasetReference": {"byPath": {"path": f"../{NOM}.SemanticModel"}}}, indent=2), encoding="utf-8")
(DEF / "version.json").write_text(json.dumps({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json", "version": "2.0.0"}, indent=2), encoding="utf-8")
(DEF / "report.json").write_text(json.dumps({
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.4.0/schema.json",
    "themeCollection": {"baseTheme": {"name": "Fluent2-CY26SU11", "reportVersionAtImport": {"visual": "2.15.0", "report": "3.4.0", "page": "2.3.1"}, "type": "SharedResources"}},
    "resourcePackages": [{"name": "SharedResources", "type": "SharedResources",
                          "items": [{"name": "Fluent2-CY26SU11", "path": "BaseThemes/Fluent2-CY26SU11.json", "type": "BaseTheme"}]}],
    "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized", "defaultDrillFilterOtherVisuals": True,
                 "allowChangeFilterTypes": True, "defaultFilterActionIsDataFilter": True, "useEnhancedTooltips": True, "useDefaultAggregateDisplayName": True, "locale": "fr-FR"}}, indent=2), encoding="utf-8")


def lit(v):
    return {"expr": {"Literal": {"Value": v}}}


def couleur(c):
    return {"solid": {"color": lit(f"'{c}'")}}


def champ(table, nom, mesure=False, libelle=None):
    cle = "Measure" if mesure else "Column"
    c = {"field": {cle: {"Expression": {"SourceRef": {"Entity": table}}, "Property": nom}},
         "queryRef": f"{table}.{nom}", "nativeQueryRef": nom}
    if libelle:
        c["displayName"] = libelle
    return c


def tri(table, nom, mesure=False, sens="Descending"):
    cle = "Measure" if mesure else "Column"
    return {"sort": [{"field": {cle: {"Expression": {"SourceRef": {"Entity": table}}, "Property": nom}}, "direction": sens}], "isDefaultSort": True}


def egal(table, col, valeur):
    return {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0,
                                                 "Left": {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": col}},
                                                 "Right": {"Literal": {"Value": f"'{valeur}'"}}}}}]}


TABLEAU = {"total": [{"properties": {"totals": lit("false")}}],
           "values": [{"properties": {"wordWrap": lit("true"), "fontSize": lit("10D")}}],
           "columnHeaders": [{"properties": {"wordWrap": lit("true"), "fontSize": lit("10D"), "bold": lit("true"),
                                             "fontColor": couleur("#FFFFFF"), "backColor": couleur(NUIT)}}]}
SANS_GRILLE = {"categoryAxis": [{"properties": {"showAxisTitle": lit("false"), "gridlineShow": lit("false")}}],
               "valueAxis": [{"properties": {"showAxisTitle": lit("false"), "gridlineShow": lit("false"), "show": lit("false")}}]}


def titre(texte, sous_titre=None, mesure_titre=None):
    t = lit(f"'{texte}'") if not mesure_titre else {"expr": {"Measure": {"Expression": {"SourceRef": {"Entity": "Ventes"}}, "Property": mesure_titre}}}
    o = {"title": [{"properties": {"show": lit("true"), "text": t, "fontSize": lit("12D"), "bold": lit("true"), "fontColor": couleur(NUIT)}}],
         "visualHeader": [{"properties": {"show": lit("false")}}]}
    if sous_titre:
        o["subTitle"] = [{"properties": {"show": lit("true"), "text": lit(f"'{sous_titre}'"), "fontSize": lit("9D"), "fontColor": couleur(GRIS_TEXTE)}}]
    else:
        o["subTitle"] = [{"properties": {"show": lit("false")}}]
    return o


def visuel(page_dir, nom, x, y, w, h, vtype, query, objects=None, container=None, z=0):
    d = page_dir / "visuals" / nom
    d.mkdir(parents=True)
    v = {"visualType": vtype, "query": query, "drillFilterOtherVisuals": True}
    if objects:
        v["objects"] = objects
    if container:
        v["visualContainerObjects"] = container
    (d / "visual.json").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.4.0/schema.json",
        "name": nom, "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z}, "visual": v},
        indent=2, ensure_ascii=False), encoding="utf-8")


def carte(page_dir, nom, x, y, w, mesure, libelle, ton=NUIT, millions=False, mesure_titre=None):
    lab = {"fontSize": lit("24D"), "color": couleur(ton), "labelDisplayUnits": lit("1000000D" if millions else "1D")}
    if millions:
        lab["labelPrecision"] = lit("1L")
    visuel(page_dir, nom, x, y, w, 110, "card",
           {"queryState": {"Values": {"projections": [champ("Ventes", mesure, True)]}}},
           {"labels": [{"properties": lab}], "categoryLabels": [{"properties": {"show": lit("false")}}]},
           {**titre(libelle, mesure_titre=mesure_titre), "background": [{"properties": {"color": couleur(FOND)}}]})


def texte(page_dir, nom, x, y, w, h, lignes, taille="20pt", gras=True, ton=NUIT):
    d = page_dir / "visuals" / nom
    d.mkdir(parents=True)
    paras = [{"textRuns": [{"value": l, "textStyle": {"fontSize": taille, "fontWeight": "bold" if gras else "normal", "color": ton}}]} for l in lignes]
    (d / "visual.json").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.4.0/schema.json",
        "name": nom, "position": {"x": x, "y": y, "z": 1, "height": h, "width": w, "tabOrder": 1},
        "visual": {"visualType": "textbox", "objects": {"general": [{"properties": {"paragraphs": paras}}]}}},
        indent=2, ensure_ascii=False), encoding="utf-8")


def page(pid, nom):
    p = DEF / "pages" / pid
    p.mkdir()
    (p / "page.json").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json",
        "name": pid, "displayName": nom, "displayOption": "FitToPage", "height": 720, "width": 1280}, indent=2, ensure_ascii=False), encoding="utf-8")
    return p


SOURCE = "Source : Contoso Data Generator V2 (SQLBI, licence MIT), données générées. Montants en dollars américains. Étude personnelle, mission fictive."
ANNEE = champ("Calendrier", "annee_texte")

# ---------------------------------------------------------------- page 1 : vue d'ensemble
p1 = page("p1vuedensemble00001", "Vue d'ensemble")
texte(p1, "t1titre000000000001", 16, 12, 1248, 70, ["Vue d'ensemble des ventes, 2017 à 2025"])
for i, (mes, lib, ton, mil) in enumerate([("CA 2025", "Chiffre d'affaires 2025 (M USD)", NUIT, True),
                                          ("Évolution 2025 sur 2024", "Évolution 2025 sur 2024", NUIT, False),
                                          ("Taux de marge 2025", "Taux de marge 2025", NUIT, False),
                                          ("Panier moyen 2025", "Panier moyen 2025 (USD)", NUIT, False),
                                          ("Délai en ligne 2025", "Délai de livraison en ligne 2025 (jours)", NUIT, False)]):
    carte(p1, f"c1carte{i}0000000000", 16 + i * 252, 92, 240, mes, lib, ton, mil)
visuel(p1, "g1caannee000000006", 16, 218, 760, 450, "columnChart",
       {"queryState": {"Category": {"projections": [{**ANNEE, "active": True}]},
                       "Series": {"projections": [champ("Ventes", "canal")]},
                       "Y": {"projections": [champ("Ventes", "CA années complètes", True)]}},
        "sortDefinition": tri("Calendrier", "annee_texte", sens="Ascending")},
       {**SANS_GRILLE,
        "dataPoint": [{"properties": {"fill": couleur(NUIT)}, "selector": egal("Ventes", "canal", "En ligne")},
                      {"properties": {"fill": couleur(GRIS)}, "selector": egal("Ventes", "canal", "Magasin")}],
        "labels": [{"properties": {"show": lit("true"), "labelDisplayUnits": lit("1000000D"), "labelPrecision": lit("0L")}}],
        "legend": [{"properties": {"show": lit("true"), "position": lit("'Top'")}}]},
       titre("Chiffre d'affaires par année et par canal (M USD)", "2016 exclue : les ventes commencent le 18 mai 2016"))
visuel(p1, "g1prix00000000007", 792, 218, 472, 217, "lineChart",
       {"queryState": {"Category": {"projections": [{**ANNEE, "active": True}]},
                       "Y": {"projections": [champ("Ventes", "Prix moyen par unité, années complètes", True)]}},
        "sortDefinition": tri("Calendrier", "annee_texte", sens="Ascending")},
       {**SANS_GRILLE, "dataPoint": [{"properties": {"fill": couleur(BLEU)}, "selector": {"metadata": "Ventes.Prix moyen par unité, années complètes"}}],
        "labels": [{"properties": {"show": lit("true")}}]},
       titre("Prix moyen de l'unité vendue (USD)", "Le tarif a changé le 3 juillet 2023"))
visuel(p1, "g1clients000000009", 792, 451, 472, 217, "lineChart",
       {"queryState": {"Category": {"projections": [{**champ("Calendrier", "premier_du_mois"), "active": True}]},
                       "Y": {"projections": [champ("Ventes", "Clients actifs depuis 2023", True)]}},
        "sortDefinition": tri("Calendrier", "premier_du_mois", sens="Ascending")},
       {"categoryAxis": [{"properties": {"showAxisTitle": lit("false"), "gridlineShow": lit("false"), "axisType": lit("'Scalar'")}}],
        "valueAxis": [{"properties": {"showAxisTitle": lit("false"), "gridlineShow": lit("false"), "show": lit("true"),
                                      "start": lit("0D"), "labelDisplayUnits": lit("1D")}}],
        "dataPoint": [{"properties": {"fill": couleur(BLEU)}, "selector": {"metadata": "Ventes.Clients actifs depuis 2023"}}]},
       titre("Clients actifs par mois, depuis 2023", "Clients ayant passé au moins une commande dans le mois"))
texte(p1, "t1source0000000008", 16, 680, 1248, 30, [SOURCE], "9pt", False, GRIS_TEXTE)

# ---------------------------------------------------------------- page 2 : d'où vient la baisse
p2 = page("p2baisse00000000001", "D'où vient la baisse")
texte(p2, "t2titre000000000001", 16, 12, 1248, 70, ["D'où vient l'écart entre 2023 et 2025 ?"])
for i, (mes, lib) in enumerate([("Écart 2025 sur 2023", "Écart total (M USD)"),
                                ("Effet volume", "Articles vendus en moins ou en plus (M USD)"),
                                ("Effet prix", "Prix des mêmes produits (M USD)"),
                                ("Effet choix de produits", "Choix de produits moins ou plus chers (M USD)")]):
    carte(p2, f"c2carte{i}0000000000", 16 + i * 315, 92, 303, mes, lib, NUIT, True)
for nom, x, w, table, col, tt in [("b2pays00000000002", 16, 408, "Clients", "pays", "Écart par pays du client (M USD)"),
                                  ("b2categ0000000003", 436, 408, "Produits", "categorie", "Écart par catégorie (M USD)"),
                                  ("b2canal0000000006", 856, 408, "Ventes", "canal", "Écart par canal (M USD)")]:
    visuel(p2, nom, x, 218, w, 390, "clusteredBarChart",
           {"queryState": {"Category": {"projections": [{**champ(table, col), "active": True}]},
                           "Y": {"projections": [champ("Ventes", "Écart 2025 sur 2023", True)]}},
            "sortDefinition": tri("Ventes", "Écart 2025 sur 2023", True, "Ascending")},
           {**SANS_GRILLE, "dataPoint": [{"properties": {"fill": couleur(NUIT)}}],
            "labels": [{"properties": {"show": lit("true"), "labelDisplayUnits": lit("1000000D"), "labelPrecision": lit("1L")}}]},
           titre(tt))
texte(p2, "t2lecture0000000004", 16, 618, 1248, 50,
      ["Lecture : cliquer sur un pays montre ce qui y recule. L'écart total est la somme des trois autres cartes."],
      "11pt", False, NUIT)
texte(p2, "t2source0000000005", 16, 680, 1248, 30, [SOURCE], "9pt", False, GRIS_TEXTE)

# ---------------------------------------------------------------- page 3 : produits ABC
p3 = page("p3produits000000001", "Produits (ABC)")
texte(p3, "t3titre000000000001", 16, 12, 1248, 70, ["Un quart des produits fait 80 % de la marge"])
visuel(p3, "x3abc0000000000002", 16, 92, 520, 260, "tableEx",
       {"queryState": {"Values": {"projections": [champ("Produits", "Classe ABC", libelle="Classe"),
                                                  champ("Ventes", "Nombre de produits", True, "Produits"),
                                                  champ("Ventes", "Marge 2025 (USD)", True, "Marge 2025 (USD)"),
                                                  champ("Ventes", "Part de la marge 2025", True, "Part de la marge")]}},
        "sortDefinition": tri("Produits", "Classe ABC", sens="Ascending")},
       TABLEAU, titre("Classement ABC sur la marge 2025", "A : 80 premiers pourcents de la marge ; B : 80 à 95 % ; C : le reste"))
texte(p3, "t3lecture0000000003", 16, 368, 520, 200,
      ["Comment s'en servir : les produits A ne doivent jamais manquer en stock et méritent la meilleure place. "
       "Les produits C sont à revoir : peu de marge pour une place dans le catalogue.",
       "La classe est calculée sur les ventes du monde entier : elle ne change pas d'une direction à l'autre.",
       "Cliquer sur une classe filtre la liste de droite."], "11pt", False, NUIT)
visuel(p3, "x3liste00000000004", 552, 92, 712, 576, "tableEx",
       {"queryState": {"Values": {"projections": [champ("Produits", "nom", libelle="Produit"),
                                                  champ("Produits", "Classe ABC", libelle="Classe"),
                                                  champ("Ventes", "Marge 2025 (USD)", True, "Marge 2025 (USD)"),
                                                  champ("Ventes", "Taux de marge 2025", True, "Taux de marge")]}},
        "sortDefinition": tri("Ventes", "Marge 2025 (USD)", True)},
       {**TABLEAU, "columnWidth": [{"properties": {"value": lit("330D")}, "selector": {"metadata": "Produits.nom"}}]},
       titre("Les produits, du plus au moins rentable en 2025"))
texte(p3, "t3source0000000005", 16, 680, 1248, 30, [SOURCE], "9pt", False, GRIS_TEXTE)

# ---------------------------------------------------------------- page 4 : devises et livraison
p4 = page("p4devises000000001", "Devises et livraison")
texte(p4, "t4titre000000000001", 16, 12, 1248, 70, ["Ventes dans votre devise et délai de livraison en ligne"])
visuel(p4, "s4devise0000000002", 16, 92, 300, 240, "slicer",
       {"queryState": {"Values": {"projections": [{**champ("Devises", "libelle"), "active": True}]}}},
       {"data": [{"properties": {"mode": lit("'Basic'")}}], "selection": [{"properties": {"singleSelect": lit("true")}}],
        "header": [{"properties": {"show": lit("false")}}]},
       titre("Devise d'affichage", "Aucune sélection = dollar américain"))
carte(p4, "c4ca0000000000003", 16, 348, 300, "CA 2025 (devise choisie)", "Chiffre d'affaires 2025 (millions)", BLEU, True, mesure_titre="Titre CA devise")
visuel(p4, "g4cadevise00000004", 332, 92, 932, 300, "columnChart",
       {"queryState": {"Category": {"projections": [{**ANNEE, "active": True}]},
                       "Y": {"projections": [champ("Ventes", "CA (devise choisie), années complètes", True)]}},
        "sortDefinition": tri("Calendrier", "annee_texte", sens="Ascending")},
       {**SANS_GRILLE, "dataPoint": [{"properties": {"fill": couleur(NUIT)}}],
        "labels": [{"properties": {"show": lit("true"), "labelDisplayUnits": lit("1000000D"), "labelPrecision": lit("1L")}}]},
       titre("Chiffre d'affaires par année, dans la devise choisie (millions)", "Converti au taux du jour de chaque commande"))
visuel(p4, "g4delai0000000005", 332, 408, 932, 260, "lineChart",
       {"queryState": {"Category": {"projections": [{**ANNEE, "active": True}]},
                       "Y": {"projections": [champ("Ventes", "Délai en ligne, années complètes", True)]}},
        "sortDefinition": tri("Calendrier", "annee_texte", sens="Ascending")},
       {**SANS_GRILLE, "dataPoint": [{"properties": {"fill": couleur(BLEU)}, "selector": {"metadata": "Ventes.Délai en ligne, années complètes"}}],
        "labels": [{"properties": {"show": lit("true")}}]},
       titre("Délai moyen de livraison des commandes en ligne (jours)", "En magasin, le client repart avec le produit"))
texte(p4, "t4source0000000006", 16, 680, 1248, 30, [SOURCE.replace("Montants en dollars américains", "Montants dans la devise choisie")], "9pt", False, GRIS_TEXTE)

(DEF / "pages" / "pages.json").write_text(json.dumps({
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
    "pageOrder": ["p1vuedensemble00001", "p2baisse00000000001", "p3produits000000001", "p4devises000000001"],
    "activePageName": "p1vuedensemble00001"}, indent=2), encoding="utf-8")
(SORTIE / f"{NOM}.pbip").write_text(json.dumps({"version": "1.0", "artifacts": [{"report": {"path": f"{NOM}.Report"}}],
                                                "settings": {"enableAutoRecovery": True}}, indent=2), encoding="utf-8")
print("Projet Power BI écrit :", SORTIE / f"{NOM}.pbip")
