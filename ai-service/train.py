import os
import math
import pickle
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix

# Try importing the official LightFM package.
# If not installed (e.g., on Windows systems lacking Microsoft Visual C++),
# PurePythonWARPModel from recommend.py is used.
try:
    from lightfm import LightFM
    HAS_OFFICIAL_LIGHTFM = True
except ImportError:
    HAS_OFFICIAL_LIGHTFM = False

from recommend import PurePythonWARPModel


def find_dataset_dir():
    """Locate dataset folder inside project."""
    candidates = [
        Path(__file__).resolve().parent / "dataset",
        Path(__file__).resolve().parent.parent / "data" / "raw"
    ]
    for p in candidates:
        if p.exists() and (p / "orders.csv").exists():
            return p
    raise FileNotFoundError("Could not find dataset folder containing orders.csv and order_products__prior.csv.")


def load_dataset(dataset_dir):
    """Load orders, order_products, and products CSV files."""
    print("=" * 60)
    print("Step 1: Loading Dataset")
    print("=" * 60)
    print(f"Reading CSVs from: {dataset_dir}")

    orders_path = dataset_dir / "orders.csv"
    prior_path = dataset_dir / "order_products__prior.csv"
    train_path = dataset_dir / "order_products__train.csv"
    products_path = dataset_dir / "products.csv"

    orders = pd.read_csv(orders_path)
    op_prior = pd.read_csv(prior_path)

    if train_path.exists():
        op_train = pd.read_csv(train_path)
        order_products = pd.concat([op_prior, op_train], ignore_index=True)
    else:
        order_products = op_prior

    products = pd.read_csv(products_path) if products_path.exists() else pd.DataFrame()
    return orders, order_products, products


def explore_data(orders, order_products, products):
    """Perform basic exploratory data analysis."""
    print("\n" + "=" * 60)
    print("Step 2: Basic Exploratory Data Analysis")
    print("=" * 60)
    num_orders = orders["order_id"].nunique()
    num_users = orders["user_id"].nunique()
    num_products = order_products["product_id"].nunique()
    total_records = len(order_products)

    avg_items_per_order = total_records / max(1, num_orders)
    reorder_ratio = order_products["reordered"].mean() if "reordered" in order_products.columns else 0.0
    matrix_sparsity = 100.0 * (1.0 - (total_records / max(1, (num_users * num_products))))

    print(f"Total Unique Users:        {num_users:,}")
    print(f"Total Unique Orders:       {num_orders:,}")
    print(f"Total Unique Products:     {num_products:,}")
    print(f"Total Interaction Records: {total_records:,}")
    print(f"Average Basket Size:       {avg_items_per_order:.2f} items")
    print(f"Overall Reorder Ratio:     {reorder_ratio * 100:.1f}%")
    print(f"Interaction Sparsity:      {matrix_sparsity:.2f}%")


def clean_and_prepare_interactions(orders, order_products):
    """Clean data and combine order history with user identifiers."""
    print("\n" + "=" * 60)
    print("Step 3 & 4: Cleaning Data & Creating User-Product Interactions")
    print("=" * 60)

    # Merge to attach user_id and order_number to each item purchase
    merged = order_products.merge(
        orders[["order_id", "user_id", "order_number"]],
        on="order_id",
        how="inner"
    )

    merged = merged.dropna(subset=["user_id", "product_id", "order_number"])
    merged["user_id"] = merged["user_id"].astype(int)
    merged["product_id"] = merged["product_id"].astype(int)
    merged["order_number"] = merged["order_number"].astype(int)

    print(f"Cleaned interaction records: {len(merged):,}")
    return merged


def split_time_based(df):
    """
    Time-based train/test split:
    For every user, their latest order (max order_number) forms the test set.
    All prior orders form the training set.
    """
    print("\n" + "=" * 60)
    print("Step 5: Time-Based Train / Test Split")
    print("=" * 60)

    max_orders = df.groupby("user_id")["order_number"].transform("max")
    is_latest_order = (df["order_number"] == max_orders) & (max_orders > 1)

    train_df = df[~is_latest_order].copy()
    test_df = df[is_latest_order].copy()

    print(f"Training interactions:   {len(train_df):,} rows ({train_df['user_id'].nunique():,} users)")
    print(f"Test/Validation items:   {len(test_df):,} rows ({test_df['user_id'].nunique():,} users)")
    return train_df, test_df


