"""
clustering.py
--------------
Groups countries by their malaria control pattern using K-means, on
features derived in metrics.compute_resurgence(): how low incidence got
at its best point, and how much it has rebounded since.

This groups countries into a shape like: sustained low incidence, sharp
elimination followed by resurgence, never brought under control, and
recently emerging risk. It is conceptually related to the growth
trajectory clustering used in the EV transition dashboard (level plus a
second derived dimension), but the second dimension here is resurgence
from a historic extreme, not growth rate over a fixed window, so the
features and the story they tell are different.
"""

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler


def select_k(features_scaled: np.ndarray, k_range: range = range(2, 7)) -> tuple[int, dict]:
    scores = {}
    for k in k_range:
        if k >= len(features_scaled):
            continue
        model = KMeans(n_clusters=k, random_state=42, n_init=10)
        labels = model.fit_predict(features_scaled)
        scores[k] = silhouette_score(features_scaled, labels)

    if not scores:
        raise ValueError("Could not evaluate any k value: too few observations.")

    best_k = max(scores, key=scores.get)
    return best_k, scores


def run_resurgence_clustering(
    resurgence_df: pd.DataFrame,
    k: int | None = None,
) -> tuple[pd.DataFrame, dict]:
    """
    Clusters countries on [log(historic_low_value + 0.01), resurgence_ratio],
    both standardized.

    Expects resurgence_df as produced by metrics.compute_resurgence().
    """
    df = resurgence_df.copy()
    valid_mask = df["historic_low_value"].notna() & df["resurgence_ratio"].notna()
    subset = df.loc[valid_mask]

    if len(subset) < 10:
        raise ValueError("Not enough countries for clustering (minimum 10).")

    features = np.column_stack([
        np.log(subset["historic_low_value"].values + 0.01),
        subset["resurgence_ratio"].values,
    ])
    scaler = StandardScaler()
    features_scaled = scaler.fit_transform(features)

    silhouette_scores = None
    if k is None:
        k, silhouette_scores = select_k(features_scaled)

    model = KMeans(n_clusters=k, random_state=42, n_init=10)
    cluster_labels = model.fit_predict(features_scaled)

    df["cluster"] = np.nan
    df.loc[valid_mask, "cluster"] = cluster_labels

    label_map = _interpret_clusters(subset, cluster_labels)
    df["cluster_label"] = df["cluster"].map(label_map)

    metadata = {
        "k": k,
        "silhouette_scores": silhouette_scores,
        "label_map": label_map,
    }
    return df, metadata


def _interpret_clusters(subset: pd.DataFrame, cluster_labels: np.ndarray) -> dict:
    """
    Same median-threshold labeling convention used elsewhere in this
    portfolio. Same known limitation: with k > 2, two clusters can share
    a label. Check per-cluster composition in that case.
    """
    median_low = subset["historic_low_value"].median()
    median_resurgence = subset["resurgence_ratio"].median()

    label_map = {}
    for cluster_id in np.unique(cluster_labels):
        mask = cluster_labels == cluster_id
        cluster_low = subset.loc[mask, "historic_low_value"].median()
        cluster_resurgence = subset.loc[mask, "resurgence_ratio"].median()

        low_tag = "Never got very low" if cluster_low > median_low else "Reached a low point"
        resurgence_tag = "strong resurgence" if cluster_resurgence > median_resurgence else "limited resurgence"
        label_map[float(cluster_id)] = f"{low_tag}, {resurgence_tag}"

    return label_map
