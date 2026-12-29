"""Fabrique les blocs animés du profil : des fichiers SVG autonomes, police et image comprises.
Un README GitHub n'accepte ni JavaScript ni police externe, donc tout est dans chaque fichier.
À relancer après un changement de texte : uv run --with fonttools --with brotli outils/fabriquer.py
La bannière et le bloc Activité existent en deux largeurs : 846 px pour un écran large, 360 px pour un téléphone (dossier blocs/tel).
Le bloc Activité est un gabarit (outils/activite*.gabarit.svg), rempli chaque nuit par outils/activite.mjs."""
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


def encarter(b, dessin):
    """Dessine le contenu, mesure sa hauteur, puis glisse la carte dessous."""
    avant, b.corps = b.corps, []
    b.h = dessin() + (24 if TEL else 30)
    contenu, b.corps = b.corps, avant
    b.carte()
    b.corps += contenu


def banniere():
    """Le Bowtie seul, sans texte : le nom et le reste sont du vrai texte dans le README."""
    h, h_image = (170, 250) if TEL else (240, L * 760 / 2000)
    k = h_image / 760
    x0, y0 = (L - 2000 * k) / 2, (h - h_image) / 2
    b = Bloc(h, "Le Bowtie en fils lumineux : les fils se resserrent jusqu’à la signature, puis s’ouvrent.")
    image = base64.b64encode((ICI / "panorama.jpg").read_bytes()).decode()
    b.css = (
        "@keyframes fil{from{stroke-dashoffset:100}to{stroke-dashoffset:0}}"
        "@keyframes souffle{0%,100%{opacity:.3}50%{opacity:.95}}"
        ".f{animation:fil 7s linear infinite}.n{animation:souffle 4.5s ease-in-out infinite}"
    )
    b.ajouter(
        f'<defs><clipPath id="coins"><rect width="{L}" height="{h}" rx="14"/></clipPath>'
        '<radialGradient id="coeur"><stop offset="0" stop-color="#eaf2fd" stop-opacity=".55"/><stop offset=".55" stop-color="#7aa5f5" stop-opacity=".18"/>'
        '<stop offset="1" stop-color="#7aa5f5" stop-opacity="0"/></radialGradient></defs>'
        f'<g clip-path="url(#coins)"><rect width="{L}" height="{h}" fill="{NUIT}"/>'
        f'<image href="data:image/jpeg;base64,{image}" x="{x0:.1f}" y="{y0:.1f}" width="{2000 * k:.1f}" height="{h_image:.1f}"/>'
        f'<g transform="translate({x0:.1f} {y0:.1f}) scale({k:.4f})" fill="none" stroke-linecap="round">'
    )
    fils = [
        ("M-20 140C500 240 800 370 1000 380S1550 300 2020 150", CLAIR, 3.5, 3, 7, 0),
        ("M-20 300C450 340 800 376 1000 380S1500 420 2020 520", "#b7c9e9", 3, 2.5, 9, -3),
        ("M-20 480C500 440 820 386 1000 380S1500 350 2020 260", CLAIR, 3, 2, 6, -1.5),
        ("M-20 600C520 520 820 392 1000 380S1560 470 2020 640", "#7aa5f5", 3.5, 3.5, 10, -6),
        ("M-20 220C480 300 800 372 1000 380S1540 400 2020 400", CLAIR, 2.5, 2, 8, -4.5),
    ]
    for trace, couleur, trait, eclat, duree, depart in fils:
        b.ajouter(
            f'<path class="a f" pathLength="100" d="{trace}" stroke="{couleur}" stroke-width="{trait}" '
            f'stroke-dasharray="{eclat} {100 - eclat}" style="animation-duration:{duree}s;animation-delay:{depart}s"/>'
        )
    b.ajouter(f'</g><ellipse class="a n" cx="{L / 2}" cy="{h / 2}" rx="{290 * k:.0f}" ry="{160 * k:.0f}" fill="url(#coeur)"/></g>')
    b.ecrire(SORTIE / "banniere.svg")


