import { useEffect, useState, FormEvent } from "react";
import api from "../api/client";

interface Profile {
  business_name: string;
  business_description: string;
  business_sector: string;
  products_services: string[];
  target_regions: string[];
  target_customer_types: string[];
  keywords: string[];
  stop_words: string[];
  delivery_channel: string;
  min_order_amount: number | null;
  max_order_amount: number | null;
  is_complete: boolean;
}

const EMPTY: Profile = {
  business_name: "",
  business_description: "",
  business_sector: "",
  products_services: [],
  target_regions: [],
  target_customer_types: [],
  keywords: [],
  stop_words: [],
  delivery_channel: "both",
  min_order_amount: null,
  max_order_amount: null,
  is_complete: false,
};

export default function ProfilePage() {
  const [profile, setProfile] = useState<Profile>(EMPTY);
  const [isNew, setIsNew] = useState(true);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");

  useEffect(() => {
    api
      .get("/profiles/me")
      .then(({ data }) => {
        setProfile(data);
        setIsNew(false);
      })
      .catch(() => setIsNew(true));
  }, []);

  const handleArray = (field: keyof Profile, value: string) => {
    setProfile({
      ...profile,
      [field]: value.split(",").map((s) => s.trim()).filter(Boolean),
    });
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setMsg("");
    try {
      if (isNew) {
        const { data } = await api.post("/profiles/", profile);
        setProfile(data);
        setIsNew(false);
      } else {
        const { data } = await api.put("/profiles/me", profile);
        setProfile(data);
      }
      setMsg("Профиль сохранён");
    } catch {
      setMsg("Ошибка сохранения");
    }
    setSaving(false);
  };

  return (
    <div style={{ maxWidth: 700 }}>
      <h2>Профиль поиска</h2>
      {!profile.is_complete && (
        <p style={{ background: "#fff3cd", padding: 10, borderRadius: 6 }}>
          ⚠️ Заполните все обязательные поля для начала мониторинга
        </p>
      )}
      <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: 14 }}>
        <label>
          Название бизнеса *
          <input
            value={profile.business_name}
            onChange={(e) => setProfile({ ...profile, business_name: e.target.value })}
            required
            style={{ width: "100%", padding: 8 }}
          />
        </label>
        <label>
          Описание
          <textarea
            value={profile.business_description}
            onChange={(e) => setProfile({ ...profile, business_description: e.target.value })}
            rows={3}
            style={{ width: "100%", padding: 8 }}
          />
        </label>
        <label>
          Сфера деятельности *
          <input
            value={profile.business_sector}
            onChange={(e) => setProfile({ ...profile, business_sector: e.target.value })}
            required
            placeholder="Например: общественное питание"
            style={{ width: "100%", padding: 8 }}
          />
        </label>
        <label>
          Товары / услуги * (через запятую)
          <input
            value={profile.products_services.join(", ")}
            onChange={(e) => handleArray("products_services", e.target.value)}
            required
            placeholder="кейтеринг, организация питания, комплексные обеды"
            style={{ width: "100%", padding: 8 }}
          />
        </label>
        <label>
          Целевые регионы * (через запятую)
          <input
            value={profile.target_regions.join(", ")}
            onChange={(e) => handleArray("target_regions", e.target.value)}
            required
            placeholder="Москва, Московская область"
            style={{ width: "100%", padding: 8 }}
          />
        </label>
        <label>
          Типы заказчиков * (через запятую)
          <input
            value={profile.target_customer_types.join(", ")}
            onChange={(e) => handleArray("target_customer_types", e.target.value)}
            required
            placeholder="госкомпании, частные компании"
            style={{ width: "100%", padding: 8 }}
          />
        </label>
        <label>
          Ключевые слова * (через запятую)
          <input
            value={profile.keywords.join(", ")}
            onChange={(e) => handleArray("keywords", e.target.value)}
            required
            placeholder="питание рабочих, комплексные обеды, столовая"
            style={{ width: "100%", padding: 8 }}
          />
        </label>
        <label>
          Стоп-слова (через запятую)
          <input
            value={profile.stop_words.join(", ")}
            onChange={(e) => handleArray("stop_words", e.target.value)}
            placeholder="банкет, VIP, фуршет"
            style={{ width: "100%", padding: 8 }}
          />
        </label>
        <div style={{ display: "flex", gap: 16 }}>
          <label style={{ flex: 1 }}>
            Мин. сумма (руб.)
            <input
              type="number"
              value={profile.min_order_amount ?? ""}
              onChange={(e) =>
                setProfile({ ...profile, min_order_amount: e.target.value ? +e.target.value : null })
              }
              style={{ width: "100%", padding: 8 }}
            />
          </label>
          <label style={{ flex: 1 }}>
            Макс. сумма (руб.)
            <input
              type="number"
              value={profile.max_order_amount ?? ""}
              onChange={(e) =>
                setProfile({ ...profile, max_order_amount: e.target.value ? +e.target.value : null })
              }
              style={{ width: "100%", padding: 8 }}
            />
          </label>
        </div>
        <label>
          Канал получения результатов
          <select
            value={profile.delivery_channel}
            onChange={(e) => setProfile({ ...profile, delivery_channel: e.target.value })}
            style={{ width: "100%", padding: 8 }}
          >
            <option value="both">Telegram + Веб</option>
            <option value="telegram">Только Telegram</option>
            <option value="web">Только Веб</option>
          </select>
        </label>
        {msg && <p style={{ color: msg.includes("Ошибка") ? "red" : "green" }}>{msg}</p>}
        <button type="submit" disabled={saving} style={{ padding: 10 }}>
          {saving ? "Сохраняю..." : isNew ? "Создать профиль" : "Сохранить"}
        </button>
      </form>
    </div>
  );
}
