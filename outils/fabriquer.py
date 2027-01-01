"""Fabrique les images du profil. Deux seulement bougent : le Bowtie (des points de lumière suivent les fils) et l'activité (une onde passe sur les barres).
Tout s'arrête si le visiteur a demandé moins de mouvement.
Un README GitHub n'accepte ni JavaScript ni police externe, donc police et logos sont dans chaque fichier.
À relancer après un changement : uv run --with fonttools --with brotli outils/fabriquer.py, puis JETON=<jeton> node outils/activite.mjs
Chaque image existe en deux largeurs : 846 px, et 360 px pour un téléphone (fichiers « -tel »). Le README.md s'écrit à la main."""
import base64
from socle import BLOCS, Bloc, couper, ICI
from logos import tuile
def img(nom): return "data:image/jpeg;base64," + base64.b64encode((ICI / nom).read_bytes()).decode()
def nommees(b, noms, x, y, t, pas, couleur, taille=11, bord="#d5dff2"):
    """Des tuiles alignées, le nom centré dessous. La première s'aligne sur x."""
    for i, n in enumerate(noms):
        tuile(b, n, x + i * pas + (pas - t) / 2, y, t, bord)
        b.texte(x + i * pas + pas / 2, y + t + 15, n, taille, g=500, couleur=couleur, ancre="middle")

# ---- Le Bowtie, étape par étape.
FILS = [(-.82, .5), (.3, -.7), (-.35, .85), (.9, -.2), (-.6, -.9), (.62, .3), (.05, .68), (-.12, -.45)]  # départ et arrivée de chaque point, de -1 (un bord du faisceau) à 1 (l'autre)
CSS_FILS = ("@keyframes file{to{stroke-dashoffset:var(--o)}}@keyframes souffle{0%,100%{opacity:.15}50%{opacity:.8}}"
            ".p{animation:file 11s linear infinite}.n{animation:souffle 5.5s ease-in-out infinite}@media (prefers-reduced-motion:reduce){.p,.n{display:none}}")
def lumieres(chemin, cx, cy, r):
    """Huit points qui suivent les fils, chacun avec sa traîne, et le nœud qui respire. `chemin` trace un fil à partir de son départ et de son arrivée."""
    s = f'<radialGradient id="n"><stop offset="0" stop-color="#dfeaff" stop-opacity=".85"/><stop offset=".3" stop-color="#7aa5f5" stop-opacity=".35"/><stop offset="1" stop-color="#7aa5f5" stop-opacity="0"/></radialGradient><circle class="n" cx="{cx}" cy="{cy}" r="{r}" fill="url(#n)"/>'
    for i, (a, z) in enumerate(FILS):
        d = chemin(a, z); duree = (11, 13.5, 12, 15, 12.5, 14, 10.5, 13)[i]; t = f'style="animation-duration:{duree}s;animation-delay:-{i * .382 % 1 * duree:.1f}s'
        # La traîne s'estompe : quatre traits de plus en plus courts et vifs, puis le point. Tous finissent au même endroit.
        for long, large, force, teinte in ((8, .9, .16, "#9cc0ff"), (5.5, 1, .2, "#9cc0ff"), (3.2, 1.1, .28, "#b9d3ff"), (1.5, 1.3, .45, "#dbe8ff"), (0, 2.5, 1, "#fff")):
            s += f'<path class="p" d="{d}" pathLength="100" fill="none" stroke="{teinte}" stroke-opacity="{force}" stroke-width="{large}"{" stroke-linecap=" + chr(34) + "round" + chr(34) if not long else ""} stroke-dasharray="{long} {100 - long}" stroke-dashoffset="{100 + long}" {t};--o:{long}"/>'
    return s
