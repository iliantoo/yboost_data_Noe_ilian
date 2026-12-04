# Qui va gagner la Coupe du monde 2030 ?

Projet Ynov B2 – Noé Leone & Ilian …

## Objectif
Prédire si une équipe nationale gagne son match, puis simuler la Coupe du monde 2030.

## Données
Résultats des matchs internationaux depuis 1872 :
https://github.com/martj42/international_results (licence CC0)

## Installation et lancement
```bash
pip install -r requirements.txt
python src/download.py   # télécharge les données dans data/raw/
python src/clean.py      # nettoie et crée data/processed/matches.csv
```
