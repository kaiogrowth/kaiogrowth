"""Les logos des outils, posés sur des tuiles carrées. Sources : simple-icons 16, svgl.app et les sites officiels, relevés le 01/01/2027."""
import base64
from pathlib import Path
A = Path(__file__).parent.parent
def _uri(octets, mime): return f"data:{mime};base64,{base64.b64encode(octets).decode()}"
def _si(nom, couleur):
    s = (A / "logos" / f"si-{nom}.svg").read_text().replace("<svg ", f'<svg fill="{couleur}" ', 1)
    return _uri(s.encode(), "image/svg+xml")
def _f(nom): 
    return _uri((A / "logos" / nom).read_bytes(), "image/png" if nom.endswith("png") else "image/svg+xml")
# nom : (image, la tuile est-elle remplie par le logo, part de la tuile occupée)
LOGOS = {
    "HubSpot": (_si("hubspot", "#FF7A59"), False, .62), "Attio": (_f("attio-light.svg"), False, .62), "Twenty": (_si("twenty", "#141414"), False, .62),
    "Clay": (_f("clay.png"), False, .74), "Cargo": (_f("cargo.png"), True, 1), "Pipecorn": (_f("pipecorn.svg"), True, 1), "LinkedIn": (_f("linkedin.svg"), False, .62),
    "n8n": (_f("n8n-2026.svg"), True, 1), 
    "Claude": (_f("claude-ai-icon.svg"), False, .62), "Codex": (_f("codex_light.svg"), False, .68), "Dust": (_f("dust.png"), True, 1),
    "Python": (_f("python.svg"), False, .66), "TypeScript": (_f("typescript.svg"), True, 1), "BigQuery": (_si("googlebigquery", "#4386FA"), False, .64),
    "Salesforce": (_f("n-salesforce.svg"), False, .84), "Pipedrive": (_f("pipedrive.png"), False, .74), "lemlist": (_f("lemlist.svg"), True, 1.06), "Allo": (_f("allo.png"), True, 1), "Claap": (_f("claap.png"), True, 1),
    "Muse": (_f("n-muse.svg"), False, .68), "Grok Bot": (_f("grokbot.png"), True, 1), "OpenBot": (_f("openbot.png"), True, 1.27), "Rerun": (_f("rerun.png"), True, 1), "Higgsfield": (_f("higgsfield.png"), True, 1.08), "T3 Code": (_f("n-t3logo.svg"), True, 1.04),
    "React": (_f("n-react_light.svg"), False, .7), "Next.js": (_f("n-nextjs_icon_dark.svg"), False, .72), "Supabase": (_f("n-supabase.svg"), False, .6), "PostgreSQL": (_f("n-postgresql.svg"), False, .7), "Tailscale": (_si("tailscale", "#141414"), False, .56),
    "Treg": (_f("treg.svg"), True, 1), "Apify": (_f("apify.svg"), False, .7), "Aside": (_f("aside.png"), True, 1.25),
    "Mon site": (_f("kaio-araujo.svg"), True, 1),
    "YouTube": (_f("n-youtube.svg"), False, .7), "Instagram": (_f("n-instagram-icon.svg"), True, 1.03), "X": (_f("n-x.svg"), False, .5),
    "Google Cloud": (_f("google-cloud.svg"), False, .68), "Cloudflare": (_f("cloudflare.svg"), False, .74), "Slack": (_f("slack.svg"), False, .6), "Notion": (_f("notion.svg"), False, .62),
}
_n = [0]
def tuile(b, nom, x, y, t, bord="#d5dff2"):
    """Une tuile blanche, façon icône d'application, avec le logo au centre."""
    uri, plein, part = LOGOS[nom]; r = t * .24; _n[0] += 1; i = f"t{_n[0]}"
    c = t * (1 - part) / 2
    b.ajouter(f'<clipPath id="{i}"><rect x="{x:.1f}" y="{y:.1f}" width="{t}" height="{t}" rx="{r:.1f}"/></clipPath>'
              f'<rect x="{x:.1f}" y="{y:.1f}" width="{t}" height="{t}" rx="{r:.1f}" fill="#fff"/>'
              f'<g clip-path="url(#{i})"><image href="{uri}" x="{x + c:.1f}" y="{y + c:.1f}" width="{t * part:.1f}" height="{t * part:.1f}"/></g>'
              f'<rect x="{x + .5:.1f}" y="{y + .5:.1f}" width="{t - 1}" height="{t - 1}" rx="{r - .5:.1f}" fill="none" stroke="{bord}"/>')
