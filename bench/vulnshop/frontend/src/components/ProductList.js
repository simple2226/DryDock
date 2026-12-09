import { useEffect, useState } from "react";
import { api } from "../api";

export default function ProductList({ onOrder }) {
  const [products, setProducts] = useState([]);

  useEffect(() => {
    api.get("/products").then(({ data }) => setProducts(data));
  }, []);

  async function buy(productId) {
    const { data } = await api.post("/orders", { items: [{ product_id: productId, quantity: 1 }] });
    onOrder(data);
  }

  return (
    <ul>
      {products.map((p) => (
        <li key={p.id}>
          <img src={p.image} alt="" width={64} /> {p.name} ${p.price}
          <button onClick={() => buy(p.id)}>Buy</button>
        </li>
      ))}
    </ul>
  );
}
