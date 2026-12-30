"""Tableau de bord : pression humaine et biodiversité observée autour du Mont-Blanc."""

import json
import sys
from datetime import UTC, date, datetime
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from biodiv_mont_blanc.config import load_config  # noqa: E402
from biodiv_mont_blanc.kpis import (  # noqa: E402
    DEFINITIONS,
    classement,
    comparaison_mammiferes,
    correlations,
    lecture,
)
from biodiv_mont_blanc.listes import FLORE_EMBLEMATIQUE, GRANDE_FAUNE  # noqa: E402
from biodiv_mont_blanc.monitoring import SEUIL_VARIATION_KPI, fraicheur  # noqa: E402
from biodiv_mont_blanc.pipeline import (  # noqa: E402
    FICHIER_COLLECTE,
    FICHIER_COMMUNES,
    FICHIER_ESPECES,
    FICHIER_HISTORIQUE,
)
from biodiv_mont_blanc.validate import PART_MIN_TAXONS  # noqa: E402

CFG = load_config()
DOSSIER = CFG.processed_dir
RAPPORT = ROOT / "reports" / "monitoring.json"
PRESSIONS = ["densite_hab_km2", "lits_par_habitant"]
BIODIVERSITE = [
    "faune_montagne_pour_100",
    "faune_villages_pour_100",
    "envahissantes_pour_1000",
    "pietinees_pour_100",
    "plantes_montagne_pour_100",
    "nb_especes",
]
NOMS = {
    **{k: d["nom"] for k, d in DEFINITIONS.items()},
    "nb_especes": "Espèces observées",
    "nb_observations": "Observations naturalistes",
    "nb_observateurs": "Naturalistes",
}
UNITES = {
    "densite_hab_km2": "hab./km²",
    "lits_par_habitant": "lits par habitant",
    "part_residences_secondaires_pct": "% des logements",
    "faune_montagne_pour_100": "sur 100 obs. d'oiseaux et mammifères",
    "faune_villages_pour_100": "sur 100 obs. d'oiseaux et mammifères",
    "envahissantes_pour_1000": "sur 1 000 obs. de plantes",
    "pietinees_pour_100": "sur 100 obs. de plantes",
    "plantes_montagne_pour_100": "sur 100 obs. de plantes",
    "accord_mammiferes_pct": "% des espèces de mammifères",
    "nb_especes": "espèces",
    "nb_observations": "observations",
    "nb_observateurs": "personnes",
}

AXE = alt.Axis(labelLimit=230, labelOverlap=False)  # tous les noms affichés en entier

st.set_page_config(page_title="Biodiversité et tourisme autour du Mont-Blanc", layout="wide")


@st.cache_data(ttl=3600)  # relit les fichiers au plus une fois par heure
def charger_tables() -> dict:
    """Tables produites par le pipeline."""
    return {
        "kpis": pd.read_parquet(DOSSIER / FICHIER_COMMUNES),
        "especes": pd.read_parquet(DOSSIER / FICHIER_ESPECES),
        "historique": pd.read_parquet(DOSSIER / FICHIER_HISTORIQUE),
        "collecte": json.loads((DOSSIER / FICHIER_COLLECTE).read_text(encoding="utf-8")),
    }


@st.cache_data(ttl=3600)
def charger_monitoring() -> dict | None:
    """Dernier résumé du monitoring, s'il existe."""
    if not RAPPORT.exists():
        return None
    return json.loads(RAPPORT.read_text(encoding="utf-8"))


def fr(valeur: float, decimales: int = 1) -> str:
    """Nombre écrit à la française : espace pour les milliers, virgule décimale."""
    texte = f"{valeur:,.{decimales}f}"
    return texte.replace(",", " ").replace(".", ",")


def date_fr(texte: str) -> str:
    """Date ISO écrite jj/mm/aaaa."""
    return date.fromisoformat(texte[:10]).strftime("%d/%m/%Y")


def barres(table: pd.DataFrame, x: str, titre: str, unite: str, couleur: str = "#0E7C86"):
    """Barres horizontales d'une variable par commune, avec la valeur au bout."""
    base = alt.Chart(table).encode(
        y=alt.Y("commune:N", sort="-x", title=None, axis=AXE),
        x=alt.X(f"{x}:Q", title=unite),
        tooltip=["commune", alt.Tooltip(f"{x}:Q", format=".1f", title=unite)],
    )
    texte = base.mark_text(align="left", dx=3).encode(text=alt.Text(f"{x}:Q", format=".1f"))
    return (base.mark_bar(color=couleur) + texte).properties(title=titre, height=260)


