# P03 R1 dans le navigateur

L’entrée GitHub Pages est `web/`. L’adaptateur charge Pyodide **0.27.7**
depuis jsDelivr et vérifie les empreintes SHA-256 des cinq fichiers
du runtime. Sans cet accès réseau initial, la page explique l’échec
de chargement. Aucune installation locale n’est nécessaire.

Le Worker exécute le contrat Python et le moteur d’effectifs natifs.
Le JavaScript affiche les données du moteur. Le programme et les
assertions sont sauvegardés dans le navigateur. L’export Python
contient aussi la justification sous forme de commentaires. Socrate
est un ensemble de questions locales, sans connexion Albert.

## Frontière du navigateur

Le document principal remet les fichiers vérifiés à un iframe
`sandbox="allow-scripts"` d’origine opaque. Un Worker Blob hérite de
sa politique CSP. Les requêtes HTTP et HTTPS du Worker sont refusées.
Le Worker ne possède ni DOM, ni stockage de la page, ni jeton
d’authentification. Un MessageChannel remet uniquement le programme,
les assertions et le corpus. Aucun corrigé privé, secret ni donnée
personnelle ne doit être fourni à l’atelier.

L’exécution est limitée à environ 2,5 secondes après
initialisation. Le Worker est recréé à chaque exécution et détruit
à l’expiration. La taille de réponse est plafonnée à 32 Kio
et les sorties ordinaires sont ignorées. Le navigateur n’impose pas
une limite mémoire stricte à un Worker. Python peut utiliser son pont
JavaScript dans le Worker et produire un faux rapport. Les résultats
sont des observations pédagogiques et ne constituent ni une preuve
inviolable ni une note. Cette frontière ne remplace pas la recette
de sécurité du pilote natif.

## Droits et graphisme

La version web utilise le CSS précédemment publié et conserve la
progression briefing, cours, Lab, Studio et transfert, le rail
d’étapes et les trois thèmes. Le portrait, le CSS exact du kit, les
maquettes, le prototype et les corrigés R1 restent privés. La fidélité
pixel à la référence R1 complète ne peut pas être attestée pour cet
export public. Le pilote natif continue à employer les références
intactes.

## Recette

`tools/check_p03_web.py` couvre les sept scénarios demandés, les
assertions, la reprise après timeout, les modes d’affichage, la
sauvegarde, l’export et une sonde des restrictions du Worker.
Pour rejouer contre GitHub Pages, fournir au script `P03_WEB_URL`
avec l’URL HTTPS de `web/`.

GitHub a refusé la création de Pages via l’intégration
(`403 Resource not accessible by integration`). Si le site reste
désactivé, l’administrateur du dépôt peut sélectionner
`pilote-p03-r1`, dossier `/ (root)`, dans les paramètres Pages.
