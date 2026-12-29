/** Remplit le bloc Activité : les contributions des 12 derniers mois, une barre par semaine.
 *  Tourne chaque nuit (.github/workflows/activite.yml). À la main : JETON=<jeton> node outils/activite.mjs
 *  Sur GitHub, le jeton du dépôt suffit : le profil affiche déjà les contributions privées, en totaux.
 *  Il ne sort que des totaux : aucun nom de dépôt. */
import { readFileSync, writeFileSync } from "node:fs";

const jeton = process.env.JETON;
if (!jeton) {
  console.log("Pas de jeton : le bloc Activité reste tel quel.");
  process.exit(0);
}

/* Sur GitHub : le compte propriétaire du dépôt. À la main : le compte du jeton. */
const compte = process.env.GITHUB_REPOSITORY_OWNER;
const qui = compte ? `user(login:${JSON.stringify(compte)})` : "viewer";
const reponse = await fetch("https://api.github.com/graphql", {
  method: "POST",
  headers: { authorization: `bearer ${jeton}`, "content-type": "application/json", "user-agent": "profil-activite" },
  body: JSON.stringify({ query: `{compte:${qui}{contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{contributionCount date}}}}}}` }),
});
const calendrier = (await reponse.json()).data?.compte?.contributionsCollection?.contributionCalendar;
if (!reponse.ok || !calendrier) throw new Error(`GitHub n'a pas répondu comme prévu (${reponse.status}).`);

const semaines = calendrier.weeks.map((s) => s.contributionDays.reduce((somme, j) => somme + j.contributionCount, 0));
const jours = calendrier.weeks.flatMap((s) => s.contributionDays);
const mois = (date) => new Date(date).toLocaleDateString("fr-FR", { month: "short", year: "numeric", timeZone: "UTC" });

/* Mêmes mesures que outils/fabriquer.py : 782 px de large à partir de x = 32, 120 px de haut, le pied à y = 240. */
const [x0, large, haut, pied, ecart] = [32, 782, 120, 240, 3];
const pas = (large + ecart) / semaines.length, max = Math.max(...semaines, 1);
const barres = semaines
  .map((n, i) => {
    const h = n ? Math.max(2, Math.round((n / max) * haut)) : 2;
    const couleur = !n ? "#1b2c52" : n >= 0.44 * max ? "#b7c9e9" : "#4f82e3";
    return `<rect x="${(x0 + i * pas).toFixed(1)}" y="${pied - h}" width="${(pas - ecart).toFixed(1)}" height="${h}" rx="1.5" fill="${couleur}"/>`;
  })
  .join("");

const bloc = readFileSync(new URL("activite.gabarit.svg", import.meta.url), "utf8")
  .replaceAll("{{TOTAL}}", calendrier.totalContributions.toLocaleString("fr-FR").replace(/\s/g, "\u00a0"))
  .replace("{{DEBUT}}", mois(jours[0].date))
  .replace("{{FIN}}", mois(jours.at(-1).date))
  .replace("<!--BARRES-->", barres);
writeFileSync(new URL("../blocs/activite.svg", import.meta.url), bloc);
console.log(`${calendrier.totalContributions} contributions, ${semaines.length} semaines.`);
