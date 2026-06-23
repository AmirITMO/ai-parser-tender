import { useEffect, useState } from "react";
import api from "../api/client";

interface Tender {
  id: number;
  title: string;
  customer_name: string;
  budget: number | null;
  deadline: string | null;
  region: string;
  score: number | null;
  relevance_level: string | null;
  recommendation: string | null;
  explanation: string | null;
  risks: string | null;
  url: string;
  source_name: string | null;
  is_update: boolean;
  update_description: string | null;
  law_basis: string | null;
}

const RELEVANCE_COLORS: Record<string, string> = {
  high: "#28a745",
  medium: "#ffc107",
  low: "#dc3545",
};

export default function TendersPage() {
  const [tenders, setTenders] = useState<Tender[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(false);
  const [monitoring, setMonitoring] = useState(false);

  const fetchTenders = async (p = 1) => {
    setLoading(true);
    try {
      const { data } = await api.get("/tenders/", { params: { page: p, size: 20 } });
      setTenders(data.items);
      setTotal(data.total);
      setPage(p);
    } catch {
      /* handled by interceptor */
    }
    setLoading(false);
  };

  const runMonitoring = async () => {
    setMonitoring(true);
    try {
      await api.post("/monitoring/run");
      alert("Мониторинг запущен. Результаты появятся через несколько минут.");
    } catch {
      alert("Ошибка запуска мониторинга");
    }
    setMonitoring(false);
  };

  useEffect(() => {
    fetchTenders();
  }, []);

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
        <h2>Тендеры ({total})</h2>
        <button onClick={runMonitoring} disabled={monitoring} style={{ padding: "8px 16px" }}>
          {monitoring ? "Запускаю..." : "🔍 Запустить мониторинг"}
        </button>
      </div>

      {loading ? (
        <p>Загрузка...</p>
      ) : tenders.length === 0 ? (
        <p>Нет тендеров. Запустите мониторинг или заполните профиль.</p>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          {tenders.map((t) => (
            <div
              key={t.id}
              style={{
                border: "1px solid #ddd",
                borderRadius: 8,
                padding: 16,
                borderLeft: `4px solid ${RELEVANCE_COLORS[t.relevance_level || ""] || "#999"}`,
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between" }}>
                <h3 style={{ margin: 0, fontSize: 16 }}>
                  {t.is_update && <span title="Обновлённый тендер">🔄 </span>}
                  <a href={t.url} target="_blank" rel="noopener noreferrer">
                    {t.title.slice(0, 150)}
                  </a>
                </h3>
                {t.score !== null && (
                  <span
                    style={{
                      background: RELEVANCE_COLORS[t.relevance_level || ""] || "#999",
                      color: "#fff",
                      padding: "2px 10px",
                      borderRadius: 12,
                      fontSize: 14,
                      whiteSpace: "nowrap",
                    }}
                  >
                    {t.score}% — {t.recommendation}
                  </span>
                )}
              </div>
              <div style={{ display: "flex", gap: 24, marginTop: 8, fontSize: 14, color: "#555" }}>
                {t.customer_name && <span>🏢 {t.customer_name}</span>}
                {t.budget && <span>💰 {t.budget.toLocaleString("ru")} ₽</span>}
                {t.deadline && <span>⏰ {new Date(t.deadline).toLocaleDateString("ru")}</span>}
                {t.region && <span>📍 {t.region}</span>}
                {t.source_name && <span>📡 {t.source_name}</span>}
                {t.law_basis && <span>📋 {t.law_basis}</span>}
              </div>
              {t.explanation && (
                <p style={{ fontSize: 13, color: "#666", marginTop: 8 }}>{t.explanation}</p>
              )}
              {t.risks && (
                <p style={{ fontSize: 13, color: "#cc5500", marginTop: 4 }}>⚠️ {t.risks}</p>
              )}
              {t.update_description && (
                <p style={{ fontSize: 13, color: "#0066cc", marginTop: 4 }}>
                  🔄 {t.update_description}
                </p>
              )}
            </div>
          ))}
        </div>
      )}

      {total > 20 && (
        <div style={{ display: "flex", gap: 8, marginTop: 20, justifyContent: "center" }}>
          <button disabled={page <= 1} onClick={() => fetchTenders(page - 1)}>
            ← Назад
          </button>
          <span>
            Стр. {page} из {Math.ceil(total / 20)}
          </span>
          <button disabled={page >= Math.ceil(total / 20)} onClick={() => fetchTenders(page + 1)}>
            Вперёд →
          </button>
        </div>
      )}
    </div>
  );
}
