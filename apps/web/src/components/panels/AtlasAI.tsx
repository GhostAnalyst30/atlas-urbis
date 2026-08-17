import { useState } from "react";
import { api } from "@/lib/api";
import { useMapStore } from "@/stores/mapStore";
import { useSiraStore } from "@/stores/siraStore";

const CHIPS = [
  "¿Dónde está la mayor congestión?",
  "¿Qué intersecciones tienen mayor flujo?",
  "¿Qué pasaría si cierro esta vía?",
  "¿Qué zonas deberían estudiarse?",
];

export function AtlasAI() {
  const open = useSiraStore((s) => s.aiOpen);
  const setOpen = useSiraStore((s) => s.setAiOpen);
  const selection = useMapStore((s) => s.selection);
  const [input, setInput] = useState("");
  const [log, setLog] = useState<Array<{ role: "user" | "ai"; text: string }>>([]);
  const [busy, setBusy] = useState(false);

  if (!open) {
    return (
      <button type="button" className="ai-fab primary" onClick={() => setOpen(true)}>
        Atlas AI
      </button>
    );
  }

  const send = async (text: string) => {
    const message = text.trim();
    if (!message) return;
    setLog((l) => [...l, { role: "user", text: message }]);
    setInput("");
    setBusy(true);
    try {
      const roadId = selection?.kind === "road" ? selection.id : undefined;
      const res = await api.chat(message, roadId);
      setLog((l) => [...l, { role: "ai", text: res.reply }]);
    } catch (e) {
      setLog((l) => [...l, { role: "ai", text: e instanceof Error ? e.message : "Sin respuesta" }]);
    } finally {
      setBusy(false);
    }
  };

  return (
    <aside className="panel sira-rail" style={{ left: "auto", width: 360, right: 384 }}>
      <div className="panel-header">Atlas AI</div>
      <div className="panel-body">
        <div className="chip-row">
          {CHIPS.map((c) => (
            <button key={c} type="button" onClick={() => void send(c)}>
              {c}
            </button>
          ))}
        </div>
        <div className="chat-log">
          {log.map((m, i) => (
            <div key={`${m.role}-${i}`} className={`chat-msg ${m.role}`}>
              {m.text}
            </div>
          ))}
        </div>
        <form
          className="chat-form"
          onSubmit={(e) => {
            e.preventDefault();
            void send(input);
          }}
        >
          <input value={input} onChange={(e) => setInput(e.target.value)} placeholder="Pregunta con datos del pulso" />
          <button type="submit" disabled={busy} className="primary">
            Enviar
          </button>
        </form>
        <button type="button" style={{ marginTop: 8 }} onClick={() => setOpen(false)}>
          Cerrar
        </button>
      </div>
    </aside>
  );
}
