// Historique : mesures d'une parcelle sur une période, statistiques et export CSV.
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { ArrowDown, ArrowUp, Download, Hash, History, Search, Sigma } from "lucide-react";
import { api } from "../api.js";
import Graphique from "../components/Graphique.jsx";
import { Bouton, Carte, Champ, Chargement, Indicateur, Vide } from "../components/ui.jsx";
import { CAPTEURS, LISTE_CAPTEURS, dateHeure, useChargement } from "../utils.js";

// Format attendu par <input type="datetime-local"> (heure locale)
const versLocal = (d) => new Date(d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16);

export default function Historique() {
  const [params] = useSearchParams();
  const { donnees: parcelles } = useChargement(() => api("/api/parcelles"));
  const [filtres, setFiltres] = useState({
    parcelle: params.get("parcelle") ?? "", capteur: "humidite_sol",
    debut: versLocal(new Date(Date.now() - 6 * 3600 * 1000)), fin: versLocal(new Date()), limite: 1000,
  });
  const [mesures, setMesures] = useState(null);
  const [erreur, setErreur] = useState("");

  useEffect(() => {
    if (parcelles?.length && !filtres.parcelle) setFiltres((f) => ({ ...f, parcelle: parcelles[0].code }));
  }, [parcelles]);

  async function charger(f = filtres) {
    if (!f.parcelle) return;
    const q = new URLSearchParams({ parcelle: f.parcelle, capteur: f.capteur, limite: f.limite });
    if (f.debut) q.set("debut", new Date(f.debut).toISOString());
    if (f.fin) q.set("fin", new Date(f.fin).toISOString());
    try {
      setMesures((await api(`/api/mesures?${q}`)).reverse());
      setErreur("");
    } catch (e) { setErreur(e.message); }
  }
  // Recharge automatiquement quand on change de parcelle ou de capteur
  useEffect(() => { charger(); }, [filtres.parcelle, filtres.capteur]);

  if (!parcelles) return <Chargement />;
  if (!parcelles.length) return <Carte><Vide icone={History} titre="Aucune parcelle" texte="Créez une parcelle pour consulter son historique." /></Carte>;

  const info = CAPTEURS[filtres.capteur];
  const valeurs = (mesures ?? []).map((m) => m.valeur);
  const moyenne = valeurs.length ? (valeurs.reduce((a, b) => a + b, 0) / valeurs.length).toFixed(2) : "—";
  const maj = (cle) => (e) => setFiltres({ ...filtres, [cle]: e.target.value });

  function exporter() {
    const lignes = ["horodatage;parcelle;capteur;valeur;unite", ...mesures.map((m) => `${m.horodatage};${m.parcelle};${m.capteur};${m.valeur};${m.unite}`)];
    const lien = document.createElement("a");
    lien.href = URL.createObjectURL(new Blob([lignes.join("\n")], { type: "text/csv" }));
    lien.download = `mesures_${filtres.parcelle}_${filtres.capteur}.csv`;
    lien.click();
  }

  return (
    <div className="pile">
      <Carte>
        <form className="filtres" onSubmit={(e) => { e.preventDefault(); charger(); }}>
          <Champ libelle="Parcelle">
            <select value={filtres.parcelle} onChange={maj("parcelle")}>
              {parcelles.map((p) => <option key={p.id} value={p.code}>{p.code} – {p.nom}</option>)}
            </select>
          </Champ>
          <Champ libelle="Capteur">
            <select value={filtres.capteur} onChange={maj("capteur")}>
              {LISTE_CAPTEURS.map((c) => <option key={c} value={c}>{CAPTEURS[c].nom}</option>)}
            </select>
          </Champ>
          <Champ libelle="Du"><input type="datetime-local" value={filtres.debut} onChange={maj("debut")} /></Champ>
          <Champ libelle="Au"><input type="datetime-local" value={filtres.fin} onChange={maj("fin")} /></Champ>
          <Champ libelle="Nombre max.">
            <select value={filtres.limite} onChange={maj("limite")}>{[200, 1000, 5000].map((n) => <option key={n}>{n}</option>)}</select>
          </Champ>
          <div className="filtres-actions">
            <Bouton type="submit" icone={Search}>Afficher</Bouton>
            <Bouton type="button" variante="secondaire" icone={Download} onClick={exporter} disabled={!mesures?.length}>CSV</Bouton>
          </div>
        </form>
      </Carte>

      {erreur && <p className="message-erreur">{erreur}</p>}

      <div className="grille-indicateurs">
        <Indicateur icone={Hash} ton="violet" libelle="Mesures" valeur={valeurs.length} detail="sur la période" />
        <Indicateur icone={ArrowDown} ton="bleu" libelle="Minimum" valeur={valeurs.length ? `${Math.min(...valeurs)} ${info.unite}` : "—"} />
        <Indicateur icone={Sigma} libelle="Moyenne" valeur={`${moyenne} ${valeurs.length ? info.unite : ""}`} />
        <Indicateur icone={ArrowUp} ton="orange" libelle="Maximum" valeur={valeurs.length ? `${Math.max(...valeurs)} ${info.unite}` : "—"} />
      </div>

      <Carte titre={`${info.nom} — ${filtres.parcelle}`} sousTitre="Évolution sur la période choisie">
        {mesures === null ? <Chargement /> : mesures.length ? <Graphique capteur={filtres.capteur} mesures={mesures} hauteur={320} formatDate={dateHeure} />
          : <Vide icone={History} titre="Aucune mesure" texte="Aucune mesure sur cette période. Élargissez les dates." />}
      </Carte>

      {mesures?.length > 0 && (
        <Carte titre="Détail des mesures" sousTitre={`${Math.min(mesures.length, 300)} plus récentes affichées`} corpsSansMarge>
          <div className="tableau-conteneur defilement">
            <table className="tableau">
              <thead><tr><th>Date et heure</th><th>Valeur</th></tr></thead>
              <tbody>
                {[...mesures].reverse().slice(0, 300).map((m) => (
                  <tr key={m.id}><td>{new Date(m.horodatage).toLocaleString("fr-FR")}</td><td><b>{m.valeur}</b> {m.unite}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        </Carte>
      )}
    </div>
  );
}
