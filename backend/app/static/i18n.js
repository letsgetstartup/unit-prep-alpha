/**
 * Internationalization (i18n) module for Unit Prep Alpha.
 * Supports English (LTR) and Hebrew (RTL).
 */
const I18n = (() => {
  const RTL_LANGS = ["he"];
  let currentLang = localStorage.getItem("upa_lang") || "en";
  let strings = {};

  async function load(lang) {
    try {
      const res = await fetch(`/static/locales/${lang}.json`);
      if (!res.ok) throw new Error("Locale not found");
      strings = await res.json();
      currentLang = lang;
      localStorage.setItem("upa_lang", lang);
      applyDirection();
    } catch {
      if (lang !== "en") await load("en");
    }
  }

  function t(key) {
    return strings[key] || key;
  }

  function applyDirection() {
    const isRTL = RTL_LANGS.includes(currentLang);
    document.documentElement.dir = isRTL ? "rtl" : "ltr";
    document.documentElement.lang = currentLang;
  }

  function getLang() {
    return currentLang;
  }

  function isRTL() {
    return RTL_LANGS.includes(currentLang);
  }

  async function init() {
    await load(currentLang);
  }

  return { init, load, t, getLang, isRTL };
})();
