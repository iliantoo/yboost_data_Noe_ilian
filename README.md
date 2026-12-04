# Qui va gagner la Coupe du monde 2030 ?

Projet Ynov B2 – Noé Leone & Ilian …

## Objectif
Prédire si une équipe nationale gagne son match, puis simuler la Coupe du monde 2030.

## Données
Résultats des matchs internationaux depuis 1872 :
https://github.com/martj42/international_results (licence CC0)

### Version des données
Les données brutes sont figées au 04/12/2026 dans `data/raw/` et versionnées dans git.
La source est mise à jour en continu, y compris pour des matchs anciens : on garde donc
une version fixe pour que les résultats soient identiques pour tout le monde.
`python src/download.py` permet de retélécharger la dernière version, mais les résultats
du projet peuvent alors changer.

## Installation et lancement
```bash
pip install -r requirements.txt
python src/download.py   # télécharge les données dans data/raw/
python src/clean.py      # nettoie et crée data/processed/matches.csv
```


TEST JIRA 