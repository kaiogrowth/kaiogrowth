"""Fabrique les blocs animés du profil : des fichiers SVG autonomes, police et image comprises.
Un README GitHub n'accepte ni JavaScript ni police externe, donc tout est dans chaque fichier.
À relancer après un changement de texte : uv run --with fonttools --with brotli outils/fabriquer.py
Chaque bloc existe en deux largeurs : 846 px pour un écran large, 360 px pour un téléphone (dossier blocs/tel).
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
    h_image = 250 if TEL else L * 760 / 2000
    k = h_image / 760
    x0, x = (L - 2000 * k) / 2, 24 if TEL else 36
    b = Bloc(0, "Kaio Araujo. RevOps et IA, freelance, Orléans. Je mets l’IA au travail dans vos équipes commerciales, marketing et service client.")
    bas = b.lignes(x, 26 if TEL else 32, ["RevOps & IA · Freelance · Orléans"], 13, 1.4, g=500, couleur=REPERE)
    bas = b.lignes(x, bas + 10, ["Kaio Araujo"], 44 if TEL else 58, 1.02, g=600, approche=-0.045)
    taille = 17 if TEL else 19
    phrase = couper("Je mets l’IA au travail dans vos équipes commerciales, marketing et service client.", taille, 400, min(540, L - 2 * x))
    fin = b.lignes(x, bas + 12, phrase, taille, 1.45, couleur="#d5dff2")
    large = graisse(400, taille)[1].largeur(phrase[-1], taille)
    textes, b.corps = b.corps, []
    b.h = fin + (0 if TEL else -8) + h_image
    haut = b.h - h_image
    image = base64.b64encode((ICI / "panorama.jpg").read_bytes()).decode()
    b.css = (
        "@keyframes fil{from{stroke-dashoffset:100}to{stroke-dashoffset:0}}"
        "@keyframes souffle{0%,100%{opacity:.3}50%{opacity:.95}}"
        "@keyframes curseur{0%,49%{opacity:1}50%,100%{opacity:0}}"
        ".f{animation:fil 7s linear infinite}.n{animation:souffle 4.5s ease-in-out infinite}.c{animation:curseur 1.1s linear infinite}"
    )
    b.ajouter(
        f'<defs><clipPath id="coins"><rect width="{L}" height="{b.h:.0f}" rx="14"/></clipPath>'
        '<linearGradient id="fondu" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000"/><stop offset=".22" stop-color="#fff"/></linearGradient>'
        f'<mask id="haut"><rect y="{haut:.1f}" width="{L}" height="{h_image:.1f}" fill="url(#fondu)"/></mask>'
        '<radialGradient id="coeur"><stop offset="0" stop-color="#eaf2fd" stop-opacity=".55"/><stop offset=".55" stop-color="#7aa5f5" stop-opacity=".18"/>'
        '<stop offset="1" stop-color="#7aa5f5" stop-opacity="0"/></radialGradient></defs>'
        f'<g clip-path="url(#coins)"><rect width="{L}" height="{b.h:.0f}" fill="{NUIT}"/>'
        f'<image href="data:image/jpeg;base64,{image}" x="{x0:.1f}" y="{haut:.1f}" width="{2000 * k:.1f}" height="{h_image:.1f}" mask="url(#haut)"/>'
        f'<g transform="translate({x0:.1f} {haut:.1f}) scale({k:.4f})" fill="none" stroke-linecap="round">'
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
    b.ajouter(f'</g><ellipse class="a n" cx="{L / 2}" cy="{haut + h_image / 2:.1f}" rx="{290 * k:.0f}" ry="{160 * k:.0f}" fill="url(#coeur)"/>')
    b.corps += textes
    b.ajouter(f'<rect class="a c" x="{x + large + 4:.1f}" y="{fin - taille * 1.26:.1f}" width="2" height="{taille + 1}" fill="{CLAIR}"/></g>')
    b.ecrire(SORTIE / "banniere.svg")


def methode():
    b = Bloc(0, "Ma méthode. Je commence par le CRM et les process. Ensuite, je branche l’IA. 01 CRM : un CRM HubSpot structuré. 02 Process : des process écrits quelque part. 03 IA : des agents branchés sur vos données.")
    course, dedans = L - 2 * MARGE - 8, L - 2 * MARGE
    b.css = f"@keyframes trajet{{to{{transform:translateX({course}px)}}}}.t{{animation:trajet 5s cubic-bezier(.4,0,.2,1) infinite}}"
    etapes = [("01 · CRM", "Un CRM HubSpot structuré."), ("02 · Process", "Des process écrits quelque part."), ("03 · IA", "Des agents branchés sur vos données.")]

    def dessin():
        titre = 24 if TEL else 28
        bas = b.lignes(MARGE, MARGE - 2, ["Ma méthode"], 13, 1.4, g=500, couleur=REPERE)
        bas = b.lignes(MARGE, bas + 8, couper("Je commence par le CRM et les process.", titre, 600, dedans, -0.035), titre, 1.2, g=600, approche=-0.035)
        bas = b.lignes(MARGE, bas, couper("Ensuite, je branche l’IA.", titre, 600, dedans, -0.035), titre, 1.2, g=600, approche=-0.035, couleur=SECOND) + 26
        b.ajouter(
            f'<rect x="{MARGE}" y="{bas}" width="{course}" height="2" fill="#1b2c52"/>'
            f'<g class="a t"><circle cx="{MARGE + 4}" cy="{bas + 1}" r="10" fill="#7aa5f5" opacity=".28"/><circle cx="{MARGE + 4}" cy="{bas + 1}" r="4" fill="{CLAIR}"/></g>'
        )
        colonne, haut, fond = (dedans if TEL else (dedans - 48) / 3), bas + 16, 0
        for i, (nom, detail) in enumerate(etapes):
            x = MARGE if TEL else MARGE + i * (colonne + 24)
            y = b.lignes(x, haut, [nom], 16, 1.5, g=600)
            fin = b.lignes(x, y + 4, couper(detail, 14 if not TEL else 15, 400, colonne), 14 if not TEL else 15, 1.5, couleur=DOUX)
            fond = max(fond, fin)
            if TEL:
                haut = fin + 14
        return fond

    encarter(b, dessin)
    b.ecrire(SORTIE / "methode.svg")


def offres():
    cartes = [
        ("Premier pas", "Audit", "Un état des lieux de votre CRM et de vos process."),
        ("Ensemble", "Done With You", "On construit ensemble, avec un référent projet chez vous."),
        ("Clé en main", "Done For You", "Je livre le résultat, sans que votre équipe ait à mettre les mains dedans."),
    ]
    l, corps = (L if TEL else (L - 32) / 3), 15 if TEL else 14
    coupes = [couper(texte, corps, 400, l - 48) for _, _, texte in cartes]
    haut_carte = lambda n: 24 + 18 + 10 + 26.4 + 10 + n * corps * 1.55 + 24
    hauteurs = [haut_carte(len(c)) if TEL else haut_carte(max(map(len, coupes))) for c in coupes]
    b = Bloc(sum(hauteurs) + 24 if TEL else hauteurs[0], "Trois formats. " + " ".join(f"{nom} : {texte}" for _, nom, texte in cartes))
    y = 0
    for i, ((repere, nom, _), lignes) in enumerate(zip(cartes, coupes)):
        x = 0 if TEL else i * (l + 16)
        b.carte(x, y, l, hauteurs[i])
        bas = b.lignes(x + 24, y + 24, [repere], 13, 1.4, g=500, couleur=REPERE)
        bas = b.lignes(x + 24, bas + 10, [nom], 22, 1.2, g=600, approche=-0.03)
        b.lignes(x + 24, bas + 10, lignes, corps, 1.55, couleur=DOUX)
        if TEL:
            y += hauteurs[i] + 12
    b.ecrire(SORTIE / "offres.svg")


def outils():
    noms = ["HubSpot", "n8n", "Clay", "Cargo", "Claude"]
    b = Bloc(0, "Mes outils : " + ", ".join(noms) + ".")

    def dessin():
        if TEL:
            x, y = MARGE, b.lignes(MARGE, MARGE - 2, ["Mes outils"], 13, 1.4, g=500, couleur=REPERE) + 12
        else:
            x, y = MARGE + b.texte(MARGE, 44.5, "Mes outils", 13, g=500, couleur=REPERE) + 24, 22
        for nom in noms:
            l = graisse(500, 14)[1].largeur(nom, 14) + 32
            if x + l > L - MARGE:
                x, y = MARGE, y + 46
            b.ajouter(f'<rect x="{x + 0.5:.1f}" y="{y + 0.5}" width="{l - 1:.1f}" height="35" rx="17.5" fill="none" stroke="{FILET}"/>')
            b.texte(x + 16, y + 23, nom, 14, g=500, couleur=CLAIR)
            x += l + 10
        return y + 36 - (0 if TEL else 8)

    encarter(b, dessin)
    b.ecrire(SORTIE / "outils.svg")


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


def parcours():
    b = Bloc(0, "Mon parcours : Software Engineer, puis Growth, puis Head of Growth, puis RevOps Engineer et IA. Plus de 40 entreprises B2B accompagnées, des startups aux PME.")
    etapes = ["Software Engineer", "Growth", "Head of Growth", "RevOps Engineer & IA"]

    def dessin():
        y = b.lignes(MARGE, MARGE - 2, ["Mon parcours"], 13, 1.4, g=500, couleur=REPERE) + 20
        x = MARGE
        for i, nom in enumerate(etapes):
            dernier = i == len(etapes) - 1
            l = graisse(500, 17)[1].largeur(nom, 17)
            if x > MARGE and x + l + (0 if dernier else 30) > L - MARGE:
                x, y = MARGE, y + 32
            x += b.texte(x, y + 18, nom, 17, g=500, couleur=BLANC if dernier else SECOND) + 12
            if not dernier:
                b.ajouter(f'<path transform="translate({x:.1f} {y + 3}) scale(.75)" d="M5 12h14M13 6l6 6-6 6" fill="none" stroke="#4f82e3" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')
                x += 18 + 12
        return b.lignes(MARGE, y + 45, couper("Plus de 40 entreprises B2B accompagnées, des startups aux PME.", 15, 400, L - 2 * MARGE), 15, 1.55, couleur=DOUX)

    encarter(b, dessin)
    b.ecrire(SORTIE / "parcours.svg")


def contact():
    question = f"Un projet d’IA dans votre équipe commerciale{FINE}?"
    if ord(FINE) not in graisse(600, 20)[1].avances:
        question = question.replace(FINE, "\u00a0")
    b = Bloc(0, question.replace(FINE, " ").replace("\u00a0", " "))
    encarter(b, lambda: b.lignes(L / 2, 28, couper(question, 20, 600, L - 2 * MARGE, -0.03), 20, 1.3, g=600, approche=-0.03, ancre="middle") - (6 if TEL else 2))
    b.ecrire(SORTIE / "contact.svg")
    if TEL:
        return
    for fichier, nom, plein in [("contact-site", "kaioaraujo.fr", True), ("contact-linkedin", "LinkedIn", False), ("contact-mail", "hello@kaioaraujo.fr", False)]:
        g = 600 if plein else 500
        l = round(graisse(g, 14)[1].largeur(nom, 14) + 36)
        bouton = Bloc(44, nom, largeur=l)
        bouton.carte(fond=CLAIR if plein else NUIT, bord=CLAIR if plein else FILET, rayon=21.5)
        bouton.texte(18, 27, nom, 14, g=g, couleur=NUIT if plein else CLAIR)
        bouton.ecrire(SORTIE / f"{fichier}.svg")


for L, MARGE, TEL, SORTIE in ((846, 32, False, BLOCS), (360, 24, True, BLOCS / "tel")):
    SORTIE.mkdir(exist_ok=True)
    for fabrique in (banniere, methode, offres, outils, activite, parcours, contact):
        fabrique()
