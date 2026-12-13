// Page d'accueil du site : hero, phrases d'accroche, carrousels, fonctionnalités, chiffres, témoignages.
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight, BellRing, CheckCircle2, CloudRain, Cpu, Droplets, History, LineChart, Map, PlayCircle,
  Quote, ServerCog, ShieldCheck, Sprout, Star, Thermometer, Wind,
} from "lucide-react";
import { Apparition, Carrousel, Compteur, TitreSection } from "./outils.jsx";
import { ScenePaysage, SceneSerre, SceneAlerte } from "./Illustrations.jsx";

const ACCROCHES = ["vos parcelles", "vos cultures", "vos serres", "votre récolte"];

const DIAPOS_HERO = [
  { scene: <ScenePaysage />, legende: "Champ nord · Blé · capteurs en ligne" },
  { scene: <SceneSerre />, legende: "Serre · Tomates · 24,1 °C" },
  { scene: <ScenePaysage variante="soir" />, legende: "Champ sud · Maïs · suivi nocturne" },
];

const FONCTIONS = [
  { icone: Droplets, titre: "Humidité du sol", texte: "Sachez exactement quand arroser. Fini l'arrosage au hasard : chaque goutte compte.", ton: "vert" },
  { icone: Thermometer, titre: "Température", texte: "Repérez les coups de chaleur et les gelées avant qu'ils n'abîment vos cultures.", ton: "orange" },
  { icone: Wind, titre: "Humidité de l'air", texte: "Anticipez les maladies liées à l'humidité, surtout sous serre.", ton: "bleu" },
  { icone: BellRing, titre: "Alertes intelligentes", texte: "Des seuils réglables parcelle par parcelle et une alerte dès qu'une valeur sort des clous.", ton: "rouge" },
  { icone: History, titre: "Historique complet", texte: "Courbes, statistiques et export CSV pour analyser vos saisons.", ton: "violet" },
  { icone: ShieldCheck, titre: "Toujours disponible", texte: "Une architecture distribuée : si un service tombe, aucune mesure n'est perdue.", ton: "vert" },
];

const ETAPES = [
  { icone: Map, titre: "Déclarez vos parcelles", texte: "Nom, culture, surface et capteurs installés : deux minutes suffisent." },
  { icone: Cpu, titre: "Les capteurs émettent", texte: "Les mesures arrivent en continu et sont enregistrées automatiquement." },
  { icone: LineChart, titre: "Suivez et agissez", texte: "Tableau de bord en direct, alertes, historique : vous décidez au bon moment." },
];

const VITRINE = [
  { scene: <ScenePaysage variante="aube" />, titre: "Un tableau de bord en temps réel", texte: "Toutes vos parcelles d'un coup d'œil : dernières valeurs, jauges colorées et courbes qui se mettent à jour toutes les 3 secondes.", points: ["Valeurs hors seuil en rouge", "État des services visible", "Accessible sur mobile"] },
  { scene: <SceneAlerte />, titre: "Des alertes qui vont droit au but", texte: "Sol trop sec, chaleur excessive, air trop humide : AgriSuivi vous prévient et garde la trace de chaque alerte jusqu'à ce qu'elle soit traitée.", points: ["Seuils personnalisés par parcelle", "Pas d'alerte en rafale", "Suivi « à traiter / traitée »"] },
  { scene: <SceneSerre />, titre: "Pensé pour les serres aussi", texte: "Les cultures sous abri demandent une surveillance plus fine. Réglez des seuils plus stricts et suivez l'évolution heure par heure.", points: ["Historique sur la période choisie", "Statistiques min / moyenne / max", "Export CSV en un clic"] },
];

const TEMOIGNAGES = [
  { nom: "Claire M.", role: "Céréalière, 120 ha", texte: "Avant, je faisais le tour des champs chaque matin pour vérifier l'humidité. Maintenant je regarde mon téléphone en buvant mon café." },
  { nom: "Youssef B.", role: "Maraîcher sous serre", texte: "L'alerte de sol trop sec m'a évité de perdre une rangée entière de tomates en plein mois de juillet." },
  { nom: "Antoine L.", role: "Conseiller agricole", texte: "Les seuils par parcelle, c'est exactement ce qu'il fallait : chaque culture a ses propres besoins." },
  { nom: "Sofia R.", role: "Jeune agricultrice", texte: "Prise en main immédiate. J'ai créé mes trois parcelles et les premières mesures sont arrivées dans la minute." },
];

