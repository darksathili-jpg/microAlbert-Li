# Démonstration web MicroAlbert-Li

P03 et T04 permettent de lire une activité, modifier et exporter un
brouillon et utiliser les questions Socrate hors ligne.

Pour calculer un résultat, extraire les sources et lancer depuis la
racine, avec Python 3.10 ou supérieur :

```bash
python -m microalbert.studio P03 P03.py P03.json
python -m microalbert.studio T04 T04.py T04.json
```

N’exécuter dans ce processus que son propre code et travailler dans
un environnement sans clé Albert. Importer le JSON dans l’atelier
correspondant. Le brouillon doit correspondre au fichier exécuté.

La page peut être servie par un serveur statique HTTP local.
GitHub Pages ne lance aucun calcul Python ni appel vers Albert. Le
connecteur Albert s’exécute séparément et nécessite une autorisation
institutionnelle et une clé pour le mode réel. Le mode `--simulation`
est identifié comme tel dans son rapport.

L’illustration de MicroAlbert reste dans le dépôt de production local.
