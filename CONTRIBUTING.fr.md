# Contribuer

[English](CONTRIBUTING.md) · **Français**

## La règle du projet : la spécification d'abord

Un comportement nouveau ou modifié entre **d'abord** dans [docs/spec.md](docs/spec.md), puis dans les tests, puis dans le code.
Une PR qui change un comportement sans toucher la spécification sera renvoyée vers elle.

**On peut contribuer sans écrire de code :**
- contester un choix (A1 à A19) dans une issue ;
- tester l'application sur sa distribution, son bureau et son terminal, puis compléter la matrice de compatibilité du README ;
- signaler une version de Claude Code dont le format a changé ([docs/claude-code-format.md](docs/claude-code-format.md)) ;
- trouver une règle dont le test ne vérifie pas ce que dit la règle.

## Ce qu'on attend du code

Un code propre, c'est un code qu'une autre personne, ou une IA, peut **comprendre, modifier et tester sans crainte**.
Chaque principe ci-dessous se justifie par ce qu'il coûte de changer le code plus tard.

| Principe | Chez nous |
|---|---|
| **Nommer** | En anglais, des noms qui disent le sens : `sessions_seen_by(config)`, pas `get_data()`. Une fonction du cœur porte le nom de la règle qu'elle implémente quand c'est possible. |
| **Découper** | Une fonction = une étape : lire une ligne, construire une session, construire l'arbre, préparer une reprise. |
| **Maîtriser les effets de bord** | `core/` calcule, `shell/` agit ([décision 002](docs/decisions/002-coeur-pur-coque-fine.md)). `core/` n'importe aucun module d'effet, et un test le vérifie. |
| **Préférer l'immuable** | `@dataclass(frozen=True)`, des tuples. L'interface affiche des valeurs, elle ne les modifie pas. |
| **Traiter les erreurs** | Aux frontières. Le cœur renvoie `Unreadable`, `Ignored` ou `Refusal(reason)` plutôt qu'une exception. Aucune erreur avalée en silence. |
| **Éviter la duplication** | Une seule table des terminaux, un seul lecteur de ligne, un seul endroit qui lance un processus. |
| **Tester d'abord** | Avant de modifier ou de nettoyer du code, on le protège par des tests. Une règle critique a toujours sa variante boguée. |

## Vérifier avant d'ouvrir une PR

```sh
make check    # tests, propriétés, contrôles statiques (imports du cœur, API HTML interdites, URL externes)
```