ETAPES = [
    ("Découverte", "Awareness", "Repérer les comptes qui montrent un intérêt", ["LinkedIn", "Pipecorn"]),
    ("Compréhension", "Education", "Enrichir, noter et attribuer chaque lead", ["Clay", "Cargo"]),
    ("Choix", "Selection", "Préparer le rendez-vous et la relance", ["HubSpot", "Claude"]),
    ("Signature", "Commit", "Créer la facture dès que c’est signé", ["HubSpot", "n8n"]),
    ("Démarrage", "Onboard", "Passer le relais avec le contexte de la vente", ["n8n", "Slack"]),
    ("Résultat", "Impact", "Signaler un compte à risque à temps", ["BigQuery", "Slack"]),
    ("Croissance", "Expansion", "Lire l’usage, préparer le renouvellement", ["BigQuery", "Claude"]),
]
TITRE_B = "Le Bowtie en sept étapes, avec ce que je construis et les outils que j’utilise à chacune"
def bowtie():
    l, h, m = 846, 496, 17; c = (l - 2 * m) / 7
    b = Bloc(h, TITRE_B, largeur=l); b.css = CSS_FILS
    fils = lumieres(lambda a, z: f"M0 {193 + a * 104:.1f}Q280 {193 + a * 5:.1f} 423 {193 + (a + z) * 2:.1f}Q566 {193 + z * 5:.1f} 846 {193 + z * 104:.1f}", 423, 193, 84)
    b.ajouter(f'<defs><clipPath id="c"><rect width="{l}" height="{h}" rx="12"/></clipPath><linearGradient id="v" x2="0" y2="1"><stop offset="0" stop-color="#040917"/><stop offset=".2" stop-color="#040917" stop-opacity="0"/><stop offset=".8" stop-color="#040917" stop-opacity="0"/><stop offset="1" stop-color="#040917"/></linearGradient></defs>'
              f'<g clip-path="url(#c)"><rect width="{l}" height="{h}" fill="#040917"/><image href="{img("couche.jpg")}" x="0" y="48" width="{l}" height="290" preserveAspectRatio="none"/>{fils}<rect y="48" width="{l}" height="290" fill="url(#v)"/></g>')
    for i, (fr, en, quoi, outils) in enumerate(ETAPES):
        x = m + i * c; milieu = x + c / 2
        if i: b.ajouter(f'<path d="M{x:.1f} 28V{h - 28}" stroke="#b7c9e9" stroke-opacity=".13"/>')
        b.texte(milieu, 44, fr, 14, g=600, ancre="middle", approche=-.01)
        b.texte(milieu, 62, en, 12, couleur="#93a5cf", ancre="middle")
        for k, ligne in enumerate(couper(quoi, 13, 400, c - 14)):
            b.texte(milieu, 336 + k * 18, ligne, 13, couleur="#dbe5f7", ancre="middle")
        nommees(b, outils, milieu - 54, 420, 32, 54, "#a9b8d6", bord="#ffffff")
    b.ecrire(BLOCS / "bowtie.svg")
    l, pas = 360, 112; h = 7 * pas + 24; b = Bloc(h, TITRE_B, largeur=l); b.css = CSS_FILS
    fils = lumieres(lambda a, z: f"M{57 + a * 66:.1f} 0Q{57 + a * 4:.1f} 270 {57 + (a + z):.1f} 401Q{57 + z * 4:.1f} 532 {57 + z * 66:.1f} {h}", 57, 401, 60)
    b.ajouter(f'<defs><clipPath id="c"><rect width="{l}" height="{h}" rx="12"/></clipPath><linearGradient id="v"><stop offset="0" stop-color="#040917" stop-opacity="0"/><stop offset=".7" stop-color="#040917" stop-opacity="0"/><stop offset="1" stop-color="#040917"/></linearGradient></defs>'
              f'<g clip-path="url(#c)"><rect width="{l}" height="{h}" fill="#040917"/><image href="{img("debout.jpg")}" x="-38" y="0" width="190" height="{h}" preserveAspectRatio="none"/>{fils}<rect x="0" width="152" height="{h}" fill="url(#v)"/></g>')
    for i, (fr, en, quoi, outils) in enumerate(ETAPES):
        y = 12 + i * pas
        if i: b.ajouter(f'<path d="M132 {y}H{l - 16}" stroke="#b7c9e9" stroke-opacity=".13"/>')
        w = b.texte(132, y + 27, fr, 15, g=600, approche=-.01); b.texte(132 + w + 8, y + 27, en, 12, couleur="#93a5cf")
        for k, ligne in enumerate(couper(quoi, 13, 400, 212)): b.texte(132, y + 47 + k * 17, ligne, 13, couleur="#dbe5f7")
        x = 132
        for n in outils:
            tuile(b, n, x, y + 75, 24, "#ffffff"); x += 31 + b.texte(x + 31, y + 91, n, 12, g=500, couleur="#a9b8d6") + 14
    b.ecrire(BLOCS / "bowtie-tel.svg")

