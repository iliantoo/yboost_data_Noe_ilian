"""
Nettoyage des résultats de matchs internationaux.

Entrée  : data/raw/results.csv et data/raw/former_names.csv (créés par src/download.py)
Sortie  : data/processed/matches.csv

Lancement (depuis la racine du projet) :
    python src/clean.py
"""

import os

import pandas as pd

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
RAW_DIR = "data/raw"
PROCESSED_DIR = "data/processed"
OUTPUT_FILE = os.path.join(PROCESSED_DIR, "matches.csv")

# Date limite FIXE : la source GitHub est mise à jour régulièrement.
# Sans cette limite, relancer le projet dans un mois donnerait d'autres données,
# donc d'autres résultats. Avec elle, tout le monde travaille sur les mêmes matchs.
CUTOFF_DATE = "2026-10-06"


# ---------------------------------------------------------------------------
# 1. Chargement
# ---------------------------------------------------------------------------
def load_raw_data():
    """Lit les deux fichiers bruts dont on a besoin pour le nettoyage."""
    results = pd.read_csv(os.path.join(RAW_DIR, "results.csv"))
    former_names = pd.read_csv(os.path.join(RAW_DIR, "former_names.csv"))
    return results, former_names


# ---------------------------------------------------------------------------
# 2. Dates : conversion, tri, date limite
# ---------------------------------------------------------------------------
def prepare_dates(results):
    """Convertit les dates et trie les matchs du plus ancien au plus récent.

    Pourquoi trier ? Plus tard, les variables d'un match (forme récente, etc.)
    ne devront utiliser que les matchs STRICTEMENT antérieurs : il faut donc
    que les lignes soient dans l'ordre chronologique.
    """
    results = results.copy()
    # Texte "1872-11-30" -> vraie date, pour pouvoir comparer et trier
    results["date"] = pd.to_datetime(results["date"])
    # kind="stable" : deux matchs du même jour gardent leur ordre d'origine,
    # donc le tri donne toujours le même résultat (reproductibilité)
    results = results.sort_values("date", kind="stable").reset_index(drop=True)
    return results


def apply_cutoff(results):
    """Garde uniquement les matchs joués jusqu'à CUTOFF_DATE (incluse)."""
    cutoff = pd.to_datetime(CUTOFF_DATE)
    kept = results[results["date"] <= cutoff].reset_index(drop=True)
    print(f"Date limite {CUTOFF_DATE} : {len(results) - len(kept)} match(s) retiré(s)")
    return kept


# ---------------------------------------------------------------------------
# 3. Contrôles de cohérence
# ---------------------------------------------------------------------------
def replace_former_names(results, former_names):
    """Remplace un ancien nom de pays par son nom actuel, s'il en reste.

    Aujourd'hui la source utilise déjà les noms actuels : cette fonction ne
    remplace rien (0 ligne). On la garde comme filet de sécurité : si la
    source changeait, une même équipe ne serait pas comptée sous deux noms.
    On ne remplace que pendant la période où l'ancien nom était utilisé.
    """
    results = results.copy()
    total_replaced = 0

    for _, row in former_names.iterrows():
        start = pd.to_datetime(row["start_date"])
        end = pd.to_datetime(row["end_date"])
        in_period = (results["date"] >= start) & (results["date"] <= end)

        for column in ["home_team", "away_team"]:
            mask = in_period & (results[column] == row["former"])
            total_replaced += mask.sum()
            results.loc[mask, column] = row["current"]

    print(f"Anciens noms remplacés par le nom actuel : {total_replaced}")
    return results


