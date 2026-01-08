import axios from "axios";
import type {
  Product,
  Customer,
  RecommendationsResponse,
  CheckoutResponse,
} from "../types";

const API_BASE = "http://localhost:8000";

const api = axios.create({
  baseURL: API_BASE,
  headers: {
    "Content-Type": "application/json",
  },
});

export async function getProducts(): Promise<Product[]> {
  const response = await api.get<Product[]>("/products");
  return response.data;
}

export async function getProduct(productId: number): Promise<Product> {
  const response = await api.get<Product>(`/products/${productId}`);
  return response.data;
}

export async function login(email: string): Promise<Customer> {
  const response = await api.post<Customer>("/login", { email });
  return response.data;
}

export async function checkout(
  customerId: number,
  items: { product_id: number; qty: number }[]
): Promise<CheckoutResponse> {
  const response = await api.post<CheckoutResponse>("/checkout", {
    customer_id: customerId,
    items,
  });
  return response.data;
}

export async function getRecommendations(
  customerId: number
): Promise<RecommendationsResponse> {
  const response = await api.get<RecommendationsResponse>(
    `/recommendations/${customerId}`
  );
  return response.data;
}

export async function retrain(): Promise<{
  success: boolean;
  message: string;
  customers_updated: number;
}> {
  const response = await api.post("/admin/retrain");
  return response.data;
}
