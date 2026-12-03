# 002 — Cœur pur, coque fine

**Statut** : acceptée, appliquée depuis la version 0.1.0
**Date** : 2026-12-01

## Contexte

Les règles critiques (lecture seule, reprise correcte, jamais deux processus) doivent être
vérifiées par des tests fiables. Un code qui mélange calcul et effets (lire un fichier,
lancer un processus) ne se teste qu'avec une vraie machine : lent, fragile, incomplet.

## Décision

- `core/` **calcule** : il reçoit des valeurs et renvoie des valeurs figées. Aucun accès au disque, aux processus ni au réseau.
- `shell/` **agit** : il lit, indexe, lance, donne le focus. Il est le plus mince possible et ne prend aucune décision.

Exemple : `resume.plan(session, configuration, terminal, ouvertes)` décide (cœur) ; `launcher.run(lancement)` exécute (coque).
Toute la règle R4 se teste sur la première fonction, sans rien lancer.

## Conséquences

- Chaque formule de la spécification correspond à une fonction du cœur et à son test de propriétés.
- Un test vérifie que `core/` n'importe aucun module d'effet. La règle ne repose donc pas sur la discipline.
- La coque est testée par quelques tests d'intégration (vraie arborescence temporaire, faux `claude`).
- Contrepartie : il faut transmettre explicitement à la fonction ce que la coque a lu (les sessions ouvertes, les terminaux installés). C'est voulu : les entrées d'une décision sont visibles.
