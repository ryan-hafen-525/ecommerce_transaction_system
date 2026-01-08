"""
Batch ML Pipeline for generating product recommendations.

This script:
1. Extracts purchase history from shop.db
2. Creates a User-Item purchase matrix
3. Trains a NearestNeighbors model for collaborative filtering
4. Generates top 5 recommendations for each customer
5. Stores recommendations in the database
"""

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.neighbors import NearestNeighbors

DB_PATH = Path(__file__).parent.parent / "shop.db"


def get_connection() -> sqlite3.Connection:
    """Create a database connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def extract_purchase_data() -> pd.DataFrame:
    """Extract customer purchase history from database."""
    conn = get_connection()
    query = """
        SELECT DISTINCT o.customer_id, oi.product_id
        FROM orders o
        JOIN order_items oi ON o.order_id = oi.order_id
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df


def create_user_item_matrix(purchases: pd.DataFrame) -> tuple[pd.DataFrame, list[int]]:
    """
    Create a User-Item binary matrix.

    Returns:
        matrix: DataFrame with customers as rows, products as columns
        product_ids: List of product IDs (column order)
    """
    # Create binary purchase indicator
    purchases["purchased"] = 1

    # Pivot to create user-item matrix
    matrix = purchases.pivot_table(
        index="customer_id",
        columns="product_id",
        values="purchased",
        fill_value=0,
        aggfunc="max",
    )

    product_ids = list(matrix.columns)
    return matrix, product_ids


def train_model(matrix: pd.DataFrame, n_neighbors: int = 10) -> NearestNeighbors:
    """Train a NearestNeighbors model on the user-item matrix."""
    # Use cosine similarity (via metric='cosine')
    model = NearestNeighbors(
        n_neighbors=min(n_neighbors, len(matrix)),
        metric="cosine",
        algorithm="brute",
    )
    model.fit(matrix.values)
    return model


def generate_recommendations(
    model: NearestNeighbors,
    matrix: pd.DataFrame,
    product_ids: list[int],
    n_recommendations: int = 5,
) -> dict[int, list[int]]:
    """
    Generate recommendations for each customer.

    Uses collaborative filtering: find similar users and recommend
    products they purchased that the target user hasn't.
    """
    recommendations: dict[int, list[int]] = {}
    customer_ids = list(matrix.index)

    for idx, customer_id in enumerate(customer_ids):
        user_vector = matrix.iloc[idx].values.reshape(1, -1)

        # Find nearest neighbors
        distances, indices = model.kneighbors(user_vector)

        # Get products purchased by similar users but not by this user
        user_purchases = set(
            product_ids[i] for i, val in enumerate(matrix.iloc[idx]) if val == 1
        )

        # Aggregate products from similar users
        product_scores: dict[int, float] = {}
        for neighbor_idx, distance in zip(indices[0], distances[0]):
            if neighbor_idx == idx:
                continue

            # Convert distance to similarity (cosine distance is 1 - similarity)
            similarity = 1 - distance

            neighbor_purchases = matrix.iloc[neighbor_idx]
            for i, purchased in enumerate(neighbor_purchases):
                if purchased == 1:
                    pid = product_ids[i]
                    if pid not in user_purchases:
                        product_scores[pid] = product_scores.get(pid, 0) + similarity

        # Sort by score and take top N
        sorted_products = sorted(
            product_scores.items(), key=lambda x: x[1], reverse=True
        )
        top_products = [pid for pid, _ in sorted_products[:n_recommendations]]

        # If not enough recommendations, fill with bestsellers
        if len(top_products) < n_recommendations:
            conn = get_connection()
            cursor = conn.execute(
                """
                SELECT product_id, SUM(quantity) as total_qty
                FROM order_items
                GROUP BY product_id
                ORDER BY total_qty DESC
                LIMIT ?
                """,
                (n_recommendations * 2,),
            )
            bestsellers = [row["product_id"] for row in cursor.fetchall()]
            conn.close()

            for pid in bestsellers:
                if pid not in user_purchases and pid not in top_products:
                    top_products.append(pid)
                    if len(top_products) >= n_recommendations:
                        break

        recommendations[customer_id] = top_products[:n_recommendations]

    return recommendations


def save_recommendations(recommendations: dict[int, list[int]]) -> int:
    """Save recommendations to the database, replacing existing ones."""
    conn = get_connection()
    cursor = conn.cursor()

    # Clear existing recommendations
    cursor.execute("DELETE FROM recommendations")

    # Insert new recommendations
    now = datetime.now(timezone.utc).isoformat()
    for customer_id, product_ids in recommendations.items():
        cursor.execute(
            """
            INSERT INTO recommendations (customer_id, product_ids, last_updated)
            VALUES (?, ?, ?)
            """,
            (customer_id, json.dumps(product_ids), now),
        )

    conn.commit()
    count = len(recommendations)
    conn.close()
    return count


def main() -> None:
    """Run the full ML pipeline."""
    print("Starting recommendation training pipeline...")

    # Step 1: Extract data
    print("Extracting purchase data...")
    purchases = extract_purchase_data()
    print(f"Found {len(purchases)} purchase records")

    if purchases.empty:
        print("No purchase data found. Exiting.")
        return

    # Step 2: Create user-item matrix
    print("Creating user-item matrix...")
    matrix, product_ids = create_user_item_matrix(purchases)
    print(f"Matrix shape: {matrix.shape[0]} customers x {matrix.shape[1]} products")

    # Step 3: Train model
    print("Training NearestNeighbors model...")
    model = train_model(matrix)

    # Step 4: Generate recommendations
    print("Generating recommendations...")
    recommendations = generate_recommendations(model, matrix, product_ids)

    # Step 5: Save to database
    print("Saving recommendations to database...")
    count = save_recommendations(recommendations)
    print(f"Updated recommendations for {count} customers")

    print("Training pipeline complete!")


if __name__ == "__main__":
    main()
