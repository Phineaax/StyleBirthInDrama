import html
import zlib

import pandas as pd
import streamlit as st

from couleurs import BEIGE, BLEU, OCRE, ROUGE, VERT

st.set_page_config(page_title="Annotation de genres", page_icon="🏷️", layout="wide")

GENRE_COL = "genre_flattened"
COUNT_COL = "count"
NEW_COL = "genre_associe"


# ---------- Charte graphique (dérivée de couleurs.py) ----------
def mix(c1: str, c2: str, t: float) -> str:
    """Mélange deux couleurs hex : t=0 -> c1, t=1 -> c2."""
    a = [int(c1[i : i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i : i + 2], 16) for i in (1, 3, 5)]
    return "#%02X%02X%02X" % tuple(round(x * (1 - t) + y * t) for x, y in zip(a, b))


BEIGE_FONCE = mix(BEIGE, OCRE, 0.18)
BRUN = mix(OCRE, "#000000", 0.7)  # marron foncé pour titres et libellés
PAPIER = mix(BEIGE, "#FFFFFF", 0.55)
SURLIGNE = mix(PAPIER, OCRE, 0.28)
ACCENTS = [ROUGE, BLEU, OCRE, VERT]

st.markdown(
    f"""<style>
.stApp {{ background: {BEIGE}; }}
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stSidebar"] {{ background: {BEIGE_FONCE}; border-right: 2px solid {OCRE}; }}
.stApp {{ color-scheme: light; }}
.stApp h1, .stApp h2, .stApp h3, .stApp h4,
[data-testid="stHeading"], [data-testid="stHeading"] *,
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {{
  color: {BRUN} !important; font-family: Georgia, 'Times New Roman', serif; }}
h1 {{ border-bottom: 3px solid {OCRE}; padding-bottom: .3rem; }}
[data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] *,
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] *,
[data-testid="stMetricValue"], [data-testid="stCaptionContainer"],
button[data-baseweb="tab"] p {{ color: {BRUN}; }}
button[data-baseweb="tab"][aria-selected="true"] p {{ color: {ROUGE}; }}

button[data-testid="stBaseButton-secondary"], .stDownloadButton button {{
  background: {PAPIER}; color: {VERT}; border: 1.5px solid {VERT}; }}
button[data-testid="stBaseButton-secondary"]:hover, .stDownloadButton button:hover {{
  border-color: {ROUGE}; color: {ROUGE}; }}
button[data-testid="stBaseButton-primary"] {{
  background: {ROUGE}; border: 1.5px solid {ROUGE}; }}
button[data-testid="stBaseButton-primary"] p {{ color: {BEIGE}; }}
button[data-testid="stBaseButton-primary"]:hover {{ background: {VERT}; border-color: {VERT}; }}
button[data-baseweb="tab"][aria-selected="true"] {{ color: {ROUGE}; }}
div[data-baseweb="tab-highlight"] {{ background-color: {ROUGE}; }}

.card {{ background: {PAPIER}; border: 1.5px solid {VERT}; border-radius: 6px;
  padding: 20px 24px; margin-bottom: 14px; box-shadow: 5px 5px 0 {OCRE}; }}
.card-top {{ display: flex; justify-content: space-between; color: {BLEU};
  font-size: .8rem; text-transform: uppercase; letter-spacing: .07em; }}
.card-genre {{ font-family: Georgia, 'Times New Roman', serif; font-size: 2.4rem;
  font-weight: 700; color: {VERT}; margin: 8px 0 6px; line-height: 1.15; }}
.card-meta {{ display: flex; gap: 12px; align-items: center; color: {VERT}; }}
.badge {{ padding: 2px 10px; border-radius: 999px; font-size: .8rem; font-weight: 600; }}
.badge-ok {{ background: {VERT}; color: {BEIGE}; }}
.badge-todo {{ background: {OCRE}; color: {VERT}; }}
.bar {{ height: 8px; background: {BEIGE_FONCE}; border-radius: 999px; margin-top: 16px; overflow: hidden; }}
.bar > div {{ height: 100%; background: {ROUGE}; }}

.typo {{ background: {PAPIER}; border: 1px solid {mix(VERT, BEIGE, .75)}; border-left: 6px solid {VERT};
  border-radius: 4px; padding: 10px 14px; margin-bottom: 10px; }}
.typo-new {{ background: {SURLIGNE}; box-shadow: 0 0 0 2px {OCRE}; }}
.typo-head {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; }}
.typo-label {{ font-family: Georgia, 'Times New Roman', serif; font-size: 1.15rem;
  font-weight: 700; color: {BRUN}; }}
.typo-flag {{ background: {OCRE}; color: {VERT}; font-size: .65rem; font-weight: 700;
  text-transform: uppercase; letter-spacing: .06em; padding: 2px 8px; border-radius: 999px; }}
.typo-meta {{ color: {BLEU}; font-size: .8rem; margin-top: 2px; }}
.chip {{ display: inline-block; background: {BEIGE_FONCE}; color: {VERT}; border-radius: 999px;
  padding: 2px 10px; font-size: .78rem; margin: 6px 5px 0 0; }}
.chip b {{ color: {ROUGE}; font-weight: 600; margin-left: 3px; }}
.typo-empty {{ border: 1.5px dashed {OCRE}; border-radius: 6px; padding: 18px; color: {BLEU}; }}
</style>""",
    unsafe_allow_html=True,
)


