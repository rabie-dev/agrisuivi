// Page Contact : formulaire (enregistré par le service comptes) + coordonnées + FAQ.
import { useState } from "react";
import { CheckCircle2, ChevronDown, Clock, Mail, MapPin, MessageCircle, Phone, Send } from "lucide-react";
import { api } from "../api.js";
import { Apparition, TitreSection } from "./outils.jsx";

const FAQ = [
  { q: "Faut-il acheter des capteurs pour essayer ?", r: "Non. Dans cette version, les capteurs sont simulés : dès qu'une parcelle est créée, des mesures réalistes arrivent automatiquement." },
  { q: "Que se passe-t-il si un serveur tombe en panne ?", r: "Les mesures restent en file d'attente dans la messagerie et sont enregistrées dès que le service revient. L'application affiche un bandeau « mode dégradé » en attendant." },
  { q: "Puis-je régler mes propres seuils d'alerte ?", r: "Oui, pour chaque parcelle et chaque capteur. Sans réglage, les seuils par défaut définis par l'administrateur s'appliquent." },
  { q: "Mes données sont-elles visibles par les autres ?", r: "Non. Chaque agriculteur ne voit que ses propres parcelles ; seul l'administrateur a une vue d'ensemble." },
];

const VIDE = { nom: "", email: "", sujet: "", message: "" };

export default function Contact() {
  const [f, setF] = useState(VIDE);
  const [etat, setEtat] = useState("saisie"); // saisie | envoi | envoye
  const [erreur, setErreur] = useState("");
  const [ouverte, setOuverte] = useState(0);
  const maj = (champ) => (e) => setF({ ...f, [champ]: e.target.value });

  async function envoyer(e) {
    e.preventDefault();
    setErreur("");
    if (f.message.trim().length < 10) { setErreur("Votre message doit faire au moins 10 caractères."); return; }
    setEtat("envoi");
    try {
      await api("/api/contact", { methode: "POST", corps: f });
      setEtat("envoye");
      setF(VIDE);
    } catch (err) {
      setErreur(err.message);
      setEtat("saisie");
    }
  }

  return (
    <>
      <section className="page-hero">
        <div className="hero-decor" aria-hidden="true"><span /><span /></div>
        <div className="site-conteneur">
          <Apparition><span className="etiquette"><MessageCircle size={15} /> Contact</span></Apparition>
          <Apparition delai={100}><h1>Parlons de vos cultures.</h1></Apparition>
          <Apparition delai={200}><p>Une question, une idée, une démonstration ? Écrivez-nous, nous répondons sous 48 heures.</p></Apparition>
        </div>
      </section>

      <section className="section">
        <div className="site-conteneur grille-contact">
          <Apparition effet="gauche" className="contact-infos">
            <h2>Nos coordonnées</h2>
            <p>Vous pouvez aussi nous joindre directement :</p>
            {[
              { i: Mail, t: "Email", v: "contact@agrisuivi.ma" },
              { i: Phone, t: "Téléphone", v: "+212 5 28 22 71 25" },
              { i: MapPin, t: "Adresse", v: "Centre d'Excellence, Université Ibn Zohr, B.P. 32/S, Agadir 80000, Maroc" },
              { i: Clock, t: "Horaires", v: "Du lundi au vendredi, 9 h – 18 h" },
            ].map((c) => (
              <div key={c.t} className="contact-ligne">
                <div className="fonction-icone ton-vert"><c.i size={20} /></div>
                <div><small>{c.t}</small><b>{c.v}</b></div>
              </div>
            ))}
          </Apparition>

          <Apparition effet="droite" className="carte contact-formulaire">
            {etat === "envoye" ? (
              <div className="contact-merci">
                <CheckCircle2 size={56} />
                <h2>Message envoyé !</h2>
                <p>Merci, votre message a bien été enregistré. Nous vous répondrons très vite.</p>
                <button className="bouton bouton-secondaire" onClick={() => setEtat("saisie")}>Envoyer un autre message</button>
              </div>
            ) : (
              <form onSubmit={envoyer} className="formulaire">
                <h2>Envoyez-nous un message</h2>
                <div className="grille-2">
                  <label className="champ"><span className="champ-libelle">Nom complet</span><input required minLength={2} value={f.nom} onChange={maj("nom")} placeholder="Jean Dupont" /></label>
                  <label className="champ"><span className="champ-libelle">Email</span><input required type="email" value={f.email} onChange={maj("email")} placeholder="vous@exemple.fr" /></label>
                </div>
                <label className="champ"><span className="champ-libelle">Sujet</span><input required minLength={2} value={f.sujet} onChange={maj("sujet")} placeholder="Demande de démonstration" /></label>
                <label className="champ"><span className="champ-libelle">Message</span><textarea required rows={6} value={f.message} onChange={maj("message")} placeholder="Bonjour, je souhaiterais…" /></label>
                {erreur && <p className="message-erreur">{erreur}</p>}
                <button type="submit" className="bouton bouton-principal grand" disabled={etat === "envoi"}>
                  <Send size={18} /> {etat === "envoi" ? "Envoi…" : "Envoyer le message"}
                </button>
              </form>
            )}
          </Apparition>
        </div>
      </section>

      <section className="section section-teinte">
        <div className="site-conteneur etroit-site">
          <TitreSection surTitre="FAQ" titre="Questions fréquentes" />
          {FAQ.map((q, k) => (
            <Apparition key={q.q} delai={k * 80}>
              <div className={`faq ${ouverte === k ? "ouverte" : ""}`}>
                <button onClick={() => setOuverte(ouverte === k ? -1 : k)}>{q.q} <ChevronDown size={20} /></button>
                <div className="faq-reponse"><p>{q.r}</p></div>
              </div>
            </Apparition>
          ))}
        </div>
      </section>
    </>
  );
}
