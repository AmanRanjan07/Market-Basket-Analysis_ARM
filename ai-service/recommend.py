import os
import math
import pickle
from pathlib import Path
from typing import List, Dict, Any, Optional, Set
import numpy as np

DEFAULT_MODEL_PATH = Path(__file__).resolve().parent / "models" / "recommender.pkl"


class PurePythonWARPModel:
    """
    Lightweight Matrix Factorization model trained with WARP (Weighted Approximate-Rank Pairwise) loss.
    Provides complete compatibility with LightFM API when C-extensions cannot be compiled.
    """
    def __init__(self, no_components=32, learning_rate=0.05, loss="warp", random_state=42):
        self.no_components = no_components
        self.learning_rate = learning_rate
        self.loss = loss
        self.random_state = random_state
        self.user_embeddings = None
        self.item_embeddings = None
        self.user_biases = None
        self.item_biases = None

    def fit(self, interactions, epochs=15, verbose=True):
        rng = np.random.RandomState(self.random_state)
        num_users, num_items = interactions.shape

        scale = 1.0 / np.sqrt(self.no_components)
        self.user_embeddings = rng.normal(0, scale, (num_users, self.no_components)).astype(np.float32)
        self.item_embeddings = rng.normal(0, scale, (num_items, self.no_components)).astype(np.float32)
        self.user_biases = np.zeros(num_users, dtype=np.float32)
        self.item_biases = np.zeros(num_items, dtype=np.float32)

        csr = interactions.tocsr()
        user_positives = [csr.indices[csr.indptr[u]:csr.indptr[u+1]] for u in range(num_users)]

        if verbose:
            print(f"Training WARP model: {num_users} users, {num_items} items, {epochs} epochs...")

        max_trials = min(num_items - 1, 50)
        for epoch in range(1, epochs + 1):
            loss_sum = 0.0
            updates = 0

            for user_id in range(num_users):
                pos_items = user_positives[user_id]
                if len(pos_items) == 0:
                    continue

                for pos_item in pos_items:
                    pos_score = (np.dot(self.user_embeddings[user_id], self.item_embeddings[pos_item])
                                 + self.user_biases[user_id] + self.item_biases[pos_item])

                    for trial in range(1, max_trials + 1):
                        neg_item = rng.randint(0, num_items)
                        if neg_item in pos_items:
                            continue

                        neg_score = (np.dot(self.user_embeddings[user_id], self.item_embeddings[neg_item])
                                     + self.user_biases[user_id] + self.item_biases[neg_item])

                        if 1.0 + neg_score - pos_score > 0:
                            rank_weight = math.log(1.0 + (num_items - 1) / trial)
                            loss_sum += rank_weight * (1.0 + neg_score - pos_score)

                            u_vec = self.user_embeddings[user_id].copy()
                            p_vec = self.item_embeddings[pos_item].copy()
                            n_vec = self.item_embeddings[neg_item].copy()

                            lr = self.learning_rate * rank_weight
                            self.user_embeddings[user_id] += lr * (p_vec - n_vec)
                            self.item_embeddings[pos_item] += lr * u_vec
                            self.item_embeddings[neg_item] -= lr * u_vec

                            self.item_biases[pos_item] += lr
                            self.item_biases[neg_item] -= lr
                            updates += 1
                            break

            if verbose and epoch % 5 == 0:
                print(f"  Epoch {epoch:2d}/{epochs:2d} completed | Loss: {loss_sum:.2f}")

    def predict(self, user_idx, item_indices):
        user_idx = int(user_idx)
        u_emb = self.user_embeddings[user_idx]
        u_bias = self.user_biases[user_idx]
        i_embs = self.item_embeddings[item_indices]
        i_biases = self.item_biases[item_indices]
        return np.dot(i_embs, u_emb) + u_bias + i_biases


