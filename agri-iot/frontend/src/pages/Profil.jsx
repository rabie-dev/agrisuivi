// Profil : informations du compte, nom, mot de passe.
import { useState } from "react";
import { KeyRound, Save } from "lucide-react";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import { Badge, Bouton, Carte, Champ, Chargement, useNotifier } from "../components/ui.jsx";
import { dateLongue, initiales, useChargement } from "../utils.js";

export default function Profil() {
  const { majUtilisateur } = useAuth();
  const notifier = useNotifier();
  const { donnees: moi, recharger } = useChargement(() => api("/api/moi"));
  const [nom, setNom] = useState(null);
  const [mdp, setMdp] = useState({ actuel: "", nouveau: "", confirmation: "" });
  const [erreurMdp, setErreurMdp] = useState("");

  if (!moi) return <Chargement />;

  async function enregistrerNom(e) {
    e.preventDefault();
    try {
      const u = await api("/api/moi", { methode: "PUT", corps: { nom: nom ?? moi.nom } });
      majUtilisateur({ nom: u.nom });
      notifier("Profil mis à jour");
      recharger();
    } catch (err) { notifier(err.message, "erreur"); }
  }

  async function changerMdp(e) {
    e.preventDefault();
    if (mdp.nouveau !== mdp.confirmation) return setErreurMdp("Les deux mots de passe sont différents.");
    try {
      await api("/api/moi", { methode: "PUT", corps: { mot_de_passe_actuel: mdp.actuel, nouveau_mot_de_passe: mdp.nouveau } });
      setMdp({ actuel: "", nouveau: "", confirmation: "" });
      setErreurMdp("");
      notifier("Mot de passe modifié");
    } catch (err) { setErreurMdp(err.message); }
  }

  return (
    <div className="pile etroit">
      <div className="carte profil-entete">
        <div className="avatar tres-grand">{initiales(moi.nom)}</div>
        <div>
          <h2>{moi.nom}</h2>
          <p className="discret">{moi.email}</p>
          <div className="ligne-badges">
            <Badge ton={moi.role === "admin" ? "violet" : "vert"}>{moi.role === "admin" ? "Administrateur" : "Agriculteur"}</Badge>
            <span className="discret">Membre depuis le {dateLongue(moi.cree_le)}</span>
          </div>
        </div>
      </div>

      <div className="grille-1-1">
        <Carte titre="Informations personnelles">
          <form className="formulaire" onSubmit={enregistrerNom}>
            <Champ libelle="Nom ou exploitation"><input required minLength={2} value={nom ?? moi.nom} onChange={(e) => setNom(e.target.value)} /></Champ>
            <Champ libelle="Email" aide="L'email ne peut pas être modifié."><input value={moi.email} disabled /></Champ>
            <div><Bouton type="submit" icone={Save}>Enregistrer</Bouton></div>
          </form>
        </Carte>
        <Carte titre="Sécurité" sousTitre="Changer votre mot de passe">
          <form className="formulaire" onSubmit={changerMdp}>
            <Champ libelle="Mot de passe actuel"><input type="password" required value={mdp.actuel} onChange={(e) => setMdp({ ...mdp, actuel: e.target.value })} autoComplete="current-password" /></Champ>
            <Champ libelle="Nouveau mot de passe" aide="6 caractères minimum"><input type="password" required minLength={6} value={mdp.nouveau} onChange={(e) => setMdp({ ...mdp, nouveau: e.target.value })} autoComplete="new-password" /></Champ>
            <Champ libelle="Confirmation"><input type="password" required value={mdp.confirmation} onChange={(e) => setMdp({ ...mdp, confirmation: e.target.value })} autoComplete="new-password" /></Champ>
            {erreurMdp && <p className="message-erreur">{erreurMdp}</p>}
            <div><Bouton type="submit" icone={KeyRound}>Changer le mot de passe</Bouton></div>
          </form>
        </Carte>
      </div>
    </div>
  );
}
