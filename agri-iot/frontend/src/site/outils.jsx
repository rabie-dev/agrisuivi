// Outils du site vitrine : apparition au défilement, compteurs animés, carrousel.
import { useEffect, useRef, useState } from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";

// Fait apparaître un bloc en douceur quand il entre dans l'écran
export function Apparition({ children, delai = 0, className = "", effet = "monter" }) {
  const ref = useRef(null);
  const [visible, setVisible] = useState(false);
  useEffect(() => {
    const obs = new IntersectionObserver(([e]) => { if (e.isIntersecting) { setVisible(true); obs.disconnect(); } }, { threshold: 0.15 });
    obs.observe(ref.current);
    return () => obs.disconnect();
  }, []);
  return (
    <div ref={ref} className={`apparition effet-${effet} ${visible ? "visible" : ""} ${className}`} style={{ transitionDelay: `${delai}ms` }}>
      {children}
    </div>
  );
}

// Nombre qui « compte » jusqu'à sa valeur quand il devient visible
export function Compteur({ valeur, suffixe = "", duree = 1600 }) {
  const ref = useRef(null);
  const [n, setN] = useState(0);
  useEffect(() => {
    const obs = new IntersectionObserver(([e]) => {
      if (!e.isIntersecting) return;
      obs.disconnect();
      const debut = performance.now();
      const etape = (t) => {
        const p = Math.min(1, (t - debut) / duree);
        setN(Math.round(valeur * (1 - Math.pow(1 - p, 3))));
        if (p < 1) requestAnimationFrame(etape);
      };
      requestAnimationFrame(etape);
    }, { threshold: 0.4 });
    obs.observe(ref.current);
    return () => obs.disconnect();
  }, [valeur, duree]);
  return <span ref={ref}>{n.toLocaleString("fr-FR")}{suffixe}</span>;
}

// Carrousel générique : défilement automatique, flèches et points
export function Carrousel({ elements, rendu, intervalle = 5000, className = "", fleches = true }) {
  const [i, setI] = useState(0);
  const [pause, setPause] = useState(false);
  const n = elements.length;
  useEffect(() => {
    if (pause) return;
    const id = setInterval(() => setI((x) => (x + 1) % n), intervalle);
    return () => clearInterval(id);
  }, [pause, n, intervalle]);
  return (
    <div className={`carrousel ${className}`} onMouseEnter={() => setPause(true)} onMouseLeave={() => setPause(false)}>
      <div className="carrousel-piste" style={{ transform: `translateX(-${i * 100}%)` }}>
        {elements.map((e, k) => <div className={`carrousel-diapo ${k === i ? "active" : ""}`} key={k}>{rendu(e, k === i)}</div>)}
      </div>
      {fleches && (
        <>
          <button className="carrousel-fleche gauche" onClick={() => setI((i - 1 + n) % n)} aria-label="Précédent"><ChevronLeft size={22} /></button>
          <button className="carrousel-fleche droite" onClick={() => setI((i + 1) % n)} aria-label="Suivant"><ChevronRight size={22} /></button>
        </>
      )}
      <div className="carrousel-points">
        {elements.map((_, k) => <button key={k} className={k === i ? "actif" : ""} onClick={() => setI(k)} aria-label={`Diapositive ${k + 1}`} />)}
      </div>
    </div>
  );
}

// Titre de section (sur-titre + titre + texte)
export function TitreSection({ surTitre, titre, texte, centre = true, clair = false }) {
  return (
    <Apparition className={`titre-section ${centre ? "centre" : ""} ${clair ? "clair" : ""}`}>
      {surTitre && <span className="sur-titre">{surTitre}</span>}
      <h2>{titre}</h2>
      {texte && <p>{texte}</p>}
    </Apparition>
  );
}
