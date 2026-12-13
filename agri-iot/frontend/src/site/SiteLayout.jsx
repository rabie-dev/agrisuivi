// En-tête et pied de page du site public (Accueil, À propos, Contact).
import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import { ArrowRight, Mail, MapPin, Menu, Phone, Sprout, X } from "lucide-react";
import { useAuth } from "../auth.jsx";

const LIENS = [
  { vers: "/", libelle: "Accueil" },
  { vers: "/a-propos", libelle: "À propos" },
  { vers: "/contact", libelle: "Contact" },
];

export default function SiteLayout() {
  const { utilisateur } = useAuth();
  const [defile, setDefile] = useState(false);
  const [ouvert, setOuvert] = useState(false);
  const lieu = useLocation();

  // L'en-tête devient opaque quand on fait défiler la page
  useEffect(() => {
    const surDefilement = () => setDefile(window.scrollY > 30);
    surDefilement();
    window.addEventListener("scroll", surDefilement);
    return () => window.removeEventListener("scroll", surDefilement);
  }, []);
  // Retour en haut à chaque changement de page
  useEffect(() => { window.scrollTo(0, 0); setOuvert(false); }, [lieu.pathname]);

  return (
    <div className="site">
      <header className={`site-entete ${defile ? "defile" : ""}`}>
        <div className="site-conteneur site-entete-interieur">
          <Link to="/" className="site-marque">
            <span className="marque-logo"><Sprout size={20} /></span> AgriSuivi
          </Link>
          <nav className={`site-nav ${ouvert ? "ouverte" : ""}`}>
            {LIENS.map((l) => <NavLink key={l.vers} to={l.vers} end className="site-lien">{l.libelle}</NavLink>)}
            {utilisateur ? (
              <Link to="/app" className="bouton bouton-principal">Mon espace <ArrowRight size={16} /></Link>
            ) : (
              <>
                <Link to="/connexion" className="site-lien">Connexion</Link>
                <Link to="/inscription" className="bouton bouton-principal">Essayer gratuitement</Link>
              </>
            )}
          </nav>
          <button className="icone-bouton site-burger" onClick={() => setOuvert(!ouvert)} aria-label="Menu">
            {ouvert ? <X size={22} /> : <Menu size={22} />}
          </button>
        </div>
      </header>

      <main><Outlet /></main>

      <footer className="site-pied">
        <div className="site-conteneur site-pied-grille">
          <div>
            <Link to="/" className="site-marque clair"><span className="marque-logo"><Sprout size={20} /></span> AgriSuivi</Link>
            <p>La supervision connectée de vos parcelles : capteurs, alertes et historique réunis dans une seule application.</p>
          </div>
          <div>
            <h4>Navigation</h4>
            <Link to="/">Accueil</Link><Link to="/a-propos">À propos</Link><Link to="/contact">Contact</Link>
          </div>
          <div>
            <h4>Application</h4>
            <Link to="/connexion">Se connecter</Link><Link to="/inscription">Créer un compte</Link><Link to="/app">Tableau de bord</Link>
          </div>
          <div>
            <h4>Contact</h4>
            <span><MapPin size={15} /> Centre d'Excellence, Université Ibn Zohr, B.P. 32/S, Agadir 80000, Maroc</span>
            <span><Mail size={15} /> contact@agrisuivi.ma</span>
            <span><Phone size={15} /> +212 5 28 22 71 25</span>
          </div>
        </div>
        <div className="site-conteneur site-pied-bas">
          <span>© 2026 AgriSuivi · Projet Systèmes Répartis et Distribués</span>
          <span>Fait avec React, FastAPI et RabbitMQ</span>
        </div>
      </footer>
    </div>
  );
}
