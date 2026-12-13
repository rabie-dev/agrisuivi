// Contexte d'authentification : qui est connecté, connexion, déconnexion.
import { createContext, useContext, useEffect, useState } from "react";
import { api, quandSessionExpire, session } from "./api.js";

const Contexte = createContext(null);

export function AuthProvider({ children }) {
  const [utilisateur, setUtilisateur] = useState(() => session.lire()?.utilisateur ?? null);

  useEffect(() => quandSessionExpire(() => { session.effacer(); setUtilisateur(null); }), []);

  async function connexion(email, mot_de_passe) {
    const { jeton, utilisateur } = await api("/api/auth/connexion", { methode: "POST", corps: { email, mot_de_passe } });
    session.enregistrer({ jeton, utilisateur });
    setUtilisateur(utilisateur);
  }

  function deconnexion() {
    session.effacer();
    setUtilisateur(null);
  }

  function majUtilisateur(champs) {
    const s = session.lire();
    const nouveau = { ...s.utilisateur, ...champs };
    session.enregistrer({ ...s, utilisateur: nouveau });
    setUtilisateur(nouveau);
  }

  const valeur = { utilisateur, estAdmin: utilisateur?.role === "admin", connexion, deconnexion, majUtilisateur };
  return <Contexte.Provider value={valeur}>{children}</Contexte.Provider>;
}

export const useAuth = () => useContext(Contexte);
