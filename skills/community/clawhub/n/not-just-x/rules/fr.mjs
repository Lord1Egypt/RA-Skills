// Rules for French (beta), written from French usage. Ordinary connectors, politeness and idiomatic negation are not
// flagged by themselves. The pack is beta until it has a measured corpus and native review.
const rules = [
  {
    id: "fr-leftover-chat", strength: 3,
    why: "A chatbot's reply to its user is still in the text.", fix: "Delete it and start with the answer.",
    find: /(?:en tant qu['’](?:IA|intelligence artificielle|modèle de langage|assistant))[^.\n]{0,35}|je ne peux pas (?:accéder|vérifier|consulter|confirmer)[^.\n]{0,30}|n['’]hésitez pas à[^.\n]{0,30}(?:demander|me le dire|me contacter)|j['’]espère que (?:cela|ceci|ces)[^.\n]{0,30}(?:vous )?(?:aidera|servira|sera utile)|voici (?:une|quelques|les)[^.\n]{0,25}(?:informations|conseils|étapes|points)/giu,
    examples: [["En tant qu'IA, je ne peux pas vérifier le stock actuel. N'hésitez pas à demander si besoin.", "Le stock actuel se vérifie par téléphone au magasin."], ["Voici quelques conseils pour réduire vos dépenses. J'espère que cela vous aidera.", "Pour réduire vos dépenses, commencez par les abonnements inutilisés."]],
    fine: ["Le stock est mis à jour chaque matin.", "Pour toute question, appelez l'accueil."],
  },
  {
    id: "fr-contrast-frame", strength: 3,
    why: "It knocks down something nobody claimed in order to praise something else.", fix: "Say what it is. Keep the contrast only if a real person holds the first view.",
    find: /ce n['’]est pas (?:seulement|juste|simplement)[^.\n]{1,40}(?:mais|c['’]est)[^.\n]{1,40}|il ne s['’]agit pas (?:seulement|simplement|juste) de[^.\n]{1,40}mais[^.\n]{1,40}|(?:non pas|pas seulement)[^.\n]{1,30}mais[^.\n]{1,30}/giu,
    examples: [["Ce n'est pas simplement une mise à jour, c'est une révolution de la façon de travailler.", "Cette mise à jour ajoute l'export groupé et l'enregistrement automatique, sans changer le prix."], ["Il ne s'agit pas seulement de réduire les coûts, mais de transformer toute l'entreprise.", "Objectif : réduire les coûts de 8 % sur les fournitures."]],
    fine: ["Ce n'est pas un bouton de suppression mais un bouton pour masquer.", "Il ne s'agit pas d'une erreur de calcul."],
  },
  {
    id: "fr-stock-opening", strength: 3,
    why: "An opening that would fit any article on any topic.", fix: "Start with the first sentence that could only be in this text.",
    find: /à l['’]ère (?:du numérique|de l['’]IA|des nouvelles technologies|du digital)|dans le monde (?:actuel|d['’]aujourd['’]hui)|de nos jours[^.\n]{0,35}(?:il est|nous sommes|les entreprises|chacun)|aujourd['’]hui plus que jamais|dans un contexte de[^.\n]{0,35}(?:croissante|mutation|transition|transformation)|depuis quelques années[^.\n]{0,40}(?:connaît|voit|assiste)/giu,
    examples: [["À l'ère du numérique, la transformation digitale est devenue indispensable pour les entreprises.", "Depuis mars, les notes de frais passent en ligne et le délai est tombé de cinq à deux jours."], ["De nos jours, il est essentiel de maîtriser les outils numériques.", "Notre équipe a suivi deux jours de formation sur le nouvel outil."]],
    fine: ["Depuis quelques années, la boulangerie du coin ferme le lundi.", "Le numérique a changé nos habitudes de lecture."],
  },
  {
    id: "fr-meta-opening", strength: 2,
    why: "It announces what the text will cover instead of starting with the point.", fix: "Start with the first fact, step or argument.",
    find: /(?:dans (?:cet|cette) (?:article|post|guide|page)|(?:cet|cette) (?:article|post|guide|page))[, ]+(?:nous (?:allons|verrons|présentons|expliquons|voyons)|on (?:va|voit|verra)|je (?:vais|vous présente|vous explique)|présente|explique|vous montre|revient sur)|(?:plongeons|entrons|passons|voyons|découvrons)[^.\n]{0,25}(?:dans le vif du sujet|ensemble|maintenant|tout de suite|ce qu['’]il faut|les étapes)|(?:pour|à) (?:commencer|finir),? (?:voyons|regardons|parlons de)|(?:dans|par) ce qui suit/giu,
    examples: [["Dans cet article, nous allons voir comment réduire vos notes de frais en cinq étapes.", "Depuis mars, les notes de frais passent par l'application et le délai est passé de cinq à deux jours."], ["Plongeons ensemble dans les étapes clés de la méthode.", "Ouvrez le formulaire, choisissez le mois et joignez le justificatif."]],
    fine: ["L'auteur de cet article tient une boulangerie près de la gare.", "Les trois boutiques citées plus bas sont à cinq minutes à pied de la gare."],
  },
  {
    id: "fr-buzzword", strength: 2,
    why: "Big borrowed nouns promise transformation without saying who does what.", fix: "Name the action, the number or the person.",
    find: /(?:solution|plateforme) (?:innovante|clé en main|sur mesure|révolutionnaire)|transformation digitale|digitalisation à 360|excellence opérationnelle|accompagner (?:nos|les) clients dans leur (?:transformation|digitalisation)|créer de la valeur ajoutée|synergies? (?:fortes?|puissantes?)|écosystème (?:innovant|complet)|révolutionner (?:le|la|les) [^.\n]{0,25}/giu,
    examples: [["Notre solution innovante crée de la valeur ajoutée et accompagne nos clients dans leur transformation digitale.", "Le formulaire en ligne a réduit l'attente au guichet de 30 à 10 minutes."], ["Cette plateforme révolutionnaire permet une digitalisation à 360 de votre activité.", "Le logiciel calcule le stock une fois par jour."]],
    fine: ["Le logiciel calcule le stock une fois par jour.", "Nous avons refait la page d'accueil en trois semaines."],
  },
  {
    id: "fr-popularity-claim", strength: 2, onlyIn: ["general", "content", "product"],
    why: "A crowd or a ranking does the arguing, with no source or count.", fix: "Name the source, the count or the measure; cut the claim if there is none.",
    find: /(?:des|de nombreuses|de plus en plus d['’]|des milliers d['’]|des centaines d['’])(?: milliers de| centaines de)?\s*(?:entreprises|marques|équipes|personnes|clients|foyers)[^.\n]{0,30}(?:nous font confiance|utilisent|ont adopté|recommandent|choisissent|font appel à|nous rejoignent)|(?:ils|elles) nous font confiance|(?:n° ?1|numéro (?:un|1)) (?:en France|du marché|sur le marché|du secteur|mondial)|leader (?:incontesté|incontestée|du marché|mondial|en France)|(?:premier|meilleur) (?:choix|acteur|fournisseur) (?:en France|du marché|du secteur)|(?:la|une) (?:solution|marque|plateforme|référence) (?:préférée|la plus utilisée|la plus populaire)|(?:des milliers de|des centaines de) clients satisfaits/giu,
    examples: [["Des milliers d'entreprises nous font confiance et utilisent notre outil chaque jour.", "L'outil est utilisé par 14 services dans trois hôpitaux de Lyon."], ["Notre solution est le leader du marché et la référence préférée de ses clients.", "L'outil est utilisé par plusieurs services de santé de la région."]],
    fine: ["L'outil est utilisé par 14 services dans trois hôpitaux de Lyon.", "Le premier mai, le marché du quartier ouvre à 7 h."],
  },
  {
    id: "fr-formal-pile", strength: 2,
    why: "Report-style phrases, or stacked politeness, take many words to say one thing; one ordinary polite sentence is normal French.", fix: "Use the plain verb, or say who does what by when; keep ordinary courtesy when the register needs it.",
    measure: (doc) => {
      const hard = [], polite = [];
      for (const s of doc.sentences) {
        for (const m of s.text.matchAll(/il est important de (?:noter|souligner|rappeler|préciser)|il convient de (?:noter|souligner|préciser)|force est de constater|il va sans dire|dans le cadre de (?:notre|ce|vos)[^.\n]{0,30}|au niveau de la[^.\n]{0,20}/giu)) hard.push({ index: s.index + m.index, quote: m[0] });
        for (const m of s.text.matchAll(/nous vous prions de bien vouloir|nous vous remercions par avance/giu)) polite.push({ index: s.index + m.index, quote: m[0] });
      }
      return hard.length ? hard : polite.length >= 2 ? polite : [];
    },
    examples: [["Il est important de noter que, dans le cadre de notre démarche, il convient de souligner les bénéfices de ce dispositif.", "Le dispositif raccourcit le délai de remboursement de 5 à 2 jours."], ["Nous vous prions de bien vouloir nous confirmer votre présence avant vendredi. Nous vous remercions par avance.", "Confirmez votre présence avant vendredi."]],
    fine: ["Il faut apporter la facture pour être remboursé.", "Le train part de la voie 4.", "Nous vous remercions par avance.", "Nous vous prions de bien vouloir confirmer votre présence."],
  },
  {
    id: "fr-hype-hook", strength: 2, onlyIn: ["general", "content", "product"],
    why: "A save-it-now hook promises a shortcut or a secret instead of saying what the text covers.", fix: "Say what the reader gets, with the steps, numbers or limits.",
    find: /à (?:ne pas manquer|absolument (?:voir|lire)|sauvegarder pour plus tard)|enregistrez ce post|vous ne devinerez jamais|personne ne vous le dira|la méthode secrète|guide ultime|astuce de pro|le secret des experts|incroyable[^.\n]{0,20}(?:astuce|méthode|résultat)|révolutionnaire[^.\n]{0,15}(?:método|astuce|produit)/giu,
    examples: [["À sauvegarder absolument ! La méthode secrète des experts que personne ne vous dira.", "Les notes de frais sont à envoyer avant le 25 du mois."], ["Vous ne devinerez jamais cette astuce de pro, le guide ultime pour tout réussir.", "Inscrivez-vous à l'atelier avant vendredi."]],
    fine: ["Ce café ferme à 19 heures.", "La recette tient sur une page."],
  },
  {
    id: "fr-hope-ending", strength: 2,
    why: "The text ends on a cheer or a generic hope rather than a fact or next step; simple courtesy stays.", fix: "End on the last fact, or what happens next and when; keep ordinary courtesy when the register needs it.",
    measure: (doc) => { const s = doc.sentences.at(-1); return s && /j['’]espère que (?:cela|ceci|ces)[^.]{0,30}(?:aidera|servira)|n['’]hésitez pas à (?:partager|commenter|diffuser)|ensemble[ ,]+(?:nous|on) (?:pouvons|allons)/iu.test(s.text) ? [{ index: s.index, quote: s.text }] : []; },
    examples: [["Les fichiers seront partagés vendredi. J'espère que cela vous aidera, et n'hésitez pas à partager !", "Les fichiers seront partagés vendredi."], ["Le dossier est prêt. Ensemble, nous allons réussir !", "Le dossier est prêt."]],
    fine: ["Le train part à 8 h 10.", "Le fichier sera partagé vendredi.", "Bonne journée.", "Bonne continuation.", "Nous vous remercions par avance."],
  },
  {
    id: "fr-thanks-closer", strength: 2,
    why: "The text ends with a stock thank-you for reading.", fix: "End on the last fact, or what happens next and when.",
    measure: (doc) => { const s = doc.sentences.at(-1); return s && /merci (?:de|d['’]avoir) (?:nous avoir )?(?:lu|lus|suivi|votre lecture|suivre)|merci d['’]avoir (?:lu|lus|suivi) (?:cet article|ce guide|ce post|jusqu['’]au bout)|j['’]espère que (?:cet article|ce guide|ces conseils)[^.]{0,25}(?:vous a (?:plu|aidé|été utile)|vous aidera|vous servira)|(?:on se retrouve|rendez-vous) (?:bientôt|la semaine prochaine|dans un prochain article)|à bientôt pour (?:un prochain article|de nouvelles aventures)/iu.test(s.text) ? [{ index: s.index, quote: s.text }] : []; },
    examples: [["Les fichiers seront partagés vendredi. Merci de votre lecture.", "Les fichiers seront partagés vendredi."], ["Le dossier est prêt. J'espère que cet article vous a plu.", "Le dossier est prêt."]],
    fine: ["Merci de votre réponse avant vendredi.", "Le prochain article sortira mardi."],
  },
  {
    id: "fr-connector-pile", strength: 2,
    why: "The same formal signposts (premièrement, ensuite, enfin, par ailleurs, en conclusion) open sentence after sentence.", fix: "Let the order carry itself, or keep one connector that the reader needs.",
    measure: (doc) => { const hits = [...doc.body.matchAll(/(?:^|[.!?\n])\s*(premièrement|deuxièmement|troisièmement|tout d['’]abord|ensuite|enfin|par ailleurs|en conclusion|pour résumer|en somme|à noter que)[, ]?/giu)].map((m) => ({ index: m.index + m[0].indexOf(m[1]), quote: m[1].toLowerCase() })); return hits.length >= 3 && new Set(hits.map((h) => h.quote)).size >= 3 ? hits : []; },
    examples: [["Premièrement, nous vérifions l'existant. Deuxièmement, nous listons les problèmes. Enfin, nous proposons des solutions.", "Nous vérifions l'existant, listons trois problèmes et proposons une solution vendredi."], ["Tout d'abord, regardons les ventes. Ensuite, le stock. En conclusion, le budget publicitaire.", "Regardons les ventes et le stock avant de fixer le budget publicitaire."]],
    fine: ["D'abord on marche jusqu'à la gare, puis on prend le train.", "Ensuite, les personnes inscrites recevront un courriel."],
  },
  {
    id: "fr-vague-source", strength: 2,
    why: "An unnamed study or expert sounds like evidence but cannot be checked.", fix: "Name the source, or cut the claim; do not invent a report.",
    find: /selon (?:une|des) (?:étude|enquête|recherche|statistiques)|des études (?:montrent|révèlent|indiquent)|les experts (?:disent|expliquent|recommandent|estiment)|beaucoup de gens (?:pensent|disent|estiment)|les chiffres (?:montrent|révèlent)|il est bien connu que/giu,
    examples: [["Selon une étude, les experts recommandent de marcher 10 000 pas par jour.", "Le club de marche a accueilli 32 personnes samedi."], ["Les études montrent que beaucoup de gens pensent manquer de temps.", "Notre sondage interne a reçu 48 réponses."]],
    fine: ["L'étude porte sur trois commerces de la rue.", "Les chiffres du mois dernier sont dans le fichier."],
  },
  {
    id: "fr-overpromise", strength: 2,
    why: "A promise with no limit or condition oversells the result.", fix: "Give the number, the condition and the limit.",
    find: /100\s*%\s*(?:garanti|sûr|efficace)|garanti à 100\s*%|résultat garanti|guérit définitivement|solution miracle|sans aucun risque|zéro risque|en un instant|du jour au lendemain|marche à tous les coups|ne rate jamais|pour toujours/giu,
    examples: [["Cette méthode garantit un résultat 100 % et sans aucun risque, du jour au lendemain.", "La méthode tient en 15 minutes de pratique par jour pendant 30 jours."], ["Le remède miracle guérit définitivement, essayez-le en un instant.", "Le traitement prend deux semaines, selon le médecin."]],
    fine: ["Le remboursement prend en général deux jours ouvrés.", "100 personnes ont répondu au questionnaire."],
  },
  {
    id: "fr-empty-cta", strength: 2, onlyIn: ["general", "content", "product"],
    why: "A comment, follow or generic contact prompt that fits any post.", fix: "Stop at the last real point, or ask for one thing you really need.",
    find: /qu['’]en pensez-vous|dites-moi en commentaire|commentez ci-dessous|abonnez-vous|likez et partagez|n['’]oubliez pas de (?:liker|partager|vous abonner)|partagez si vous êtes d['’]accord|n['’]hésitez pas à (?:nous )?contacter|contactez-nous dès (?:aujourd'hui|maintenant)/giu,
    examples: [["Qu'en pensez-vous ? Dites-moi en commentaire et n'oubliez pas de liker et partager !", "L'adresse du magasin est 3 rue de la Gare."], ["Abonnez-vous et likez et partagez cet article !", "Le prochain atelier aura lieu le 8 novembre."], ["L'essai gratuit est ouvert jusqu'au 15 avril. N'hésitez pas à nous contacter dès aujourd'hui !", "L'essai gratuit est ouvert jusqu'au 15 avril."]],
    fine: ["Si vous avez une question, posez-la à l'accueil.", "L'adresse est 3 rue de la Gare."],
  },
  {
    id: "fr-dash-pile", strength: 2,
    why: "Two or more dramatic dashes turn a paragraph into a stage whisper.", fix: "Use full stops and commas; keep one dash only if a real interruption needs it.",
    measure: (doc) => { const hits = [...doc.source.matchAll(/—|–/gu)].map((m) => ({ index: m.index, quote: m[0] })); return hits.length >= 2 ? hits : []; },
    examples: [["Le prix est bas — les fonctions sont nombreuses — le support est réactif.", "L'abonnement coûte 9,80 € par mois et comprend la sauvegarde automatique."]],
    fine: ["« Attends — j'arrive » dit-il."],
  },
  {
    id: "fr-hedge-stack", strength: 2,
    why: "Hedges pile up until the sentence says nothing checkable.", fix: "Keep one hedge or give the number and the limit.",
    find: /(?:pourrait|peut-être|il est possible que)[^.\n]{0,30}(?:pourrait|peut-être|éventuellement|il se pourrait|possible que)[^.\n]{0,25}|il se pourrait bien que[^.\n]{0,30}(?:pourrait|peut-être)/giu,
    examples: [["Ce changement pourrait peut-être avoir un impact sur les ventes.", "Après ce changement, les ventes de la semaine passée ont baissé de 3 %."], ["Il se pourrait bien que cela pourrait éventuellement aider l'équipe.", "L'équipe a gagné deux heures par semaine depuis le nouveau formulaire."]],
    fine: ["Il va peut-être pleuvoir demain.", "Le responsable confirmera après vérification."],
  },
  {
    id: "fr-pseudo-insight", strength: 2,
    why: "A claim is dressed up as deeper or more certain than the facts show.", fix: "Say what changed and by how much; drop the claim of depth.",
    find: /n['’]est rien (?:d['’]autre|moins) qu['’]|il ne fait aucun doute que|(?:cela|ça|ceci) ne fait aucun doute|sans l['’]ombre d['’]un doute|il est indéniable que|(?:c['’]est|une) preuve irréfutable/giu,
    examples: [["Cette mise à jour n'est rien d'autre qu'une révolution pour l'équipe.", "Cette mise à jour divise par deux le temps de préparation des commandes."], ["Sans l'ombre d'un doute, cette méthode est la meilleure. C'est une preuve irréfutable de son efficacité.", "Cette méthode a fait gagner deux heures par semaine à trois des cinq personnes testées."]],
    fine: ["Il n'y a aucun doute sur la date de livraison : le colis arrive mardi.", "Cette recette ne contient rien d'autre que de la farine, de l'eau et du sel."],
  },
  {
    id: "fr-anglicism", strength: 2,
    why: "English calques and translated buzzwords make the sentence read like copy translated from English.", fix: "Use the French verb or phrase: avoir du sens, traiter un problème, mettre en œuvre, en gros.",
    find: /(?:faire|fait|font|faisait|faisaient) du sens|adress(?:er|e|ent|ait|aient) (?:un|le|ce) (?:problème|sujet|enjeu)|basiquement|(?:approche|solution|stratégie) holistique|définitivement (?:pas|oui|meilleur)|implément(?:er|e|ent|ait|aient) (?:une|la|sa) (?:stratégie|solution|idée|approche)|supporter (?:une|la) (?:charge|équipe)/giu,
    examples: [["Cette décision fait du sens et adresse un problème réel.", "Cette décision a du sens et règle un vrai problème."], ["Nous allons implémenter une stratégie holistique, basiquement pour tout simplifier.", "Nous allons mettre en place une stratégie simple pour réduire le nombre d'étapes."]],
    fine: ["Le logiciel implémente l'API décrite dans la documentation.", "Cette solution a du sens pour l'équipe.", "Il faut implémenter l'API avant vendredi."],
  },
  {
    id: "fr-participle-depth", strength: 2,
    why: "Stacked -ant clauses add analysis that the sentence does not earn.", fix: "Use a full clause with who does what, or cut the extra clause.",
    measure: (doc) => {
      const out = [];
      for (const s of doc.sentences) {
        const hits = [...s.text.matchAll(/(?:,\s*|\s+)(?:soulignant|mettant en lumière|reflétant|symbolisant|contribuant à|favorisant|englobant|illustrant|assurant|permettant)(?=\s)[^.,;!?\n]{3,90}/giu)];
        if (hits.length >= 2) for (const m of hits) out.push({ index: s.index + m.index + m[0].indexOf(m[0].trimStart()), quote: m[0].trim() });
      }
      return out;
    },
    examples: [["La palette mêle bleu et or, reflétant la région, symbolisant son histoire et contribuant à son rayonnement.", "L'architecte a choisi du bleu, du vert et de l'or pour rappeler les champs et la côte."], ["Le rapport détaille les coûts, soulignant la hausse du transport, mettant en lumière la part du carburant et permettant de comparer les offres.", "Le rapport détaille les coûts : le transport représente 40 % de la hausse, dont 18 points viennent du carburant."]],
    fine: ["Le rapport détaille les coûts, soulignant la hausse du transport.", "Le logiciel calcule le stock une fois par jour."],
  },
  {
    id: "fr-ai-lexicon", strength: 2,
    why: "Abstract superlatives (crucial, essentiel, clé, incontournable) repeat until every claim sounds equally important.", fix: "Say what changes, for whom and by how much; keep one exact word instead of three grand ones.",
    measure: (doc) => {
      const hits = [...doc.body.matchAll(/(?:crucial(?:e)?s?|essentiel(?:le)?s?|clé(?:s)?|incontournable|dans le paysage|au cœur de|force est de constater)/giu)].map((m) => ({ index: m.index, quote: m[0] }));
      return hits.length >= 3 ? hits : [];
    },
    examples: [["Cette étape cruciale est essentielle et clé pour réussir.", "Cette étape réduit le délai de 5 à 2 jours."], ["Dans le paysage actuel, cette solution incontournable est essentielle.", "Le logiciel calcule le stock une fois par jour."]],
    fine: ["La clé USB contient les trois fichiers.", "Cette étape est essentielle ; elle réduit le délai de 5 à 2 jours."],
  },
];
export default rules.map((r) => ({ lang: "fr", ...r }));