class GroceryRecommender:
    """
    Inference service for grocery recommendations using the trained LightFM model.
    Supports personalized user recommendations, cart item recommendations,
    and automatic popularity fallbacks for new users / cold-starts.
    """

    def __init__(self, model_path: Optional[str] = None):
        self.model_path = Path(model_path) if model_path else DEFAULT_MODEL_PATH
        self.model = None
        self.item_embeddings = None
        self.user_to_idx: Dict[int, int] = {}
        self.idx_to_user: Dict[int, int] = {}
        self.item_to_idx: Dict[int, int] = {}
        self.idx_to_item: Dict[int, int] = {}
        self.product_names: Dict[int, str] = {}
        self.product_meta: Dict[int, dict] = {}
        self.popular_product_ids: List[int] = []
        self.user_purchases: Dict[int, Set[int]] = {}
        self.metrics: Dict[str, Any] = {}
        self.is_loaded = False

        if os.getenv("ALLOW_LEGACY_PICKLE_LOAD", "false").lower() == "true":
            self.load()

    def load(self) -> bool:
        """Load the trained model and lookup mappings from disk."""
        if not self.model_path.exists():
            print(f"Warning: Model file not found at {self.model_path}. Please run train.py first.")
            return False

        try:
            with open(self.model_path, "rb") as f:
                data = pickle.load(f)

            self.model = data.get("model")
            self.user_to_idx = data.get("user_to_idx", {})
            self.idx_to_user = data.get("idx_to_user", {})
            self.item_to_idx = data.get("item_to_idx", {})
            self.idx_to_item = data.get("idx_to_item", {})
            self.product_names = data.get("product_names", {})
            self.product_meta = data.get("product_meta", {})
            self.popular_product_ids = data.get("popular_product_ids", [])
            self.user_purchases = data.get("user_purchases", {})
            self.metrics = data.get("metrics", {})

            # Cache item embeddings for fast cart similarity
            if hasattr(self.model, "item_embeddings") and self.model.item_embeddings is not None:
                self.item_embeddings = self.model.item_embeddings
            elif "item_embeddings" in data:
                self.item_embeddings = data["item_embeddings"]

            self.is_loaded = True
            print(f"Recommender loaded: {len(self.user_to_idx)} users, {len(self.item_to_idx)} items.")
            return True
        except Exception as e:
            print(f"Error loading recommendation model: {e}")
            return False

    def get_product_name(self, product_id: int) -> str:
        """Return human-readable product name or fallback."""
        return self.product_names.get(product_id, f"Product #{product_id}")

    def recommend_for_user(
        self,
        user_id: int,
        limit: int = 5,
        exclude_purchased: bool = False,
        current_cart: Optional[List[int]] = None
    ) -> List[Dict[str, Any]]:
        """
        Generate personalized grocery recommendations for a user.
        Falls back to popularity baseline for new or unseen users.
        """
        cart_set = set(current_cart or [])
        purchased_set = self.user_purchases.get(user_id, set()) if exclude_purchased else set()
        exclude_set = cart_set.union(purchased_set)

        # Cold-start fallback if model is not loaded or user is new
        if not self.is_loaded or user_id not in self.user_to_idx:
            recommendations = []
            for pid in self.popular_product_ids:
                if pid in exclude_set:
                    continue
                recommendations.append({
                    "productId": int(pid),
                    "productName": self.get_product_name(pid),
                    "score": None,
                    "support": None,
                    "confidence": None,
                    "lift": None,
                    "isAssociationRule": False,
                    "metricsAvailable": False,
                    "reason": "Popularity baseline fallback (personalized rules pending)"
                })
                if len(recommendations) >= limit:
                    break
            return recommendations

        # Known user: Rank all catalog items using the LightFM model
        u_idx = self.user_to_idx[user_id]
        all_item_indices = np.arange(len(self.item_to_idx))
        scores = self.model.predict(u_idx, all_item_indices)
        ranked_indices = np.argsort(-scores)

        recommendations = []
        for i_idx in ranked_indices:
            pid = self.idx_to_item[i_idx]
            if pid in exclude_set:
                continue

            raw_score = float(scores[i_idx])
            normalized_score = round(1.0 / (1.0 + np.exp(-raw_score)), 4)

            recommendations.append({
                "productId": int(pid),
                "productName": self.get_product_name(pid),
                "score": float(normalized_score),
                "reason": "Personalized based on your grocery purchase patterns"
            })

            if len(recommendations) >= limit:
                break

        return recommendations

    def recommend_for_cart(
        self,
        cart_product_ids: List[int],
        limit: int = 4
    ) -> List[Dict[str, Any]]:
        """
        Find complementary items matching items currently in the user's cart
        using item latent embedding similarity.
        """
        cart_set = set(cart_product_ids)
        if not self.is_loaded or self.item_embeddings is None:
            return self._popular_fallback(cart_set, limit, "Popular grocery item")

        # Map cart product IDs to model indices
        cart_indices = [self.item_to_idx[pid] for pid in cart_product_ids if pid in self.item_to_idx]
        if not cart_indices:
            return self._popular_fallback(cart_set, limit, "Store favorite")

        # Average embedding of items in the cart
        cart_vector = np.mean(self.item_embeddings[cart_indices], axis=0)
        norm_cart = np.linalg.norm(cart_vector)
        if norm_cart > 0:
            cart_vector = cart_vector / norm_cart

        # Compute cosine similarity with all items
        norms = np.linalg.norm(self.item_embeddings, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        normalized_embs = self.item_embeddings / norms
        similarities = np.dot(normalized_embs, cart_vector)

        ranked_indices = np.argsort(-similarities)

        recommendations = []
        for i_idx in ranked_indices:
            pid = self.idx_to_item[i_idx]
            if pid in cart_set:
                continue

            sim_score = float(similarities[i_idx])
            recommendations.append({
                "productId": int(pid),
                "productName": self.get_product_name(pid),
                "score": float(round(max(0.0, sim_score), 4)),
                "support": None,
                "confidence": None,
                "lift": None,
                "isAssociationRule": False,
                "metricsAvailable": False,
                "reason": "Embedding similarity fallback (association rule metrics unavailable)"
            })

            if len(recommendations) >= limit:
                break

        return recommendations

    def recommend_for_product(
        self,
        product_id: int,
        limit: int = 4
    ) -> List[Dict[str, Any]]:
        """
        Find complementary products for a single viewed product.
        """
        return self.recommend_for_cart([product_id], limit=limit)

    def _popular_fallback(self, exclude_set: Set[int], limit: int, reason: str) -> List[Dict[str, Any]]:
        recs = []
        for pid in self.popular_product_ids:
            if pid not in exclude_set:
                recs.append({
                    "productId": int(pid),
                    "productName": self.get_product_name(pid),
                    "score": None,
                    "support": None,
                    "confidence": None,
                    "lift": None,
                    "isAssociationRule": False,
                    "metricsAvailable": False,
                    "reason": f"{reason} (association metrics unavailable)"
                })
                if len(recs) >= limit:
                    break
        return recs


# Global singleton instance for FastAPI
recommender = GroceryRecommender()
