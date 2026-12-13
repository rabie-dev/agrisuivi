import { Droplets, Thermometer, Wind } from "lucide-react";
import { useEffect, useRef, useState } from "react";

// Description des 3 types de capteurs
export const CAPTEURS = {
  humidite_sol: { nom: "Humidité du sol", court: "Sol", unite: "%", couleur: "#15803d", icone: Droplets },
  temperature: { nom: "Température", court: "Temp.", unite: "°C", couleur: "#ea580c", icone: Thermometer },
  humidite_air: { nom: "Humidité de l'air", court: "Air", unite: "%", couleur: "#0284c7", icone: Wind },
};
export const LISTE_CAPTEURS = Object.keys(CAPTEURS);

export const NIVEAUX = { trop_bas: "Trop bas", trop_haut: "Trop haut" };

export const heure = (iso) => new Date(iso).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
export const dateHeure = (iso) => new Date(iso).toLocaleString("fr-FR", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" });
export const dateLongue = (iso) => new Date(iso).toLocaleDateString("fr-FR", { day: "numeric", month: "long", year: "numeric" });

export function depuis(iso) {
  const s = Math.round((Date.now() - new Date(iso)) / 1000);
  if (s < 60) return `il y a ${Math.max(s, 0)} s`;
  if (s < 3600) return `il y a ${Math.round(s / 60)} min`;
  if (s < 86400) return `il y a ${Math.round(s / 3600)} h`;
  return `il y a ${Math.round(s / 86400)} j`;
}

export const horsSeuil = (v, s) => !!s && (v < s.min || v > s.max);

export const initiales = (nom = "") =>
  nom.split(/\s+/).filter(Boolean).slice(0, 2).map((m) => m[0].toUpperCase()).join("") || "?";

// Exécute une fonction tout de suite puis à intervalle régulier (rafraîchissement temps réel)
export function useRafraichissement(fonction, delaiMs, deps = []) {
  const ref = useRef(fonction);
  ref.current = fonction;
  useEffect(() => {
    let actif = true;
    const tick = () => actif && ref.current();
    tick();
    const id = setInterval(tick, delaiMs);
    return () => { actif = false; clearInterval(id); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
}

// Charge une ressource une fois (et la recharge quand les dépendances changent)
export function useChargement(fonction, deps = []) {
  const [etat, setEtat] = useState({ donnees: null, erreur: null, chargement: true });
  const recharger = async () => {
    try {
      setEtat({ donnees: await fonction(), erreur: null, chargement: false });
    } catch (e) {
      setEtat({ donnees: null, erreur: e.message, chargement: false });
    }
  };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { recharger(); }, deps);
  return { ...etat, recharger };
}
