# Mesures

Les cibles viennent de la [spécification, section 8](spec.md#8-mesures-de-réussite).
Les mesures de vitesse ne valent que pour la machine indiquée.

**Machine** : portable de 2014, Intel i5-4200U (2 cœurs, 4 fils), 8 Go, SSD, Debian 12, XFCE sous X11, WebKitGTK 2.50.
**Historique** : 71 fichiers de session, 4 comptes, 67 sessions après regroupement, le plus gros fichier fait 53 Mo.

| Mesure | Cible | Mesuré | |
|---|---|---|---|
| Premier lancement (index construit) | ≤ 30 s pour 1 000 sessions | 5,1 s pour 71 fichiers | ✅ |
| Lancements suivants (index à jour) | ≤ 2 s | 1 ms pour vérifier l'index | ✅ |
| Recherche dans tout l'historique | — | 7 ms | |
| Ouvrir la plus grosse session (53 Mo) | ≤ 1 s pour 5 000 messages | 0,27 s côté Python, puis 150 messages affichés à la fois | ✅ |
| Mémoire, fenêtre ouverte, sessions listées | ≤ 300 Mo PSS | 271 Mo | ✅ |
| Mémoire, session de 1 675 messages ouverte | ≤ 300 Mo PSS | 355 Mo | ❌ |
| Ports ouverts | 0 | 0 | ✅ |
| De l'ouverture à la session reprise, au clavier | ≤ 5 s | pas encore chronométré | ❓ |

## Où part la mémoire

Pour une très longue session ouverte : Python ~160 Mo, `WebKitWebProcess` ~165 Mo, `WebKitNetworkProcess` ~32 Mo.

- **WebKit** n'affiche que 150 messages, puis les suivants quand on approche de la fin. Les messages hors de l'écran ne sont pas mis en page (`content-visibility`).
  Sans cela, la même session coûtait 560 Mo.
- **Python** garde la session ouverte en mémoire pour ouvrir un appel d'outil sans relire le fichier.
  Le corps des appels d'outils n'est envoyé à la fenêtre que lorsqu'on en ouvre un.
  Rendre la mémoire au système après la lecture n'a fait gagner que 8 Mo. La piste suivante serait de relire le fichier à la demande au lieu de le garder.

## Refaire les mesures

Mémoire : additionner la ligne `Pss:` de `/proc/<pid>/smaps_rollup` pour le processus Python et ses descendants `WebKit*`.
Ports : `ss -ltnp` pendant que la fenêtre est ouverte.