# ---- Les outils, en clair et en sombre.
GROUPES = [
    ("CRM", "Le pipeline et les données", ["HubSpot", "Salesforce", "Pipedrive", "Attio", "Twenty"]),
    ("Prospection", "Trouver, enrichir, contacter", ["Clay", "Cargo", "Pipecorn", "Apify", "Treg", "LinkedIn", "lemlist"]),
    ("Automatisation", "Relier les outils entre eux", ["n8n"]),
    ("IA et agents", "Préparer, rédiger, produire", ["Claude", "Codex", "Dust", "Muse", "Grok Bot", "OpenBot", "Rerun", "Higgsfield"]),
    ("Code", "Écrire ce qui manque", ["Python", "TypeScript", "React", "Next.js", "T3 Code"]),
    ("Données et réseau", "Stocker, héberger, relier", ["PostgreSQL", "Supabase", "Google Cloud", "BigQuery", "Cloudflare", "Tailscale"]),
    ("Au quotidien", "Appeler, partager, naviguer", ["Allo", "Claap", "Slack", "Notion", "Aside"]),
]
def panneau():
    titre = "Mes outils. " + " ".join(f"{n} : {', '.join(o)}." for n, _, o in GROUPES)
    for theme, fond, texte, doux, trait, bord in (("clair", "#ffffff", "#1f2328", "#59636e", "#d1d9e0", "#d1d9e0"), ("sombre", "#0d1117", "#f0f6fc", "#9198a1", "#3d444d", "#ffffff")):
        h = 88; b = Bloc(h * len(GROUPES) + 1, titre, largeur=846); b.ajouter(f'<rect width="846" height="{b.h}" fill="{fond}"/>'); pas = (846 - 226) / 8
        for r, (nom, quoi, outils) in enumerate(GROUPES):
            y = r * h
            b.ajouter(f'<path d="M0 {y + .5}H846" stroke="{trait}"/>')
            b.texte(0, y + 41, nom, 16, g=600, couleur=texte, approche=-.01); b.texte(0, y + 61, quoi, 13, couleur=doux)
            for i, n in enumerate(outils):
                x = 226 + i * pas; tuile(b, n, x + (pas - 40) / 2, y + 13, 40, bord); b.texte(x + pas / 2, y + 71, n, 12 if n != "Google Cloud" else 11.5, g=500, couleur=doux, ancre="middle")
        b.ajouter(f'<path d="M0 {b.h - .5}H846" stroke="{trait}"/>'); b.ecrire(BLOCS / f"outils-{theme}.svg")
        b = Bloc(0, titre, largeur=360); y = 0; c = []
        for nom, quoi, outils in GROUPES:
            rangs = [outils[i:i + 4] for i in range(0, len(outils), 4)]
            b.ajouter(f'<path d="M0 {y + .5}H360" stroke="{trait}"/>'); b.texte(0, y + 29, nom, 16, g=600, couleur=texte, approche=-.01); b.texte(0, y + 49, quoi, 13, couleur=doux); y += 62
            for rang in rangs:
                for i, n in enumerate(rang): tuile(b, n, i * 92, y, 46, bord); b.texte(i * 92, y + 65, n, 13, g=500, couleur=doux)
                y += 82
            y += 4
        b.h = y; b.corps.insert(0, f'<rect width="360" height="{y}" fill="{fond}"/>'); b.ecrire(BLOCS / f"outils-{theme}-tel.svg")

