import { useEffect, useState } from "react";
import type { Product } from "../types";
import { getRecommendations } from "../services/api";
import { ProductCard } from "./ProductCard";
import { useApp } from "../context/AppContext";

export function RecommendationRow() {
  const { customer } = useApp();
  const [products, setProducts] = useState<Product[]>([]);
  const [source, setSource] = useState<string>("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!customer) {
      setProducts([]);
      setSource("");
      return;
    }

    const customerId = customer.customer_id;

    async function fetchRecommendations() {
      setLoading(true);
      setError(null);
      try {
        const data = await getRecommendations(customerId);
        setProducts(data.products);
        setSource(data.source);
      } catch (err) {
        setError("Failed to load recommendations");
        console.error(err);
      } finally {
        setLoading(false);
      }
    }

    fetchRecommendations();
  }, [customer]);

  if (!customer) {
    return null;
  }

  if (loading) {
    return (
      <section className="mb-8">
        <h2 className="text-xl font-bold text-gray-900 mb-4">
          Recommended for You
        </h2>
        <div className="flex gap-4 overflow-x-auto pb-4">
          {[1, 2, 3, 4, 5].map((i) => (
            <div
              key={i}
              className="min-w-[250px] h-[200px] bg-gray-200 rounded-lg animate-pulse"
            />
          ))}
        </div>
      </section>
    );
  }

  if (error) {
    return (
      <section className="mb-8">
        <h2 className="text-xl font-bold text-gray-900 mb-4">
          Recommended for You
        </h2>
        <p className="text-red-600">{error}</p>
      </section>
    );
  }

  if (products.length === 0) {
    return null;
  }

  return (
    <section className="mb-8">
      <div className="flex items-center gap-2 mb-4">
        <h2 className="text-xl font-bold text-gray-900">Recommended for You</h2>
        <span className="text-xs bg-gray-100 text-gray-600 px-2 py-1 rounded">
          {source === "personalized" ? "Personalized" : "Popular Items"}
        </span>
      </div>
      <div className="flex gap-4 overflow-x-auto pb-4">
        {products.map((product) => (
          <div key={product.product_id} className="min-w-[250px]">
            <ProductCard product={product} />
          </div>
        ))}
      </div>
    </section>
  );
}
