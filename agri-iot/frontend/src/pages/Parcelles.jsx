// Gestion des parcelles : liste, création, modification, suppression.
import { useState } from "react";
import { Link } from "react-router-dom";
import { Eye, Map, Pencil, Plus, Search, Trash2 } from "lucide-react";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import { Bouton, Carte, Champ, Chargement, Fenetre, Vide, useNotifier } from "../components/ui.jsx";
import { CAPTEURS, LISTE_CAPTEURS, dateLongue, useChargement } from "../utils.js";

export default function Parcelles() {
  const { estAdmin } = useAuth();
  const notifier = useNotifier();
  const { donnees: parcelles, recharger } = useChargement(() => api("/api/parcelles"));
  const [edition, setEdition] = useState(null);      // null | {} (nouvelle) | parcelle
  const [suppression, setSuppression] = useState(null);
  const [recherche, setRecherche] = useState("");

  if (!parcelles) return <Chargement />;
  const filtrees = parcelles.filter((p) => `${p.code} ${p.nom} ${p.culture} ${p.proprietaire}`.toLowerCase().includes(recherche.toLowerCase()));

  async function supprimer() {
    try {
      await api(`/api/parcelles/${suppression.id}`, { methode: "DELETE" });
      notifier(`Parcelle ${suppression.code} supprimée`);
      setSuppression(null);
      recharger();
    } catch (e) { notifier(e.message, "erreur"); }
  }

  return (
    <div className="pile">
      <div className="bienvenue">
        <div>
          <h2>{estAdmin ? "Toutes les parcelles" : "Mes parcelles"}</h2>
          <p className="discret">{parcelles.length} parcelle(s) · {parcelles.reduce((s, p) => s + p.surface_ha, 0).toFixed(1)} ha</p>
        </div>
        <Bouton icone={Plus} onClick={() => setEdition({})}>Nouvelle parcelle</Bouton>
      </div>

      <Carte corpsSansMarge
        titre={<div className="saisie-icone recherche"><Search size={16} /><input placeholder="Rechercher une parcelle…" value={recherche} onChange={(e) => setRecherche(e.target.value)} /></div>}>
        {filtrees.length === 0 ? (
          <Vide icone={Map} titre={parcelles.length ? "Aucun résultat" : "Aucune parcelle"}
            texte={parcelles.length ? "Essayez un autre mot-clé." : "Créez votre première parcelle pour commencer la surveillance."} />
        ) : (
          <div className="tableau-conteneur">
            <table className="tableau">
              <thead>
                <tr><th>Parcelle</th><th>Culture</th><th>Surface</th><th>Capteurs</th>{estAdmin && <th>Propriétaire</th>}<th>Créée le</th><th className="droite">Actions</th></tr>
              </thead>
              <tbody>
                {filtrees.map((p) => (
                  <tr key={p.id}>
                    <td><Link to={`/app/parcelles/${p.id}`} className="cellule-parcelle"><span className="code">{p.code}</span> <b>{p.nom}</b></Link></td>
                    <td>{p.culture || <span className="discret">—</span>}</td>
                    <td className="nowrap">{p.surface_ha} ha</td>
                    <td>
                      <div className="icones-capteurs">
                        {p.capteurs.map((c) => { const I = CAPTEURS[c].icone; return <span key={c} title={CAPTEURS[c].nom} style={{ color: CAPTEURS[c].couleur }}><I size={16} /></span>; })}
                      </div>
                    </td>
                    {estAdmin && <td>{p.proprietaire}</td>}
                    <td className="discret nowrap">{dateLongue(p.cree_le)}</td>
                    <td className="droite nowrap">
                      <Link to={`/app/parcelles/${p.id}`} className="icone-bouton" title="Voir"><Eye size={17} /></Link>
                      <button className="icone-bouton" title="Modifier" onClick={() => setEdition(p)}><Pencil size={17} /></button>
                      <button className="icone-bouton danger" title="Supprimer" onClick={() => setSuppression(p)}><Trash2 size={17} /></button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Carte>

      {edition && <FormulaireParcelle parcelle={edition.id ? edition : null} onFermer={() => setEdition(null)} onEnregistre={() => { setEdition(null); recharger(); }} />}

      {suppression && (
        <Fenetre titre="Supprimer la parcelle ?" onFermer={() => setSuppression(null)}
          pied={<><Bouton variante="secondaire" onClick={() => setSuppression(null)}>Annuler</Bouton><Bouton variante="danger" icone={Trash2} onClick={supprimer}>Supprimer</Bouton></>}>
          <p>La parcelle <b>{suppression.code} – {suppression.nom}</b> sera supprimée et ses capteurs arrêteront d'envoyer des mesures. L'historique déjà enregistré est conservé.</p>
        </Fenetre>
      )}
    </div>
  );
}

function FormulaireParcelle({ parcelle, onFermer, onEnregistre }) {
  const notifier = useNotifier();
  const [f, setF] = useState({
    code: parcelle?.code ?? "", nom: parcelle?.nom ?? "", culture: parcelle?.culture ?? "",
    surface_ha: parcelle?.surface_ha ?? 1, capteurs: parcelle?.capteurs ?? [...LISTE_CAPTEURS],
  });
  const [erreur, setErreur] = useState("");
  const [chargement, setChargement] = useState(false);
  const maj = (cle) => (e) => setF({ ...f, [cle]: e.target.value });
  const basculer = (c) => setF({ ...f, capteurs: f.capteurs.includes(c) ? f.capteurs.filter((x) => x !== c) : [...f.capteurs, c] });

  async function envoyer(e) {
    e.preventDefault();
    if (!f.capteurs.length) return setErreur("Choisissez au moins un capteur.");
    setChargement(true);
    const corps = { nom: f.nom, culture: f.culture, surface_ha: Number(f.surface_ha), capteurs: f.capteurs };
    try {
      if (parcelle) await api(`/api/parcelles/${parcelle.id}`, { methode: "PUT", corps });
      else await api("/api/parcelles", { methode: "POST", corps: { ...corps, code: f.code } });
      notifier(parcelle ? "Parcelle modifiée" : "Parcelle créée — premières mesures dans 30 s");
      onEnregistre();
    } catch (err) {
      setErreur(err.message);
      setChargement(false);
    }
  }

  return (
    <Fenetre titre={parcelle ? `Modifier ${parcelle.code}` : "Nouvelle parcelle"} onFermer={onFermer}
      pied={<><Bouton variante="secondaire" type="button" onClick={onFermer}>Annuler</Bouton><Bouton form="form-parcelle" type="submit" chargement={chargement}>Enregistrer</Bouton></>}>
      <form id="form-parcelle" className="formulaire" onSubmit={envoyer}>
        <div className="grille-2">
          <Champ libelle="Code" aide={parcelle ? "Non modifiable" : "Identifiant des capteurs, ex. P4"}>
            <input required pattern="[A-Za-z0-9_\-]{1,20}" value={f.code} onChange={maj("code")} disabled={!!parcelle} placeholder="P4" />
          </Champ>
          <Champ libelle="Surface (ha)"><input type="number" step="0.1" min="0.1" required value={f.surface_ha} onChange={maj("surface_ha")} /></Champ>
        </div>
        <Champ libelle="Nom"><input required value={f.nom} onChange={maj("nom")} placeholder="Champ de l'est" /></Champ>
        <Champ libelle="Culture"><input value={f.culture} onChange={maj("culture")} placeholder="Blé, maïs, tomates…" /></Champ>
        <div className="champ">
          <span className="champ-libelle">Capteurs installés</span>
          <div className="choix-capteurs">
            {LISTE_CAPTEURS.map((c) => {
              const I = CAPTEURS[c].icone;
              const actif = f.capteurs.includes(c);
              return (
                <button type="button" key={c} className={`choix ${actif ? "actif" : ""}`} onClick={() => basculer(c)}>
                  <I size={18} style={{ color: CAPTEURS[c].couleur }} /> {CAPTEURS[c].nom}
                </button>
              );
            })}
          </div>
        </div>
        {erreur && <p className="message-erreur">{erreur}</p>}
      </form>
    </Fenetre>
  );
}
