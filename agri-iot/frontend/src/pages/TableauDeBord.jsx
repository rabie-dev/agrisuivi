// Tableau de bord : vue d'ensemble en temps réel (rafraîchie toutes les 3 s).
import { useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, BellRing, Cpu, Map, Plus, Server, Sprout } from "lucide-react";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import Mesure from "../components/Mesure.jsx";
import TableauAlertes from "../components/TableauAlertes.jsx";
import { Carte, Chargement, Indicateur, Pastille, Vide } from "../components/ui.jsx";
import { depuis, horsSeuil, useRafraichissement } from "../utils.js";

export default function TableauDeBord() {
  const { utilisateur } = useAuth();
  const [parcelles, setParcelles] = useState(null);
  const [seuils, setSeuils] = useState({});
  const [dernieres, setDernieres] = useState({});
  const [alertes, setAlertes] = useState([]);
  const [etat, setEtat] = useState(null);

  async function chargerParcelles() {
    const liste = await api("/api/parcelles");
    setParcelles(liste);
    const s = {};
    await Promise.all(liste.map(async (p) => {
      try { s[p.code] = await api(`/api/seuils?parcelle=${encodeURIComponent(p.code)}`); } catch { /* panne */ }
    }));
    setSeuils(s);
  }
  useRafraichissement(() => chargerParcelles().catch(() => setParcelles((p) => p ?? [])), 30000);

  async function rafraichir() {
    try {
      const parCode = {};
      for (const m of await api("/api/mesures/dernieres")) (parCode[m.parcelle] ??= {})[m.capteur] = m;
      setDernieres(parCode);
    } catch { /* bandeau global */ }
    try { setAlertes(await api("/api/alertes?statut=a_traiter&limite=200")); } catch { /* idem */ }
    try { setEtat(await api("/api/etat")); } catch { /* idem */ }
  }
  useRafraichissement(rafraichir, 3000);

  if (!parcelles) return <Chargement />;

  const nbCapteurs = parcelles.reduce((n, p) => n + p.capteurs.length, 0);
  const horsNorme = parcelles.reduce((n, p) => n + p.capteurs.filter((c) => {
    const m = dernieres[p.code]?.[c];
    return m && horsSeuil(m.valeur, seuils[p.code]?.[c]);
  }).length, 0);
  const enLigne = etat?.services.filter((s) => s.disponible).length;
  const heureJour = new Date().getHours();

  return (
    <div className="pile">
      <div className="bienvenue">
        <div>
          <h2>{heureJour < 18 ? "Bonjour" : "Bonsoir"}, {utilisateur.nom} 👋</h2>
          <p className="discret">Voici l'état de vos cultures en ce moment.</p>
        </div>
        <Link to="/app/parcelles" className="bouton bouton-principal"><Plus size={16} /> Nouvelle parcelle</Link>
      </div>

      <div className="grille-indicateurs">
        <Indicateur icone={Map} libelle="Parcelles suivies" valeur={parcelles.length}
          detail={`${parcelles.reduce((s, p) => s + p.surface_ha, 0).toFixed(1)} ha au total`} />
        <Indicateur icone={Cpu} ton="bleu" libelle="Capteurs actifs" valeur={nbCapteurs}
          detail={horsNorme ? `${horsNorme} valeur(s) hors seuil` : "Toutes les valeurs sont normales"} />
        <Indicateur icone={BellRing} ton={alertes.length ? "rouge" : "vert"} libelle="Alertes à traiter" valeur={alertes.length}
          detail={alertes.length ? `Dernière ${depuis(alertes[0].horodatage)}` : "Rien à signaler"} />
        <Indicateur icone={Server} ton={etat && enLigne < etat.services.length ? "orange" : "violet"} libelle="Services en ligne"
          valeur={etat ? `${enLigne}/${etat.services.length}` : "…"} detail="Architecture distribuée" />
      </div>

      {parcelles.length === 0 ? (
        <Carte>
          <Vide icone={Sprout} titre="Aucune parcelle pour l'instant"
            texte="Déclarez votre première parcelle : ses capteurs commenceront à envoyer des mesures dans les 30 secondes."
            action={<Link to="/app/parcelles" className="bouton bouton-principal"><Plus size={16} /> Créer une parcelle</Link>} />
        </Carte>
      ) : (
        <div className="grille-parcelles">
          {parcelles.map((p) => {
            const valeurs = dernieres[p.code] || {};
            const recente = Object.values(valeurs).map((m) => m.horodatage).sort().at(-1);
            const nbAlertes = alertes.filter((a) => a.parcelle === p.code).length;
            return (
              <Link key={p.id} to={`/app/parcelles/${p.id}`} className="carte carte-parcelle">
                <div className="carte-parcelle-entete">
                  <div className="parcelle-icone"><Sprout size={18} /></div>
                  <div className="parcelle-titre">
                    <h3>{p.nom}</h3>
                    <p className="discret">{p.culture || "Culture non renseignée"} · {p.surface_ha} ha</p>
                  </div>
                  <span className="code">{p.code}</span>
                </div>
                <div className="grille-mesures">
                  {p.capteurs.map((c) => <Mesure key={c} capteur={c} mesure={valeurs[c]} seuil={seuils[p.code]?.[c]} compact />)}
                </div>
                <div className="carte-parcelle-pied">
                  <span className="discret"><span className={`point ${recente ? "ok" : "attente"}`} /> {recente ? `Mis à jour ${depuis(recente)}` : "En attente de mesures"}</span>
                  {nbAlertes > 0 ? <span className="badge badge-rouge">{nbAlertes} alerte(s)</span> : <ArrowRight size={16} className="discret" />}
                </div>
              </Link>
            );
          })}
        </div>
      )}

      <div className="grille-2-1">
        <Carte titre="Alertes à traiter" sousTitre="Les plus récentes de vos parcelles"
          action={<Link to="/app/alertes" className="lien-action">Tout voir <ArrowRight size={14} /></Link>} corpsSansMarge>
          {alertes.length ? <TableauAlertes alertes={alertes.slice(0, 6)} onChange={rafraichir} compact />
            : <Vide icone={BellRing} titre="Aucune alerte en attente" texte="Toutes vos parcelles sont dans les seuils." />}
        </Carte>
        <Carte titre="État du système" sousTitre="Services et files RabbitMQ">
          <div className="liste-services">
            {etat?.services.map((s) => (
              <div key={s.nom} className="service-ligne"><span>{s.nom}</span><Pastille ok={s.disponible}>{s.disponible ? "En ligne" : "Hors ligne"}</Pastille></div>
            ))}
          </div>
          <div className="files">
            {etat?.files.map((f) => (
              <div key={f.file} className="file">
                <span className="discret">{f.file}</span>
                <b className={f.en_attente > 20 ? "texte-rouge" : ""}>{f.en_attente} en attente</b>
              </div>
            ))}
          </div>
        </Carte>
      </div>
    </div>
  );
}
