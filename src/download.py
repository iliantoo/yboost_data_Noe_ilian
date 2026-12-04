import os
import pandas as pd

# 1. Configuration des URLs et du dossier de destination
BASE_URL = "https://raw.githubusercontent.com/martj42/international_results/master/"
DATA_DIR = "data/raw"
FILES = ["results.csv", "shootouts.csv", "former_names.csv", "goalscorers.csv"]

os.makedirs(DATA_DIR, exist_ok=True)


def fetch_international_results():
    datasets = {}

    for filename in FILES:
        url = BASE_URL + filename
        local_path = os.path.join(DATA_DIR, filename)

        print(f"Téléchargement de {filename}...")
        df = pd.read_csv(url)

        # Sauvegarde locale pour éviter de retélécharger à chaque exécution
        df.to_csv(local_path, index=False)
        datasets[filename.replace(".csv", "")] = df
        print(f" -> {len(df):,} lignes sauvegardées dans {local_path}")

    return datasets


if __name__ == "__main__":
    fetch_international_results()