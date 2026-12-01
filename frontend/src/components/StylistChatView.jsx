import React, { useState } from "react";
import { Bot, Send, Sparkles, User as UserIcon } from "lucide-react";
import { api } from "../api";

const QUICK_PROMPTS = [
  "Give me Bridgerton vibes under ₹4,000",
  "Wedding lehenga in maroon under ₹3,600, no sequins",
  "Make it a complete outfit with matching accessories",
  "What size fits me best for tailored dresses?",
  "Formal office look, no stripes",
];

export default function StylistChatView({ onBook, onViewOutfit }) {
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content:
        "Hi! I'm your **AMMR Agentic Fashion Stylist**. Tell me your occasion, vibe (e.g., *Bridgerton vibes*, *sangeet*, *old money*), budget, or exclusions (*no stripes*, *not red*), and I will reason over live inventory, availability, and your body measurements.",
      trace: null,
      recommendations: [],
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);

  const sendMessage = async (textToSend) => {
    const msg = (textToSend ?? input).trim();
    if (!msg || loading) return;
    if (!textToSend) setInput("");

    const nextHistory = [...messages, { role: "user", content: msg }];
    setMessages(nextHistory);
    setLoading(true);

    try {
      const res = await api.stylistChat({
        message: msg,
        session_id: "stylist-chat",
        history: nextHistory.map((m) => ({ role: m.role, content: m.content })),
        rental_days: 3,
      });
      setMessages([
        ...nextHistory,
        {
          role: "assistant",
          content: res.reply,
          trace: res.agent_trace,
          recommendations: res.recommendations || [],
          outfitBundle: res.outfit_bundle,
        },
      ]);
    } catch (err) {
      setMessages([
        ...nextHistory,
        { role: "assistant", content: `Sorry, something went wrong: ${err.message}` },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="section-card" style={{ display: "flex", flexDirection: "column", height: "78vh" }}>
      <div className="section-header">
        <h3 className="section-title">
          <Sparkles size={18} color="var(--accent-pink)" />
          AMMR Multi-Turn Agentic Fashion Stylist
        </h3>
        <span className="mini-pill size-ai">Thought → Action → Critic → Speak</span>
      </div>

      <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginBottom: 12 }}>
        {QUICK_PROMPTS.map((q) => (
          <button
            key={q}
            className="btn-soft"
            style={{ fontSize: 11.5 }}
            onClick={() => sendMessage(q)}
          >
            {q}
          </button>
        ))}
      </div>

      <div
        style={{
          flex: 1,
          overflowY: "auto",
          padding: 12,
          background: "#fcf9fa",
          borderRadius: 14,
          border: "1px solid var(--border-light)",
          display: "flex",
          flexDirection: "column",
          gap: 14,
        }}
      >
        {messages.map((m, i) => (
          <div
            key={i}
            style={{
              display: "flex",
              flexDirection: "column",
              alignItems: m.role === "user" ? "flex-end" : "flex-start",
            }}
          >
            <div
              style={{
                maxWidth: "85%",
                padding: "12px 15px",
                borderRadius: 16,
                background:
                  m.role === "user"
                    ? "linear-gradient(90deg, #e13c74, #c1275d)"
                    : "#ffffff",
                color: m.role === "user" ? "#fff" : "var(--text-navy)",
                border: m.role === "user" ? "none" : "1px solid var(--border-light)",
                fontSize: 13.5,
                lineHeight: 1.5,
              }}
            >
              <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 4, fontSize: 11.5, opacity: 0.85, fontWeight: 700 }}>
                {m.role === "user" ? <UserIcon size={13} /> : <Bot size={14} />}
                {m.role === "user" ? "You" : "StyleRent Agentic Planner"}
              </div>
              <div>{m.content}</div>

              {m.trace && (
                <div
                  style={{
                    marginTop: 10,
                    padding: 10,
                    background: "#f7f5fb",
                    borderRadius: 10,
                    fontSize: 11.5,
                    color: "#4b4a63",
                  }}
                >
                  <div>
                    <strong>Thought:</strong> {m.trace.thought?.join(" • ")}
                  </div>
                  <div>
                    <strong>Action:</strong> {m.trace.action?.join(" • ")}
                  </div>
                  <div>
                    <strong>Critic:</strong> {m.trace.critic?.join(" • ")}
                  </div>
                </div>
              )}

              {m.recommendations?.length > 0 && (
                <div
                  style={{
                    display: "grid",
                    gridTemplateColumns: "repeat(auto-fill, minmax(175px, 1fr))",
                    gap: 10,
                    marginTop: 12,
                  }}
                >
                  {m.recommendations.map((rec) => (
                    <div
                      key={rec.product.id}
                      style={{
                        border: "1px solid var(--border-light)",
                        borderRadius: 12,
                        padding: 8,
                        background: "#fff",
                      }}
                    >
                      <img
                        src={rec.product.image_url}
                        alt={rec.product.name}
                        style={{
                          width: "100%",
                          height: 110,
                          objectFit: "contain",
                          background: "#f9f5f3",
                          borderRadius: 8,
                        }}
                      />
                      <div style={{ fontWeight: 700, fontSize: 12.5, marginTop: 6 }}>
                        {rec.product.name}
                      </div>
                      <div style={{ fontSize: 12, color: "var(--accent-pink)", fontWeight: 700 }}>
                        ₹ {rec.effective_price.toLocaleString("en-IN")} •{" "}
                        {rec.is_available ? "Available" : "Booked"}
                      </div>
                      <div style={{ display: "flex", gap: 5, marginTop: 6 }}>
                        <button
                          className="btn-primary"
                          style={{ flex: 1, padding: "5px 8px", fontSize: 11 }}
                          onClick={() => onBook(rec.product, rec.recommended_size)}
                        >
                          Book
                        </button>
                        <button
                          className="btn-outline"
                          style={{ padding: "5px 8px", fontSize: 11 }}
                          onClick={() => onViewOutfit(rec.product.id)}
                        >
                          Outfit
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}
        {loading && (
          <div style={{ fontSize: 12.5, color: "var(--text-muted)" }}>
            Agentic Planner reasoning over catalog & availability...
          </div>
        )}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          sendMessage();
        }}
        style={{ display: "flex", gap: 10, marginTop: 12 }}
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder='Ask anything: e.g. "Show me something royal under ₹3,500 without stripes"'
          style={{
            flex: 1,
            padding: "11px 14px",
            borderRadius: 12,
            border: "1px solid var(--border-light)",
            fontSize: 13.5,
          }}
        />
        <button className="btn-primary" type="submit" disabled={loading}>
          <Send size={15} /> Send
        </button>
      </form>
    </div>
  );
}
