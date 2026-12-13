// Page « À propos » : histoire du projet, valeurs, équipe, technologies.
import { Link } from "react-router-dom";
import { ArrowRight, Boxes, Database, Gauge, HeartHandshake, Leaf, Lightbulb, MessagesSquare, Rabbit, Server, Target, Users } from "lucide-react";
import { Apparition, Carrousel, Compteur, TitreSection } from "./outils.jsx";
import { ScenePaysage } from "./Illustrations.jsx";

const VALEURS = [
  { icone: Leaf, titre: "Utile au terrain", texte: "Chaque écran répond à une question concrète d'agriculteur : faut-il arroser ? fait-il trop chaud ?" },
  { icone: Lightbulb, titre: "Simple à prendre en main", texte: "Pas besoin d'être informaticien : on crée un compte, on déclare ses parcelles, c'est parti." },
  { icone: HeartHandshake, titre: "Fiable", texte: "Les mesures ne se perdent pas, même quand une partie du système tombe en panne." },
];

const EQUIPE = [
  { initiales: "RH", nom: "Rabie Haji", role: "Capteurs et stockage", texte: "Simulateur de capteurs, messagerie RabbitMQ, service de stockage des mesures et base de données.", couleur: "vert" },
  { initiales: "JK", nom: "Jihane Karim Idrissi", role: "Alertes et supervision", texte: "Service d'alertes à seuils, Prometheus et Grafana, tests de charge et mesures de performance.", couleur: "rouge" },
  { initiales: "AS", nom: "Ayoub Smaini", role: "Conception, sécurité et API", texte: "Architecture du projet, inscription, connexion par jeton, droits d'accès, passerelle (gateway) et mode dégradé.", couleur: "bleu" },
  { initiales: "KE", nom: "Khalid Elgargati", role: "Application web et déploiement", texte: "Site et application React, Docker Compose, tests d'intégration et scénarios de panne.", couleur: "orange" },
];

const TECHNOS = [
  { icone: Boxes, nom: "React", texte: "Interface web moderne : site public et application connectée." },
  { icone: Server, nom: "FastAPI (Python)", texte: "Cinq services indépendants qui exposent des API REST." },
  { icone: Rabbit, nom: "RabbitMQ", texte: "Messagerie asynchrone : les mesures attendent en file si un service est en panne." },
  { icone: Database, nom: "PostgreSQL", texte: "Une base de données par service, comme dans une vraie architecture microservices." },
  { icone: Gauge, nom: "Prometheus & Grafana", texte: "Supervision technique : débits, files d'attente, temps de réponse." },
  { icone: MessagesSquare, nom: "Docker Compose", texte: "Toute la plateforme se lance avec une seule commande." },
];

export default function APropos() {
  return (
    <>
      <section className="page-hero">
        <div className="hero-decor" aria-hidden="true"><span /><span /></div>
        <div className="site-conteneur">
          <Apparition><span className="etiquette"><Users size={15} /> À propos</span></Apparition>
          <Apparition delai={100}><h1>Rapprocher le numérique <br />de la terre.</h1></Apparition>
          <Apparition delai={200}><p>AgriSuivi est né d'une idée simple : un agriculteur ne devrait pas avoir à deviner l'état de ses cultures. Les capteurs savent, l'application vous le dit.</p></Apparition>
        </div>
      </section>

      <section className="section">
        <div className="site-conteneur grille-histoire">
          <Apparition effet="gauche" className="histoire-visuel"><ScenePaysage variante="aube" /></Apparition>
          <Apparition effet="droite">
            <span className="sur-titre">Notre histoire</span>
            <h2>Un projet étudiant, des besoins bien réels</h2>
            <p>AgriSuivi a été conçu par une équipe de quatre étudiants en Master, dans le cadre du module <b>Systèmes Répartis et Distribués</b>. Le défi : construire une plateforme où des capteurs répartis sur plusieurs parcelles envoient leurs mesures en continu, sans jamais en perdre.</p>
            <p>Nous avons voulu aller plus loin qu'une démonstration technique : une application web complète, avec des comptes, des parcelles, des alertes et un historique, que l'on pourrait réellement confier à un exploitant.</p>
            <div className="mini-chiffres">
              <div><strong><Compteur valeur={5} /></strong><span>services</span></div>
              <div><strong><Compteur valeur={73} /></strong><span>tests automatisés</span></div>
              <div><strong><Compteur valeur={3} /></strong><span>membres</span></div>
            </div>
          </Apparition>
        </div>
      </section>

      <section className="section section-teinte">
        <div className="site-conteneur">
          <TitreSection surTitre="Notre mission" titre="Ce qui nous guide" />
          <div className="grille-3">
            {VALEURS.map((v, k) => (
              <Apparition key={v.titre} delai={k * 120} className="carte-fonction">
                <div className="fonction-icone ton-vert"><v.icone size={24} /></div>
                <h3>{v.titre}</h3><p>{v.texte}</p>
              </Apparition>
            ))}
          </div>
        </div>
      </section>

      <section className="section">
        <div className="site-conteneur">
          <TitreSection surTitre="L'équipe" titre="Quatre personnes, quatre rôles" texte="Le travail est réparti pour que chacun maîtrise une partie du système de bout en bout." />
          <div className="grille-4">
            {EQUIPE.map((m, k) => (
              <Apparition key={m.nom} delai={k * 120} className="carte-membre">
                <div className={`membre-avatar ton-${m.couleur}`}>{m.initiales}</div>
                <h3>{m.nom}</h3>
                <span className="membre-role">{m.role}</span>
                <p>{m.texte}</p>
              </Apparition>
            ))}
          </div>
        </div>
      </section>

      <section className="section section-sombre">
        <div className="site-conteneur">
          <TitreSection surTitre="Technologies" titre="Les briques du projet" clair />
          <Apparition>
            <Carrousel elements={[TECHNOS.slice(0, 3), TECHNOS.slice(3)]} intervalle={4500} className="carrousel-technos"
              rendu={(groupe) => (
                <div className="grille-3">
                  {groupe.map((t) => (
                    <div key={t.nom} className="carte-techno">
                      <t.icone size={28} /><h3>{t.nom}</h3><p>{t.texte}</p>
                    </div>
                  ))}
                </div>
              )} />
          </Apparition>
        </div>
      </section>

      <section className="section">
        <div className="site-conteneur">
          <Apparition effet="zoom" className="cta">
            <Target size={34} />
            <h2>Envie de voir l'application en action ?</h2>
            <p>Connectez-vous avec le compte de démonstration et explorez trois parcelles déjà équipées.</p>
            <div className="hero-actions centre">
              <Link to="/connexion" className="bouton bouton-blanc grand">Voir la démo <ArrowRight size={18} /></Link>
              <Link to="/contact" className="bouton bouton-contour grand">Nous écrire</Link>
            </div>
          </Apparition>
        </div>
      </section>
    </>
  );
}
