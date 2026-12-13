// Tuile d'une valeur de capteur, avec une jauge qui situe la valeur par rapport aux seuils.
import { CAPTEURS, horsSeuil } from "../utils.js";

export default function Mesure({ capteur, mesure, seuil, compact = false }) {
  const info = CAPTEURS[capteur];
  const Icone = info.icone;
  const alerte = mesure && horsSeuil(mesure.valeur, seuil);

  // Position de la valeur sur une échelle allant un peu au-delà des seuils
  let position = null;
  if (mesure && seuil) {
    const marge = (seuil.max - seuil.min) * 0.35;
    const bas = seuil.min - marge, haut = seuil.max + marge;
    position = Math.min(100, Math.max(0, ((mesure.valeur - bas) / (haut - bas)) * 100));
  }
  const debutNormal = 100 * 0.35 / 1.7, finNormal = 100 - debutNormal;

  return (
    <div className={`mesure ${alerte ? "alerte" : ""} ${compact ? "compact" : ""}`}>
      <div className="mesure-titre">
        <Icone size={15} style={{ color: info.couleur }} />
        <span>{compact ? info.court : info.nom}</span>
      </div>
      <div className="mesure-valeur">
        {mesure ? <>{mesure.valeur}<small>{info.unite}</small></> : <span className="discret">—</span>}
      </div>
      {position !== null && (
        <div className="jauge" title={`Normal entre ${seuil.min} et ${seuil.max} ${info.unite}`}>
          <div className="jauge-normal" style={{ left: `${debutNormal}%`, width: `${finNormal - debutNormal}%` }} />
          <div className="jauge-curseur" style={{ left: `${position}%` }} />
        </div>
      )}
    </div>
  );
}
