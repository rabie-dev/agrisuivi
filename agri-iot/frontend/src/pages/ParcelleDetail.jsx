// Détail d'une parcelle : valeurs actuelles, courbes temps réel, seuils personnalisés, alertes.
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, BellRing, History, RotateCcw, Save, Sprout } from "lucide-react";
import { api } from "../api.js";
import Graphique from "../components/Graphique.jsx";
import Mesure from "../components/Mesure.jsx";
import TableauAlertes from "../components/TableauAlertes.jsx";
import { Badge, Bouton, Carte, Chargement, Vide, useNotifier } from "../components/ui.jsx";
import { CAPTEURS, useChargement, useRafraichissement } from "../utils.js";

export default function ParcelleDetail() {
  const { id } = useParams();
  const notifier = useNotifier();
  const { donnees: p, erreur } = useChargement(() => api(`/api/parcelles/${id}`), [id]);
  const [seuils, setSeuils] = useState(null);
  const [saisie, setSaisie] = useState({});
  const [series, setSeries] = useState({});
  const [alertes, setAlertes] = useState([]);

  async function chargerSeuils(code) {
    const s = await api(`/api/seuils?parcelle=${encodeURIComponent(code)}`);
    setSeuils(s);
    setSaisie(Object.fromEntries(Object.entries(s).map(([c, v]) => [c, { min: v.min, max: v.max }])));
  }

  useRafraichissement(async () => {
    if (!p) return;
    if (!seuils) chargerSeuils(p.code).catch(() => {});
    const nouvelles = {};
    await Promise.all(p.capteurs.map(async (c) => {
      try { nouvelles[c] = (await api(`/api/mesures?parcelle=${encodeURIComponent(p.code)}&capteur=${c}&limite=80`)).reverse(); } catch { /* panne */ }
    }));
    setSeries((s) => ({ ...s, ...nouvelles }));
    try { setAlertes(await api(`/api/alertes?parcelle=${encodeURIComponent(p.code)}&limite=12`)); } catch { /* panne */ }
  }, 3000, [p]);

  if (erreur) return <Carte><Vide icone={Sprout} titre="Parcelle introuvable" texte={erreur} action={<Link to="/app/parcelles" className="bouton bouton-secondaire">Retour aux parcelles</Link>} /></Carte>;
  if (!p) return <Chargement />;

  async function enregistrer(c) {
    try {
      await api(`/api/seuils/${encodeURIComponent(p.code)}/${c}`, { methode: "PUT", corps: { min: Number(saisie[c].min), max: Number(saisie[c].max) } });
      notifier(`Seuil « ${CAPTEURS[c].nom} » enregistré`);
      chargerSeuils(p.code);
    } catch (e) { notifier(e.message, "erreur"); }
  }
  async function reinitialiser(c) {
    await api(`/api/seuils/${encodeURIComponent(p.code)}/${c}`, { methode: "DELETE" });
    notifier("Seuil par défaut rétabli");
    chargerSeuils(p.code);
  }

  return (
    <div className="pile">
      <Link to="/app/parcelles" className="lien-retour"><ArrowLeft size={16} /> Toutes les parcelles</Link>

      <div className="entete-parcelle carte">
        <div className="parcelle-icone grand"><Sprout size={26} /></div>
        <div className="entete-parcelle-texte">
          <div className="ligne-titre"><h2>{p.nom}</h2><span className="code">{p.code}</span></div>
          <p className="discret">{p.culture || "Culture non renseignée"} · {p.surface_ha} ha · propriétaire : {p.proprietaire}</p>
        </div>
        <Link to={`/app/historique?parcelle=${encodeURIComponent(p.code)}`} className="bouton bouton-secondaire"><History size={16} /> Historique</Link>
      </div>

      <div className="grille-mesures-larges">
        {p.capteurs.map((c) => <div key={c} className="carte"><Mesure capteur={c} mesure={series[c]?.at(-1)} seuil={seuils?.[c]} /></div>)}
      </div>

      <div className="grille-graphiques">
        {p.capteurs.map((c) => (
          <Carte key={c} titre={CAPTEURS[c].nom} sousTitre="80 dernières mesures · temps réel">
            <Graphique capteur={c} mesures={series[c] ?? []} seuil={seuils?.[c]} />
          </Carte>
        ))}
      </div>

      <div className="grille-1-1">
        <Carte titre="Seuils d'alerte" sousTitre="Une alerte est déclenchée quand une mesure sort de l'intervalle.">
          {!seuils ? <Chargement /> : (
            <div className="liste-seuils">
              {p.capteurs.map((c) => {
                const I = CAPTEURS[c].icone;
                return (
                  <div key={c} className="seuil-ligne">
                    <div className="seuil-nom">
                      <I size={18} style={{ color: CAPTEURS[c].couleur }} />
                      <div><b>{CAPTEURS[c].nom}</b><br />{seuils[c].personnalise ? <Badge ton="vert">Personnalisé</Badge> : <Badge>Par défaut</Badge>}</div>
                    </div>
                    <div className="seuil-saisies">
                      <label>Min<input type="number" step="0.1" value={saisie[c]?.min ?? ""} onChange={(e) => setSaisie({ ...saisie, [c]: { ...saisie[c], min: e.target.value } })} /></label>
                      <label>Max<input type="number" step="0.1" value={saisie[c]?.max ?? ""} onChange={(e) => setSaisie({ ...saisie, [c]: { ...saisie[c], max: e.target.value } })} /></label>
                      <span className="unite">{CAPTEURS[c].unite}</span>
                    </div>
                    <div className="seuil-actions">
                      <button className="icone-bouton" title="Enregistrer" onClick={() => enregistrer(c)}><Save size={17} /></button>
                      {seuils[c].personnalise && <button className="icone-bouton" title="Revenir au seuil par défaut" onClick={() => reinitialiser(c)}><RotateCcw size={17} /></button>}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </Carte>
        <Carte titre="Dernières alertes" corpsSansMarge action={<Link to="/app/alertes" className="lien-action">Toutes les alertes</Link>}>
          {alertes.length ? <TableauAlertes alertes={alertes} avecParcelle={false} compact onChange={async () => setAlertes(await api(`/api/alertes?parcelle=${encodeURIComponent(p.code)}&limite=12`))} />
            : <Vide icone={BellRing} titre="Aucune alerte" texte="Cette parcelle n'a jamais dépassé ses seuils." />}
        </Carte>
      </div>
    </div>
  );
}