# ---- L'activité : un gabarit, rempli chaque nuit par outils/activite.mjs, qui donne à chaque barre son retard (--d) et sa couleur (--c).
CSS_BARRES = ("@keyframes pousse{from{transform:scaleY(0)}}@keyframes onde{0%,15%,to{fill:var(--c)}5%{fill:#f2f7ff}}"
              ".b{transform-box:fill-box;transform-origin:bottom;animation:pousse .8s cubic-bezier(.2,.7,.2,1) var(--d) backwards,onde 9s linear calc(2s + var(--d)) infinite}@media (prefers-reduced-motion:reduce){.b{animation:none}}")
def activite_courte():
    for l, m, sortie in ((846, 24, "activite.gabarit.svg"), (360, 20, "activite-tel.gabarit.svg")):
        tel = l == 360; h = 128 if tel else 96; b = Bloc(h, "Activité sur GitHub : {{TOTAL}} contributions en 12 mois, une barre par semaine.", largeur=l); b.css = CSS_BARRES; b.carte(rayon=12)
        x0, haut, pied = (m, 40, 96) if tel else (216, 46, 66)
        b.texte(m, 37 if tel else 47, "{{TOTAL}}", 24 if tel else 30, g=600, approche=-.015, jeu="0123456789\u00a0")
        if tel: b.texte(l - m, 35, "contributions en 12 mois", 13, couleur="#a9b8d6", ancre="end")
        else: b.texte(m + 1, 69, "contributions en 12 mois", 13, couleur="#a9b8d6")
        b.ajouter(f"<!--MESURES {x0} {l - m - x0} {haut} {pied} 2--><!--BARRES-->"); jeu = "0123456789 .abcdefijlmnoprstuvéû"
        b.texte(x0, pied + 18, "{{DEBUT}}", 12, couleur="#8ea3cc", jeu=jeu); b.texte(l - m, pied + 18, "{{FIN}}", 12, couleur="#8ea3cc", ancre="end", jeu=jeu)
        b.ecrire(ICI / sortie)

# ---- Les cartes des réseaux.
# YouTube : à remettre en tête quand la chaîne existe, avec son lien dans le README : ("youtube", "YouTube", "@kaioaraujo", "Des vidéos longues et des Shorts")
RESEAUX = [("instagram", "Instagram", "@kaioaraujo_ops", "Les formats courts et les coulisses"),
           ("x", "X", "@kaioaraujo_ops", "Ce que je construis, au jour le jour"), ("linkedin", "LinkedIn", "kaioaraujo-ops", "Mes analyses RevOps et GTM"), ("site", "Mon site", "kaioaraujo.fr", "Ma méthode, mes projets et mes articles")]
