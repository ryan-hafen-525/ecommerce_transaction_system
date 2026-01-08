export interface Product {
  product_id: number;
  sku: string;
  product_name: string;
  category: string;
  price: number;
}

export interface Customer {
  customer_id: number;
  full_name: string;
  email: string;
}

export interface CartItem {
  product: Product;
  qty: number;
}

export interface RecommendationsResponse {
  customer_id: number;
  products: Product[];
  source: "personalized" | "bestsellers";
}

export interface CheckoutResponse {
  order_id: number;
  order_total: number;
  message: string;
}
