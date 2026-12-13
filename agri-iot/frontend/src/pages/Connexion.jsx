import { useState } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, BellRing, LineChart, Lock, Mail, ShieldCheck, Sprout } from "lucide-react";
import { useAuth } from "../auth.jsx";
import { Bouton } from "../components/ui.jsx";

export function PageAuth({ children }) {
  return (
    <div className="auth">
      <div className="auth-visuel">
        <Link to="/" className="auth-marque"><div className="marque-logo"><Sprout size={22} /></div> AgriSuivi</Link>
        <div className="auth-accroche">
          <h1>Vos parcelles,<br />sous surveillance en temps réel.</h1>
          <p>Humidité du sol, température, humidité de l'air : suivez chaque capteur et soyez alerté dès qu'une valeur sort de vos seuils.</p>
          <ul>
            <li><LineChart size={18} /> Courbes en temps réel et historique complet</li>
            <li><BellRing size={18} /> Alertes configurables parcelle par parcelle</li>
            <li><ShieldCheck size={18} /> Architecture distribuée tolérante aux pannes</li>
          </ul>
        </div>
        <p className="auth-pied">Projet Systèmes Répartis et Distribués · 2026</p>
      </div>
      <div className="auth-formulaire">
        <Link to="/" className="lien-retour auth-retour"><ArrowLeft size={16} /> Retour au site</Link>
        {children}
      </div>
    </div>
  );
}

export default function Connexion() {
  const { connexion } = useAuth();
  const [email, setEmail] = useState("");
  const [mdp, setMdp] = useState("");
  const [erreur, setErreur] = useState("");
  const [chargement, setChargement] = useState(false);

  async function envoyer(e) {
    e.preventDefault();
    setErreur("");
    setChargement(true);
    try {
      await connexion(email, mdp);
    } catch (err) {
      setErreur(err.message);
      setChargement(false);
    }
  }

  const remplir = (m, p) => { setEmail(m); setMdp(p); };

  return (
    <PageAuth>
      <form className="auth-carte" onSubmit={envoyer}>
        <h2>Connexion</h2>
        <p className="discret">Heureux de vous revoir ! Connectez-vous à votre espace.</p>
        <label className="champ">
          <span className="champ-libelle">Email</span>
          <div className="saisie-icone"><Mail size={16} /><input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="vous@exemple.fr" autoComplete="username" /></div>
        </label>
        <label className="champ">
          <span className="champ-libelle">Mot de passe</span>
          <div className="saisie-icone"><Lock size={16} /><input type="password" required value={mdp} onChange={(e) => setMdp(e.target.value)} placeholder="••••••••" autoComplete="current-password" /></div>
        </label>
        {erreur && <p className="message-erreur">{erreur}</p>}
        <Bouton type="submit" chargement={chargement} className="large">Se connecter</Bouton>
        <p className="centre discret">Pas encore de compte ? <Link to="/inscription">Créer un compte</Link></p>
        <div className="demo">
          <p>Comptes de démonstration</p>
          <div>
            <button type="button" onClick={() => remplir("demo@agri.local", "demo123")}>Agriculteur</button>
            <button type="button" onClick={() => remplir("admin@agri.local", "admin123")}>Administrateur</button>
          </div>
        </div>
      </form>
    </PageAuth>
  );
}
