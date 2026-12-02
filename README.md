# claude-sessions (nom provisoire)

**Cherchez dans votre historique Claude Code. Revenez dans n'importe quelle session en un instant.**

Tapez quelques mots, lisez la conversation, appuyez sur `Entrée` : vous êtes de retour dans la session,
dans votre terminal, avec le bon compte. Sous Linux, en lecture seule, sans serveur.

> Statut : **spécification**. Le code commence quand la spécification est validée.
> Les remarques sont les bienvenues, voir [CONTRIBUTING.md](CONTRIBUTING.md).

<!-- GIF de démonstration ici : taper, lire, Entrée, le terminal s'ouvre sur la session -->

## Pourquoi

Chercher une ancienne session dans le terminal décourage de la chercher. Cette application :

1. **Retrouve** : recherche dans le texte de tout l'historique, rangé par projet, avec titre, date, branche et PR.
2. **Fait relire** : la conversation affichée lisiblement, avec **les sous-agents et leurs échanges** à l'endroit où ils ont été appelés. Relire ne lance rien.
3. **Ramène dans la session** : avec le bon compte, dans le bon dossier, dans le terminal de votre choix. Si elle est déjà ouverte, l'application y va au lieu d'en lancer une seconde.
4. **Ne touche à rien** : aucun fichier de Claude Code n'est modifié, aucun port n'est ouvert.

Plusieurs comptes (`CLAUDE_CONFIG_DIR`) ? Ils sont tous dans le même arbre. Un seul compte ? Vous n'en entendrez pas parler.

*Projet indépendant, ni affilié à Anthropic ni approuvé par Anthropic.*

## Ce qui est garanti

| Promesse | Vérifiée par |
|---|---|
| Lecture seule : aucun fichier de Claude Code n'est jamais modifié | empreintes avant/après toute la suite de tests |
| Aucun port réseau, aucune télémétrie, aucun CDN | `ss` pendant les tests, contrôle des ressources |
| Le contenu des sessions ne peut rien exécuter dans la fenêtre | fuzzing et contrôle statique |
| La reprise lance exactement la bonne commande, avec le bon compte | tests de propriétés |

Le détail, et ce que chaque test doit attraper : [SECURITY.md](SECURITY.md) et [docs/spec.md](docs/spec.md).

## Compatibilité

| Bureau | X11 | Wayland | Aller sur une session ouverte |
|---|---|---|---|
| GNOME | ❓ | ❓ | ❓ |
| KDE Plasma | ❓ | ❓ | ❓ |
| XFCE | ❓ | — | ❓ |
| sway / Hyprland | — | ❓ | ❓ |

| Terminal | Reprise | Aller sur l'onglet exact |
|---|---|---|
| kitty | ❓ | ❓ (`allow_remote_control`) |
| GNOME Terminal / Ptyxis | ❓ | — |
| Konsole | ❓ | — |
| Tilix | ❓ | — |
| WezTerm | ❓ | ❓ |
| Alacritty / foot | ❓ | — |

✅ testé · ❌ ne marche pas · ❓ pas encore testé. Testé sur votre machine ? Une PR suffit.

## Documentation

| Pour… | Lire |
|---|---|
| comprendre ce que fait l'application et pourquoi | [docs/spec.md](docs/spec.md) |
| comprendre le code | [docs/architecture.md](docs/architecture.md), [docs/decisions/](docs/decisions/) |
| réparer après une mise à jour de Claude Code | [docs/claude-code-format.md](docs/claude-code-format.md) |
| signaler une faille | [SECURITY.md](SECURITY.md) |
| contribuer | [CONTRIBUTING.md](CONTRIBUTING.md) |