tables = charger_tables()
kpis, especes, historique, collecte = (
    tables["kpis"],
    tables["especes"],
    tables["historique"],
    tables["collecte"],
)

st.title("Biodiversité et tourisme autour du Mont-Blanc")
st.caption(
    "Huit communes de la haute vallée de l'Arve. Sources : atlas de la biodiversité "
    "Biodiv'AURA, Observatoire national des mammifères, INSEE (API Melodi)."
)

# Bandeau de fraîcheur : vert si la dernière collecte a moins de 8 jours
etat = fraicheur(collecte, CFG.age_max_jours, datetime.now(UTC))
origine = "copie figée du dépôt" if collecte["source"] == "frozen" else "collecte automatique"
message = (
    f"Données collectées le {date_fr(etat['date_collecte'])}, il y a {etat['age_jours']} "
    f"jours ({origine})."
)
if etat["ok"]:
    st.success(f"{message} Les sites sont relus chaque semaine.")
else:
    st.error(
        f"{message} Plus de {CFG.age_max_jours:.0f} jours : le rafraîchissement "
        "hebdomadaire est peut-être en panne (voir l'onglet Qualité des données)."
    )

st.sidebar.header("Filtres")
choix = st.sidebar.multiselect("Communes", list(kpis["commune"]), default=list(kpis["commune"]))
choix = choix or list(kpis["commune"])
selection = kpis[kpis["commune"].isin(choix)]
st.sidebar.caption("Les communes sont rangées de la moins à la plus densément peuplée.")

onglets = st.tabs(
    [
        "Indicateurs",
        "Habitants et touristes",
        "Pression humaine et biodiversité",
        "Espèces",
        "Évolution",
        "Qualité des données",
    ]
)

with onglets[0]:
    st.subheader("Indicateurs par commune")
    territoire = "Ensemble des communes choisies"
    cible = st.selectbox("Commune", [territoire, *choix])
    lignes = selection if cible == territoire else selection[selection["commune"] == cible]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Habitants", fr(lignes["population"].sum(), 0), border=True)
    c2.metric("Lits touristiques", fr(lignes["lits_touristiques"].sum(), 0), border=True)
    c3.metric(
        "Lits par habitant",
        fr(lignes["lits_touristiques"].sum() / lignes["population"].sum(), 1),
        border=True,
    )
    c4.metric("Observations naturalistes", fr(lignes["nb_observations"].sum(), 0), border=True)
    st.caption(
        "Lits touristiques : 2 par chambre d'hôtel, 3 par emplacement de camping, 5 par "
        "résidence secondaire, plus les lits des résidences de tourisme et villages vacances "
        "(convention INSEE). Observations : "
        "toutes celles de l'atlas, cumulées depuis le début des relevés."
    )

    colonnes = ["commune", *DEFINITIONS]
    st.dataframe(
        lignes[colonnes],
        hide_index=True,
        width="stretch",
        column_config={
            k: st.column_config.NumberColumn(
                d["nom"], help=f"{d['unite']}. {d['definition']}", format="%.1f"
            )
            for k, d in DEFINITIONS.items()
        },
    )
    with st.expander("Définition de chaque indicateur"):
        for d in DEFINITIONS.values():
            st.markdown(
                f"**{d['nom']}** ({d['unite']}). {d['definition']}  \n"
                f"Période : {d['periode']}. Exclusions : {d['exclusions']}."
            )

with onglets[1]:
    st.subheader("Où vivent les habitants, où dorment les touristes ?")
    g1, g2 = st.columns(2)
    g1.altair_chart(
        barres(selection, "densite_hab_km2", "Habitants par km²", "habitants par km²", "#12303A"),
        width="stretch",
    )
    g2.altair_chart(
        barres(
            selection,
            "lits_par_habitant",
            "Lits touristiques par habitant",
            "lits par habitant",
            "#F2A33A",
        ),
        width="stretch",
    )
    types = pd.DataFrame(
        {
            "commune": selection["commune"],
            "résidences secondaires": 5 * selection["residences_secondaires"],
            "hôtels": 2 * selection["chambres_hotels"],
            "campings": 3 * selection["emplacements_campings"],
            "hébergements collectifs": selection["lits_autres_hebergements"],
        }
    ).melt("commune", var_name="hébergement", value_name="lits")
    types["part"] = 100 * types["lits"] / types.groupby("commune")["lits"].transform("sum")
    st.altair_chart(
        alt.Chart(types)
        .mark_bar()
        .encode(
            y=alt.Y("commune:N", title=None, sort=list(selection["commune"]), axis=AXE),
            x=alt.X("part:Q", title="part des lits touristiques (%)", stack="zero"),
            color=alt.Color("hébergement:N", title="Hébergement"),
            tooltip=[
                "commune",
                "hébergement",
                alt.Tooltip("lits:Q", format=",.0f"),
                alt.Tooltip("part:Q", format=".1f", title="part (%)"),
            ],
        )
        .properties(title="Type d'hébergement des lits touristiques", height=260),
        width="stretch",
    )
    rho, p = classement(kpis["densite_hab_km2"], kpis["lits_par_habitant"])
    part_rs = 100 * (5 * kpis["residences_secondaires"]).sum() / kpis["lits_touristiques"].sum()
    st.markdown(
        f"Les communes les plus peuplées sont les moins touristiques : les deux "
        f"classements sont presque inversés (ρ de Spearman = {fr(rho, 2)}, p = "
        f"{fr(p, 3)}, 8 communes). Les résidences secondaires font {fr(part_rs, 0)} % "
        "des lits du territoire. Un lit n'est pas un touriste : c'est une capacité "
        "d'accueil, pas une fréquentation."
    )