def activite():
    """Le gabarit : {{TOTAL}}, {{DEBUT}}, {{FIN}} et <!--BARRES--> sont remplis par outils/activite.mjs.
    Les mesures du graphique (x, largeur, hauteur, pied, écart) sont écrites dans le gabarit, activite.mjs les y lit."""
    b = Bloc(0, "Activité sur GitHub : {{TOTAL}} contributions en 12 mois, une barre par semaine.")
    large, haut_barres = L - 2 * MARGE, 100 if TEL else 120
    b.css = f"@keyframes trajet{{to{{transform:translateX({large - 2}px)}}}}.t{{animation:trajet 7s linear infinite}}"
    chiffres, mois = "0123456789\u00a0", "0123456789 .abcdefijlmnoprstuvéû"

    def dessin():
        bas = b.lignes(MARGE, MARGE - 2, ["Activité sur GitHub"], 13, 1.4, g=500, couleur=REPERE)
        b.texte(MARGE, bas + 6 + 38, "{{TOTAL}}", 44, g=600, approche=-0.045, jeu=chiffres)
        bas += 6 + 44
        if TEL:
            bas = b.lignes(MARGE, bas + 6, ["contributions en 12 mois, une barre par semaine"], 13, 1.5, couleur=DOUX)
        else:
            b.lignes(L - MARGE, bas - 42, ["contributions en 12 mois", "une barre par semaine"], 14, 1.5, couleur=DOUX, ancre="end")
        sommet = bas + 22
        pied = sommet + haut_barres
        b.ajouter(
            f'<!--MESURES {MARGE} {large} {haut_barres} {pied:.0f} {2 if TEL else 3}--><!--BARRES-->'
            f'<g class="a t"><rect x="{MARGE - 6}" y="{sommet:.0f}" width="14" height="{haut_barres}" fill="#7aa5f5" opacity=".22"/>'
            f'<rect x="{MARGE}" y="{sommet:.0f}" width="2" height="{haut_barres}" fill="{CLAIR}" opacity=".85"/></g>'
        )
        b.texte(MARGE, pied + 36, "{{DEBUT}}", 13, couleur=SECOND, jeu=mois)
        b.texte(L - MARGE, pied + 36, "{{FIN}}", 13, couleur=SECOND, ancre="end", jeu=mois)
        return pied + 40

    encarter(b, dessin)
    b.ecrire(ICI / ("activite-tel.gabarit.svg" if TEL else "activite.gabarit.svg"))


def pastille(fichier, nom, plein=False, hauteur=44):
    """Une pastille sombre, lisible sur le thème clair comme sur le thème sombre de GitHub."""
    g = 600 if plein else 500
    l = round(graisse(g, 14)[1].largeur(nom, 14) + 36)
    b = Bloc(hauteur, nom, largeur=l)
    b.carte(fond=CLAIR if plein else NUIT, bord=CLAIR if plein else FILET, rayon=hauteur / 2 - 0.5)
    b.texte(18, hauteur / 2 + 5, nom, 14, g=g, couleur=NUIT if plein else CLAIR)
    b.ecrire(BLOCS / f"{fichier}.svg")


for L, MARGE, TEL, SORTIE in ((846, 32, False, BLOCS), (360, 24, True, BLOCS / "tel")):
    SORTIE.mkdir(exist_ok=True)
    banniere()
    activite()
for nom in ("HubSpot", "n8n", "Clay", "Cargo", "Claude"):
    pastille(f"outil-{nom.lower()}", nom, hauteur=36)
for fichier, nom, plein in (("contact-site", "kaioaraujo.fr", True), ("contact-linkedin", "LinkedIn", False), ("contact-mail", "hello@kaioaraujo.fr", False)):
    pastille(fichier, nom, plein)
