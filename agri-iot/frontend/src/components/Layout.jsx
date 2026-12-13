// Mise en page de l'application connectée : barre latérale + barre du haut + contenu.
import { useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { AlertTriangle, Bell, Globe, History, LayoutDashboard, LogOut, Mail, Map, Menu, ShieldCheck, Sprout, UserRound, X } from "lucide-react";
import { useAuth } from "../auth.jsx";
import { api } from "../api.js";
import { initiales, useRafraichissement } from "../utils.js";

const MENU = [
  { vers: "/app", libelle: "Tableau de bord", icone: LayoutDashboard, exact: true },
  { vers: "/app/parcelles", libelle: "Parcelles", icone: Map },
  { vers: "/app/historique", libelle: "Historique", icone: History },
  { vers: "/app/alertes", libelle: "Alertes", icone: Bell, compteur: true },
];

const TITRES = {
  "/app": "Tableau de bord", "/app/parcelles": "Parcelles", "/app/historique": "Historique des mesures",
  "/app/alertes": "Alertes", "/app/profil": "Mon profil", "/app/admin": "Administration",
  "/app/messages": "Messages de contact",
};

export default function Layout() {
  const { utilisateur, estAdmin, deconnexion } = useAuth();
  const [menuOuvert, setMenuOuvert] = useState(false);
  const [aTraiter, setATraiter] = useState(0);
  const [enPanne, setEnPanne] = useState([]);
  const lieu = useLocation();
  const naviguer = useNavigate();

  // Surveillance globale : services en panne et nombre d'alertes à traiter
  useRafraichissement(async () => {
    try {
      const etat = await api("/api/etat");
      setEnPanne(etat.services.filter((s) => !s.disponible).map((s) => s.nom));
    } catch {
      setEnPanne(["gateway"]);
    }
    try {
      setATraiter((await api("/api/alertes?statut=a_traiter&limite=1000")).length);
    } catch { /* déjà signalé */ }
  }, 5000);

  const titre = TITRES[lieu.pathname] ?? (lieu.pathname.startsWith("/app/parcelles/") ? "Détail de la parcelle" : "");

  return (
    <div className="appli">
      <aside className={`barre-laterale ${menuOuvert ? "ouverte" : ""}`}>
        <Link to="/" className="marque">
          <div className="marque-logo"><Sprout size={20} /></div>
          <div>
            <strong>AgriSuivi</strong>
            <span>Supervision agricole</span>
          </div>
        </Link>
        <button className="icone-bouton fermer-menu" onClick={() => setMenuOuvert(false)} aria-label="Fermer le menu"><X size={18} /></button>

        <nav className="menu">
          <p className="menu-titre">Navigation</p>
          {MENU.map(({ vers, libelle, icone: Icone, exact, compteur }) => (
            <NavLink key={vers} to={vers} end={exact} onClick={() => setMenuOuvert(false)} className="menu-lien">
              <Icone size={18} /> <span>{libelle}</span>
              {compteur && aTraiter > 0 && <span className="menu-compteur">{aTraiter}</span>}
            </NavLink>
          ))}
          {estAdmin && (
            <>
              <p className="menu-titre">Gestion</p>
              <NavLink to="/app/admin" onClick={() => setMenuOuvert(false)} className="menu-lien">
                <ShieldCheck size={18} /> <span>Administration</span>
              </NavLink>
              <NavLink to="/app/messages" onClick={() => setMenuOuvert(false)} className="menu-lien">
                <Mail size={18} /> <span>Messages</span>
              </NavLink>
            </>
          )}
        </nav>

        <div className="systeme">
          <span className={`point ${enPanne.length ? "ko" : "ok"}`} />
          {enPanne.length ? `${enPanne.length} service(s) en panne` : "Tous les services en ligne"}
        </div>

        <div className="profil-mini">
          <div className="avatar">{initiales(utilisateur.nom)}</div>
          <div className="profil-mini-texte">
            <strong>{utilisateur.nom}</strong>
            <span>{estAdmin ? "Administrateur" : "Agriculteur"}</span>
          </div>
          <button className="icone-bouton" title="Se déconnecter" onClick={() => { deconnexion(); naviguer("/"); }}><LogOut size={18} /></button>
        </div>
      </aside>
      {menuOuvert && <div className="voile" onClick={() => setMenuOuvert(false)} />}

      <div className="principal">
        <header className="barre-haut">
          <button className="icone-bouton ouvrir-menu" onClick={() => setMenuOuvert(true)} aria-label="Menu"><Menu size={20} /></button>
          <h1>{titre}</h1>
          <div className="barre-haut-droite">
            <Link to="/" className="icone-bouton" title="Voir le site"><Globe size={20} /></Link>
            <button className="icone-bouton cloche" onClick={() => naviguer("/app/alertes")} title="Alertes à traiter">
              <Bell size={20} />
              {aTraiter > 0 && <span className="cloche-compteur">{aTraiter > 99 ? "99+" : aTraiter}</span>}
            </button>
            <button className="utilisateur" onClick={() => naviguer("/app/profil")}>
              <div className="avatar petit">{initiales(utilisateur.nom)}</div>
              <span>{utilisateur.nom}</span>
              <UserRound size={16} className="discret" />
            </button>
          </div>
        </header>

        {enPanne.length > 0 && (
          <div className="bandeau-panne">
            <AlertTriangle size={18} />
            <span><b>Mode dégradé :</b> service(s) indisponible(s) : {enPanne.join(", ")}. Les données affichées peuvent dater de la dernière réponse connue.</span>
          </div>
        )}

        <main className="contenu">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