def build_interaction_matrices(train_df, test_df):
    """Map IDs to contiguous zero-indexed integers and build sparse matrices."""
    unique_users = sorted(train_df["user_id"].unique())
    unique_items = sorted(list(set(train_df["product_id"].unique()).union(test_df["product_id"].unique())))

    user_to_idx = {uid: idx for idx, uid in enumerate(unique_users)}
    idx_to_user = {idx: uid for uid, idx in user_to_idx.items()}
    item_to_idx = {iid: idx for idx, iid in enumerate(unique_items)}
    idx_to_item = {idx: iid for iid, idx in item_to_idx.items()}

    # Aggregate purchase counts
    train_agg = train_df.groupby(["user_id", "product_id"]).size().reset_index(name="weight")

    train_rows = [user_to_idx[uid] for uid in train_agg["user_id"]]
    train_cols = [item_to_idx[iid] for iid in train_agg["product_id"]]
    train_matrix = csr_matrix((train_agg["weight"].values, (train_rows, train_cols)),
                              shape=(len(unique_users), len(unique_items)), dtype=np.float32)

    # Build test interactions dictionary: user_idx -> set of item_indices
    test_positives = {}
    for _, row in test_df.iterrows():
        uid = row["user_id"]
        iid = row["product_id"]
        if uid in user_to_idx and iid in item_to_idx:
            u_idx = user_to_idx[uid]
            i_idx = item_to_idx[iid]
            test_positives.setdefault(u_idx, set()).add(i_idx)

    return train_matrix, test_positives, user_to_idx, idx_to_user, item_to_idx, idx_to_item


def evaluate_ranking(predict_fn, test_positives, num_items, k_list=(5, 10)):
    """Compute Precision@K, Recall@K, and NDCG@K across all test users."""
    metrics = {f"precision@{k}": [] for k in k_list}
    metrics.update({f"recall@{k}": [] for k in k_list})
    metrics.update({f"ndcg@{k}": [] for k in k_list})

    all_item_indices = np.arange(num_items)

    for user_idx, actual_positives in test_positives.items():
        if not actual_positives:
            continue

        scores = predict_fn(user_idx, all_item_indices)
        top_indices = np.argsort(-scores)

        for k in k_list:
            top_k = top_indices[:k]
            hits = len(set(top_k).intersection(actual_positives))

            # Precision@K
            precision = hits / float(k)
            metrics[f"precision@{k}"].append(precision)

            # Recall@K
            recall = hits / float(len(actual_positives))
            metrics[f"recall@{k}"].append(recall)

            # NDCG@K
            dcg = 0.0
            for rank_idx, item_id in enumerate(top_k):
                if item_id in actual_positives:
                    dcg += 1.0 / math.log2(rank_idx + 2)

            idcg = sum(1.0 / math.log2(r + 2) for r in range(min(k, len(actual_positives))))
            ndcg = (dcg / idcg) if idcg > 0 else 0.0
            metrics[f"ndcg@{k}"].append(ndcg)

    return {metric: float(np.mean(vals)) for metric, vals in metrics.items()}


