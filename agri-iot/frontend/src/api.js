// Accès à l'API de la gateway. Ajoute automatiquement le jeton de connexion.
const CLE = "agrisuivi-session";

export const session = {
  lire() {
    try { return JSON.parse(localStorage.getItem(CLE)); } catch { return null; }
  },
  enregistrer(valeur) { localStorage.setItem(CLE, JSON.stringify(valeur)); },
  effacer() { localStorage.removeItem(CLE); },
};

// Prévenu quand la session expire (le contexte d'authentification s'y abonne)
let surExpiration = () => {};
export function quandSessionExpire(fn) { surExpiration = fn; }

export async function api(chemin, { methode = "GET", corps } = {}) {
  const entetes = { "Content-Type": "application/json" };
  const s = session.lire();
  if (s?.jeton) entetes.Authorization = `Bearer ${s.jeton}`;

  let reponse;
  try {
    reponse = await fetch(chemin, { method: methode, headers: entetes, body: corps ? JSON.stringify(corps) : undefined });
  } catch {
    throw new Error("Serveur injoignable");
  }
  if (reponse.status === 401 && s) {
    surExpiration();
    throw new Error("Session expirée, reconnectez-vous");
  }
  if (reponse.status === 204) return null;
  const donnees = await reponse.json().catch(() => ({}));
  if (!reponse.ok) throw new Error(messageErreur(donnees, reponse.status));
  donnees && typeof donnees === "object" && Object.defineProperty(donnees, "degrade", {
    value: reponse.headers.get("X-Mode-Degrade") === "oui", enumerable: false,
  });
  return donnees;
}

function messageErreur(d, statut) {
  if (d.erreur) return capitaliser(d.erreur);
  if (typeof d.detail === "string") return capitaliser(d.detail);
  if (Array.isArray(d.detail)) return d.detail.map((x) => `${x.loc?.at(-1) ?? ""} : ${x.msg}`).join(" ; ");
  return `Erreur ${statut}`;
}

const capitaliser = (t) => t.charAt(0).toUpperCase() + t.slice(1);