# ---------- Chargement ----------
def load_csv(file) -> pd.DataFrame:
    # sep=None : détecte automatiquement "," ou ";"
    df = pd.read_csv(file, sep=None, engine="python")
    missing = {GENRE_COL, COUNT_COL} - set(df.columns)
    if missing:
        raise ValueError(f"Colonnes manquantes : {', '.join(sorted(missing))}")
    df[COUNT_COL] = pd.to_numeric(df[COUNT_COL], errors="coerce").fillna(0).astype(int)
    if NEW_COL not in df.columns:
        df[NEW_COL] = ""
    df[NEW_COL] = df[NEW_COL].fillna("").astype(str)
    return df.sort_values(COUNT_COL, ascending=False).reset_index(drop=True)


def fmt(n: int) -> str:
    return f"{n:,}".replace(",", " ")


# ---------- Callbacks ----------
def go(i: int):
    df = st.session_state.df
    st.session_state.idx = max(0, min(len(df) - 1, i))
    st.session_state.label_input = df.at[st.session_state.idx, NEW_COL]


def validate():
    i = st.session_state.idx
    df = st.session_state.df
    label = st.session_state.label_input.strip()
    df.at[i, NEW_COL] = label
    if label:
        st.session_state.last_saved = label
        st.toast(f"« {df.at[i, GENRE_COL]} » → « {label} »", icon="✅")
    else:
        st.toast(f"Annotation retirée pour « {df.at[i, GENRE_COL]} »", icon="🧹")
    go(i + 1)


def clear_label():
    st.session_state.label_input = ""


def set_label(value: str):
    st.session_state.label_input = value


def next_unannotated():
    df = st.session_state.df
    todo = df.index[df[NEW_COL] == ""]
    if len(todo):
        go(int(todo[0]))


# ---------- Composants HTML ----------
def card_html(genre: str, n: int, current: str, pos: int, total: int, done: int) -> str:
    pct = int(100 * done / total) if total else 0
    badge = (
        f'<span class="badge badge-ok">→ {html.escape(current)}</span>'
        if current
        else '<span class="badge badge-todo">non annoté</span>'
    )
    return (
        '<div class="card">'
        f'<div class="card-top"><span>Ligne {pos} / {total}</span><span>{done} annotées ({pct} %)</span></div>'
        f'<div class="card-genre">{html.escape(genre)}</div>'
        f'<div class="card-meta"><span>{fmt(n)} occurrences</span>{badge}</div>'
        f'<div class="bar"><div style="width:{pct}%"></div></div>'
        "</div>"
    )


def typology_html(df: pd.DataFrame, last: str | None) -> str:
    sub = df[df[NEW_COL] != ""]
    if sub.empty:
        return (
            '<div class="typo-empty">Aucune annotation pour l’instant. '
            "Chaque genre validé apparaîtra ici, regroupé par genre associé.</div>"
        )

    groups = []
    for label, g in sub.groupby(NEW_COL):
        g = g.sort_values(COUNT_COL, ascending=False)
        groups.append((label, int(g[COUNT_COL].sum()), list(zip(g[GENRE_COL], g[COUNT_COL]))))
    # Dernier ajout épinglé en tête, puis tri par volume décroissant
    groups.sort(key=lambda x: (x[0] != last, -x[1]))

    out = []
    for label, total, sources in groups:
        color = ACCENTS[zlib.crc32(label.encode()) % len(ACCENTS)]
        is_new = label == last
        chips = "".join(
            f'<span class="chip">{html.escape(str(s))}<b>{fmt(int(n))}</b></span>' for s, n in sources[:10]
        )
        if len(sources) > 10:
            chips += f'<span class="chip">+{len(sources) - 10}</span>'
        flag = '<span class="typo-flag">dernier ajout</span>' if is_new else ""
        out.append(
            f'<div class="typo{" typo-new" if is_new else ""}" style="border-left-color:{color}">'
            f'<div class="typo-head"><span class="typo-label">{html.escape(label)}</span>{flag}</div>'
            f'<div class="typo-meta">{len(sources)} genre{"s" if len(sources) > 1 else ""} · {fmt(total)} occurrences</div>'
            f"{chips}</div>"
        )
    return "".join(out)


