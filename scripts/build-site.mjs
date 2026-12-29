// Builds one static page per language from site/index.html and scripts/site-i18n.mjs,
// so search engines can index every language. Run: node scripts/build-site.mjs
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { translations } from "./site-i18n.mjs";

const ORIGIN = "https://vovoci.com";
const LANGS = ["en", "zh-TW", "ko", "ja", "th"];
const LABELS = { en: "EN", "zh-TW": "繁中", ko: "한국어", ja: "日本語", th: "ไทย" };
const OG_LOCALES = { en: "en_US", "zh-TW": "zh_TW", ko: "ko_KR", ja: "ja_JP", th: "th_TH" };
const root = new URL("../", import.meta.url);
const read = (path) => readFileSync(new URL(path, root), "utf8").replace(/\r\n/g, "\n");
const write = (path, text) => writeFileSync(new URL(path, root), text.replace(/\n/g, "\r\n"));
const version = read("app.py").match(/^APP_VERSION = "([\d.]+)"/m)[1];
const pathFor = (lang) => (lang === "en" ? "/" : `/${lang}/`);
const escape = (text) => text.replace(/&(?!\w+;)/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
// Screenshots exist in English and Traditional Chinese.
const imageLang = (lang) => (lang === "zh-TW" ? "zh" : "en");

function text(lang, key) {
  const value = translations[lang][key] ?? translations.en[key];
  if (value === undefined) throw new Error(`Missing text: ${key}`);
  return value;
}

function seo(lang) {
  const url = ORIGIN + pathFor(lang);
  const title = escape(text(lang, "meta.title"));
  const description = escape(text(lang, "meta.description"));
  const image = `${ORIGIN}/og-${imageLang(lang)}.jpg`;
  const plain = (key) => text(lang, key).replace(/<[^>]+>/g, "");
  const data = {
    "@context": "https://schema.org",
    "@graph": [
      { "@type": "Organization", "@id": `${ORIGIN}/#org`, name: "OceanAds", url: "https://oceanads.org/" },
      { "@type": "WebSite", "@id": `${ORIGIN}/#site`, name: "VOVOCI", url: `${ORIGIN}/`, publisher: { "@id": `${ORIGIN}/#org` } },
      {
        "@type": "SoftwareApplication", name: "VOVOCI", url, description: text(lang, "meta.description"), inLanguage: lang,
        applicationCategory: "UtilitiesApplication", operatingSystem: "Windows 10, Windows 11, macOS, Linux",
        softwareVersion: version, image, screenshot: `${ORIGIN}/app-light-${imageLang(lang)}.webp`,
        downloadUrl: "https://github.com/lovemage/vovoci/releases/latest", license: "https://www.apache.org/licenses/LICENSE-2.0",
        sameAs: "https://github.com/lovemage/vovoci", isAccessibleForFree: true,
        featureList: [1, 2, 3, 4, 5, 6].map((n) => plain(`news.${n}t`)),
        offers: { "@type": "Offer", price: "0", priceCurrency: "USD" }, publisher: { "@id": `${ORIGIN}/#org` },
      },
      {
        "@type": "FAQPage", inLanguage: lang,
        mainEntity: [1, 2, 3, 4, 5, 6, 7].map((n) => ({
          "@type": "Question", name: plain(`faq.q${n}`), acceptedAnswer: { "@type": "Answer", text: plain(`faq.a${n}`) },
        })),
      },
    ],
  };
  return [
    `<title>${title}</title>`,
    `<meta name="description" content="${description}">`,
    `<meta name="robots" content="index, follow, max-image-preview:large">`,
    `<link rel="canonical" href="${url}">`,
    ...LANGS.map((other) => `<link rel="alternate" hreflang="${other}" href="${ORIGIN}${pathFor(other)}">`),
    `<link rel="alternate" hreflang="x-default" href="${ORIGIN}/">`,
    `<meta property="og:type" content="website">`,
    `<meta property="og:site_name" content="VOVOCI">`,
    `<meta property="og:locale" content="${OG_LOCALES[lang]}">`,
    `<meta property="og:url" content="${url}">`,
    `<meta property="og:title" content="${title}">`,
    `<meta property="og:description" content="${description}">`,
    `<meta property="og:image" content="${image}">`,
    `<meta property="og:image:width" content="1200">`,
    `<meta property="og:image:height" content="630">`,
    `<meta property="og:image:alt" content="${escape(text(lang, "alt.hero"))}">`,
    `<meta name="twitter:card" content="summary_large_image">`,
    `<meta name="twitter:title" content="${title}">`,
    `<meta name="twitter:description" content="${description}">`,
    `<meta name="twitter:image" content="${image}">`,
    `<script type="application/ld+json">${JSON.stringify(data).replace(/</g, "\\u003c")}</script>`,
  ].map((line) => `  ${line}`).join("\n");
}

function page(template, lang) {
  return template
    .replace(/<html lang="[^"]*">/, `<html lang="${lang}">`)
    .replace(/<!-- seo:start -->[\s\S]*?<!-- seo:end -->/, () => `<!-- seo:start -->\n${seo(lang)}\n  <!-- seo:end -->`)
    .replace(/(<(\w+)\b[^>]*\sdata-i18n="([^"]+)"[^>]*>)[\s\S]*?(<\/\2>)/g, (_all, open, _tag, key, close) => open + escape(text(lang, key)) + close)
    .replace(/(<(\w+)\b[^>]*\sdata-i18n-html="([^"]+)"[^>]*>)[\s\S]*?(<\/\2>)/g, (_all, open, _tag, key, close) => open + text(lang, key) + close)
    .replace(/alt="[^"]*" data-i18n-alt="([^"]+)"/g, (_all, key) => `alt="${escape(text(lang, key))}" data-i18n-alt="${key}"`)
    .replace(/(src="\/(?:hero|parrot-states|app-alerts|app-light)-)(?:en|zh)\.webp/g, `$1${imageLang(lang)}.webp`)
    .replace(/(<span class="lang-current-label">)[^<]*/, `$1${LABELS[lang]}`)
    .replace(/class="lang-option( nav-mobile-lang-opt)?(?: active)?" data-lang="([^"]+)"/g,
      (_all, extra, other) => `class="lang-option${extra ?? ""}${other === lang ? " active" : ""}" data-lang="${other}"`)
    .replace(/(class="hero-version">[^<]*<strong>)v[\d.]+/, `$1v${version}`);
}

const template = read("site/index.html");
for (const lang of LANGS) {
  if (lang !== "en") mkdirSync(new URL(`site/${lang}/`, root), { recursive: true });
  write(lang === "en" ? "site/index.html" : `site/${lang}/index.html`, page(template, lang));
}

const today = new Date().toISOString().slice(0, 10);
const alternates = [...LANGS.map((lang) => [lang, pathFor(lang)]), ["x-default", "/"]]
  .map(([lang, path]) => `    <xhtml:link rel="alternate" hreflang="${lang}" href="${ORIGIN}${path}"/>`).join("\n");
write("site/sitemap.xml", `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">
${LANGS.map((lang) => `  <url>\n    <loc>${ORIGIN}${pathFor(lang)}</loc>\n    <lastmod>${today}</lastmod>\n${alternates}\n  </url>`).join("\n")}
</urlset>
`);
console.log(`Built ${LANGS.length} pages for v${version}`);
