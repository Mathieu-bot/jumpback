# Contribuer

[English](CONTRIBUTING.md) · **Français**

## La règle du projet : la spécification d'abord

Un comportement nouveau ou modifié entre **d'abord** dans [docs/spec.md](docs/spec.md), puis dans les tests, puis dans le code.
Une PR qui change un comportement sans toucher la spécification sera renvoyée vers elle.

**On peut contribuer sans écrire de code :**
- contester un choix (A1 à A19) dans une issue ;
- tester l'application sur sa distribution, son bureau et son terminal, puis compléter la matrice de compatibilité du README ;
- signaler une version de Claude Code dont le format a changé ([docs/claude-code-format.fr.md](docs/claude-code-format.fr.md)) ;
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

## Publier une version

1. Dans une pull request, mettez la nouvelle `version` dans `pyproject.toml`, puis fusionnez-la.
2. Étiquetez main avec cette version et poussez l'étiquette : `git tag vX.Y.Z && git push origin vX.Y.Z`.
3. Le [workflow de publication](.github/workflows/release.yml) fait le reste : il construit `jumpback.deb` ([packaging/build-deb.sh](packaging/build-deb.sh)), l'installe et le lance sur Debian 12, Ubuntu 22.04 et Ubuntu 24.04, puis publie la version avec le .deb en pièce jointe.
   - Les notes commencent par la section d'installation de [packaging/release-notes.md](packaging/release-notes.md), suivie de la liste des pull requests fusionnées.
   - Pour mettre en avant les nouveautés, modifiez la version sur GitHub ensuite.

Le bouton de téléchargement du site pointe toujours vers la dernière version : il n'y a jamais besoin de le changer. Le site est dans [site/](site/) et est déployé par [pages.yml](.github/workflows/pages.yml) à chaque changement sur main.

Les versions des dépendances Python utilisées par le CI et embarquées dans le .deb sont fixées à un seul endroit : [packaging/requirements.txt](packaging/requirements.txt).

Pour essayer le paquet en local : `sh packaging/build-deb.sh`, puis `sudo apt install ./dist/jumpback.deb`.
