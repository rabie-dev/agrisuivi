// Administration : comptes, seuils par défaut, état détaillé des services.
import { useState } from "react";
import { Activity, ExternalLink, Map, Save, Trash2, Users } from "lucide-react";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import { Bouton, Carte, Chargement, Fenetre, Indicateur, Pastille, useNotifier } from "../components/ui.jsx";
import { CAPTEURS, LISTE_CAPTEURS, dateLongue, initiales, useChargement, useRafraichissement } from "../utils.js";

export default function Admin() {
  const { utilisateur } = useAuth();
  const notifier = useNotifier();
  const { donnees: comptes, recharger } = useChargement(() => api("/api/admin/utilisateurs"));
  const { donnees: seuilsDefaut } = useChargement(() => api("/api/seuils?parcelle=defaut"));
  const [saisie, setSaisie] = useState(null);
  const [etat, setEtat] = useState(null);
  const [suppression, setSuppression] = useState(null);

  useRafraichissement(async () => { try { setEtat(await api("/api/etat")); } catch { /* bandeau */ } }, 3000);

  if (!comptes || !seuilsDefaut) return <Chargement />;
  const valeurs = saisie ?? seuilsDefaut;

  async function changerRole(u, role) {
    try {
      await api(`/api/admin/utilisateurs/${u.id}/role`, { methode: "PUT", corps: { role } });
      notifier(`${u.nom} est maintenant ${role === "admin" ? "administrateur" : "agriculteur"}`);
      recharger();
    } catch (e) { notifier(e.message, "erreur"); }
  }

  async function supprimer() {
    try {
      await api(`/api/admin/utilisateurs/${suppression.id}`, { methode: "DELETE" });
      notifier("Compte supprimé");
      setSuppression(null);
      recharger();
    } catch (e) { notifier(e.message, "erreur"); }
  }

  async function enregistrerSeuils() {
    try {
      for (const c of LISTE_CAPTEURS) {
        await api(`/api/seuils/defaut/${c}`, { methode: "PUT", corps: { min: Number(valeurs[c].min), max: Number(valeurs[c].max) } });
      }
      notifier("Seuils par défaut enregistrés");
    } catch (e) { notifier(e.message, "erreur"); }
  }

  return (
    <div className="pile">
      <div className="grille-indicateurs">
        <Indicateur icone={Users} libelle="Comptes" valeur={comptes.length} detail={`${comptes.filter((c) => c.role === "admin").length} administrateur(s)`} />
        <Indicateur icone={Map} ton="bleu" libelle="Parcelles" valeur={comptes.reduce((n, c) => n + Number(c.nb_parcelles), 0)} detail="toutes exploitations" />
        <Indicateur icone={Activity} ton="violet" libelle="Services en ligne" valeur={etat ? `${etat.services.filter((s) => s.disponible).length}/${etat.services.length}` : "…"} />
      </div>

      <Carte titre="Comptes utilisateurs" corpsSansMarge>
        <div className="tableau-conteneur">
          <table className="tableau">
            <thead><tr><th>Utilisateur</th><th>Rôle</th><th>Parcelles</th><th>Inscrit le</th><th className="droite"></th></tr></thead>
            <tbody>
              {comptes.map((u) => (
                <tr key={u.id}>
                  <td>
                    <div className="cellule-utilisateur">
                      <div className="avatar petit">{initiales(u.nom)}</div>
                      <div><b>{u.nom}</b><br /><span className="discret">{u.email}</span></div>
                    </div>
                  </td>
                  <td>
                    <select className="select-compact" value={u.role} disabled={u.id === utilisateur.id} onChange={(e) => changerRole(u, e.target.value)}>
                      <option value="agriculteur">Agriculteur</option>
                      <option value="admin">Administrateur</option>
                    </select>
                  </td>
                  <td>{u.nb_parcelles}</td>
                  <td className="discret nowrap">{dateLongue(u.cree_le)}</td>
                  <td className="droite">
                    {u.id === utilisateur.id ? <span className="discret">Vous</span>
                      : <button className="icone-bouton danger" title="Supprimer" onClick={() => setSuppression(u)}><Trash2 size={17} /></button>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Carte>

      <div className="grille-1-1">
        <Carte titre="Seuils par défaut" sousTitre="Appliqués aux parcelles sans seuil personnalisé"
          action={<Bouton icone={Save} onClick={enregistrerSeuils}>Enregistrer</Bouton>}>
          <div className="liste-seuils">
            {LISTE_CAPTEURS.map((c) => {
              const I = CAPTEURS[c].icone;
              return (
                <div key={c} className="seuil-ligne">
                  <div className="seuil-nom"><I size={18} style={{ color: CAPTEURS[c].couleur }} /><b>{CAPTEURS[c].nom}</b></div>
                  <div className="seuil-saisies">
                    <label>Min<input type="number" step="0.1" value={valeurs[c].min} onChange={(e) => setSaisie({ ...valeurs, [c]: { ...valeurs[c], min: e.target.value } })} /></label>
                    <label>Max<input type="number" step="0.1" value={valeurs[c].max} onChange={(e) => setSaisie({ ...valeurs, [c]: { ...valeurs[c], max: e.target.value } })} /></label>
                    <span className="unite">{CAPTEURS[c].unite}</span>
                  </div>
                </div>
              );
            })}
          </div>
        </Carte>

        <Carte titre="Services et files de messages" sousTitre="Rafraîchi toutes les 3 secondes">
          <div className="liste-services">
            {etat?.services.map((s) => (
              <div key={s.nom} className="service-ligne">
                <div><b>{s.nom}</b><br /><span className="discret petit-texte">
                  {typeof s.details === "string" ? s.details : Object.entries(s.details).filter(([k]) => k !== "service").map(([k, v]) => `${k} ${v ? "✓" : "✗"}`).join(" · ")}
                </span></div>
                <Pastille ok={s.disponible}>{s.disponible ? "En ligne" : "Hors ligne"}</Pastille>
              </div>
            ))}
          </div>
          <div className="files">
            {etat?.files.map((f) => (
              <div key={f.file} className="file"><span className="discret">{f.file}</span><b>{f.en_attente} en attente · {f.consommateurs} consommateur(s)</b></div>
            ))}
          </div>
          <div className="liens-externes">
            <a href="http://localhost:3000" target="_blank" rel="noreferrer">Grafana <ExternalLink size={13} /></a>
            <a href="http://localhost:15672" target="_blank" rel="noreferrer">RabbitMQ <ExternalLink size={13} /></a>
            <a href="http://localhost:9090" target="_blank" rel="noreferrer">Prometheus <ExternalLink size={13} /></a>
          </div>
        </Carte>
      </div>

      {suppression && (
        <Fenetre titre="Supprimer ce compte ?" onFermer={() => setSuppression(null)}
          pied={<><Bouton variante="secondaire" onClick={() => setSuppression(null)}>Annuler</Bouton><Bouton variante="danger" icone={Trash2} onClick={supprimer}>Supprimer</Bouton></>}>
          <p>Le compte <b>{suppression.nom}</b> ({suppression.email}) et ses {suppression.nb_parcelles} parcelle(s) seront supprimés définitivement.</p>
        </Fenetre>
      )}
    </div>
  );
}
