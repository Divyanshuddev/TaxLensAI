"use client";

import React, { createContext, useContext, useEffect, useState } from "react";

type Lang = "en" | "hi";

const DICT: Record<string, { en: string; hi: string }> = {
  tagline: {
    en: "Upload. Verify. Know What You're Paying For.",
    hi: "अपलोड करें। सत्यापित करें। जानें आप किस चीज़ का भुगतान कर रहे हैं।",
  },
  nav_overview: { en: "Overview", hi: "अवलोकन" },
  nav_scan: { en: "Scan Bill", hi: "बिल स्कैन करें" },
  nav_bills: { en: "Bill History", hi: "बिल इतिहास" },
  nav_tax_intel: { en: "Tax Intelligence", hi: "कर बुद्धिमत्ता" },
  nav_rules: { en: "Government Rules", hi: "सरकारी नियम" },
  nav_calculator: { en: "GST Calculator", hi: "GST कैलकुलेटर" },
  nav_gstin: { en: "GSTIN Verification", hi: "GSTIN सत्यापन" },
  nav_compare: { en: "Compare Bills", hi: "बिल तुलना" },
  nav_complaints: { en: "Complaints", hi: "शिकायतें" },
  nav_assistant: { en: "AI Assistant", hi: "AI सहायक" },
  nav_analytics: { en: "Analytics", hi: "विश्लेषण" },
  nav_business: { en: "Business", hi: "व्यापार" },
  nav_admin: { en: "Admin", hi: "प्रशासन" },
  nav_settings: { en: "Settings", hi: "सेटिंग्स" },
  sign_in: { en: "Sign In", hi: "लॉग इन" },
  get_started: { en: "Get Started", hi: "शुरू करें" },
  sign_out: { en: "Sign Out", hi: "लॉग आउट" },
  search_placeholder: { en: "Search bills, GSTIN, rules…", hi: "बिल, GSTIN, नियम खोजें…" },
  sample_banner: { en: "Sample Demonstration Data", hi: "नमूना प्रदर्शन डेटा" },
};

interface I18nCtx {
  lang: Lang;
  setLang: (l: Lang) => void;
  t: (key: string, fallback?: string) => string;
}

const I18nContext = createContext<I18nCtx>({
  lang: "en",
  setLang: () => {},
  t: (k, f) => f || k,
});

export function I18nProvider({ children }: { children: React.ReactNode }) {
  const [lang, setLangState] = useState<Lang>("en");

  useEffect(() => {
    const saved = typeof window !== "undefined" ? localStorage.getItem("taxlens_lang") : null;
    if (saved === "hi" || saved === "en") setLangState(saved);
  }, []);

  const setLang = (l: Lang) => {
    setLangState(l);
    if (typeof window !== "undefined") {
      localStorage.setItem("taxlens_lang", l);
      document.documentElement.lang = l;
    }
  };

  const t = (key: string, fallback?: string) => DICT[key]?.[lang] ?? fallback ?? key;

  return <I18nContext.Provider value={{ lang, setLang, t }}>{children}</I18nContext.Provider>;
}

export function useI18n() {
  return useContext(I18nContext);
}
