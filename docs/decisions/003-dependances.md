# 003 — Trois dépendances, pas plus

**Statut** : proposée
**Date** : 2026-12-03

## Contexte

Chaque dépendance est du code qu'on n'a pas relu et qui lit des sessions contenant des secrets.
Mais réécrire un analyseur Markdown ou un colorateur de code serait plus risqué que de les emprunter.

## Décision

| Dépendance | Pour | Pourquoi pas à la main |
|---|---|---|
| `pywebview` | la fenêtre et le pont natif ([ADR-001](001-application-desktop-sans-port.md)) | c'est l'option choisie |
| `markdown-it-py` | Markdown → jetons, transformés en arbre de nœuds sur liste blanche (R3) | CommonMark est subtil ; un analyseur maison laisserait passer des cas |
| `Pygments` | code → jetons colorés (C14) | des centaines de langages |

Plus, côté système : WebKitGTK 4.1 et PyGObject (`python3-gi`), présents sur les bureaux GTK courants.
Pour les tests seulement : `pytest` et `hypothesis`.

## Conséquences

- Les trois sont en Python pur : aucune compilation à l'installation.
- Aucune ne reçoit de HTML : `markdown-it-py` est réglé sans HTML brut (`html=False`), et nous produisons les nœuds.
- Toute nouvelle dépendance passe par une décision ici.
