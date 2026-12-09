import { useState } from "react";
import { api } from "../api";
import { STRIPE_KEY } from "../config";

export default function Checkout({ order }) {
  const [status, setStatus] = useState(order.status);

  async function pay() {
    // Card tokenisation would use STRIPE_KEY here; the backend records the charge.
    if (!STRIPE_KEY) return;
    const { data } = await api.post("/payments/checkout", { order_id: order.id });
    setStatus(data.provider_ref ? "paid" : status);
  }

  return (
    <section>
      <p>
        Order {order.id}: ${order.total} ({status})
      </p>
      <button onClick={pay}>Pay</button>
    </section>
  );
}
