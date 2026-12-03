# 004 — Distribuer un paquet .deb

**Statut** : acceptée, appliquée depuis la version 0.1.1
**Date** : 2026-12-03

## Contexte

Installer depuis les sources demande cinq commandes (paquets système, clone, environnement virtuel, `pip`, entrée de menu).
Beaucoup de personnes abandonnent avant d'avoir vu l'application.
Le critère 5 de la [décision 001](001-application-desktop-sans-port.md) demande une installation en une commande.

## Options

| Option | Pour | Contre |
|---|---|---|
| **A. Paquet .deb sur les versions GitHub** | un fichier, `apt` installe GTK et WebKit ; Debian, Ubuntu, Mint, Pop!_OS | une famille de distributions seulement |
| B. Flatpak (Flathub) | toutes les distributions | le bac à sable empêche de lire `~/.claude` et de lancer le terminal de l'utilisateur sans larges dérogations (`flatpak-spawn --host`) ; WebKit embarqué |
| C. AppImage | un fichier pour toutes les distributions | embarquer WebKitGTK : plusieurs centaines de Mo, fragile d'une distribution à l'autre |
| D. Script `curl … \| sh` | une commande | exécuter un script téléchargé contredit les promesses de sécurité |
| E. Archive `.pyz` unique | un fichier | l'interface et pywebview lisent leurs fichiers sur le disque, ce qui casse dans une archive |

## Décision

**A. Un paquet .deb**, construit et publié par l'intégration continue à chaque étiquette `v*`.

- Les dépendances Python sont **embarquées** dans `/usr/lib/jumpback`, aux versions de [packaging/requirements.txt](../../packaging/requirements.txt), les mêmes que les tests. Le `python3-webview` de Debian est trop ancien (3.x, il faut 5 ou plus).
- Le paquet ne dépend que du système : `python3 (>= 3.10)`, `python3-gi`, `gir1.2-gtk-3.0`, `gir1.2-webkit2-4.1`.
- `/usr/bin/jumpback` lance Python en mode isolé (`-I`) : rien n'est importé depuis le dossier où on le lance, et `PYTHONPATH` n'est pas posé, car les terminaux ouverts par l'application héritent de son environnement.
- Python 3.10 suffit, pour couvrir Ubuntu 22.04 et Linux Mint 21.

## Conséquences

- Chaque version est installée puis démarrée automatiquement sur Debian 12, Ubuntu 22.04 et Ubuntu 24.04 ([release.yml](../../.github/workflows/release.yml)).
- Le lien `releases/latest/download/jumpback.deb` reste stable : le site et le README n'ont jamais à changer. Une version marquée « pre-release » n'est jamais « latest » : le workflow publie donc des versions normales.
- Les autres distributions installent depuis les sources ; un paquet AUR ou RPM viendra si des utilisateurs le demandent.
- La procédure de publication est dans [CONTRIBUTING.md](../../CONTRIBUTING.md#publishing-a-release).
