import { useState } from "react";
import { OPENAI_KEY } from "../config";

export default function ShopAssistant() {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");

  async function ask(event) {
    event.preventDefault();
    const response = await fetch("https://api.openai.com/v1/chat/completions", {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${OPENAI_KEY}` },
      body: JSON.stringify({
        model: "gpt-4o-mini",
        messages: [{ role: "user", content: question }],
      }),
    });
    const data = await response.json();
    setAnswer(data.choices?.[0]?.message?.content ?? "");
  }

  return (
    <form onSubmit={ask}>
      <input value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Ask" />
      <button type="submit">Ask</button>
      <p>{answer}</p>
    </form>
  );
}
