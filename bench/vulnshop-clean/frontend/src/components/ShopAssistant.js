import { useState } from "react";
import { SUPPORT_EMAIL } from "../config";

// Answers come from a local FAQ: no model key is ever shipped to the browser.
const FAQ = [
  { keywords: ["ship", "delivery"], answer: "Orders ship within two working days." },
  { keywords: ["return", "refund"], answer: "Returns are accepted within 30 days." },
  { keywords: ["pay", "card"], answer: "We take cards at checkout; payment runs on our server." },
];

export default function ShopAssistant() {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");

  function ask(event) {
    event.preventDefault();
    const q = question.toLowerCase();
    const hit = FAQ.find((entry) => entry.keywords.some((k) => q.includes(k)));
    setAnswer(hit ? hit.answer : `Please write to ${SUPPORT_EMAIL}.`);
  }

  return (
    <form onSubmit={ask}>
      <input value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Ask" />
      <button type="submit">Ask</button>
      <p>{answer}</p>
    </form>
  );
}
