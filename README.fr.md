<h1>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-dark.png">
    <img src="docs/images/logo-light.png" alt="Jumpback" width="411">
  </picture>
</h1>

[English](README.md) · **Français**

[![tests](https://github.com/Mathieu-bot/jumpback/actions/workflows/tests.yml/badge.svg)](https://github.com/Mathieu-bot/jumpback/actions/workflows/tests.yml) [![license: MIT](https://img.shields.io/badge/license-MIT-0b7a6f)](LICENSE) ![platform: Linux](https://img.shields.io/badge/platform-Linux-0b7a6f)

**Cherchez dans votre historique Claude Code. Revenez dans n'importe quelle session en un instant.**

[**Télécharger pour Debian / Ubuntu**](https://github.com/Mathieu-bot/jumpback/releases/latest/download/jumpback.deb) · [Site web](https://mathieu-bot.github.io/jumpback/)

Tapez quelques mots, lisez la conversation, appuyez sur `Entrée` : vous êtes de retour dans la session,
dans votre terminal, avec le bon compte. Sous Linux, en lecture seule, sans serveur.

> Statut : **préversion**. Testée sur Debian 12 avec XFCE (X11) ; les autres bureaux attendent vos retours.
> Les remarques sont les bienvenues, voir [CONTRIBUTING.fr.md](CONTRIBUTING.fr.md).

![Jumpback : taper « token » trouve la session, la conversation s'ouvre à droite, le travail d'un sous-agent se déplie sur sa propre voie, puis les commandes et le raisonnement sont masqués](docs/images/demo.gif)

## Pourquoi

Chercher une ancienne session dans le terminal décourage de la chercher. Cette application :

1. **Retrouve** : recherche dans le texte de tout l'historique, rangé par projet, avec titre, date, branche et PR.
2. **Fait relire** : la conversation affichée lisiblement, avec **les sous-agents et leurs échanges** à l'endroit où ils ont été appelés. Relire ne lance rien.
3. **Ramène dans la session** : avec le bon compte, dans le bon dossier, dans le terminal de votre choix. Si elle est déjà ouverte, l'application y va au lieu d'en lancer une seconde.
4. **Ne touche à rien** : aucun fichier de Claude Code n'est modifié, aucun port n'est ouvert.

![Un sous-agent part du fil principal sur sa propre voie puis y revient ; une branche abandonnée apparaît en pointillés](docs/images/subagents.png)

Vous ne voulez que ce qui a été dit ? Dans les réglages, masquez les commandes, les outils et les messages de Claude Code, ou le raisonnement de Claude, séparément. Les sous-agents restent à leur place.

Plusieurs comptes (`CLAUDE_CONFIG_DIR`) ? Ils sont tous dans le même arbre. Un seul compte ? Vous n'en entendrez pas parler.

### Pourquoi pas simplement `/resume` ?

`/resume` est parfait quand vous savez quelle session vous voulez. Jumpback sert quand vous ne le savez pas : il cherche dans le texte même des conversations, dans tous vos projets et tous vos comptes, et vous laisse relire une session, sous-agents compris, avant de décider de la reprendre.

*Projet indépendant, ni affilié à Anthropic ni approuvé par Anthropic.*

## Installer

Sur **Debian 12, Ubuntu 22.04 ou plus récent, Linux Mint et Pop!_OS** : téléchargez [jumpback.deb](https://github.com/Mathieu-bot/jumpback/releases/latest/download/jumpback.deb), puis

```sh
sudo apt install ~/Téléchargements/jumpback.deb
```

apt installe GTK et WebKit s'ils manquent, et Jumpback apparaît dans le menu des applications.
Pour le retirer : `sudo apt remove jumpback`.

### Depuis les sources (autres distributions)

Il faut Python 3.10 ou plus récent et WebKitGTK 4.1. Sur Debian ou Ubuntu :

```sh
sudo apt install python3-venv python3-gi gir1.2-gtk-3.0 gir1.2-webkit2-4.1
sudo apt install wmctrl          # facultatif : aller sur une session déjà ouverte, sous X11
```

Puis récupérez le code et installez-le :

```sh
git clone https://github.com/Mathieu-bot/jumpback.git && cd jumpback
python3 -m venv --system-site-packages .venv   # --system-site-packages : pour voir GTK et WebKit du système
.venv/bin/pip install .
.venv/bin/jumpback --install-desktop           # une seule fois : ajoute Jumpback au menu des applications
```

Ensuite, Jumpback se lance depuis le menu des applications, comme n'importe quelle application.
Pour retrouver la fenêtre déjà ouverte, relancez-la : elle revient au premier plan au lieu de s'ouvrir deux fois.
Un raccourci clavier du bureau vers Jumpback en fait donc un raccourci global.

Aucun service ne tourne en arrière-plan : l'application ne fait rien tant que sa fenêtre est fermée.

## Au clavier

| Touche | Effet |
|---|---|
| taper | chercher dans tout l'historique |
| `↑` `↓` | choisir une session : elle s'affiche à droite |
| `Entrée` | revenir dans la session (ou y aller si elle est déjà ouverte) |
| `Ctrl+K` | retour à la recherche |
| `Ctrl+F` | chercher dans la session affichée |
| `Ctrl+Début` `Ctrl+Fin` | début ou vraie fin de la session |
| `Alt+↑` `Alt+↓` | ton message précédent ou suivant dans la session |
| `Échap` | vider la recherche |

À la souris ou au pavé tactile, la bande au bord droit du lecteur est une carte de toute la session : survole un de tes messages pour voir son début, clique pour y aller. Les boutons dans le coin font la même chose que les raccourcis.

## Partager une session

**Exporter…**, en haut de la session, l'enregistre dans un seul fichier à envoyer à qui vous voulez :

- une **page web** qui s'ouvre dans n'importe quel navigateur et ne charge rien depuis internet, ou du **Markdown**, à coller dans une issue ou un document ;
- par défaut, **la conversation seulement** : vos messages et les réponses de Claude ;
- avec **Inclure les détails techniques**, il contient aussi les raisonnements de Claude, les appels d'outils et leurs sorties, les sous-agents et les branches abandonnées. Ils contiennent le contenu des fichiers et des commandes que Claude a lus : vérifiez avant de partager ;
- un aperçu montre ce que contiendra le fichier avant de choisir où l'enregistrer ;
- **Copier en Markdown** met le même Markdown dans le presse-papiers, à coller directement dans une issue ou une discussion.

Le fichier commence par le titre de la session, le nom du dossier du projet (jamais son chemin complet, qui révélerait votre nom d'utilisateur) et sa date. Rien n'est envoyé nulle part : vous décidez qui le reçoit.

## Ce qui est garanti

| Promesse | Vérifiée par |
|---|---|
| Lecture seule : aucun fichier de Claude Code n'est jamais modifié | empreintes avant/après toute la suite de tests |
| Aucun port réseau, aucune télémétrie, aucun CDN | `ss` pendant les tests, contrôle des ressources |
| Le contenu des sessions ne peut rien exécuter dans la fenêtre | fuzzing et contrôle statique |
| La reprise lance exactement la bonne commande, avec le bon compte | tests de propriétés |

Le détail, et ce que chaque test doit attraper : [SECURITY.fr.md](SECURITY.fr.md) et [docs/spec.md](docs/spec.md).

## Compatibilité

| Bureau | X11 | Wayland | Aller sur une session ouverte |
|---|---|---|---|
| GNOME | ❓ | ❓ | ❓ |
| KDE Plasma | ❓ | ❓ | ❓ |
| XFCE | ✅ | — | ✅ (`wmctrl`) |
| Hyprland (CachyOS) | — | ✅ | ❓ |
| sway | — | ❓ | ❓ |

| Terminal | Reprise | Aller sur l'onglet exact |
|---|---|---|
| kitty | ✅ (Debian 12, CachyOS) | ❓ (`allow_remote_control`) |
| GNOME Terminal / Ptyxis | ❓ | — |
| Konsole | ❓ | — |
| Tilix | ✅ | — |
| WezTerm | ❓ | ❓ |
| Alacritty / foot | ❓ | — |
| XTerm | ✅ | — |

✅ testé · ❌ ne marche pas · ❓ pas encore testé. Testé sur votre machine ? [Dites-le en une minute](https://github.com/Mathieu-bot/jumpback/issues/new?template=compatibility.yml), ou envoyez une PR.

## Documentation

| Pour… | Lire |
|---|---|
| comprendre ce que fait l'application et pourquoi | [docs/spec.md](docs/spec.md) |
| comprendre le code | [docs/architecture.fr.md](docs/architecture.fr.md), [docs/decisions/](docs/decisions/) |
| connaître les mesures (mémoire, vitesse) | [docs/mesures.md](docs/mesures.md) |
| réparer après une mise à jour de Claude Code | [docs/claude-code-format.fr.md](docs/claude-code-format.fr.md) |
| signaler une faille | [SECURITY.fr.md](SECURITY.fr.md) |
| contribuer | [CONTRIBUTING.fr.md](CONTRIBUTING.fr.md) |
