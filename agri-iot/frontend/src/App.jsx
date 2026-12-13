// Routes : le site public (/, /a-propos, /contact), l'authentification, puis l'application sous /app.
import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./auth.jsx";
import SiteLayout from "./site/SiteLayout.jsx";
import Accueil from "./site/Accueil.jsx";
import APropos from "./site/APropos.jsx";
import Contact from "./site/Contact.jsx";
import Layout from "./components/Layout.jsx";
import Connexion from "./pages/Connexion.jsx";
import Inscription from "./pages/Inscription.jsx";
import TableauDeBord from "./pages/TableauDeBord.jsx";
import Parcelles from "./pages/Parcelles.jsx";
import ParcelleDetail from "./pages/ParcelleDetail.jsx";
import Historique from "./pages/Historique.jsx";
import Alertes from "./pages/Alertes.jsx";
import Profil from "./pages/Profil.jsx";
import Admin from "./pages/Admin.jsx";
import Messages from "./pages/Messages.jsx";

export default function App() {
  const { utilisateur, estAdmin } = useAuth();
  const connecte = Boolean(utilisateur);

  return (
    <Routes>
      {/* Site public */}
      <Route element={<SiteLayout />}>
        <Route index element={<Accueil />} />
        <Route path="a-propos" element={<APropos />} />
        <Route path="contact" element={<Contact />} />
      </Route>

      {/* Connexion / inscription (renvoie vers l'application si déjà connecté) */}
      <Route path="connexion" element={connecte ? <Navigate to="/app" replace /> : <Connexion />} />
      <Route path="inscription" element={connecte ? <Navigate to="/app" replace /> : <Inscription />} />

      {/* Application (réservée aux utilisateurs connectés) */}
      <Route path="app" element={connecte ? <Layout /> : <Navigate to="/connexion" replace />}>
        <Route index element={<TableauDeBord />} />
        <Route path="parcelles" element={<Parcelles />} />
        <Route path="parcelles/:id" element={<ParcelleDetail />} />
        <Route path="historique" element={<Historique />} />
        <Route path="alertes" element={<Alertes />} />
        <Route path="profil" element={<Profil />} />
        {estAdmin && <Route path="admin" element={<Admin />} />}
        {estAdmin && <Route path="messages" element={<Messages />} />}
        <Route path="*" element={<Navigate to="/app" replace />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
