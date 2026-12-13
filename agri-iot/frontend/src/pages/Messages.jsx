// Administration : messages reçus via le formulaire de contact du site.
import { useState } from "react";
import { CheckCheck, Inbox, Mail, MailOpen } from "lucide-react";
import { api } from "../api.js";
import { Badge, Bouton, Carte, Chargement, Vide, useNotifier } from "../components/ui.jsx";
import { dateLongue, initiales, useChargement } from "../utils.js";

export default function Messages() {
  const notifier = useNotifier();
  const { donnees: messages, recharger } = useChargement(() => api("/api/admin/messages"));
  const [choisi, setChoisi] = useState(null);

  if (!messages) return <Chargement />;
  const nonLus = messages.filter((m) => !m.lu).length;
  const courant = messages.find((m) => m.id === choisi) ?? messages[0];

  async function ouvrir(m) {
    setChoisi(m.id);
    if (!m.lu) {
      try { await api(`/api/admin/messages/${m.id}/lu`, { methode: "PUT" }); recharger(); }
      catch (e) { notifier(e.message, "erreur"); }
    }
  }

  if (messages.length === 0) {
    return <Carte><Vide icone={Inbox} titre="Aucun message" texte="Les messages envoyés depuis la page Contact du site apparaîtront ici." /></Carte>;
  }

  return (
    <div className="pile">
      <p className="discret">{messages.length} message(s) reçu(s) · {nonLus} non lu(s)</p>
      <div className="boite-reception">
        <Carte corpsSansMarge className="liste-messages">
          {messages.map((m) => (
            <button key={m.id} className={`ligne-message ${m.id === courant.id ? "actif" : ""} ${m.lu ? "" : "non-lu"}`} onClick={() => ouvrir(m)}>
              <div className="avatar petit">{initiales(m.nom)}</div>
              <div className="ligne-message-texte">
                <strong>{m.nom}</strong>
                <span>{m.sujet}</span>
              </div>
              {!m.lu && <span className="point-non-lu" />}
            </button>
          ))}
        </Carte>
        <Carte className="message-detail" titre={courant.sujet} sousTitre={dateLongue(courant.cree_le)}
          action={courant.lu ? <Badge ton="vert"><CheckCheck size={14} /> Lu</Badge> : <Badge ton="orange">Nouveau</Badge>}>
          <div className="message-expediteur">
            <div className="avatar">{initiales(courant.nom)}</div>
            <div><strong>{courant.nom}</strong><a href={`mailto:${courant.email}`}>{courant.email}</a></div>
          </div>
          <p className="message-corps">{courant.message}</p>
          <div className="ligne-badges">
            <a className="bouton bouton-principal" href={`mailto:${courant.email}?subject=${encodeURIComponent("Re : " + courant.sujet)}`}><Mail size={16} /> Répondre par email</a>
            {!courant.lu && <Bouton variante="secondaire" icone={MailOpen} onClick={() => ouvrir(courant)}>Marquer comme lu</Bouton>}
          </div>
        </Carte>
      </div>
    </div>
  );
}