# ---------- Sidebar ----------
with st.sidebar:
    st.header("📂 Données")
    uploaded = st.file_uploader(f"CSV ({GENRE_COL}, {COUNT_COL})", type=["csv"])

if uploaded is not None:
    file_key = f"{uploaded.name}-{uploaded.size}"
    if st.session_state.get("file_key") != file_key:
        try:
            st.session_state.df = load_csv(uploaded)
        except Exception as e:
            st.error(f"Impossible de lire le fichier : {e}")
            st.stop()
        st.session_state.file_key = file_key
        st.session_state.idx = 0
        st.session_state.last_saved = None
        st.session_state.table_version = 0
        st.session_state.label_input = st.session_state.df.at[0, NEW_COL]

if "df" not in st.session_state:
    st.title("🏷️ Annotation de genres")
    st.info(f"Charge un CSV avec les colonnes `{GENRE_COL}` et `{COUNT_COL}` dans la barre latérale.")
    st.stop()

df: pd.DataFrame = st.session_state.df
total = len(df)
done = int((df[NEW_COL] != "").sum())

with st.sidebar:
    st.metric("Annotées", f"{done} / {total}")
    st.download_button(
        "⬇️ Télécharger le CSV annoté",
        df.to_csv(index=False).encode("utf-8"),
        file_name="genres_annotes.csv",
        mime="text/csv",
        use_container_width=True,
    )
    st.button("⏭️ Prochaine non annotée", on_click=next_unannotated, use_container_width=True)

st.title("🏷️ Annotation de genres")
tab_one, tab_table = st.tabs(["Annotation une par une", "Vue tableau"])

# ---------- Onglet 1 : annotation + typologie latérale ----------
with tab_one:
    left, right = st.columns([3, 2], gap="large")

    with left:
        i = st.session_state.idx
        row = df.iloc[i]
        st.markdown(
            card_html(str(row[GENRE_COL]), int(row[COUNT_COL]), row[NEW_COL], i + 1, total, done),
            unsafe_allow_html=True,
        )

        st.text_input("Genre associé", key="label_input", placeholder="Saisis le nouveau genre…")

        used = df.loc[df[NEW_COL] != "", NEW_COL].value_counts().head(4).index.tolist()
        if used:
            st.caption("Déjà utilisés :")
            cols = st.columns(len(used))
            for c, label in zip(cols, used):
                c.button(label, key=f"sug_{label}", on_click=set_label, args=(label,), use_container_width=True)

        b1, b2, b3, b4 = st.columns(4)
        b1.button("◀ Précédent", on_click=go, args=(i - 1,), disabled=i == 0, use_container_width=True)
        b2.button("Passer ▶", on_click=go, args=(i + 1,), disabled=i == total - 1, use_container_width=True)
        b3.button("🧹 Effacer", on_click=clear_label, use_container_width=True)
        b4.button("✅ Valider", on_click=validate, type="primary", use_container_width=True)

    with right:
        n_labels = df.loc[df[NEW_COL] != "", NEW_COL].nunique()
        st.subheader(f"Typologie ({n_labels})")
        with st.container(height=560, border=False):
            st.markdown(typology_html(df, st.session_state.get("last_saved")), unsafe_allow_html=True)

# ---------- Onglet 2 : tableau ----------
with tab_table:
    only_todo = st.toggle("Afficher seulement les lignes non annotées", value=False)
    view = df[df[NEW_COL] == ""] if only_todo else df
    edited = st.data_editor(
        view,
        disabled=[GENRE_COL, COUNT_COL],
        use_container_width=True,
        height=450,
        key=f"editor_{only_todo}_{st.session_state.table_version}",
    )
    # Reporte les modifications dans le DataFrame principal
    if not edited[NEW_COL].equals(view[NEW_COL]):
        st.session_state.df.loc[edited.index, NEW_COL] = edited[NEW_COL]
        st.session_state.table_version += 1  # repart d'un éditeur propre (évite le décalage de lignes filtrées)
        st.rerun()