# 001 — Application desktop, aucun port réseau

**Statut** : acceptée le 2026-12-03, après le prototype (voir « Validation »)
**Date** : 2026-12-01

## Contexte

L'application lit des sessions qui contiennent du code, des chemins et parfois des secrets,
et elle **lance des commandes** (la reprise dans un terminal). Deux formes sont possibles :
une page dans le navigateur, servie par un serveur local, ou une fenêtre desktop.

Un serveur local est exactement ce qui a permis des failles graves dans des outils de développeur :
- [MCP Inspector, CVE-2025-49596](https://www.oligo.security/blog/critical-rce-vulnerability-in-anthropic-mcp-inspector-cve-2025-49596) : exécution de code sur la machine après la simple visite d'un site ;
- [Ollama, CVE-2024-28224](https://www.nccgroup.com/research/technical-advisory-ollama-dns-rebinding-attack-cve-2024-28224/) : accès complet à l'API locale par rebinding DNS.

## Critères, par ordre d'importance

1. **Sécurité** : surface d'attaque minimale pour un outil qui lance des commandes.
2. **Légèreté** : machines modestes ; mesurée en mémoire et en taille d'installation.
3. **Confort** : une vraie fenêtre, les sessions ouvertes affichées en direct.
4. **Coût pour contribuer** : un seul langage côté logique, pas de chaîne de compilation lourde.
5. **Distribution** : installation en une commande, Flathub à terme.

## Options

| Option | Pour | Contre |
|---|---|---|
| A. Navigateur + serveur local | rien à installer côté interface ; fonctionne à distance | **un port à défendre pour toujours** (jeton, `Host`, `Origin`) ; un onglet parmi d'autres |
| B. Electron | écosystème énorme | ~200 Mo installé, mémoire élevée : contraire à « léger » |
| C. Tauri 2 (Rust + WebKitGTK) | très léger à l'installation ; pas de port | compiler du Rust : plusieurs Go de disque, contributeurs Rust |
| **D. Python + pywebview (WebKitGTK)** | même moteur d'affichage que C ; pas de port ; logique en Python, facile à tester | dépend de WebKitGTK et PyGObject sur le système ; serveur HTTP interne à désactiver |
| E. GTK natif | le plus léger | afficher des conversations riches (code, Markdown) devient très coûteux |

## Décision

**D. Python + pywebview**, interface en HTML/CSS/JS sans framework.
- Aucun port : la menace « site web malveillant » disparaît au lieu d'être combattue.
- Même rendu que Tauri, sans compilation.
- La logique en Python se prête aux tests de propriétés, qui traduisent la spécification.

## Conséquences

- **Nouvelle menace propre au desktop** : une page étrangère chargée dans la fenêtre aurait accès au pont. D'où R3 : aucune navigation hors des fichiers de l'app ; liens externes ouverts dans le navigateur du système.
- **Le serveur interne de pywebview** démarre si l'interface est chargée par chemin relatif. Elle doit l'être par chemin absolu, sans serveur. R2 le vérifie.
- **Flathub** : lancer un terminal exige de sortir du bac à sable (`flatpak-spawn --host`). D'autres applications ont cette permission (VS Code, GNOME Builder), mais la règle officielle de Flathub reste à vérifier avant de promettre ce canal.
- **Pas d'usage à distance** : non-objectif de la v1.

## Validation

Prototype jetable du 2026-12-03 (Debian 12, XFCE, X11, WebKitGTK 2.50.6, pywebview 6) :
une fenêtre chargée en `file://`, un pont natif, puis kitty et tilix lancés avec un faux `claude`.

| Point | Résultat |
|---|---|
| Pont natif sans serveur HTTP, page en `file://` | ✅ |
| `ss -ltnp` : aucun port ouvert par le processus | ✅ |
| CSS moderne (grilles, `:has()`, thème du système) | ✅ |
| kitty et tilix : le faux `claude` reçoit le bon dossier et le bon `CLAUDE_CONFIG_DIR` (retiré pour `~/.claude` même s'il était dans l'environnement) ; identifiant piégé inerte | ✅ |
| Mémoire ≤ 150 Mo | ❌ **225 Mo** (PSS, page vide, trois processus : Python, `WebKitWebProcess`, `WebKitNetworkProcess`) |

**Ce qu'on en tire :**
- L'objectif de 150 Mo était irréaliste pour **toute** fenêtre web : l'option C (Tauri) utilise le même WebKitGTK et coûterait autant. Le repli prévu sur C n'apporterait rien. L'objectif devient **≤ 300 Mo PSS** avec un historique réel (spec, section 8).
- **pywebview évalue du JavaScript** pour faire fonctionner son pont : la CSP doit autoriser `'unsafe-eval'`. Elle continue d'interdire les scripts en ligne et toute source externe ; la défense principale de R3 reste la construction du DOM sans HTML.
