# Spécification

> Règle du projet : **un comportement entre d'abord ici, puis dans le code.** Chaque promesse
> a un test qui la vérifie. Les choix ambigus sont écrits et peuvent être contestés.

Sommaire : [1. Le problème](#1-le-problème) · [2. Pour qui](#2-pour-qui) · [3. Périmètre](#3-périmètre) ·
[4. Exigences](#4-exigences) · [5. Choix sur les points ambigus](#5-choix-sur-les-points-ambigus) ·
[6. Règles critiques](#6-règles-critiques-formules) · [7. Comportements](#7-comportements) ·
[8. Mesures de réussite](#8-mesures-de-réussite)

Voir aussi : [architecture](architecture.fr.md) · [format de Claude Code](claude-code-format.fr.md) ·
[sécurité](../SECURITY.fr.md) · [décisions](decisions/)

---

## 1. Le problème

Claude Code garde chaque session dans un fichier, mais les retrouver depuis le terminal
est assez pénible pour qu'on renonce à les chercher, même quand on voulait relire ou reprendre une session précise.

L'application est un **sélecteur**, pas une visionneuse : on l'ouvre, on tape quelques mots,
la conversation s'affiche, et `Entrée` ramène dans la session. Elle s'appuie sur :

- une recherche dans **tout le texte** de l'historique, de tous les comptes ;
- une lecture confortable, **sans rien reprendre** si on veut seulement relire ;
- une reprise **avec le compte** qui voit la session, **dans le terminal choisi**, dans le bon dossier ;
- le passage **sur** une session déjà ouverte au lieu d'en lancer une seconde ;
- aucune **écriture** dans les fichiers de Claude Code, et **aucun port** réseau.

**But : de l'ouverture de l'application à la bonne session, en quelques secondes et sans rien configurer.**

## 2. Pour qui

| Profil | Ce qu'il veut | Ce qui doit marcher sans réglage |
|---|---|---|
| **P1. Un compte, un terminal** (la majorité) | retrouver une session, la relire ou la reprendre | aucune mention de compte ni de terminal dans l'interface |
| **P2. Plusieurs comptes** (`CLAUDE_CONFIG_DIR`) | voir tout au même endroit, reprendre avec le bon compte | comptes détectés, même s'ils partagent leurs sessions par lien symbolique |
| **P3. Utilisateur d'agents** (sous-agents, équipes, agents en arrière-plan) | comprendre ce que les agents se sont dit | sous-agents et échanges affichés au point d'appel |
| **P4. Celui qui partage** | montrer une conversation à quelqu'un | export en un fichier, sans serveur |

## 3. Périmètre

Une seule version complète, la **1.0**. Rien n'est remis à « plus tard » sauf ce qui est en non-objectif.

### Retrouver
- à l'ouverture, le curseur est dans la recherche ; les résultats se mettent à jour à chaque frappe (C12) ;
- recherche dans le texte de tout l'historique, de tous les comptes (A15, C8) ;
- arbre des projets ; filtres : compte, projet, période, sessions ouvertes, favoris ;
- chaque session : titre, dates, durée, branche git, liens vers les PR, comptes, état « ouverte ».

### Relire
- conversation lisible : Markdown sur liste blanche, code coloré, images collées ;
- raisonnements et appels d'outils repliés, avec un résumé d'une ligne (commande, fichier, recherche) ;
- sous-agents et échanges entre agents au point d'appel (C6) ;
- branches abandonnées et compactions signalées, sans rien cacher (A16) ;
- recherche dans la session ouverte, avec résultat suivant et précédent ;
- carte de la session sur le bord du lecteur, et sauts directs au début, à la fin ou à tes messages, à la souris comme au clavier (C19) ;
- fiche de la session : modèles, version de Claude Code, coût s'il est enregistré, fichiers modifiés, session qui la continue (C15).

### Reprendre
- `Entrée` : passage sur la session si elle est ouverte (C5), sinon reprise (R4) avec choix du terminal (A1) ;
- jamais deux processus sur une session (R5) ;
- commande de reprise à copier, toujours disponible ; ouvrir le dossier du projet.

### Suivre
- état des sessions ouvertes en direct : « en cours » ou « attend ta réponse » (A17) ;
- notification optionnelle, désactivée par défaut, quand une session ouverte attend une réponse (C16) ;
- l'arbre et les sessions se mettent à jour tout seuls (C9).

### Garder et partager
- favoris et notes personnelles, stockés chez nous (A18) ;
- export en HTML autonome ou en Markdown, ou copie en Markdown dans le presse-papiers (A12, C10).

### Partout
- clavier complet, lecteurs d'écran, thème clair/sombre du système ou choisi, anglais et français ;
- relancer l'application ramène sa fenêtre au lieu d'en ouvrir une seconde (A19) : un raccourci du bureau qui la lance sert de raccourci global.

### Non-objectifs (on ne les fera pas, et pourquoi)

| Non-objectif | Raison |
|---|---|
| Écrire à Claude depuis l'application | le terminal le fait déjà ; il faudrait refaire permissions, flux et commandes |
| Renommer, modifier ou supprimer une session | viole R1 (lecture seule) ; `claude` le fait lui-même |
| Mode navigateur, accès à distance | ouvrirait un port réseau (voir [ADR-001](decisions/001-application-desktop-sans-port.md)) |
| Autres assistants (Codex, Gemini…) | chaque assistant a son format et sa reprise ; on en fait un seul, sans faute |
| Tableaux de bord de coûts et de tokens | ne sert ni à retrouver ni à reprendre ; le coût d'une session reste affiché dans sa fiche |
| Icône dans la barre système | prise en charge inégale (GNOME, Wayland) ; l'instance unique et le raccourci du bureau couvrent le besoin |
| macOS, Windows | on ne vise et ne teste que les bureaux Linux |

## 4. Exigences

Chaque exigence passe trois questions, dans l'ordre :
1. **Peut-on l'écrire sans ambiguïté ?** Sinon : exemples, puis relecture humaine.
2. **Une brique reconnue le fait-elle déjà ?** Si oui : la brique, avec la règle d'usage.
3. **Un échec coûterait-il des données, la sécurité ou la confiance ?** Si oui : règle critique (section 6), formule et test qui doit échouer sur une variante boguée. Sinon : tests ordinaires.

| # | Exigence | Q1 | Q2 | Q3 | Garantie | Règle |
|---|---|---|---|---|---|---|
| E1 | Ne jamais modifier, créer ni supprimer un fichier de Claude Code | oui | non | **données** | critique | R1 |
| E2 | N'ouvrir aucun port réseau | oui | non | **sécurité** | critique | R2 |
| E3 | Le contenu d'une session ne s'exécute jamais dans la fenêtre | oui | non | **sécurité** | critique | R3 |
| E4 | Reprendre avec le bon compte, dans le bon dossier | oui | non | **confiance** | critique | R4 |
| E5 | Jamais deux processus sur une même session | oui | non | **données** | critique | R5 |
| E6 | Chaque session apparaît une seule fois | oui | non | confiance | critique | R6 |
| E7 | Trouver tous les dossiers de configuration | oui | non | confort | tests | C1 |
| E8 | Arbre par vrai chemin de projet | oui | non | confort | tests | C2 |
| E9 | Plusieurs comptes, un seul nœud par projet | oui, après un choix | non | confort | tests | C3 |
| E10 | Choisir parmi les terminaux installés | oui | `.desktop` (freedesktop), `xdg-terminal-exec` | confort | brique + tests | C4 |
| E11 | Aller sur une session déjà ouverte | partiellement (dépend du bureau) | outils du terminal ou du bureau | confort | matrice testée | C5 |
| E12 | Sous-agents et échanges entre agents au point d'appel | oui | non | confort | tests sur sessions réelles | C6 |
| E13 | Le lecteur ne plante sur aucune ligne | oui | non | confiance | tests + fuzzing | C7 |
| E14 | Recherche plein texte | oui | SQLite FTS5 | confort | brique + oracle naïf | C8 |
| E15 | Une nouvelle session apparaît d'elle-même | oui | non | confort | tests | C9 |
| E16 | Exporter une conversation en un fichier, ou la copier en Markdown | oui, après un choix | non | **données** (contenu partagé) | tests | C10 |
| E17 | Rapide et léger | **non** → objectif chiffré | non | confort | mesure | section 8 |
| E18 | Toute distribution Linux, X11 et Wayland | oui | non | confiance | matrice de compatibilité | README |
| E19 | Belle interface, lisible | **non** | non | confort | relecture humaine | — |
| E20 | Accessible au clavier et aux lecteurs d'écran | oui | rôles ARIA | confiance | tests + relecture | C11 |
| E21 | Revenir dans une session en quelques frappes, depuis l'ouverture de l'application | oui | non | confort | chronométrage | C12 |
| E22 | Afficher la conversation telle qu'elle a eu lieu, branches et compactions comprises | oui, après un choix | non | confiance | sessions réelles anonymisées | A16, C13 |
| E23 | Colorer le code et afficher les images collées sans exécuter de contenu | oui | Pygments, Markdown-it (avec R3) | sécurité | fuzzing | R3, C14 |
| E24 | Fiche de session : modèles, coût, fichiers modifiés, suite | oui | non | confort | tests | C15 |
| E25 | État des sessions ouvertes et notification | partiellement (heuristique) | `notify-send` | confort | tests + relecture | A17, C16 |
| E26 | Favoris et notes | oui | non | **données** (saisies de l'utilisateur) | tests | A18, C17 |
| E27 | Une seule fenêtre de l'application | oui | non | confort | tests | A19 |
| E28 | Ouvrir le dossier du projet, copier la commande de reprise | oui | `xdg-open` | confort | tests | C18 |
| E29 | Se déplacer dans une longue session sans la faire défiler | oui | non | confort | relecture sur une longue session réelle | C19 |

## 5. Choix sur les points ambigus

À valider en premier : une règle correctement implémentée mais mal choisie ne vaut rien.

| # | Ambiguïté | Choix | Conséquence |
|---|---|---|---|
| A1 | Terminal « automatique » ? | Détection automatique des terminaux installés ; **choix** au moment de reprendre ; le dernier utilisé est présélectionné ; aucune question s'il n'y en a qu'un | Zéro réglage ; jamais un terminal absent |
| A2 | Quels comptes ? | Tous les dossiers de configuration détectés (C1) | Un nouveau compte apparaît tout seul |
| A3 | Même projet, plusieurs comptes ? | Le **projet** est l'identité ; le compte est une **couleur** (pastille sur la session, barre de répartition sur le projet) et un **filtre** | Un projet reste un seul nœud |
| A4 | Un « compte », c'est quoi ? | Le **compte Anthropic** (`accountUuid`) qui a parlé dans la session, pas le dossier par lequel on la lit | Le badge dit qui a travaillé |
| A5 | Session déjà ouverte ? | Aller dessus ; sinon dire où elle est ; **jamais** en lancer une seconde | Voir R5 et C5 |
| A6 | Sous-agents ? | Imbriqués au point d'appel, repliés ; échanges entre agents montrés comme un fil | L'arbre ne montre que les sessions principales |
| A7 | Le dossier de travail change pendant la session ? | Projet = **premier** `cwd` | Une session est dans un seul projet |
| A8 | Avec quelle configuration reprendre ? | Une configuration qui **voit** le fichier, dont le compte est le **dernier** à avoir parlé ; à égalité, la première par ordre alphabétique de chemin. Choix possible parmi toutes celles qui voient le fichier | `--resume` ne peut pas échouer pour « session introuvable » ; le choix est déterministe même si deux configurations ont le même compte |
| A9 | Que se passe-t-il quand Claude se termine dans le terminal ouvert ? | Le terminal **reste ouvert** sur le shell de l'utilisateur, dans le dossier du projet, **avec le même compte** | On peut continuer à travailler, ou relancer `claude`, sans rouvrir |
| A10 | Un seul compte ? | **Aucune** mention de compte dans l'interface | P1 ne voit rien qui ne le concerne pas |
| A11 | Même `sessionId` dans deux fichiers **différents** (copie, pas lien) ? | Les deux sont affichés, marqués « doublon » | Rien n'est caché ni choisi à la place de l'utilisateur |
| A12 | Que contient un export ? | Par défaut **la conversation seulement** (messages et réponses). Case « inclure les détails techniques » (sorties d'outils, sous-agents) avec l'avertissement : « contient le contenu des fichiers et des commandes que Claude a lus » | Le contenu par défaut est celui dont l'utilisateur est conscient. Pas de détecteur de secrets : il ne trouverait jamais tout et rassurerait à tort. L'en-tête ne donne que le **nom** du dossier du projet, jamais son chemin complet : il révélerait le nom d'utilisateur et l'arborescence de la machine |
| A13 | Langue | Code et documentation publique en anglais ; interface en anglais et en français | Utilisable hors francophonie |
| A14 | Que fait la sélection, que fait `Entrée` ? | **Sélectionner** un résultat (flèches, clic) affiche la conversation, rien d'autre. **`Entrée`** ou le bouton « Reprendre » ramène dans la session : passage sur la session si elle est ouverte (C5), sinon reprise (R4) | Relire ne coûte rien et ne lance jamais de terminal par erreur |
| A15 | Qu'est-ce que la recherche couvre ? | Les messages de l'utilisateur et de Claude, les titres, et le résumé d'une ligne de chaque appel d'outil (commande, fichier). **Pas** les sorties d'outils ni les raisonnements | Index petit et rapide ; on retrouve ce qui a été **dit**. Les sorties d'outils contiennent surtout du bruit et des secrets |
| A16 | Une conversation a des branches (message modifié, retour en arrière) ? | On affiche **tout**, dans l'ordre du fichier. Le fil principal est la chaîne des parents du dernier message (en traversant les compactions). Un message hors de ce fil et sans lien d'outil avec lui est marqué « branche abandonnée », replié | Rien n'est caché ni inventé ; la lecture suit ce que l'utilisateur a vécu |
| A17 | Comment savoir si une session ouverte attend une réponse ? | D'abord le champ `status` du registre des sessions ouvertes (`busy` = « en cours », toute autre valeur = « attend ta réponse »). S'il manque : « attend ta réponse » si le dernier message du fil est une réponse de Claude sans appel d'outil en attente, « en cours » sinon | Le registre est écrit par Claude Code lui-même ; l'heuristique ne sert que de repli et est signalée comme telle |
| A18 | Où vivent favoris et notes ? | `$XDG_DATA_HOME/<app>/` (données de l'utilisateur, pas le cache), indexés par `sessionId`. Écriture atomique (fichier temporaire puis renommage) | Survivent à la suppression du cache ; jamais dans les fichiers de Claude Code (R1) |
| A19 | Instance unique, comment ? | Un fichier `$XDG_RUNTIME_DIR/<app>.pid` ; la seconde instance envoie `SIGUSR2` à la première, qui montre sa fenêtre, puis se termine. **Aucune** socket. Pas `SIGUSR1` : le moteur JavaScript de WebKit s'en sert pour son ramasse-miettes | Compatible avec R2 ; le focus final dépend du bureau |

## 6. Règles critiques (formules)

Seules les règles dont l'échec coûte des données, la sécurité ou la confiance sont écrites en formule.
Chacune a sa **traduction** (où le code l'implémente), son **test**, et une **variante boguée** que le test doit attraper.
Si le test ne l'attrape pas, il est creux.

Notations (détails dans [claude-code-format.fr.md](claude-code-format.fr.md)) :

| Notation | Sens |
|---|---|
| `réel(f)` | chemin canonique du fichier `f` (liens symboliques résolus) |
| `voit(c)` | `{ réel(f) : f session sous c/projects }` |
| `compte(c)` | `accountUuid` déclaré par la configuration `c` |
| `claude` | chemin absolu de l'exécutable `claude`, résolu au démarrage |
| `projet(s)` | premier `cwd` de la session `s` (A7) |
| `comptes(s)` | `accountUuid` des lignes `session-owner` de `s`, dans l'ordre |
| `ouverte(s)` | il existe un processus `p` du registre avec `sessionId(p) = id(s)`, `/proc/pid(p)` présent et le même instant de démarrage |

### R1 — Lecture seule

```
∀ configuration c, ∀ chemin x sous c, ∀ exécution :  contenu(x) et existence(x) inchangés
```
On n'écrit que dans `$XDG_CACHE_HOME/<app>/` (jetable), `$XDG_CONFIG_HOME/<app>/` (préférences), `$XDG_DATA_HOME/<app>/` (favoris, notes), `$XDG_RUNTIME_DIR/<app>.pid`, et le fichier d'export choisi par l'utilisateur (refusé s'il est sous une configuration).
- **Traduction** : un seul module ouvre les fichiers de Claude Code, en `"rb"`.
- **Test** : empreinte et date de chaque fichier d'une configuration factice, avant et après toute la suite ; contrôle statique (aucun mode d'écriture, `unlink` ni `rename` hors du module qui écrit chez nous).
- **Variante boguée** : un lecteur qui ouvre en `"r+"`.

### R2 — Aucun port réseau

```
∀ instant de l'exécution :  sockets_en_écoute(processus de l'app) = ∅
```
- **Traduction** : l'interface est chargée comme fichier local ; elle parle au code par le pont natif de la fenêtre, sans HTTP.
- **Test** : `ss -ltnp` filtré sur notre processus pendant un parcours complet.
- **Variante boguée** : chargement de l'interface par chemin relatif (ce qui démarre le serveur interne de pywebview).

### R3 — Le contenu ne s'exécute jamais

```
∀ texte x issu d'une session :  rendu(x) ne crée que des nœuds texte et des éléments d'une liste blanche, sans attribut actif
∀ navigation :  origine(page) = fichiers de l'app ; tout lien externe s'ouvre dans le navigateur du système
```
Dans une application desktop, une page piégée affichée dans la fenêtre aurait accès au pont, donc au lancement de terminaux. R3 est la règle de sécurité principale.
- **Traduction** : le code transforme le Markdown en **arbre de nœuds** (données, pas du HTML) ; l'interface le construit avec `createElement` et `textContent`. Aucun `innerHTML`, `outerHTML`, `insertAdjacentHTML` ni `eval` dans l'interface. La politique de sécurité du contenu (CSP) interdit les scripts en ligne et toute source externe ; elle autorise `'unsafe-eval'`, dont le pont de pywebview a besoin ([ADR-001](decisions/001-application-desktop-sans-port.md)).
- **Test** : fuzzing du convertisseur (aucune balise ni attribut hors liste blanche) ; corpus d'injections connues ; contrôle statique des fonctions interdites ; test de navigation (un lien externe n'est pas chargé dans la fenêtre).
- **Variante boguée** : rendu d'un message par `innerHTML`.

### R4 — Reprise correcte

```
reprendre(s, c, t) lance exactement :
    argv   = lanceur(t) ++ ["/bin/sh", "-c", SCRIPT, "_", projet(s), var(c), claude, id(s)]
    SCRIPT = 'cd -- "$1" && {
                if [ -n "$2" ]; then export CLAUDE_CONFIG_DIR="$2"; else unset CLAUDE_CONFIG_DIR; fi
                "$3" --resume "$4"
              }
              exec "${SHELL:-/bin/sh}"'
    var(c) = ""          si c = ~/.claude
             chemin(c)   sinon

pré :  réel(fichier(s)) ∈ voit(c)
     ∧ t ∈ terminaux offerts (C4)
     ∧ projet(s) est un dossier existant
     ∧ id(s) est un UUID présent dans l'index
     ∧ ¬ouverte(s)                                                     (R5)
sinon : aucun lancement, un message qui dit pourquoi
```
- Le dossier, la configuration, `claude` et `id(s)` passent en **arguments** (`$1` à `$4`), jamais collés dans le script : aucune injection possible.
- Le dossier et la variable sont posés **par le script**, pas confiés au terminal. Certains terminaux ouvrent la fenêtre depuis un processus déjà lancé (GNOME Terminal, kitty en instance unique, toute l'application sous Flatpak via `flatpak-spawn --host`) et peuvent ne pas transmettre le dossier ni l'environnement de celui qui les lance (supposé pour chacun, le prototype le vérifie ; la règle n'en dépend pas).
- Pour `~/.claude`, la variable est **retirée**, pas posée : posée explicitement, elle change le fichier de configuration lu.
- `claude` est résolu en chemin absolu au démarrage : une application lancée depuis le menu n'a souvent pas `~/.local/bin` dans son `PATH`.
- **Traduction** : une fonction pure qui renvoie `Lancement(argv)` ou `Refus(raison)` ; un seul endroit du code lance un processus.
- **Test** : propriétés sur la fonction pure ; un faux `claude` qui enregistre son dossier, son environnement et ses arguments, lancé à travers chaque terminal de la table.
- **Variantes boguées** : `CLAUDE_CONFIG_DIR=~/.claude` exporté ; identifiant collé dans le script ; dossier confié au terminal (`cwd` du processus lancé) au lieu du `cd`.

### R5 — Jamais deux processus sur une session

```
∀ s :  ouverte(s) → reprendre(s, _, _) ne lance rien
```
L'instant de démarrage est comparé, pas seulement le `pid` : un `pid` réutilisé n'est pas une session ouverte.
- **Test** : registre factice (vivant, mort, `pid` réutilisé, fichier corrompu).
- **Variante boguée** : vérifier le `pid` seul.

### R6 — Une session, une ligne

```
∀ s₁, s₂ affichées :  réel(fichier(s₁)) = réel(fichier(s₂)) → s₁ = s₂
```
- **Test** : propriétés sur N configurations avec liens symboliques aléatoires : sessions affichées = fichiers réels distincts.
- **Variante boguée** : dédoublonner par chemin non résolu.

## 7. Comportements

Une phrase, un test. Pas de formule : une ambiguïté ici ne coûte que du confort.

| # | Comportement | Vérifié par |
|---|---|---|
| C1 | Configurations = `~/.claude`, `~/.claude-*`, `$CLAUDE_CONFIG_DIR` et ajouts manuels, s'ils contiennent `projects/` | arborescences factices |
| C2 | Le projet d'une session est son vrai chemin. Le nom encodé du dossier (`-home-x-mon-projet`) n'est jamais décodé, car il perd l'information | chemins aléatoires contenant des `-` |
| C3 | Un projet = un nœud, quels que soient les comptes ; pastille par compte, barre de répartition, filtre qui s'applique à tout l'arbre ; sous les filtres, une légende donne la couleur de chaque compte, et un clic sur un nom applique ce filtre (un second clic l'enlève) | propriétés + relecture |
| C4 | Terminaux offerts = applications `.desktop` de catégorie `TerminalEmulator`. Lancement : table des syntaxes connues, sinon `xdg-terminal-exec`, sinon commande à copier | un test par terminal de la table |
| C5 | Aller sur une session ouverte : outil du terminal (kitty, WezTerm), sinon outil du bureau (X11 EWMH, sway, Hyprland, KDE), sinon message « ouverte dans X, dossier Y, depuis Z » | matrice publiée dans le README |
| C6 | Sous-agents rattachés à leur appel ; sinon affichés en fin de session, marqués « non rattachés » ; jamais dans l'arbre | sessions réelles anonymisées |
| C7 | Toute ligne donne un message, « ignorée » (type inconnu) ou « illisible » ; les deux derniers cas sont comptés et affichés | fuzzing |
| C8 | Recherche insensible à la casse et aux accents | oracle de sous-chaîne naïf ; écarts de tokenisation listés |
| C9 | Un fichier dont la date ou la taille a changé est réindexé ; l'arbre est revérifié toutes les 10 s et à chaque retour sur la fenêtre | ajout, croissance, suppression |
| C10 | Export : choix A12, aperçu avant enregistrement, fichier HTML autonome (sans ressource externe) ou Markdown ; « Copier en Markdown » met dans le presse-papiers exactement le Markdown que l'export enregistrerait | contrôle « aucune URL externe » dans l'HTML produit ; le texte copié est celui du fichier Markdown ; aucun chemin complet dans l'en-tête |
| C11 | Tout est faisable au clavier ; l'arbre utilise les rôles `tree`/`treeitem` | parcours clavier + lecteur d'écran (Orca) |
| C12 | À l'ouverture, la recherche a le focus ; les résultats se mettent à jour à chaque frappe ; `Entrée` applique A14 au résultat sélectionné | parcours clavier chronométré |
| C13 | Fil principal et branches selon A16 ; une compaction est affichée comme un séparateur « conversation résumée ici » | sessions réelles anonymisées, branches et compactions construites |
| C14 | Code coloré par Pygments en jetons (données) ; images : seulement `image/png`, `jpeg`, `gif`, `webp` en base64, rendues en `data:` | fuzzing ; une image SVG est refusée |
| C15 | Fiche : modèles distincts, versions, coût de la dernière ligne `cost-state`, fichiers des appels `Write`, `Edit`, `NotebookEdit` (chemin, nombre de modifications), lien vers la session indiquée par `continued-in` | tests sur lignes construites |
| C16 | Les sessions ouvertes sont relues toutes les 2 s tant que la fenêtre est ouverte ; une notification part au passage de « en cours » à « attend ta réponse », si l'option est active | horloge et registre factices |
| C17 | Favori et note se modifient depuis la session ; une note est du texte brut, affiché comme texte | écriture interrompue simulée : l'ancien fichier reste intact |
| C18 | « Ouvrir le dossier » lance `xdg-open` sur `projet(s)` pris dans l'index, jamais sur un chemin venu de l'interface | test du pont |
| C19 | Une bande à droite du lecteur place chaque message selon son rang : tes messages en traits cliquables, sous-agents dans leur couleur, compactions en anneaux ; au survol, chaque marque dit ce qu'elle est, son heure et le début de son texte ; les messages que Claude Code écrit au nom de l'utilisateur, entourés d'une balise, n'y sont pas. Boutons et raccourcis : `Ctrl+Début` / `Ctrl+Fin` pour le début et la vraie fin, `Alt+↑` / `Alt+↓` pour ton message précédent ou suivant, quelle que soit la page déjà affichée | relecture sur une longue session réelle |

## 8. Mesures de réussite

| Mesure | Cible | Comment |
|---|---|---|
| Retrouver une session | ≤ 30 s, 5 tâches sur 5 | test avec 5 personnes qui ne connaissent pas l'app |
| De l'ouverture à la session reprise, au clavier | ≤ 5 s pour une session dont on connaît un mot | parcours chronométré |
| Premier affichage | ≤ 2 s (index prêt), ≤ 30 s (premier lancement, 1 000 sessions) | script de mesure |
| Ouvrir une session de 5 000 messages | ≤ 1 s | script de mesure |
| Mémoire | ≤ 300 Mo PSS, WebKit compris (225 Mo mesurés pour une page vide) | `/proc/*/smaps_rollup` pendant le parcours de mesure |
| Fichiers de Claude Code modifiés | 0 | R1 |
| Ports ouverts | 0 | R2 |
| Environnements testés avant la 1.0 | ≥ 3 bureaux × X11 et Wayland | matrice du README |

Les mesures de vitesse ne valent que pour la machine indiquée dans le rapport de mesure.
