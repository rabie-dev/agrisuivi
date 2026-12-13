// Illustrations vectorielles (SVG) dessinées pour le site : aucune image externe nécessaire.

export function ScenePaysage({ variante = "jour" }) {
  const ciel = { jour: ["#bbf7d0", "#ecfccb"], aube: ["#fed7aa", "#fef3c7"], soir: ["#c7d2fe", "#fce7f3"] }[variante];
  return (
    <svg viewBox="0 0 600 420" className="illustration" aria-hidden="true">
      <defs>
        <linearGradient id={`ciel-${variante}`} x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor={ciel[0]} /><stop offset="1" stopColor={ciel[1]} /></linearGradient>
        <linearGradient id="colline1" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#4ade80" /><stop offset="1" stopColor="#16a34a" /></linearGradient>
        <linearGradient id="colline2" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#22c55e" /><stop offset="1" stopColor="#15803d" /></linearGradient>
      </defs>
      <rect width="600" height="420" rx="28" fill={`url(#ciel-${variante})`} />
      <circle cx="470" cy="95" r="42" fill="#fde047" className="soleil" />
      <g className="nuage" fill="#fff" opacity=".9"><ellipse cx="140" cy="80" rx="46" ry="16" /><ellipse cx="170" cy="70" rx="30" ry="18" /></g>
      <path d="M0 250 Q150 190 300 235 T600 215 V420 H0Z" fill="url(#colline1)" />
      <path d="M0 300 Q200 250 380 290 T600 280 V420 H0Z" fill="url(#colline2)" />
      {/* rangées de cultures */}
      {Array.from({ length: 9 }).map((_, k) => (
        <path key={k} d={`M${-40 + k * 80} 420 Q${40 + k * 60} 350 ${120 + k * 55} 300`} stroke="#166534" strokeWidth="5" fill="none" opacity=".35" />
      ))}
      {/* capteur connecté */}
      <g transform="translate(250 255)" className="capteur-anime">
        <rect x="-4" y="0" width="8" height="70" rx="3" fill="#334155" />
        <rect x="-22" y="-30" width="44" height="34" rx="8" fill="#fff" stroke="#0f172a" strokeWidth="3" />
        <circle cx="0" cy="-13" r="6" fill="#22c55e" />
        <path d="M-16 -46 Q0 -60 16 -46" stroke="#fff" strokeWidth="4" fill="none" className="onde onde1" />
        <path d="M-28 -56 Q0 -80 28 -56" stroke="#fff" strokeWidth="4" fill="none" className="onde onde2" />
      </g>
      {/* carte de mesure flottante */}
      <g transform="translate(345 150)" className="flotte">
        <rect width="190" height="92" rx="16" fill="#fff" filter="drop-shadow(0 10px 20px rgba(0,0,0,.12))" />
        <text x="18" y="32" fontSize="14" fill="#64748b" fontFamily="Inter, sans-serif">Humidité du sol</text>
        <text x="18" y="68" fontSize="30" fontWeight="700" fill="#15803d" fontFamily="Inter, sans-serif">42,5 %</text>
        <path d="M120 70 l14 -16 l12 8 l20 -26" stroke="#22c55e" strokeWidth="4" fill="none" strokeLinecap="round" />
      </g>
    </svg>
  );
}