def cartes():
    """Chaque image occupe la moitié de la ligne, sans espace entre elles : la gouttière (G) est dans l'image, côté milieu."""
    for k, (fichier, nom, compte, quoi) in enumerate(RESEAUX):
        gauche = k % 2 == 0
        for L2, h, G, fin in ((423, 92, 6, ""), (180, 62, 4, "-tel")):
            l = L2 - G; x0 = 0 if gauche else G; iw = 2 * l; ih = max(iw * .45, h); b = Bloc(h, f"{nom}, {compte} : {quoi}", largeur=L2)
            b.ajouter(f'<defs><clipPath id="c"><rect width="{l}" height="{h}" rx="12"/></clipPath><linearGradient id="v"><stop offset="0" stop-color="#040917"/><stop offset=".45" stop-color="#040917" stop-opacity=".9"/><stop offset="1" stop-color="#040917" stop-opacity=".1"/></linearGradient></defs>'
                      f'<g transform="translate({x0} 0)"><g clip-path="url(#c)"><rect width="{l}" height="{h}" fill="#040917"/><image href="{img("couche-petite.jpg")}" x="{0 if gauche else -l}" y="{(h - ih) / 2:.1f}" width="{iw}" height="{ih:.1f}"/><rect width="{l}" height="{h}" fill="url(#v)"/></g>'
                      f'<rect x=".5" y=".5" width="{l - 1}" height="{h - 1}" rx="11.5" fill="none" stroke="#21325c"/>')
            if fin: tuile(b, nom, 13, 13, 36, "#ffffff"); b.texte(60, 37, nom, 16, g=600, approche=-.015)
            else:
                tuile(b, nom, 18, 22, 48, "#ffffff"); w = b.texte(82, 42, nom, 17, g=600, approche=-.015); b.texte(82 + w + 9, 42, compte, 13, couleur="#93a5cf"); b.texte(82, 64, quoi, 13.5, couleur="#dbe5f7")
                b.ajouter(f'<path d="M{l - 31} 21h9v9M{l - 22} 21l-11 11" fill="none" stroke="#eaf2fd" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>')
            b.ajouter("</g>"); b.ecrire(BLOCS / f"lien-{fichier}{fin}.svg")
# ---- Les deux livres blancs. Textes et couvertures : les pages du site.
LIVRES = [("bowtie", ["Le Bowtie", "pour les PME B2B"], "Où votre revenu se perd", "PDF · 19 pages"), ("revops", ["Le RevOps, de zéro", "à opérationnel"], "Relier marketing, ventes et suivi client", "PDF · 182 pages")]
def livres():
    for k, (fichier, titre, quoi, format) in enumerate(LIVRES):
        for L2, h, G, fin in ((423, 176, 6, ""), (180, 262, 4, "-tel")):
            l = L2 - G; x0 = G * k; b = Bloc(h, f"Livre blanc : {' '.join(titre)}. {quoi}. {format}.", largeur=L2)
            cl, cx, cy = (102, 18, 16) if not fin else (102, (l - 102) / 2, 16); ch = cl * 2339 / 1654
            b.ajouter(f'<defs><clipPath id="c"><rect x="{cx}" y="{cy}" width="{cl}" height="{ch:.1f}" rx="4"/></clipPath><linearGradient id="v" x2="1" y2="1"><stop offset="0" stop-color="#0c1a3e"/><stop offset="1" stop-color="#040917"/></linearGradient></defs>'
                      f'<g transform="translate({x0} 0)"><rect x=".5" y=".5" width="{l - 1}" height="{h - 1}" rx="11.5" fill="url(#v)" stroke="#21325c"/>'
                      f'<image href="{img(f"livre-{fichier}.jpg")}" x="{cx}" y="{cy}" width="{cl}" height="{ch:.1f}" clip-path="url(#c)"/><rect x="{cx + .5}" y="{cy + .5}" width="{cl - 1}" height="{ch - 1:.1f}" rx="3.5" fill="none" stroke="#b7c9e9" stroke-opacity=".25"/>')
            x, y = (142, 52) if not fin else (14, 190)
            for i, ligne in enumerate(titre): b.texte(x, y + i * (23 if not fin else 20), ligne, 18 if not fin else 15, g=600, approche=-.015)
            if fin: b.texte(x, y + 46, format, 13, couleur="#93a5cf")
            else:
                b.texte(x, y + 51, quoi, 13.5, couleur="#dbe5f7"); b.texte(x, 144, format, 13, couleur="#93a5cf")
                b.ajouter(f'<path d="M{l - 31} 21h9v9M{l - 22} 21l-11 11" fill="none" stroke="#eaf2fd" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>')
            b.ajouter("</g>"); b.ecrire(BLOCS / f"livre-{fichier}{fin}.svg")
if __name__ == "__main__":
    bowtie(); panneau(); activite_courte(); cartes(); livres()
