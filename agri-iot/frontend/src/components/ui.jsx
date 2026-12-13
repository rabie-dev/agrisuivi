// Petits composants d'interface réutilisés partout.
import { createContext, useCallback, useContext, useState } from "react";
import { CheckCircle2, Loader2, X, XCircle } from "lucide-react";
import { NIVEAUX } from "../utils.js";

export function Carte({ titre, sousTitre, action, children, className = "", corpsSansMarge = false }) {
  return (
    <section className={`carte ${className}`}>
      {(titre || action) && (
        <header className="carte-entete">
          <div>
            {titre && <h2>{titre}</h2>}
            {sousTitre && <p className="discret">{sousTitre}</p>}
          </div>
          {action}
        </header>
      )}
      <div className={corpsSansMarge ? "" : "carte-corps"}>{children}</div>
    </section>
  );
}

export function Indicateur({ icone: Icone, libelle, valeur, detail, ton = "vert" }) {
  return (
    <div className="carte indicateur">
      <div className={`indicateur-icone ton-${ton}`}><Icone size={20} /></div>
      <div>
        <p className="indicateur-libelle">{libelle}</p>
        <p className="indicateur-valeur">{valeur}</p>
        {detail && <p className="indicateur-detail">{detail}</p>}
      </div>
    </div>
  );
}

export function Bouton({ variante = "principal", icone: Icone, chargement, children, className = "", ...props }) {
  return (
    <button className={`bouton bouton-${variante} ${className}`} disabled={chargement || props.disabled} {...props}>
      {chargement ? <Loader2 size={16} className="tourne" /> : Icone && <Icone size={16} />}
      {children}
    </button>
  );
}

export function BadgeNiveau({ niveau }) {
  return <span className={`badge badge-${niveau === "trop_bas" ? "orange" : "rouge"}`}>{NIVEAUX[niveau]}</span>;
}

export function Badge({ ton = "gris", children }) {
  return <span className={`badge badge-${ton}`}>{children}</span>;
}

export function Pastille({ ok, children }) {
  return <span className={`pastille ${ok ? "ok" : "ko"}`}>{children}</span>;
}

export function Vide({ icone: Icone, titre, texte, action }) {
  return (
    <div className="vide">
      <div className="vide-icone"><Icone size={26} /></div>
      <h3>{titre}</h3>
      {texte && <p className="discret">{texte}</p>}
      {action}
    </div>
  );
}

export function Chargement() {
  return <div className="chargement"><Loader2 className="tourne" size={22} /> Chargement…</div>;
}

export function Champ({ libelle, aide, children }) {
  return (
    <label className="champ">
      <span className="champ-libelle">{libelle}</span>
      {children}
      {aide && <span className="champ-aide">{aide}</span>}
    </label>
  );
}

export function Fenetre({ titre, onFermer, children, pied }) {
  return (
    <div className="fenetre-fond" onMouseDown={(e) => e.target === e.currentTarget && onFermer()}>
      <div className="fenetre" role="dialog" aria-modal="true">
        <header className="fenetre-entete">
          <h2>{titre}</h2>
          <button className="icone-bouton" onClick={onFermer} aria-label="Fermer"><X size={18} /></button>
        </header>
        <div className="fenetre-corps">{children}</div>
        {pied && <footer className="fenetre-pied">{pied}</footer>}
      </div>
    </div>
  );
}

// ---------- Notifications (« toasts ») ----------
const ContexteToast = createContext(() => {});

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);
  const notifier = useCallback((message, type = "ok") => {
    const id = Math.random();
    setToasts((t) => [...t, { id, message, type }]);
    setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 3500);
  }, []);
  return (
    <ContexteToast.Provider value={notifier}>
      {children}
      <div className="toasts">
        {toasts.map((t) => (
          <div key={t.id} className={`toast toast-${t.type}`}>
            {t.type === "ok" ? <CheckCircle2 size={18} /> : <XCircle size={18} />} {t.message}
          </div>
        ))}
      </div>
    </ContexteToast.Provider>
  );
}

export const useNotifier = () => useContext(ContexteToast);
