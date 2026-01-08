import { useState } from "react";
import { login } from "../services/api";
import { useApp } from "../context/AppContext";

export function Login() {
  const { customer, setCustomer } = useApp();
  const [email, setEmail] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!email.trim()) return;

    setIsLoading(true);
    setError(null);

    try {
      const user = await login(email.trim());
      setCustomer(user);
      setEmail("");
    } catch (err) {
      setError("Customer not found. Please check your email.");
      console.error(err);
    } finally {
      setIsLoading(false);
    }
  }

  if (customer) {
    return (
      <div className="flex items-center gap-4">
        <span className="text-sm text-gray-600">
          Welcome, <span className="font-medium">{customer.full_name}</span>
        </span>
        <button
          onClick={() => setCustomer(null)}
          className="text-sm text-blue-600 hover:text-blue-700 cursor-pointer"
        >
          Logout
        </button>
      </div>
    );
  }

  return (
    <form onSubmit={handleSubmit} className="flex items-center gap-2">
      <input
        type="email"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        placeholder="Enter your email"
        className="px-3 py-2 border border-gray-300 rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
      />
      <button
        type="submit"
        disabled={isLoading}
        className="px-4 py-2 bg-blue-600 text-white text-sm font-medium rounded-md hover:bg-blue-700 disabled:bg-gray-300 cursor-pointer"
      >
        {isLoading ? "..." : "Login"}
      </button>
      {error && <span className="text-sm text-red-600">{error}</span>}
    </form>
  );
}
