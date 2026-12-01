import pandas as pd
from lxml import etree

NS = {"t": "http://www.tei-c.org/ns/1.0"}


def _first(root, xpath):
    """Premier résultat XPath, nettoyé (texte ou valeur d'attribut), sinon None."""
    res = root.xpath(xpath, namespaces=NS)
    if not res:
        return None
    r = res[0]
    txt = r if isinstance(r, str) else "".join(r.itertext())
    txt = " ".join(txt.split())
    return txt or None


import re
from copy import deepcopy
from lxml import etree

TEI = "http://www.tei-c.org/ns/1.0"
NS = {"t": TEI}

def _clean(s):
    return re.sub(r"\s+", " ", s).strip()

def _extract_text(root):
    """Texte du <body> : un vers (ou paragraphe) par ligne, sans didascalies ni notes.
    Les vers partagés entre locuteurs (part=I/M/F) sont recollés."""
    body = root.find(".//t:text/t:body", namespaces=NS)
    if body is None:
        return None

    body = deepcopy(body)
    # with_tail=False : on garde le texte qui suit l'élément supprimé
    etree.strip_elements(body, f"{{{TEI}}}stage", f"{{{TEI}}}note", with_tail=False)

    lines, last_n = [], None
    for u in body.xpath(".//t:l | .//t:p", namespaces=NS):
        line = _clean("".join(u.itertext()))
        if not line:
            continue
        n = u.get("n")
        if u.get("part") in ("M", "F") and lines and n is not None and n == last_n:
            lines[-1] += " " + line      # suite d'un vers déjà commencé
        else:
            lines.append(line)
        last_n = n

    return "\n".join(lines)

def tei_to_df(xml_path):
    """Renvoie un DataFrame d'une ligne : title, author, date, genre."""
    root = etree.parse(xml_path).getroot()

    title = _first(root, ".//t:titleStmt/t:title[not(@type)]")
    genre = _first(root, ".//t:titleStmt/t:title[@type='sub']")

    # Auteur : "Prénom Nom", sinon le texte brut de <author>
    forename = _first(root, ".//t:titleStmt/t:author/t:persName/t:forename") or ""
    surname = _first(root, ".//t:titleStmt/t:author/t:persName/t:surname") or ""
    author = f"{forename} {surname}".strip() or _first(root, ".//t:titleStmt/t:author")

    # Date : impression, à défaut docDate, à défaut première représentation
    date = (_first(root, ".//t:event[@type='print']/@when")
            or _first(root, ".//t:docDate/@when")
            or _first(root, ".//t:event[@type='premiere']/@when"))
    year = pd.to_numeric(date[:4], errors="coerce") if date else pd.NA

    return pd.DataFrame([{
        "title": title,
        "author": author,
        "date": year,
        "genre": genre,
        "text": _extract_text(root)
    }]).astype({"date": "Int64"})