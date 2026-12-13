import { useState } from "react";
import { Link } from "react-router-dom";
import { Lock, Mail, Tractor } from "lucide-react";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import { Bouton } from "../components/ui.jsx";
import { PageAuth } from "./Connexion.jsx";

export default function Inscription() {
  const { connexion } = useAuth();
  const [f, setF] = useState({ nom: "", email: "", mot_de_passe: "", confirmation: "" });
  const [erreur, setErreur] = useState("");
  const [chargement, setChargement] = useState(false);
  const maj = (cle) => (e) => setF({ ...f, [cle]: e.target.value });

  async function envoyer(e) {
    e.preventDefault();
    if (f.mot_de_passe !== f.confirmation) return setErreur("Les deux mots de passe sont différents.");
    setErreur("");
    setChargement(true);
    try {
      await api("/api/auth/inscription", { methode: "POST", corps: { nom: f.nom, email: f.email, mot_de_passe: f.mot_de_passe } });
      await connexion(f.email, f.mot_de_passe); // connexion automatique
    } catch (err) {
      setErreur(err.message);
      setChargement(false);
    }
  }

  return (
    <PageAuth>
      <form className="auth-carte" onSubmit={envoyer}>
        <h2>Créer un compte</h2>
        <p className="discret">Quelques secondes suffisent pour suivre vos parcelles.</p>
        <label className="champ"><span className="champ-libelle">Nom ou exploitation</span>
          <div className="saisie-icone"><Tractor size={16} /><input required minLength={2} value={f.nom} onChange={maj("nom")} placeholder="Ferme des Oliviers" /></div></label>
        <label className="champ"><span className="champ-libelle">Email</span>
          <div className="saisie-icone"><Mail size={16} /><input type="email" required value={f.email} onChange={maj("email")} placeholder="vous@exemple.fr" autoComplete="username" /></div></label>
        <div className="grille-2">
          <label className="champ"><span className="champ-libelle">Mot de passe</span>
            <div className="saisie-icone"><Lock size={16} /><input type="password" required minLength={6} value={f.mot_de_passe} onChange={maj("mot_de_passe")} placeholder="6 caractères min." autoComplete="new-password" /></div></label>
          <label className="champ"><span className="champ-libelle">Confirmation</span>
            <div className="saisie-icone"><Lock size={16} /><input type="password" required value={f.confirmation} onChange={maj("confirmation")} placeholder="••••••" autoComplete="new-password" /></div></label>
        </div>
        {erreur && <p className="message-erreur">{erreur}</p>}
        <Bouton type="submit" chargement={chargement} className="large">Créer mon compte</Bouton>
        <p className="centre discret">Déjà inscrit ? <Link to="/connexion">Se connecter</Link></p>
      </form>
    </PageAuth>
  );
}
