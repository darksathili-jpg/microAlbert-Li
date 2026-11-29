# Pilote P03 avec la référence R1

Le serveur déploie uniquement P03 sur loopback. Il adapte la composition
du prototype R1 à la volée et vérifie l’empreinte du manifeste et de
chaque fichier. Le kit demeure dans son dossier privé. Les fichiers de
conception et leur code JavaScript de démonstration restent intacts.
L’application ne lit ni ne sert les corrigés. Les visualisations
utilisent les effectifs retournés par le programme Python isolé.

## Lancer sur un poste Linux

Requis : Python 3.10+, Docker **rootless** et le kit R1 original
décompressé à part. Fixer l’image approuvée du poste par son identifiant
local exact. Le serveur ne télécharge aucune image à l’exécution.

```bash
docker pull python:3.12-alpine
P03_IMAGE="$(docker image inspect python:3.12-alpine --format '{{.Id}}')"
python -m microalbert.p03_server /chemin/vers/le/kit-r1 --image "$P03_IMAGE"
```

Ouvrir l’adresse indiquée sur le poste qui exécute le serveur. Le serveur
refuse les autres origines pour les calculs et ne lance jamais les
programmes dans le processus HTTP. Une seule exécution isolée en parallèle.
La sortie du programme est une observation pédagogique, sans garantie
d’authenticité contre un programme qui cherche à falsifier son résultat.
Ne pas exposer ce serveur expérimental sur Internet.

Socrate sélectionne une question locale à partir de l’identifiant du
résultat réel et des interventions déjà affichées. Son mode Albert
est simulé dans cette version. La correction pédagogique reste humaine.
La fiche R1 complète est disponible dans le cours et le transfert
calcule les maxima ex æquo avec le même programme.

## Diagnostic et preuves

```bash
P03_IMAGE="$P03_IMAGE" python -m unittest discover -s tests/p03 -v
P03_IMAGE="$P03_IMAGE" P03_REFERENCE=/chemin/vers/le/kit-r1 \
  P03_CAPTURES=/tmp/p03-captures PYTHONPATH=. python tools/check_p03_r1.py
```

| Critère | État et limite |
|---|---|
| Intégrité R1 | Manifest et fichiers vérifiés. L’approbation du manifeste reste externe. |
| Parcours technique P03 | Échec Python, indice simulé, correction et tests, Lab calculé, transfert et sauvegarde de justification vérifiés sous Chromium. |
| Consommation des effectifs | Deux implémentations valides et une mutation qui conserve la somme, mais change la distribution. Le contrôle échoue sur un vrai défaut de comptage. |
| Isolation locale | Docker rootless, UID distinct, conteneur sans montage ni réseau, racine en lecture seule et limites. Les sondes de base, le timeout et la taille de sortie sont testés. La recette adversariale complète des descendants, quotas et nettoyage sur le poste cible reste ouverte. |
| Design | 75 combinaisons largeur, thème et vue sans dépassement horizontal. Comparaison du bandeau stable limitée à 1440 px. La revue complète des zones stables, le zoom et les contrastes AA restent ouverts. |
| Albert | Simulé, secours local et fin de boucle. Aucun essai avec une clé autorisée ni validation institutionnelle. |
| Classe et ARM | La session x86_64 ne vaut ni recette Pi ni observation des élèves. |
| Livraison web intégrée | Requiert un hébergement privé et authentifié du serveur isolé et l’autorisation des ressources R1. Une page statique ne peut pas faire tourner l’isolateur. |