with onglets[2]:
    st.subheader("Les communes peuplées ou touristiques ont-elles une autre nature ?")
    a, b = st.columns(2)
    x = a.selectbox("Pression humaine (axe horizontal)", PRESSIONS, format_func=NOMS.get)
    y = b.selectbox("Biodiversité observée (axe vertical)", BIODIVERSITE, format_func=NOMS.get)
    base = alt.Chart(selection).encode(
        x=alt.X(f"{x}:Q", title=UNITES[x]),
        y=alt.Y(f"{y}:Q", title=UNITES[y]),
        tooltip=[
            "commune",
            alt.Tooltip(f"{x}:Q", format=".2f"),
            alt.Tooltip(f"{y}:Q", format=".2f"),
        ],
    )
    nuage = base.mark_circle(size=140, color="#0E7C86") + base.mark_text(
        align="left", dx=8, dy=-6
    ).encode(text="commune:N")
    st.altair_chart(
        nuage.properties(title=f"{NOMS[y]} selon {NOMS[x].lower()}", height=380), width="stretch"
    )
    if len(selection) >= 4:
        rho, p = classement(selection[x], selection[y])
        m1, m2, m3 = st.columns(3)
        m1.metric("ρ de Spearman", fr(rho, 2), border=True)
        m2.metric("p-valeur", fr(p, 3), border=True)
        m3.metric("Communes comparées", len(selection), border=True)
        st.markdown(f"**Lecture :** {lecture(rho)}.")
    st.caption(
        "ρ compare le classement des communes selon les deux axes : +1 même ordre, −1 "
        "ordre inversé, 0 aucun lien. Avec 8 communes, un ρ fort reste fragile, et un "
        "lien ne prouve pas une cause : stations et haute montagne vont ensemble."
    )
    with st.expander("Toutes les comparaisons (8 communes)"):
        st.dataframe(correlations(kpis), hide_index=True, width="stretch")

