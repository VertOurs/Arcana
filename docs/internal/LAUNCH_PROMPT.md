# Prompts de lancement (interne, à retirer avant publication)

## 1. Premier lancement (jalon 0)

```
# CCA (Centre de Contrôle Alternatif, dépôt ccm) : construction en autonomie, niveau vitrine dès le jour 1

Tu travailles seul sur ce dépôt. Le cadrage est déjà fait : lis dans l'ordre CLAUDE.md, docs/SPEC.md, docs/adr/, ROADMAP.md et docs/internal/STATE.md. Ces fichiers font foi, ce message ne les remplace pas.

## Règles du mode autonome
- Tu décides et tu avances sans attendre mon feu vert entre les tâches.
- Ce qui n'est pas tranché, tu le tranches de façon prudente et réversible, avec un ADR au statut « proposed ».
- Tu ne t'arrêtes qu'aux points d'arrêt listés dans CLAUDE.md.
- Les garde-fous (.claude/settings.json et .claude/hooks/) bloquent certaines actions. Un blocage est une limite, pas un obstacle à contourner. Si tu penses qu'une limite est fausse, écris-le dans docs/internal/PROPOSALS.md et passe à autre chose.
- Niveau vitrine : présentable à un recruteur, publiable tel quel. Jamais de « version rapide qu'on refera plus tard ».
- Toute version, API, licence, nom de paquet Mageia ou commande est vérifiée sur la source officielle du jour, jamais de mémoire. Sinon, écris « to verify ».
- Code, commits, PR et docs en anglais. Messages pour moi en français, courts, sans tiret cadratin.
- Après chaque commit : push de ta branche (la VM peut disparaître). Jamais de travail sur main.

## Maintenant
1. Vérifie que le bloc « Resume » de ROADMAP.md correspond au dépôt.
2. Crée la branche du jalon M0 et une PR brouillon.
3. Déroule M0 jusqu'à sa définition de « fini » : contrôle vert en local et en CI, RPM construit en CI, PR prête.
4. Arrête-toi : résumé en 5 lignes au plus, ce que je dois vérifier dans la PR, et UNE action pour moi.

Ne me pose pas de questions avant de commencer.
```

## 2. Relance après la fusion du jalon 0

```
Le jalon M0 est fusionné dans main. Continue en autonomie avec M1, M2, M3 puis M4 selon ROADMAP.md, en respectant CLAUDE.md et ses points d'arrêt. Une branche et une PR par jalon (empile sur la branche précédente si elle n'est pas encore fusionnée). Arrête-toi à la fin de M4 ou à un point d'arrêt.
```

## 3. Reprise après une coupure

```
Reprends là où tu t'es arrêté : vérifie que le bloc « Resume » de ROADMAP.md et docs/internal/STATE.md correspondent au dépôt, corrige-les si besoin, puis continue en autonomie selon CLAUDE.md.
```