const BANDEAU = ["Humidité du sol", "Température", "Humidité de l'air", "Alertes en temps réel", "Historique", "Export CSV", "Seuils par parcelle", "Mode dégradé", "Multi-parcelles", "Accès mobile"];

function PhraseTournante() {
  const [i, setI] = useState(0);
  useEffect(() => {
    const id = setInterval(() => setI((x) => (x + 1) % ACCROCHES.length), 2600);
    return () => clearInterval(id);
  }, []);
  return <span className="phrase-tournante" key={i}>{ACCROCHES[i]}</span>;
}

export default function Accueil() {
  return (
    <>
      {/* ---------- HERO ---------- */}
      <section className="hero">
        <div className="hero-decor" aria-hidden="true"><span /><span /><span /></div>
        <div className="site-conteneur hero-grille">
          <div className="hero-texte">
            <Apparition><span className="etiquette"><CloudRain size={15} /> Agriculture connectée</span></Apparition>
            <Apparition delai={100}>
              <h1>Prenez soin de <br /><PhraseTournante /><br /> sans quitter le bureau.</h1>
            </Apparition>
            <Apparition delai={200}>
              <p className="hero-sous-titre">AgriSuivi surveille l'humidité du sol, la température et l'humidité de l'air de chacune de vos parcelles, et vous alerte au moment exact où il faut agir.</p>
            </Apparition>
            <Apparition delai={300} className="hero-actions">
              <Link to="/inscription" className="bouton bouton-principal grand">Commencer gratuitement <ArrowRight size={18} /></Link>
              <Link to="/connexion" className="bouton bouton-secondaire grand"><PlayCircle size={18} /> Voir la démo</Link>
            </Apparition>
            <Apparition delai={400} className="hero-confiance">
              <div className="avatars">{["CM", "YB", "AL", "SR"].map((a) => <span key={a}>{a}</span>)}</div>
              <div>
                <div className="etoiles">{Array.from({ length: 5 }).map((_, k) => <Star key={k} size={14} fill="currentColor" />)}</div>
                <small>Adopté par les exploitants qui l'ont testé</small>
              </div>
            </Apparition>
          </div>
          <Apparition delai={200} effet="zoom" className="hero-visuel">
            <Carrousel elements={DIAPOS_HERO} intervalle={4000} fleches={false} className="carrousel-hero"
              rendu={(d) => (<div className="diapo-hero">{d.scene}<span className="diapo-legende"><span className="point ok" /> {d.legende}</span></div>)} />
            <div className="badge-flottant haut"><Cpu size={18} /> <div><small>Capteurs en ligne</small><b>9 / 9</b></div></div>
            <div className="badge-flottant bas"><BellRing size={18} /> <div><small>Nouvelle alerte</small><b>Serre P3</b></div></div>
          </Apparition>
        </div>
      </section>

      {/* ---------- BANDEAU DÉFILANT ---------- */}
      <section className="bandeau-defilant" aria-hidden="true">
        <div className="bandeau-piste">
          {[...BANDEAU, ...BANDEAU].map((m, k) => <span key={k}><Sprout size={18} /> {m}</span>)}
        </div>
      </section>

      {/* ---------- FONCTIONNALITÉS ---------- */}
      <section className="section">
        <div className="site-conteneur">
          <TitreSection surTitre="Fonctionnalités" titre="Tout ce qu'il faut pour piloter vos cultures"
            texte="Trois capteurs essentiels, des alertes qui tombent au bon moment et un historique pour progresser saison après saison." />
          <div className="grille-fonctions">
            {FONCTIONS.map((f, k) => (
              <Apparition key={f.titre} delai={k * 80} className="carte-fonction">
                <div className={`fonction-icone ton-${f.ton}`}><f.icone size={24} /></div>
                <h3>{f.titre}</h3>
                <p>{f.texte}</p>
              </Apparition>
            ))}
          </div>
        </div>
      </section>

      {/* ---------- VITRINE (carrousel) ---------- */}
      <section className="section section-teinte">
        <div className="site-conteneur">
          <TitreSection surTitre="L'application" titre="Une vraie application, pas juste des chiffres" />
          <Carrousel elements={VITRINE} intervalle={6000} className="carrousel-vitrine"
            rendu={(v) => (
              <div className="diapo-vitrine">
                <div className="diapo-vitrine-visuel">{v.scene}</div>
                <div className="diapo-vitrine-texte">
                  <h3>{v.titre}</h3>
                  <p>{v.texte}</p>
                  <ul>{v.points.map((p) => <li key={p}><CheckCircle2 size={18} /> {p}</li>)}</ul>
                  <Link to="/inscription" className="lien-fleche">Essayer maintenant <ArrowRight size={16} /></Link>
                </div>
              </div>
            )} />
        </div>
      </section>

      {/* ---------- COMMENT ÇA MARCHE ---------- */}
      <section className="section">
        <div className="site-conteneur">
          <TitreSection surTitre="Comment ça marche" titre="Opérationnel en trois étapes" />
          <div className="grille-etapes">
            {ETAPES.map((e, k) => (
              <Apparition key={e.titre} delai={k * 150} className="etape">
                <span className="etape-numero">{k + 1}</span>
                <div className="etape-icone"><e.icone size={26} /></div>
                <h3>{e.titre}</h3>
                <p>{e.texte}</p>
              </Apparition>
            ))}
          </div>
        </div>
      </section>

      {/* ---------- CHIFFRES ---------- */}
      <section className="section-chiffres">
        <div className="site-conteneur grille-chiffres">
          {[
            { v: 1000, s: "+", t: "mesures traitées par seconde" },
            { v: 3, s: "", t: "capteurs par parcelle" },
            { v: 19, s: " ms", t: "de temps de réponse médian" },
            { v: 0, s: "", t: "mesure perdue en cas de panne" },
          ].map((c, k) => (
            <Apparition key={c.t} delai={k * 100} className="chiffre">
              <strong><Compteur valeur={c.v} suffixe={c.s} /></strong>
              <span>{c.t}</span>
            </Apparition>
          ))}
        </div>
      </section>

      {/* ---------- TÉMOIGNAGES ---------- */}
      <section className="section">
        <div className="site-conteneur">
          <TitreSection surTitre="Ils en parlent" titre="Ce qu'en disent les agriculteurs" />
          <Apparition>
            <Carrousel elements={TEMOIGNAGES} intervalle={5000} className="carrousel-temoignages"
              rendu={(t) => (
                <figure className="temoignage">
                  <Quote size={36} className="temoignage-guillemets" />
                  <blockquote>« {t.texte} »</blockquote>
                  <figcaption>
                    <span className="avatar">{t.nom.split(" ").map((m) => m[0]).join("")}</span>
                    <div><b>{t.nom}</b><small>{t.role}</small></div>
                  </figcaption>
                </figure>
              )} />
          </Apparition>
        </div>
      </section>

      {/* ---------- TECHNIQUE ---------- */}
      <section className="section section-teinte">
        <div className="site-conteneur grille-technique">
          <Apparition effet="gauche">
            <span className="sur-titre">Sous le capot</span>
            <h2>Une plateforme distribuée, robuste par conception</h2>
            <p>Les mesures transitent par une messagerie (RabbitMQ) qui les conserve tant qu'elles ne sont pas enregistrées. Chaque service a sa propre base de données. Si l'un d'eux s'arrête, les autres continuent et le retard est rattrapé automatiquement.</p>
            <Link to="/a-propos" className="lien-fleche">Découvrir le projet <ArrowRight size={16} /></Link>
          </Apparition>
          <Apparition effet="droite" className="schema-technique">
            {[
              { i: Cpu, t: "Capteurs", d: "mesures en continu" },
              { i: ServerCog, t: "Messagerie", d: "aucune perte" },
              { i: LineChart, t: "Stockage & alertes", d: "services indépendants" },
              { i: Map, t: "Application web", d: "React + API" },
            ].map((b, k) => (
              <div key={b.t} className="schema-bloc" style={{ animationDelay: `${k * 0.4}s` }}>
                <b.i size={22} /><div><b>{b.t}</b><small>{b.d}</small></div>
              </div>
            ))}
          </Apparition>
        </div>
      </section>

      {/* ---------- APPEL À L'ACTION ---------- */}
      <section className="section">
        <div className="site-conteneur">
          <Apparition effet="zoom" className="cta">
            <h2>Vos cultures méritent mieux qu'une estimation.</h2>
            <p>Créez votre compte, déclarez vos parcelles et recevez vos premières mesures dans la minute.</p>
            <div className="hero-actions centre">
              <Link to="/inscription" className="bouton bouton-blanc grand">Créer mon compte <ArrowRight size={18} /></Link>
              <Link to="/contact" className="bouton bouton-contour grand">Nous contacter</Link>
            </div>
          </Apparition>
        </div>
      </section>
    </>
  );
}

