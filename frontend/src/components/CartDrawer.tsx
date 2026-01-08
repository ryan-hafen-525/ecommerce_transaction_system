import { useState } from "react";
import { useApp } from "../context/AppContext";
import { checkout } from "../services/api";

export function CartDrawer() {
  const {
    customer,
    cart,
    cartTotal,
    removeFromCart,
    updateQuantity,
    clearCart,
    isCartOpen,
    setIsCartOpen,
  } = useApp();

  const [isCheckingOut, setIsCheckingOut] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  async function handleCheckout() {
    if (!customer) {
      setMessage("Please log in to checkout");
      return;
    }

    if (cart.length === 0) {
      setMessage("Your cart is empty");
      return;
    }

    setIsCheckingOut(true);
    setMessage(null);

    try {
      const items = cart.map((item) => ({
        product_id: item.product.product_id,
        qty: item.qty,
      }));
      const response = await checkout(customer.customer_id, items);
      setMessage(response.message);
      clearCart();
    } catch (err) {
      setMessage("Checkout failed. Please try again.");
      console.error(err);
    } finally {
      setIsCheckingOut(false);
    }
  }

  if (!isCartOpen) {
    return null;
  }

  return (
    <div className="fixed inset-0 z-50 flex justify-end">
      <div
        className="absolute inset-0 bg-black/50"
        onClick={() => setIsCartOpen(false)}
      />
      <div className="relative w-full max-w-md bg-white h-full shadow-xl flex flex-col">
        <div className="flex items-center justify-between p-4 border-b">
          <h2 className="text-lg font-bold text-gray-900">Your Cart</h2>
          <button
            onClick={() => setIsCartOpen(false)}
            className="text-gray-500 hover:text-gray-700 text-2xl leading-none cursor-pointer"
          >
            &times;
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-4">
          {cart.length === 0 ? (
            <p className="text-gray-500 text-center py-8">Your cart is empty</p>
          ) : (
            <div className="space-y-4">
              {cart.map((item) => (
                <div
                  key={item.product.product_id}
                  className="flex gap-4 bg-gray-50 p-3 rounded-lg"
                >
                  <div className="flex-1">
                    <h3 className="font-medium text-gray-900">
                      {item.product.product_name}
                    </h3>
                    <p className="text-sm text-gray-500">
                      ${item.product.price.toFixed(2)} each
                    </p>
                    <div className="flex items-center gap-2 mt-2">
                      <button
                        onClick={() =>
                          updateQuantity(item.product.product_id, item.qty - 1)
                        }
                        className="w-8 h-8 flex items-center justify-center bg-gray-200 rounded text-gray-700 hover:bg-gray-300 cursor-pointer"
                      >
                        -
                      </button>
                      <span className="w-8 text-center">{item.qty}</span>
                      <button
                        onClick={() =>
                          updateQuantity(item.product.product_id, item.qty + 1)
                        }
                        className="w-8 h-8 flex items-center justify-center bg-gray-200 rounded text-gray-700 hover:bg-gray-300 cursor-pointer"
                      >
                        +
                      </button>
                      <button
                        onClick={() => removeFromCart(item.product.product_id)}
                        className="ml-auto text-red-600 text-sm hover:text-red-700 cursor-pointer"
                      >
                        Remove
                      </button>
                    </div>
                  </div>
                  <div className="text-right">
                    <p className="font-medium text-gray-900">
                      ${(item.product.price * item.qty).toFixed(2)}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="border-t p-4 space-y-4">
          {message && (
            <p
              className={`text-sm text-center ${
                message.includes("failed") || message.includes("Please")
                  ? "text-red-600"
                  : "text-green-600"
              }`}
            >
              {message}
            </p>
          )}
          <div className="flex justify-between text-lg font-bold">
            <span>Total</span>
            <span>${cartTotal.toFixed(2)}</span>
          </div>
          <button
            onClick={handleCheckout}
            disabled={isCheckingOut || cart.length === 0}
            className="w-full bg-blue-600 text-white py-3 rounded-lg font-medium hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed transition-colors cursor-pointer"
          >
            {isCheckingOut ? "Processing..." : "Checkout"}
          </button>
        </div>
      </div>
    </div>
  );
}
