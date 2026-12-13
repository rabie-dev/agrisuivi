// Alertes : filtres et traitement (acquittement).
import { useState } from "react";
import { BellOff, CheckCheck } from "lucide-react";
import { api } from "../api.js";
import TableauAlertes from "../components/TableauAlertes.jsx";
import { Bouton, Carte, Champ, Chargement, Vide, useNotifier } from "../components/ui.jsx";
import { CAPTEURS, LISTE_CAPTEURS, useChargement, useRafraichissement } from "../utils.js";

const ONGLETS = [
  { valeur: "a_traiter", libelle: "À traiter" },
  { valeur: "acquittees", libelle: "Traitées" },
  { valeur: "", libelle: "Toutes" },
];

export default function Alertes() {
  const notifier = useNotifier();
  const { donnees: parcelles } = useChargement(() => api("/api/parcelles"));
  const [f, setF] = useState({ statut: "a_traiter", parcelle: "", capteur: "", niveau: "", debut: "", fin: "" });
  const [alertes, setAlertes] = useState(null);
  const [toutEnCours, setToutEnCours] = useState(false);

  async function charger() {
    const q = new URLSearchParams({ limite: 300 });
    for (const cle of ["statut", "parcelle", "capteur", "niveau"]) if (f[cle]) q.set(cle, f[cle]);
    if (f.debut) q.set("debut", new Date(`${f.debut}T00:00`).toISOString());
    if (f.fin) q.set("fin", new Date(`${f.fin}T23:59:59`).toISOString());
    try { setAlertes(await api(`/api/alertes?${q}`)); } catch (e) { notifier(e.message, "erreur"); }
  }
  useRafraichissement(charger, 10000, [f]);

  const maj = (cle) => (e) => setF({ ...f, [cle]: e.target.value });

  async function toutTraiter() {
    setToutEnCours(true);
    const aTraiter = alertes.filter((a) => !a.acquittee);
    for (const a of aTraiter) {
      try { await api(`/api/alertes/${a.id}/acquitter`, { methode: "PUT" }); } catch { /* on continue */ }
    }
    notifier(`${aTraiter.length} alerte(s) traitée(s)`);
    setToutEnCours(false);
    charger();
  }

  return (
    <div className="pile">
      <div className="onglets">
        {ONGLETS.map((o) => (
          <button key={o.libelle} className={f.statut === o.valeur ? "actif" : ""} onClick={() => setF({ ...f, statut: o.valeur })}>{o.libelle}</button>
        ))}
      </div>

      <Carte>
        <div className="filtres">
          <Champ libelle="Parcelle">
            <select value={f.parcelle} onChange={maj("parcelle")}>
              <option value="">Toutes</option>
              {parcelles?.map((p) => <option key={p.id} value={p.code}>{p.code} – {p.nom}</option>)}
            </select>
          </Champ>
          <Champ libelle="Capteur">
            <select value={f.capteur} onChange={maj("capteur")}>
              <option value="">Tous</option>
              {LISTE_CAPTEURS.map((c) => <option key={c} value={c}>{CAPTEURS[c].nom}</option>)}
            </select>
          </Champ>
          <Champ libelle="Type">
            <select value={f.niveau} onChange={maj("niveau")}>
              <option value="">Tous</option><option value="trop_bas">Trop bas</option><option value="trop_haut">Trop haut</option>
            </select>
          </Champ>
          <Champ libelle="Du"><input type="date" value={f.debut} onChange={maj("debut")} /></Champ>
          <Champ libelle="Au"><input type="date" value={f.fin} onChange={maj("fin")} /></Champ>
        </div>
      </Carte>

      <Carte corpsSansMarge titre={alertes ? `${alertes.length} alerte(s)` : "Alertes"}
        action={alertes?.some((a) => !a.acquittee) && <Bouton variante="secondaire" icone={CheckCheck} chargement={toutEnCours} onClick={toutTraiter}>Tout marquer comme traité</Bouton>}>
        {alertes === null ? <Chargement /> : alertes.length ? <TableauAlertes alertes={alertes} onChange={charger} />
          : <Vide icone={BellOff} titre="Aucune alerte" texte={f.statut === "a_traiter" ? "Bravo, tout est traité !" : "Aucune alerte ne correspond à ces filtres."} />}
      </Carte>
    </div>
  );
}
