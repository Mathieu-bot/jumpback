# Sécurité

## Ce que l'application promet

| Promesse | Règle | Comment c'est vérifié |
|---|---|---|
| Aucun fichier de Claude Code n'est modifié, créé ou supprimé | [R1](docs/spec.md#r1--lecture-seule) | empreintes avant/après toute la suite de tests ; contrôle statique |
| Aucun port réseau n'est ouvert | [R2](docs/spec.md#r2--aucun-port-réseau) | `ss` pendant un parcours complet |
| Le contenu d'une session ne s'exécute jamais dans la fenêtre | [R3](docs/spec.md#r3--le-contenu-ne-sexécute-jamais) | fuzzing, corpus d'injections, aucune API HTML dangereuse dans l'interface |
| Une reprise ne lance que `claude --resume <id>`, l'identifiant étant passé en argument | [R4](docs/spec.md#r4--reprise-correcte) | tests de propriétés, faux `claude` |
| Rien ne sort de la machine sans une action explicite (export) | [C10](docs/spec.md#7-comportements) | aucune ressource externe dans l'interface ni dans les exports |

Chaque règle a une **variante boguée** dans les tests. Si le test ne l'attrape pas, il est considéré comme cassé.

## Pourquoi ces promesses

L'application lit des sessions qui contiennent du code, des chemins et parfois des secrets,
et elle lance des commandes. Des outils proches ont eu des failles graves pour cette raison,
par exemple [MCP Inspector (CVE-2025-49596)](https://www.oligo.security/blog/critical-rce-vulnerability-in-anthropic-mcp-inspector-cve-2025-49596)
et [Ollama (CVE-2024-28224)](https://www.nccgroup.com/research/technical-advisory-ollama-dns-rebinding-attack-cve-2024-28224/).
C'est pourquoi l'application n'a pas de serveur ([décision 001](docs/decisions/001-application-desktop-sans-port.md)).

## Ce qui est hors de portée

- **Les secrets présents dans les sessions** restent lisibles par quiconque utilise la session graphique de l'utilisateur. L'application ne les masque pas : elle ne les fait pas sortir.
- **L'export** : par défaut, il ne contient que la conversation. Avec « détails techniques », il contient le contenu des fichiers et des commandes que Claude a lus. L'utilisateur en est averti avant d'enregistrer.
- **Un attaquant qui a déjà les droits de l'utilisateur** peut lire les sessions sans passer par l'application.

## Versions supportées

Seule la dernière version publiée reçoit des correctifs de sécurité.

## Signaler une faille

Ne pas ouvrir d'issue publique. Utiliser **« Report a vulnerability »** dans l'onglet Security du dépôt (signalement privé de GitHub).
Une réponse est donnée sous 7 jours.