export function SceneSerre() {
  return (
    <svg viewBox="0 0 600 420" className="illustration" aria-hidden="true">
      <defs><linearGradient id="fond-serre" x1="0" x2="1" y1="0" y2="1"><stop offset="0" stopColor="#dcfce7" /><stop offset="1" stopColor="#e0f2fe" /></linearGradient></defs>
      <rect width="600" height="420" rx="28" fill="url(#fond-serre)" />
      <rect x="0" y="320" width="600" height="100" rx="0" fill="#86efac" />
      <path d="M90 320 V200 Q300 70 510 200 V320Z" fill="#f0fdf4" stroke="#16a34a" strokeWidth="5" />
      {[170, 250, 330, 410].map((x) => <line key={x} x1={x} y1="320" x2={x} y2={x < 300 ? 150 + (300 - x) / 3 : 150 + (x - 300) / 3} stroke="#16a34a" strokeWidth="3" opacity=".5" />)}
      {[130, 200, 270, 340, 410].map((x, k) => (
        <g key={x} transform={`translate(${x} 300)`} className="plante" style={{ animationDelay: `${k * 0.3}s` }}>
          <path d="M20 20 V-10" stroke="#15803d" strokeWidth="4" />
          <ellipse cx="10" cy="-12" rx="12" ry="7" fill="#22c55e" transform="rotate(-30 10 -12)" />
          <ellipse cx="30" cy="-18" rx="12" ry="7" fill="#16a34a" transform="rotate(30 30 -18)" />
          <circle cx="20" cy="-28" r="7" fill="#ef4444" />
        </g>
      ))}
      <g transform="translate(380 90)" className="flotte">
        <rect width="170" height="84" rx="16" fill="#fff" filter="drop-shadow(0 10px 20px rgba(0,0,0,.12))" />
        <circle cx="30" cy="42" r="14" fill="#ffedd5" /><text x="23" y="48" fontSize="16">🌡️</text>
        <text x="56" y="36" fontSize="13" fill="#64748b" fontFamily="Inter, sans-serif">Température</text>
        <text x="56" y="62" fontSize="24" fontWeight="700" fill="#ea580c" fontFamily="Inter, sans-serif">24,1 °C</text>
      </g>
    </svg>
  );
}

export function SceneAlerte() {
  return (
    <svg viewBox="0 0 600 420" className="illustration" aria-hidden="true">
      <defs><linearGradient id="fond-alerte" x1="0" x2="1" y1="0" y2="1"><stop offset="0" stopColor="#fef9c3" /><stop offset="1" stopColor="#dcfce7" /></linearGradient></defs>
      <rect width="600" height="420" rx="28" fill="url(#fond-alerte)" />
      {/* téléphone */}
      <g transform="translate(200 40)">
        <rect width="200" height="350" rx="30" fill="#0f172a" />
        <rect x="12" y="14" width="176" height="322" rx="22" fill="#f8fafc" />
        <rect x="28" y="50" width="144" height="70" rx="14" fill="#fff" stroke="#fecaca" strokeWidth="3" className="pulse" />
        <circle cx="50" cy="85" r="12" fill="#fee2e2" /><text x="44" y="91" fontSize="14">⚠️</text>
        <text x="70" y="78" fontSize="11" fontWeight="700" fill="#b91c1c" fontFamily="Inter, sans-serif">Alerte · Serre P3</text>
        <text x="70" y="96" fontSize="10" fill="#475569" fontFamily="Inter, sans-serif">Sol trop sec : 18 %</text>
        <rect x="28" y="136" width="144" height="80" rx="14" fill="#fff" stroke="#e2e8f0" strokeWidth="2" />
        <path d="M40 196 l20 -18 l18 10 l22 -26 l20 8 l24 -20" stroke="#16a34a" strokeWidth="4" fill="none" strokeLinecap="round" />
        <rect x="28" y="230" width="68" height="60" rx="12" fill="#dcfce7" /><rect x="104" y="230" width="68" height="60" rx="12" fill="#e0f2fe" />
        <text x="44" y="268" fontSize="16" fontWeight="700" fill="#15803d" fontFamily="Inter, sans-serif">42%</text>
        <text x="116" y="268" fontSize="16" fontWeight="700" fill="#0369a1" fontFamily="Inter, sans-serif">65%</text>
      </g>
      <circle cx="420" cy="90" r="26" fill="#ef4444" className="pulse" /><text x="411" y="99" fontSize="24" fill="#fff" fontWeight="700">!</text>
      <g fill="#16a34a" opacity=".25"><circle cx="90" cy="320" r="40" /><circle cx="520" cy="330" r="55" /></g>
    </svg>
  );
}
