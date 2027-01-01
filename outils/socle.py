"""Le dessin de base : police Inter embarquée, texte mesuré, cartes. Repris du profil du 30/12/2026."""
import base64
import io
from html import escape
from pathlib import Path

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ICI = Path(__file__).parent
BLOCS = ICI.parent / "blocs"
BLOCS.mkdir(exist_ok=True)
L, MARGE, TEL, SORTIE = 846, 32, False, BLOCS
NUIT, BORD, FILET = "#040917", "#16233f", "#2b4276"
BLANC, CLAIR, DOUX, REPERE, SECOND = "#ffffff", "#eaf2fd", "#a9b8d6", "#9fb4dc", "#8ea3cc"
FINE = "\u202f"


class Graisse:
    """Une graisse fixe d'Inter : ses largeurs pour mesurer, ses octets pour l'embarquer."""

    def __init__(self, graisse, optique):
        police = TTFont(ICI / "Inter-latin.woff2")
        axes = {a.axisTag for a in police["fvar"].axes}
        police = instantiateVariableFont(police, {"wght": graisse, **({"opsz": optique} if "opsz" in axes else {})})
        police.flavor = None
        tampon = io.BytesIO()
        police.save(tampon)
        self.octets = tampon.getvalue()
        table, avances = police.getBestCmap(), police["hmtx"]
        self.unite = police["head"].unitsPerEm
        self.avances = {code: avances[nom][0] for code, nom in table.items()}

    def largeur(self, texte, taille, approche=0.0):
        return sum(self.avances[ord(c)] for c in texte) / self.unite * taille + approche * taille * len(texte)

    def reduite(self, lettres):
        police = TTFont(io.BytesIO(self.octets))
        outil = Subsetter(Options(layout_features=[], hinting=False, name_IDs=[1, 2], notdef_outline=True))
        outil.populate(unicodes=[ord(c) for c in lettres])
        outil.subset(police)
        police.flavor = "woff2"
        tampon = io.BytesIO()
        police.save(tampon)
        return base64.b64encode(tampon.getvalue()).decode()


_graisses = {}


def graisse(g, taille):
    cle = (g, 32 if taille >= 24 else 14)
    if cle not in _graisses:
        _graisses[cle] = Graisse(*cle)
    return cle, _graisses[cle]


def couper(texte, taille, g, largeur, approche=0.0):
    """Coupe un texte en lignes qui tiennent dans la largeur."""
    _, police = graisse(g, taille)
    lignes, ligne = [], ""
    for mot in texte.split(" "):
        essai = f"{ligne} {mot}".strip()
        if ligne and police.largeur(essai, taille, approche) > largeur:
            lignes.append(ligne)
            ligne = mot
        else:
            ligne = essai
    return lignes + [ligne]


class Bloc:
    def __init__(self, hauteur, titre, largeur=None):
        self.l, self.h, self.titre, self.corps, self.lettres, self.css = largeur or L, hauteur, titre, [], {}, ""

    def carte(self, x=0, y=0, l=None, h=None, fond=NUIT, bord=BORD, rayon=14):
        l, h = l or self.l, h or self.h
        self.corps.append(f'<rect x="{x + 0.5}" y="{y + 0.5}" width="{l - 1}" height="{h - 1}" rx="{rayon}" fill="{fond}" stroke="{bord}"/>')

    def texte(self, x, base, texte, taille, g=400, couleur=BLANC, approche=0.0, ancre="start", jeu=None):
        cle, police = graisse(g, taille)
        self.lettres.setdefault(cle, set()).update(jeu or texte)
        serre = f' letter-spacing="{approche * taille:.2f}"' if approche else ""
        self.corps.append(
            f'<text x="{x:.1f}" y="{base:.1f}" font-family="K{cle[0]}o{cle[1]},Inter,system-ui,sans-serif" font-weight="{g}" '
            f'font-size="{taille}" fill="{couleur}"{serre} text-anchor="{ancre}">{escape(texte)}</text>'
        )
        return 0 if jeu else police.largeur(texte, taille, approche)

    def lignes(self, x, haut, lignes, taille, interligne, **reglages):
        """Pose des lignes à partir du haut de leur boîte, comme en CSS. Rend le bas de la boîte."""
        pas = interligne * taille
        for i, ligne in enumerate(lignes):
            self.texte(x, haut + i * pas + (pas - 1.21 * taille) / 2 + 0.969 * taille, ligne, taille, **reglages)
        return haut + len(lignes) * pas

    def ajouter(self, balise):
        self.corps.append(balise)

    def ecrire(self, chemin):
        polices = "".join(
            f'@font-face{{font-family:"K{g}o{o}";font-weight:{g};src:url(data:font/woff2;base64,{_graisses[(g, o)].reduite(lettres)}) format("woff2")}}'
            for (g, o), lettres in sorted(self.lettres.items())
        )
        repos = "@media (prefers-reduced-motion:reduce){.a{animation:none!important}}" if self.css else ""
        chemin.write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.l}" height="{round(self.h)}" viewBox="0 0 {self.l} {round(self.h)}" '
            f'role="img" aria-label="{escape(self.titre)}"><title>{escape(self.titre)}</title>'
            f"<style>{polices}{self.css}{repos}</style>{''.join(self.corps)}</svg>\n"
        )
        print(chemin.name, round(chemin.stat().st_size / 1024), "ko")


