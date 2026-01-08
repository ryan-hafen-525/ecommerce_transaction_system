import type { Product } from "../types";
import { useApp } from "../context/AppContext";

interface ProductCardProps {
  product: Product;
}

export function ProductCard({ product }: ProductCardProps) {
  const { addToCart } = useApp();

  return (
    <div className="bg-white rounded-lg shadow-md p-4 flex flex-col">
      <div className="flex-1">
        <span className="text-xs text-gray-500 uppercase tracking-wide">
          {product.category}
        </span>
        <h3 className="font-semibold text-gray-900 mt-1 line-clamp-2">
          {product.product_name}
        </h3>
        <p className="text-sm text-gray-500 mt-1">SKU: {product.sku}</p>
      </div>
      <div className="mt-4 flex items-center justify-between">
        <span className="text-lg font-bold text-gray-900">
          ${product.price.toFixed(2)}
        </span>
        <button
          onClick={() => addToCart(product)}
          className="bg-blue-600 text-white px-4 py-2 rounded-md text-sm font-medium hover:bg-blue-700 transition-colors cursor-pointer"
        >
          Add to Cart
        </button>
      </div>
    </div>
  );
}
