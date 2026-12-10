import { useState } from "react";
import { api } from "../api";

export default function Checkout({ order }) {
  const [status, setStatus] = useState(order.status);

  async function pay() {
    // The backend holds the payment key and records the charge.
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
