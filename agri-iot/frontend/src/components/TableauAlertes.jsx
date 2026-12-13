// Tableau d'alertes avec bouton « Traiter » (acquittement).
import { useState } from "react";
import { Check, CheckCheck } from "lucide-react";
import { api } from "../api.js";
import { CAPTEURS, dateHeure } from "../utils.js";
import { BadgeNiveau, useNotifier } from "./ui.jsx";

export default function TableauAlertes({ alertes, onChange, avecParcelle = true, compact = false }) {
  const notifier = useNotifier();
  const [enCours, setEnCours] = useState(null);

  async function traiter(id) {
    setEnCours(id);
    try {
      await api(`/api/alertes/${id}/acquitter`, { methode: "PUT" });
      notifier("Alerte marquée comme traitée");
      await onChange?.();
    } catch (e) {
      notifier(e.message, "erreur");
    } finally {
      setEnCours(null);
    }
  }

  return (
    <div className="tableau-conteneur">
      <table className="tableau">
        <thead>
          <tr>
            <th>Date</th>
            {avecParcelle && <th>Parcelle</th>}
            <th>Capteur</th>
            <th>Valeur</th>
            {!compact && <th>Seuil</th>}
            <th className="droite">Statut</th>
          </tr>
        </thead>
        <tbody>
          {alertes.map((a) => {
            const info = CAPTEURS[a.capteur];
            const Icone = info.icone;
            return (
              <tr key={a.id} className={a.acquittee ? "attenue" : ""}>
                <td className="nowrap">{dateHeure(a.horodatage)}</td>
                {avecParcelle && <td><span className="code">{a.parcelle}</span></td>}
                <td><span className="capteur-cellule"><Icone size={15} style={{ color: info.couleur }} />{compact ? info.court : info.nom}</span></td>
                <td className="nowrap"><BadgeNiveau niveau={a.niveau} /> <b>{a.valeur}</b> {info.unite}</td>
                {!compact && <td className="discret nowrap">{a.seuil_min} – {a.seuil_max} {info.unite}</td>}
                <td className="droite">
                  {a.acquittee ? (
                    <span className="traitee" title={`par ${a.acquittee_par}`}><CheckCheck size={15} /> Traitée</span>
                  ) : (
                    <button className="bouton bouton-mini" disabled={enCours === a.id} onClick={() => traiter(a.id)}>
                      <Check size={14} /> Traiter
                    </button>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
