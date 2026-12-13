// Courbe d'un capteur (Recharts) avec la zone « normale » entre les seuils min et max.
import { Area, AreaChart, CartesianGrid, ReferenceArea, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { CAPTEURS, heure } from "../utils.js";

export default function Graphique({ capteur, mesures, seuil, hauteur = 240, formatDate = heure }) {
  const info = CAPTEURS[capteur];
  const donnees = mesures.map((m) => ({ t: m.horodatage, v: m.valeur }));
  const id = `degrade-${capteur}`;
  return (
    <ResponsiveContainer width="100%" height={hauteur}>
      <AreaChart data={donnees} margin={{ top: 8, right: 8, left: -12, bottom: 0 }}>
        <defs>
          <linearGradient id={id} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={info.couleur} stopOpacity={0.28} />
            <stop offset="100%" stopColor={info.couleur} stopOpacity={0.02} />
          </linearGradient>
        </defs>
        <CartesianGrid stroke="#eef1ec" vertical={false} />
        <XAxis dataKey="t" tickFormatter={formatDate} tick={{ fontSize: 11, fill: "#8a948a" }} axisLine={false} tickLine={false} minTickGap={40} />
        <YAxis tick={{ fontSize: 11, fill: "#8a948a" }} axisLine={false} tickLine={false} domain={["auto", "auto"]} width={44} />
        {seuil && <ReferenceArea y1={seuil.min} y2={seuil.max} fill="#16a34a" fillOpacity={0.04} />}
        {seuil && <ReferenceLine y={seuil.min} stroke="#f59e0b" strokeDasharray="4 4" label={{ value: `min ${seuil.min}`, position: "insideBottomRight", fontSize: 10, fill: "#b45309" }} />}
        {seuil && <ReferenceLine y={seuil.max} stroke="#ef4444" strokeDasharray="4 4" label={{ value: `max ${seuil.max}`, position: "insideTopRight", fontSize: 10, fill: "#b91c1c" }} />}
        <Tooltip
          labelFormatter={(t) => new Date(t).toLocaleString("fr-FR")}
          formatter={(v) => [`${v} ${info.unite}`, info.nom]}
          contentStyle={{ borderRadius: 10, border: "1px solid #e5e9e3", fontSize: 13 }}
        />
        <Area type="monotone" dataKey="v" stroke={info.couleur} strokeWidth={2.2} fill={`url(#${id})`} isAnimationActive={false} dot={false} />
      </AreaChart>
    </ResponsiveContainer>
  );
}
