import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import logo from "../assets/images/logo.png";
import { useLanguage } from "../contexts/LanguageContext";
import { useTheme } from "../contexts/ThemeContext";
import "../styles/components/footer.css";

const FOOTER_COLUMNS = [
  {
    heading: { tr: "Platform", en: "Platform" },
    links: [
      { to: "/", tr: "Ana Sayfa", en: "Home" },
      { to: "/tani", tr: "Tanı Karar Destek", en: "Diagnosis Engine" },
      { to: "/vlm", tr: "Görsel Yapay Zekâ", en: "Visual AI Studio" },
      { to: "/lab", tr: "3D Sanal Müze", en: "3D Virtual Museum" },
    ],
  },
  {
    heading: { tr: "Araştırma", en: "Research" },
    links: [
      { to: "/jeoloji", tr: "Jeoloji ve Ortamlar", en: "Geology & Environments" },
      { to: "/vr-geotime", tr: "VR GeoTime", en: "VR GeoTime" },
      { to: "/arama", tr: "Arşivde Ara", en: "Search Archive" },
    ],
  },
  {
    heading: { tr: "Etkinlikler", en: "Dispatches" },
    links: [
      { to: "/haberler", tr: "Haberler ve Etkinlikler", en: "News & Events" },
      { to: "/haberler#day-1", tr: "STONE Eskişehir", en: "STONE Eskişehir" },
      { to: "/haberler#day-2", tr: "Yazılıkaya Saha Günü", en: "Yazılıkaya Field Day" },
    ],
  },
  {
    heading: { tr: "GeoKnow", en: "GeoKnow" },
    links: [
      { to: "/hakkinda", tr: "Proje ve Ontoloji", en: "Project & Ontology" },
      { to: "/iletisim", tr: "İletişim", en: "Contact" },
      { to: "/tani", tr: "v33 Karar Ağacı", en: "v33 Decision Tree" },
    ],
  },
];

const RELEASE_TAG = process.env.REACT_APP_RELEASE_TAG || "v33";
const HEALTH_URL = (process.env.REACT_APP_API_URL || "") + "/api/health";

function Footer() {
  const { t, lang, toggleLanguage } = useLanguage();
  const { theme, toggleTheme } = useTheme();
  const year = new Date().getFullYear();
  const [showTop, setShowTop] = useState(false);
  const [healthRelease, setHealthRelease] = useState(null);

  useEffect(() => {
    const onScroll = () => setShowTop(window.scrollY > 420);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    let cancelled = false;
    fetch(HEALTH_URL)
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (!cancelled && data) {
          setHealthRelease({
            tag: data.graph?.tag || data.api?.tag || RELEASE_TAG,
            dataSha256: data.graph?.dataSha256 || data.api?.dataSha256 || null,
            status: data.status || "ok",
          });
        }
      })
      .catch(() => {});
    return () => { cancelled = true; };
  }, []);

  const scrollToTop = () => {
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  return (
    <footer className="site-footer">
      {showTop && (
        <button
          type="button"
          className="ms-back-to-top"
          onClick={scrollToTop}
          aria-label={lang === "tr" ? "Sayfa başına dön" : "Back to top"}
        >
          <span aria-hidden="true">↑</span>
          <span>{lang === "tr" ? "Yukarı" : "Top"}</span>
        </button>
      )}

      <div className="site-footer-inner">
        <div className="site-footer-brand-row">
          <div className="site-footer-brand">
            <img src={logo} alt="GeoKnow" width="104" height="44" loading="lazy" />
            <div>
              <p className="site-footer-title">{t("footer.title")}</p>
              <p className="site-footer-meta">{t("footer.lab")} · {t("footer.uni")}</p>
            </div>
          </div>
          <p className="site-footer-version" data-testid="release-version">
            GeoKnow {healthRelease?.tag || RELEASE_TAG}
            {healthRelease?.dataSha256 ? ` · ${healthRelease.dataSha256.slice(0, 8)}` : ""}
            {healthRelease?.status === "version_mismatch" ? " (version mismatch)" : ""}
          </p>
        </div>

        <nav className="site-footer-columns" aria-label={lang === "tr" ? "Alt bilgi bağlantıları" : "Footer links"}>
          {FOOTER_COLUMNS.map(column => (
            <div className="site-footer-column" key={column.heading.en}>
              <h2>{column.heading[lang]}</h2>
              <ul>
                {column.links.map(link => (
                  <li key={`${column.heading.en}-${link.to}-${link.en}`}>
                    <Link to={link.to}>{link[lang]}</Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}
          <div className="site-footer-column">
            <h2>{lang === "tr" ? "Kurum" : "Institution"}</h2>
            <ul>
              <li><span>{t("footer.uni")}</span></li>
              <li><span>{lang === "tr" ? "Jeoloji Mühendisliği Bölümü" : "Dept. of Geological Engineering"}</span></li>
              <li><a href="mailto:kokur@ogu.edu.tr">kokur@ogu.edu.tr</a></li>
            </ul>
          </div>
        </nav>

        <div className="site-footer-bottom">
          <p className="site-footer-copy">© GeoKnow {year} · {t("footer.rights")}</p>
          <p className="site-footer-disclaimer">{t("warning.disclaimer")}</p>
          <div className="site-footer-toggles">
            <button
              type="button"
              className="site-footer-mono-btn"
              onClick={toggleLanguage}
              aria-label={lang === "tr" ? "Switch to English" : "Türkçeye geç"}
            >
              {lang === "tr" ? "LANG: TR" : "LANG: EN"}
            </button>
            <button
              type="button"
              className="site-footer-mono-btn"
              onClick={toggleTheme}
              aria-pressed={theme === "dark"}
            >
              {theme === "dark" ? (lang === "tr" ? "TEMA: KOYU" : "THEME: DARK") : (lang === "tr" ? "TEMA: AÇIK" : "THEME: LIGHT")}
            </button>
            <button
              type="button"
              className="site-footer-mono-btn"
              onClick={scrollToTop}
            >
              ↑ {lang === "tr" ? "BAŞA DÖN" : "TOP"}
            </button>
          </div>
        </div>
      </div>
    </footer>
  );
}

export default Footer;
