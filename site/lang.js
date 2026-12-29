/* Language menu, and the visitor's language on the first visit to the home page. */
(() => {
  const LANGS = ["en", "zh-TW", "ko", "ja", "th"];
  const pathFor = (lang) => (lang === "en" ? "/" : `/${lang}/`);
  const read = () => { try { return localStorage.getItem("vovoci-lang"); } catch { return null; } };
  const save = (lang) => { try { localStorage.setItem("vovoci-lang", lang); } catch { /* private mode */ } };

  if (location.pathname === "/" || location.pathname === "/index.html") {
    const asked = new URLSearchParams(location.search).get("lang");
    const browser = navigator.language || "en";
    const match = (value) => LANGS.find((lang) => lang === value) || LANGS.find((lang) => lang === value.split("-")[0]);
    const lang = (asked && match(asked)) || read() || match(browser) || "en";
    if (LANGS.includes(lang) && lang !== "en") {
      location.replace(pathFor(lang) + location.hash);
      return;
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll(".lang-option").forEach((link) => {
      link.addEventListener("click", () => save(link.dataset.lang));
    });
    const switcher = document.querySelector(".lang-switcher");
    const button = document.querySelector(".lang-current");
    if (!switcher || !button) return;
    const setOpen = (open) => {
      switcher.classList.toggle("open", open);
      button.setAttribute("aria-expanded", String(open));
    };
    button.addEventListener("click", (event) => {
      event.stopPropagation();
      setOpen(!switcher.classList.contains("open"));
    });
    document.addEventListener("click", () => setOpen(false));
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && switcher.classList.contains("open")) {
        setOpen(false);
        button.focus();
      }
    });
  });
})();
