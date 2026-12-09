import { useEffect, useState } from "react";
import { api, setToken } from "./api";
import ProductList from "./components/ProductList";
import Checkout from "./components/Checkout";
import ShopAssistant from "./components/ShopAssistant";

export default function App() {
  const [token, setTokenState] = useState(localStorage.getItem("token"));
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [order, setOrder] = useState(null);

  useEffect(() => setToken(token), [token]);

  async function login(event) {
    event.preventDefault();
    const { data } = await api.post("/auth/login", { email, password });
    localStorage.setItem("token", data.token);
    setTokenState(data.token);
  }

  if (!token) {
    return (
      <form onSubmit={login}>
        <input value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Email" />
        <input value={password} onChange={(e) => setPassword(e.target.value)} type="password" />
        <button type="submit">Sign in</button>
      </form>
    );
  }

  return (
    <main>
      <h1>vulnshop</h1>
      <ProductList onOrder={setOrder} />
      {order && <Checkout order={order} />}
      <ShopAssistant />
    </main>
  );
}
