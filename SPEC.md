1. Architecture & Tech Stack
Frontend: React (Vite + Axios for API calls).

Backend: Python FastAPI.

Database: SQLite (Existing shop.db).

ML Engine: Scikit-Learn (Nearest Neighbors or SVD).

Orchestration: Python Script (triggered manually or via cron for batch training).

Code snippet

graph LR
    User[React Frontend] -- HTTP JSON --> API[FastAPI Backend]
    API -- Read/Write --> DB[(SQLite: shop.db)]
    
    subgraph "Batch ML Pipeline"
    DB -- 1. Fetch History --> Trainer[Training Script]
    Trainer -- 2. Train Model --> Model[Scikit-Learn Model]
    Model -- 3. Pre-compute Recs --> RecsDB[(Recs Table / Cache)]
    end
    
    API -- Read Recs --> RecsDB
2. Database Schema Modifications
We will use your existing tables (products, customers, orders) and add one new table to store the pre-computed recommendations (since this is a batch system).

Existing Tables Used:

customers: To identify users.

orders & order_items: To build the purchase matrix (User vs. Product).

products: To display product details.

New Table:

recommendations

customer_id (FK to customers)

product_ids (JSON/Text string, e.g., "[101, 45, 12]")

last_updated (Timestamp)

3. Machine Learning Specification (Batch)
Algorithm: Simple Collaborative Filtering (Item-based or User-based).

Logic: "Customers who bought items in your cart also bought these."

Training Trigger: Scheduled batch process (not real-time).

Input Data:

Rows: customer_id

Columns: product_id

Values: 1 (Purchased) or 0 (Not Purchased).

The Batch Workflow:

Extract: Python script pulls all orders and order_items from shop.db.

Transform: Pivot data into a User-Item Matrix.

Train: Fit a NearestNeighbors model (e.g., metric='cosine').

Predict: For every user in the DB, generate the top 5 product_ids.

Load: Wipe the recommendations table and insert the new lists.

4. API Specification (FastAPI)
A. Storefront Endpoints
GET /products

Returns list of all products (ID, Name, Price, Category).

GET /products/{id}

Returns details for a specific product.

B. User & Cart
POST /login

Accepts email; returns customer_id (Mock auth).

POST /checkout

Body: {"customer_id": 1, "items": [{"product_id": 10, "qty": 1}]}

Action: Creates a record in orders and order_items.

Note: Does not trigger ML training immediately.

C. Recommendations
GET /recommendations/{customer_id}

Logic: Queries the recommendations table.

Fallback: If no record exists (new user), return top 5 best-sellers from order_items.

D. Admin / MLOps
POST /admin/retrain

Action: Manually triggers the Batch ML Pipeline script to update the recommendations table immediately.

5. Frontend Specification (React)
Components
ProductCard.tsx: Displays title, category, price, and "Add to Cart" button.

RecommendationRow.js: A horizontally scrolling list of ProductCards labeled "Recommended for You".

CartDrawer.js: Slide-out cart to review items and hit "Checkout".

User Flow
Login: User enters email -> App stores customer_id in React Context/State.

Browse: Homepage loads.

Effect: Calls GET /products for main grid.

Effect: Calls GET /recommendations/{id} to populate the specific recommendation row.

Purchase: User adds items -> Clicks Checkout.

Effect: POST /checkout sent to backend.

UI: Success message: "Order placed! Recommendations will update tonight."

Implementation Guide
Step 1: Create the recommendations table in shop.db.

Step 2: Build the FastAPI skeleton with the read/write endpoints.

Step 3: Write the train_model.py script to fill the recommendations table.

Step 4: Build the React UI to consume these endpoints.