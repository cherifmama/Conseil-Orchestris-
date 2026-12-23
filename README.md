# Orchestris inc.

- `site/` : site public bilingue (statique), publié par Netlify à chaque envoi sur `main` (réglages dans `netlify.toml`).
- `src/` : API Python facultative. Le site n'en dépend pas : son formulaire passe par Netlify Forms.

Deux formulaires distincts, un par langue : `contact` et `contact-en` (noms différents, sinon la page de remerciement s'affiche dans la mauvaise langue).
Ils exigent que la détection des formulaires soit activée dans Netlify, puis un redéploiement.
Après le branchement du domaine, redéployer pour mettre à jour l'adresse dans les balises et le plan du site.
Politique de confidentialité : supprimer de Netlify Forms les demandes de plus de 24 mois.

## API (facultative)

Back-end Python du site : reçoit les demandes d'échange (formulaire de contact), les valide,
les stocke et prévient Orchestris par courriel.

## Ce qu'elle fait
- `POST /api/contact` : reçoit une demande (validée, limitée à 5 par heure et par adresse IP).
- `GET /api/admin/requests` : liste des demandes (jeton `Bearer` requis).
- `DELETE /api/admin/requests/{id}` : effacement d'une demande sur demande de la personne (Loi 25).
- `GET /health` : vérification de disponibilité.
- `python -m orchestris_api purge` : supprime les demandes plus vieilles que `RETENTION_DAYS`.

## Bonnes pratiques appliquées
- Validation stricte avec Pydantic (champs inconnus refusés, longueurs bornées, retours de ligne refusés dans le courriel).
- Requêtes SQL toujours paramétrées. Les erreurs ne renvoient jamais la valeur reçue.
- Consentement explicite obligatoire, durée de conservation configurable, droit à l'effacement.
- Aucune donnée personnelle dans les journaux.
- Anti-robots : champ piège invisible et limite de débit par adresse IP.
- Taille de requête limitée (16 Ko), CORS limité aux origines autorisées, comparaison du jeton en temps constant.
- Configuration par variables d'environnement, aucun secret dans le code, conteneur non-root.
- 30 tests automatisés.

## Démarrage local
    python -m venv .venv && source .venv/bin/activate
    pip install -e ".[dev]"
    cp .env.example .env      # puis remplir les valeurs
    pytest
    python -m orchestris_api serve

## Mise en ligne
Netlify n'exécute pas Python. L'API se déploie sur un hébergeur de conteneurs (Render, Fly.io, Railway)
avec le `Dockerfile` fourni. Monter un volume persistant sur `/app/data` (base SQLite) et définir les
variables de `.env.example`. Prévoir une tâche planifiée quotidienne : `python -m orchestris_api purge`.
Mettre `TRUST_PROXY=true` seulement derrière le proxy de l'hébergeur.

## Appel depuis le site
    const r = await fetch("https://VOTRE-API/api/contact", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, email, message, topic, company, phone, consent: true, website: "" }),
    });
`topic` : diagnostic-express, imap-360, sprint-implantation, programme-transformation, optimisation-continue, autre.
Le champ `website` doit rester vide et caché dans le formulaire (piège anti-robots).

## À faire avant la production
- Passer à PostgreSQL si le volume dépasse quelques centaines de demandes par mois.
- Le limiteur de débit est en mémoire : avec plusieurs instances, utiliser Redis.