with onglets[3]:
    st.subheader("Les espèces observées")
    f1, f2, f3 = st.columns(3)
    source = f1.radio(
        "Source",
        ["atlas", "onm"],
        horizontal=True,
        format_func={"atlas": "Atlas Biodiv'AURA", "onm": "Observatoire des mammifères"}.get,
    )
    groupes = sorted(especes.loc[especes["source"] == source, "groupe"].unique())
    groupe = f2.multiselect(
        "Groupe", groupes, default=["Mammifères"] if "Mammifères" in groupes else groupes[:1]
    )
    annees = f3.slider(
        "Dernière observation (période)", 1950, date.today().year, (1990, date.today().year)
    )
    filtre = especes[
        (especes["source"] == source)
        & especes["commune"].isin(choix)
        & especes["annee_derniere_obs"].between(*annees)
    ]
    if groupe:
        filtre = filtre[filtre["groupe"].isin(groupe)]
    top = (
        filtre.groupby("nom_affiche", as_index=False)["nb_observations"]
        .sum()
        .nlargest(15, "nb_observations")
    )
    st.altair_chart(
        alt.Chart(top)
        .mark_bar(color="#2E8B62")
        .encode(
            y=alt.Y("nom_affiche:N", sort="-x", title=None, axis=AXE),
            x=alt.X("nb_observations:Q", title="nombre d'observations"),
            tooltip=["nom_affiche", alt.Tooltip("nb_observations:Q", format=",")],
        )
        .properties(
            title="Les 15 espèces les plus observées (communes et filtres choisis)", height=380
        ),
        width="stretch",
    )
    st.caption(f"{fr(len(filtre), 0)} taxons retenus par les filtres.")

    liste_nom = st.radio(
        "Espèces emblématiques", ["Grands mammifères", "Plantes des Alpes"], horizontal=True
    )
    repere, src = (
        (GRANDE_FAUNE, "onm") if liste_nom == "Grands mammifères" else (FLORE_EMBLEMATIQUE, "atlas")
    )
    emble = especes[
        (especes["source"] == src) & especes["espece"].isin(repere) & especes["commune"].isin(choix)
    ]
    emble = emble.groupby(["espece", "commune"], as_index=False)["nb_observations"].sum()
    emble["nom"] = emble["espece"].map(repere)
    carte = alt.Chart(emble).encode(
        x=alt.X(
            "commune:N",
            sort=list(selection["commune"]),
            title=None,
            axis=alt.Axis(labelAngle=-30, labelLimit=200),
        ),
        y=alt.Y("nom:N", sort=list(repere.values()), title=None, axis=AXE),
    )
    st.altair_chart(
        (
            carte.mark_rect().encode(
                color=alt.Color(
                    "nb_observations:Q",
                    scale=alt.Scale(type="log", scheme="greens"),
                    title="observations",
                )
            )
            + carte.mark_text(fontSize=11).encode(text="nb_observations:Q")
        ).properties(
            title=f"{liste_nom} : nombre d'observations par commune "
            "(case vide : aucune observation)",
            height=360,
        ),
        width="stretch",
    )

    compare = comparaison_mammiferes(especes)
    compare["commune"] = compare["code_insee"].map(CFG.communes)
    compte = (
        compare[compare["commune"].isin(choix)]
        .groupby(["commune", "origine"], as_index=False, observed=True)
        .size()
    )
    st.altair_chart(
        alt.Chart(compte)
        .mark_bar()
        .encode(
            y=alt.Y("commune:N", sort=list(selection["commune"]), title=None, axis=AXE),
            x=alt.X("size:Q", title="espèces de mammifères (nombre)"),
            color=alt.Color(
                "origine:N",
                title="Signalée par",
                scale=alt.Scale(range=["#0E7C86", "#B0BEC5", "#C8553D"]),
            ),
            tooltip=["commune", "origine", alt.Tooltip("size:Q", title="espèces")],
        )
        .properties(
            title="Mammifères de chaque commune selon la source qui les signale", height=260
        ),
        width="stretch",
    )
    colonnes_table = [
        "commune",
        "groupe",
        "nom_affiche",
        "nom_scientifique",
        "nb_observations",
        "annee_derniere_obs",
    ]
    st.download_button(
        "Télécharger la liste filtrée (CSV)",
        filtre[colonnes_table].to_csv(index=False).encode("utf-8"),
        file_name="especes_filtrees.csv",
        mime="text/csv",
    )

with onglets[4]:
    st.subheader("Évolution des indicateurs d'une collecte à l'autre")
    kpi = st.selectbox(
        "Indicateur", [*DEFINITIONS, "nb_observations", "nb_especes"], format_func=NOMS.get
    )
    dates = sorted(historique["date_collecte"].unique())
    suivi = historique[historique["commune"].isin(choix)]
    st.altair_chart(
        alt.Chart(suivi)
        .mark_line(point=True)
        .encode(
            x=alt.X("date_collecte:T", title="date de collecte"),
            y=alt.Y(f"{kpi}:Q", title=UNITES[kpi]),
            color=alt.Color("commune:N", title="Commune"),
            tooltip=["commune", "date_collecte", alt.Tooltip(f"{kpi}:Q", format=".2f")],
        )
        .properties(title=f"{NOMS[kpi]} à chaque collecte", height=360),
        width="stretch",
    )
    if len(dates) < 2:
        st.info(
            "Une seule collecte pour l'instant : chaque rafraîchissement hebdomadaire "
            "ajoute un point à la courbe."
        )
    st.caption(f"{len(dates)} collecte(s) : {', '.join(date_fr(d) for d in dates)}.")

