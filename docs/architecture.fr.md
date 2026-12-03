# Architecture

[English](architecture.md) · **Français**

Un seul processus, deux couches : **un cœur pur** qui calcule et **une coque** qui agit sur la machine.

```
┌──────────────── fenêtre (pywebview + WebKitGTK) ────────────────┐
│  ui/  HTML · CSS · JS, sans framework, polices du système        │
│   index.html  la page et sa CSP     i18n.js  textes EN / FR      │
│   render.js   conversation → DOM, createElement/textContent (R3) │
│   app.js      liste, arbre, clavier, dialogues, suivi en direct  │
└───────────────▲──────────────────────────────┬──────────────────┘
                │ données (JSON)               │ appels du pont natif, sans HTTP (R2)
┌───────────────┴──────────────────────────────▼──────────────────┐
│  shell/ : la coque, seul endroit qui touche la machine           │
│   bridge.py      API de l'interface, identifiants seulement ;    │
│                  relit les sessions ouvertes toutes les 2 s (C16) │
│   files.py       découverte des configs, lecture "rb" (R1, C1)   │
│   index.py       cache SQLite FTS5 dans $XDG_CACHE_HOME (C8, C9) │
│   processes.py   registre sessions/*.json + /proc (R5)           │
│   terminals.py   applications .desktop (C4)                      │
│   launcher.py    seul appel à subprocess (R4)                    │
│   focus.py       une stratégie par environnement (C5)            │
│   store.py       préférences ($XDG_CONFIG_HOME), favoris et notes │
│                  ($XDG_DATA_HOME, A18), exports : écriture atomique │
│   instance.py    instance unique : fichier pid + SIGUSR2 (A19)   │
└───────────────┬─────────────────────────────────────────────────┘
                │ valeurs figées
┌───────────────▼─────────────────────────────────────────────────┐
│  core/ : le cœur, pur (aucun accès disque, processus ni réseau)  │
│   records.py   une ligne JSONL → un enregistrement typé (C7)     │
│   session.py   enregistrements → Session (projet, comptes, titre) │
│   thread.py    fil principal, branches, compactions (A16)        │
│   details.py   fiche : modèles, coût, fichiers, suite (C15)      │
│   state.py     « en cours » / « attend ta réponse » (A17)        │
│   highlight.py code → jetons colorés (C14)                       │
│   tree.py      sessions → arbre de projets (C2, C3, R6)          │
│   resume.py    → Launch(argv) ou Refusal(reason) (R4, R5)        │
│   terminal_syntax.py  table des syntaxes de lancement (C4)       │
│   nodes.py     nœuds d'affichage et leur liste blanche (R3)      │
│   markdown.py  Markdown → arbre de nœuds sur liste blanche (R3)  │
│   export.py    session → HTML autonome / Markdown (C10)          │
└─────────────────────────────────────────────────────────────────┘
```

## Les règles de structure

1. **`core/` n'importe rien de `shell/`**, ni aucun module qui touche la machine (`os`, `subprocess`, `socket`, `sqlite3`, `pathlib`, `io`, `webview`…), et n'appelle jamais `open()`. Un test lit les imports et échoue sinon.
   Ce que fait le cœur est donc entièrement testable avec des données en mémoire, sans machine réelle.
2. **Les valeurs du cœur sont figées** (`@dataclass(frozen=True)`, tuples). L'interface les affiche, elle ne les modifie pas.
3. **Les erreurs se traitent aux frontières.** Le cœur renvoie `Unreadable`, `Ignored` ou `Refusal(reason)` au lieu de lever une exception. La coque transforme les échecs de la machine (fichier disparu, terminal absent) en valeurs du même genre.
4. **Un seul endroit par effet** : une seule lecture des fichiers de Claude Code, un seul lancement de processus, une seule écriture (cache et préférences).
5. **Le pont n'accepte que des identifiants** (session, compte, terminal) qui doivent exister dans l'index. Jamais un chemin ni une commande venus de l'interface.

## Les données

| Donnée | Source de vérité | Chez nous | Si elle est perdue |
|---|---|---|---|
| Sessions | fichiers de Claude Code (lecture seule) | — | — |
| Index de recherche | dérivé des sessions | `$XDG_CACHE_HOME/<app>/index.sqlite` | reconstruit au lancement suivant |
| Préférences (dernier terminal, langue, thème, notifications, configurations ajoutées) | l'utilisateur | `$XDG_CONFIG_HOME/<app>/settings.json` | valeurs par défaut |
| Favoris et notes | l'utilisateur | `$XDG_DATA_HOME/<app>/userdata.json` | **perdus** : c'est la seule donnée qu'on ne peut pas reconstruire, d'où l'écriture atomique |

L'index n'est jamais une source de vérité : on peut le supprimer à tout moment.

## Ce qui peut échouer, et ce qui marche encore

| Échec | Ce que voit l'utilisateur |
|---|---|
| Nouveau format de Claude Code | les sessions s'affichent ; les types inconnus sont ignorés et la fiche indique « N lignes n'ont pas pu être lues » |
| Index corrompu | il est reconstruit ; rien n'est perdu |
| Terminal qui ne se lance pas | la commande de reprise à copier |
| Dossier du projet supprimé | reprise refusée, avec la raison ; relecture toujours possible |
| Impossible d'aller sur une session ouverte | « ouverte dans X, dossier Y, depuis Z » |

## Les décisions

| # | Décision | Statut |
|---|---|---|
| [001](decisions/001-application-desktop-sans-port.md) | Application desktop, aucun port réseau | acceptée (prototype du 2026-12-03) |
| [002](decisions/002-coeur-pur-coque-fine.md) | Cœur pur, coque fine | acceptée |
| [003](decisions/003-dependances.md) | Trois dépendances, pas plus | acceptée |
| [004](decisions/004-distribution-paquet-deb.md) | Distribuer un paquet .deb | acceptée (version 0.1.1) |