def check_consistency(results, former_names):
    """Affiche un rapport de contrôle et renvoie le nombre de problèmes bloquants.

    Bloquant = la ligne n'a pas de sens (score manquant, score négatif,
    équipe contre elle-même). On préfère arrêter le script plutôt que de
    produire un fichier faux qu'on utiliserait ensuite sans s'en rendre compte.
    """
    print("\n========== RAPPORT DE CONTRÔLE ==========")
    print(f"Nombre de matchs : {len(results)}")
    print(f"Période : {results['date'].min().date()} -> {results['date'].max().date()}")

    problems = 0

    # a) Doublons exacts (toutes les colonnes identiques)
    n_exact = results.duplicated().sum()
    print(f"\n[a] Doublons exacts : {n_exact}")

    # Même date + mêmes équipes mais scores différents : ce n'est pas forcément
    # une erreur (deux matchs le même jour, ça a existé). On l'affiche sans le
    # supprimer, pour pouvoir l'expliquer.
    same_match = results.duplicated(["date", "home_team", "away_team"], keep=False)
    n_same = same_match.sum()
    print(f"    Lignes avec même date et mêmes équipes : {n_same}")
    if n_same > 0:
        print(results.loc[same_match, ["date", "home_team", "away_team",
                                       "home_score", "away_score", "tournament"]]
              .to_string(index=False))

    # b) Valeurs manquantes, colonne par colonne
    missing = results.isna().sum()
    print(f"\n[b] Valeurs manquantes : {missing.sum()}")
    if missing.sum() > 0:
        print(missing[missing > 0].to_string())
    # Un score manquant est bloquant (impossible de savoir qui a gagné).
    # Une ville manquante ne l'est pas.
    problems += results[["home_score", "away_score"]].isna().any(axis=1).sum()

    # c) Scores négatifs (impossible au football)
    negative = (results["home_score"] < 0) | (results["away_score"] < 0)
    print(f"\n[c] Scores négatifs : {negative.sum()}")
    problems += negative.sum()

    # d) Équipe qui joue contre elle-même
    same_team = results["home_team"] == results["away_team"]
    print(f"\n[d] Équipe contre elle-même : {same_team.sum()}")
    problems += same_team.sum()

    # e) Plus aucun ancien nom de pays (vérifié APRÈS replace_former_names)
    teams = set(results["home_team"]) | set(results["away_team"])
    old_names_left = sorted(teams & set(former_names["former"]))
    print(f"\n[e] Anciens noms de pays encore présents : {len(old_names_left)}")
    if old_names_left:
        # Pas bloquant : un ancien nom peut apparaître hors de sa période
        # officielle. On l'affiche pour décider à la main.
        print("    " + ", ".join(old_names_left))

    print(f"\nProblèmes bloquants : {problems}")
    print("=========================================\n")
    return problems


def remove_exact_duplicates(results):
    """Supprime les lignes strictement identiques (un même match compté deux fois)."""
    before = len(results)
    results = results.drop_duplicates().reset_index(drop=True)
    print(f"Doublons exacts supprimés : {before - len(results)}")
    return results


# ---------------------------------------------------------------------------
# 4. Colonnes utiles pour la suite
# ---------------------------------------------------------------------------
def add_columns(results):
    """Ajoute des colonnes simples, calculées uniquement à partir du match lui-même.

    Aucune de ces colonnes n'utilise d'autres matchs : pas de risque de fuite
    de données ici. (Les variables basées sur l'historique viendront dans
    src/features.py.)
    """
    results = results.copy()

    # Année : pratique pour grouper par époque / décennie
    results["year"] = results["date"].dt.year

    # Résultat du point de vue de l'équipe à domicile.
    # Le score est celui à la fin du match (prolongation comprise) ;
    # une séance de tirs au but reste donc un nul "D".
    results["result"] = "D"
    results.loc[results["home_score"] > results["away_score"], "result"] = "H"
    results.loc[results["home_score"] < results["away_score"], "result"] = "A"

    # Les matchs amicaux sont souvent joués avec moins d'enjeu
    results["is_friendly"] = results["tournament"] == "Friendly"

    # Phase finale uniquement (les qualifications ont un autre nom de tournoi)
    results["is_world_cup"] = results["tournament"] == "FIFA World Cup"

    return results


# ---------------------------------------------------------------------------
# 5. Sauvegarde
# ---------------------------------------------------------------------------
def save(results):
    """Écrit le fichier nettoyé (crée le dossier s'il n'existe pas)."""
    os.makedirs(PROCESSED_DIR, exist_ok=True)
    results.to_csv(OUTPUT_FILE, index=False)
    print(f"Fichier sauvegardé : {OUTPUT_FILE} ({len(results)} lignes)")


def main():
    results, former_names = load_raw_data()
    print(f"Lignes lues dans results.csv : {len(results)}")

    results = prepare_dates(results)
    results = apply_cutoff(results)
    results = replace_former_names(results, former_names)

    problems = check_consistency(results, former_names)
    if problems > 0:
        raise ValueError(f"{problems} problème(s) bloquant(s) : voir le rapport ci-dessus.")

    results = remove_exact_duplicates(results)
    results = add_columns(results)

    # Petit résumé de la cible pour vérifier que les colonnes ont du sens
    print("\nRépartition des résultats (H domicile / D nul / A extérieur) :")
    print(results["result"].value_counts(normalize=True).round(3).to_string())
    print(f"Matchs amicaux : {results['is_friendly'].sum()}")
    print(f"Matchs de phase finale de Coupe du monde : {results['is_world_cup'].sum()}\n")

    save(results)


if __name__ == "__main__":
    main()