with onglets[5]:
    st.subheader("Qualité des données")
    lignes_brutes = collecte["lignes"]
    q1, q2, q3, q4 = st.columns(4)
    q1.metric(
        "Fichiers reçus",
        f"{collecte['fichiers_recus']} / {collecte['fichiers_demandes']}",
        border=True,
    )
    q2.metric("Lignes d'espèces", fr(lignes_brutes["especes"], 0), border=True)
    q3.metric("Doublons retirés", fr(lignes_brutes["doublons_retires"], 0), border=True)
    q4.metric("Âge de la collecte", f"{etat['age_jours']} jours", border=True)

    comptes = pd.DataFrame(collecte["lignes_par_source"]).T
    comptes.index = comptes.index.map(CFG.communes)
    st.markdown(
        "**Lignes lues par source et par commune.** Une case à 0 veut dire qu'une "
        "source n'a rien renvoyé : c'est la panne la plus probable d'un scraper."
    )
    st.dataframe(comptes, width="stretch")

    parts = pd.DataFrame(
        {
            "code_insee": list(collecte["part_taxons_extraits"]),
            "part": [100 * v for v in collecte["part_taxons_extraits"].values()],
        }
    )
    parts["commune"] = parts["code_insee"].map(CFG.communes)
    seuil = (
        alt.Chart(pd.DataFrame({"s": [100 * PART_MIN_TAXONS]}))
        .mark_rule(color="#C8553D", strokeDash=[4, 4])
        .encode(x="s:Q")
    )
    q5, q6 = st.columns(2)
    q5.altair_chart(
        (
            alt.Chart(parts)
            .mark_bar(color="#0E7C86")
            .encode(
                y=alt.Y("commune:N", title=None, axis=AXE),
                x=alt.X(
                    "part:Q",
                    title="taxons lus / compteur de la page (%)",
                    scale=alt.Scale(domain=[90, 100.5], clamp=True),
                ),
                tooltip=["commune", alt.Tooltip("part:Q", format=".2f")],
            )
            + seuil
        ).properties(title="Pages de l'atlas lues en entier ? (seuil 98 %)", height=300),
        width="stretch",
    )
    manquants = pd.DataFrame(
        {"colonne": list(especes.columns), "part": 100 * especes.isna().mean().values}
    )
    q6.altair_chart(
        alt.Chart(manquants)
        .mark_bar(color="#56666E")
        .encode(
            y=alt.Y("colonne:N", sort="-x", title=None, axis=AXE),
            x=alt.X("part:Q", title="valeurs manquantes (%)"),
            tooltip=["colonne", alt.Tooltip("part:Q", format=".1f")],
        )
        .properties(title="Valeurs manquantes par colonne (table des espèces)", height=360),
        width="stretch",
    )
    st.caption(
        "Le nom français manque pour un taxon sur trois : les sites ne l'affichent pas "
        "pour beaucoup d'insectes, de mousses et de champignons. Il est gardé vide."
    )

    resume = charger_monitoring()
    if resume is None:
        st.warning(
            "Le monitoring n'a pas encore été lancé : uv run python -m biodiv_mont_blanc.monitoring"
        )
    else:
        st.markdown(
            f"**Dernier monitoring** : {resume['generated_at'][:16].replace('T', ' ')} UTC."
        )
        controles = pd.DataFrame(
            [
                {
                    "contrôle": "fraîcheur (bloquant)",
                    "seuil": f"{resume['fraicheur']['seuil_jours']:.0f} jours",
                    "résultat": f"{resume['fraicheur']['age_jours']} jours",
                    "ok": resume["fraicheur"]["ok"],
                },
                {
                    "contrôle": "complétude (bloquant)",
                    "seuil": "40 fichiers, aucune source vide",
                    "résultat": f"{resume['completude']['fichiers_recus']} fichiers",
                    "ok": resume["completude"]["ok"],
                },
                {
                    "contrôle": "observations cumulées (bloquant)",
                    "seuil": f"baisse de moins de {CFG.baisse_max_observations:.0%}",
                    "résultat": resume["compteurs_cumules"]["comparaison"],
                    "ok": resume["compteurs_cumules"]["ok"],
                },
                *[
                    {
                        "contrôle": f"dérive de {col} (signalée)",
                        "seuil": fr(d["seuil"], 1),
                        "résultat": f"score {fr(d['score'], 3)}",
                        "ok": not d["derive"],
                    }
                    for col, d in resume["derive"].items()
                ],
            ]
        )
        st.dataframe(
            controles,
            hide_index=True,
            width="stretch",
            column_config={"ok": st.column_config.CheckboxColumn("ok")},
        )
        variations = resume["variation_kpis"]["variations"]
        if variations:
            st.markdown(
                f"Indicateurs qui ont bougé de plus de {SEUIL_VARIATION_KPI:.0%} "
                f"({resume['variation_kpis']['comparaison']}) :"
            )
            st.json(variations)
        st.caption(
            "Dérive : distance de Wasserstein (Evidently) entre la collecte du jour et la "
            "copie figée de référence. La page Evidently complète est jointe à chaque "
            "exécution du workflow GitHub (artefact monitoring-report)."
        )