def train_and_evaluate():
    """Execute complete 10-step ML lifecycle."""
    dataset_dir = find_dataset_dir()
    orders, order_products, products = load_dataset(dataset_dir)

    explore_data(orders, order_products, products)

    cleaned_df = clean_and_prepare_interactions(orders, order_products)
    train_df, test_df = split_time_based(cleaned_df)

    (train_matrix, test_positives,
     user_to_idx, idx_to_user,
     item_to_idx, idx_to_item) = build_interaction_matrices(train_df, test_df)

    num_users, num_items = train_matrix.shape

    # Step 6: Train LightFM Recommendation Model with WARP loss
    print("\n" + "=" * 60)
    print("Step 6: Training LightFM Model (WARP loss)")
    print("=" * 60)

    if HAS_OFFICIAL_LIGHTFM:
        print("Using official C-optimized LightFM library...")
        model = LightFM(loss="warp", no_components=32, learning_rate=0.05, random_state=42)
        model.fit(train_matrix, epochs=15, verbose=True)
        def predict_fn(u_idx, item_indices):
            return model.predict(u_idx, item_indices)
    else:
        print("Using Python WARP Matrix Factorization model...")
        model = PurePythonWARPModel(no_components=32, learning_rate=0.05, loss="warp", random_state=42)
        model.fit(train_matrix, epochs=15, verbose=True)
        def predict_fn(u_idx, item_indices):
            return model.predict(u_idx, item_indices)

    # Step 7: Evaluate Model (Precision@K, Recall@K, NDCG@K)
    print("\n" + "=" * 60)
    print("Step 7 & 8: Evaluating Model & Comparing with Popularity Baseline")
    print("=" * 60)

    model_metrics = evaluate_ranking(predict_fn, test_positives, num_items, k_list=(5, 10))

    # Compute Popularity Baseline: Rank items by overall purchase frequency
    item_counts = np.asarray(train_matrix.sum(axis=0)).flatten()
    def baseline_predict_fn(u_idx, item_indices):
        return item_counts[item_indices]

    baseline_metrics = evaluate_ranking(baseline_predict_fn, test_positives, num_items, k_list=(5, 10))

    # Display comparison table
    print("\n" + "-" * 55)
    print(f"{'Metric':<18} | {'Popularity Baseline':<20} | {'LightFM (WARP)':<15}")
    print("-" * 55)
    for m in ["precision@5", "recall@5", "ndcg@5", "precision@10", "recall@10", "ndcg@10"]:
        base_val = baseline_metrics.get(m, 0.0)
        model_val = model_metrics.get(m, 0.0)
        print(f"{m:<18} | {base_val:<20.4f} | {model_val:<15.4f}")
    print("-" * 55)

    # Step 9: Save Trained Model and Mappings
    print("\n" + "=" * 60)
    print("Step 9: Saving Trained Model & Mappings")
    print("=" * 60)

    models_dir = Path(__file__).resolve().parent / "models"
    models_dir.mkdir(parents=True, exist_ok=True)
    save_path = models_dir / "recommender.pkl"

    # Pre-build product metadata & lookup structures
    product_names = {}
    product_meta = {}
    if not products.empty and "product_id" in products.columns:
        for _, r in products.iterrows():
            pid = int(r["product_id"])
            pname = str(r["product_name"]) if "product_name" in r else f"Product {pid}"
            product_names[pid] = pname
            product_meta[pid] = {
                "name": pname,
                "aisle_id": int(r.get("aisle_id", 0)),
                "department_id": int(r.get("department_id", 0))
            }

    # Store popular items for cold-start fallbacks
    sorted_item_indices = np.argsort(-item_counts)
    popular_product_ids = [idx_to_item[idx] for idx in sorted_item_indices]

    # Store user purchase history to allow filtering out already purchased items
    user_purchases = {}
    for uid, u_idx in user_to_idx.items():
        user_items = train_matrix[u_idx].indices
        user_purchases[uid] = set([idx_to_item[i] for i in user_items])

    artifact = {
        "model": model,
        "is_official_lightfm": HAS_OFFICIAL_LIGHTFM,
        "user_to_idx": user_to_idx,
        "idx_to_user": idx_to_user,
        "item_to_idx": item_to_idx,
        "idx_to_item": idx_to_item,
        "product_names": product_names,
        "product_meta": product_meta,
        "popular_product_ids": popular_product_ids,
        "user_purchases": user_purchases,
        "metrics": {
            "model": model_metrics,
            "baseline": baseline_metrics
        }
    }

    with open(save_path, "wb") as f:
        pickle.dump(artifact, f)

    print(f"Model and artifacts successfully saved to: {save_path}")

    # Step 10: Quick test loading
    print("\n" + "=" * 60)
    print("Step 10: Model Verification & Sample Recommendations")
    print("=" * 60)
    sample_user = idx_to_user[0]
    u_idx = user_to_idx[sample_user]
    sample_scores = predict_fn(u_idx, np.arange(num_items))
    top_5_items = [idx_to_item[i] for i in np.argsort(-sample_scores)[:5]]
    print(f"Top 5 recommendations for User ID {sample_user}:")
    for rank, pid in enumerate(top_5_items, 1):
        name = product_names.get(pid, f"Product #{pid}")
        print(f"  {rank}. [{pid}] {name}")

    print("\nML Training Lifecycle Completed Successfully!")
    return save_path


if __name__ == "__main__":
    train_and_evaluate()
