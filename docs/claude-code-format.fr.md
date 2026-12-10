# Ce qu'on lit chez Claude Code

[English](claude-code-format.md) · **Français**

Le format des sessions de Claude Code **n'est pas documenté** et change sans prévenir.
C'est le risque principal du projet. Cette page dit tout ce sur quoi l'application s'appuie,
où on l'a constaté, et **ce qui casse si ça change**. Quand une mise à jour de Claude Code
casse quelque chose, c'est ici qu'on commence.

Statuts :
- **observé** : constaté sur Claude Code 2.1.326 à 2.1.334 (Linux) ;
- **documenté** : vient de `claude --help` ou de la [documentation officielle](https://code.claude.com/docs/en/sessions) (vérifiée le 2026-12-03) ;
- **supposé** : pas encore vérifié.

## Fichiers

| Élément | Emplacement | Statut | Utilisé par | Si ça change |
|---|---|---|---|---|
| Configuration | `~/.claude` par défaut, sinon `$CLAUDE_CONFIG_DIR` ([variables d'environnement](https://code.claude.com/docs/en/env-vars)) | documenté | C1 | Configurations non trouvées ; ajout manuel possible |
| Fichier de configuration | `$CLAUDE_CONFIG_DIR/.claude.json` si la variable est posée, **sinon `~/.claude.json`** (les deux peuvent coexister et différer) | observé | R4 | Reprise sous le mauvais compte |
| Compte d'une configuration | `oauthAccount.accountUuid` du fichier ci-dessus | observé | A4, R4 | Comptes nommés d'après leur dossier |
| Sessions | `projects/<chemin encodé>/<sessionId>.jsonl` ; le chemin encodé est le dossier de travail où chaque caractère non alphanumérique devient `-`, tronqué à 200 caractères puis suivi d'une empreinte s'il est plus long | documenté ([sessions](https://code.claude.com/docs/en/sessions)) | R6, C2 | Plus aucune session trouvée. L'application lit le dossier dans le champ `cwd`, jamais dans ce nom |
| Conservation | Claude Code supprime les fichiers plus anciens que `cleanupPeriodDays` : **30 jours par défaut**, minimum 1 | documenté ([dossier .claude](https://code.claude.com/docs/en/claude-directory)) | C9 | Les sessions supprimées disparaissent de la liste : l'index oublie les fichiers disparus (C9) |
| `projects/` partagé | peut être un lien symbolique commun à plusieurs configurations | observé | R6 | — (déjà géré) |
| Sous-agents | `projects/<…>/<sessionId>/subagents/agent-<id>.jsonl` et `agent-<id>.meta.json` (`agentType`, `description`, `toolUseId`, `spawnDepth`, `model`) | observé | C6 | Sous-agents affichés en fin de session, « non rattachés » ; rien de faux |
| Sessions ouvertes | `<config>/sessions/<pid>.json` : `pid`, `sessionId`, `cwd`, `procStart` (= champ 22 de `/proc/<pid>/stat`), `startedAt`, `status` (`busy`…), `statusUpdatedAt` | observé (2.1.334) | R5, C5, A17 | **R5 ne protège plus.** Repli : chercher un processus `claude --resume <id>`, moins fiable |

## Lignes d'une session (JSON Lines, une ligne = un objet avec `type`)

| `type` | Champs utilisés | Statut | Utilisé par |
|---|---|---|---|
| `user`, `assistant` | `message`, `cwd`, `timestamp`, `gitBranch`, `isSidechain`, `uuid`, `parentUuid`, `version` | observé | conversation, C2 |
| `user` (résultat d'outil d'un sous-agent) | `toolUseResult.agentId` | observé | C6 |
| `assistant` | `message.content[]` : `text`, `thinking`, `tool_use` ; `message.model` ; `message.stop_reason` | observé | conversation, A17, C15 |
| `user` | `message.content` : texte, ou `text`, `tool_result`, `image` (`source.media_type`, `source.data` en base64) | observé | conversation, C14 |
| `system` | `content`, `subtype`, `timestamp` | observé | conversation (repliée) |
| `session-owner` | `accountUuid` | observé | A4, A8 |
| `ai-title` | `aiTitle` | observé | titre |
| `agent-name` | `agentName` | observé | titre (s'il est défini, il prime) |
| `pr-link` | `prUrl`, `prNumber`, `prRepository` | observé | liens vers les PR |
| `cost-state` | `totalCostUSD`, `modelUsage`, `totalDuration` | observé | C15 |
| `continued-in` | `continuedInSessionId` | observé | C15 |
| `last-prompt` | `leafUuid` | observé | — (le fil se calcule depuis le dernier message) |
| `system`, sous-type `compact_boundary` | `logicalParentUuid` (le `parentUuid` est vide) | observé | A16, C13 |
| `user`, texte qui commence par une balise | `<command-name>`, `<command-args>` ; `<local-command-stdout>`, `<local-command-caveat>`, `<bash-input>`, `<task-notification>`… ; `isMeta`; `<pasted_content>` | observé | ce que le lecteur peut masquer : une commande est propre à Claude Code quand sa sortie ou une ligne `system` la suit |
| tous les autres (environ 20 types : `attachment`, `api-request`, `mode`…) | — | observé | ignorés et comptés (C7) |

## Ce qui n'est pas dans les fichiers

- **Une demande de permission en attente** n'est pas écrite dans la session : seul le `status` du registre peut la refléter ; sans lui, l'état « attend ta réponse » (A17) est une heuristique.
- **Plusieurs enfants pour un même parent** sont fréquents (appels d'outils en parallèle) : seuls ceux sans lien d'outil avec le fil principal sont une vraie branche (A16). Mesuré : 2 % de messages hors du fil, dont 92 % de résultats d'outils parallèles.

## Commandes

| Commande | Statut | Utilisé par | Si ça change |
|---|---|---|---|
| `claude --resume <sessionId>`, lancée dans le dossier du projet | documenté ([sessions](https://code.claude.com/docs/en/sessions)) : elle marche depuis n'importe quel dossier, l'identifiant est cherché dans le projet courant puis dans tous les autres. On la lance quand même dans le dossier du projet : Claude y travaille, le terminal y reste ensuite (A9), et les versions plus anciennes ne cherchaient que dans le projet courant | R4 | Reprise en échec : la commande à copier reste affichée |

## Ajouter une version testée

1. Lancer `scripts/format-report` (ou `scripts/format-report <dossier de configuration>`). Il liste les `type` et les champs rencontrés, **sans aucun contenu**, et ne fait que lire.
2. Comparer avec les tableaux ci-dessus.
3. Ouvrir une issue avec le rapport, ou une PR qui met à jour cette page (dans les deux langues) et le corpus de tests.
