import { useEffect, useRef, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { useLanguage } from "../contexts/LanguageContext";
import logo from "../assets/images/logo.png";
import SiteSearchDialog from "./SiteSearchDialog";
import "../styles/components/navbar.css";

const MEGA_MENUS = {
  platform: {
    label: { tr: "Platform", en: "Platform" },
    items: [
      {
        to: "/tani",
        title: { tr: "Tanı Karar Destek", en: "Diagnostic Decision Support" },
        desc: {
          tr: "75 bentik cins için karar ağacı ve 21 karakterli puanlama motoru.",
          en: "Decision tree & 21-character scoring engine across 75 benthic genera.",
        },
        badge: "NEW",
      },
      {
        to: "/vlm",
        title: { tr: "Görsel Yapay Zekâ", en: "Visual AI Studio" },
        desc: {
          tr: "İnce kesit fotoğraflarından otomatik duvar ve loca çıkarımı.",
          en: "Automated wall & chamber trait extraction from thin-section imagery.",
        },
      },
      {
        to: "/lab",
        title: { tr: "3D Sanal Müze", en: "3D Virtual Museum" },
        desc: {
          tr: "Etkileşimli üç boyutlu foraminifer kavkıları ve kesit inceleme.",
          en: "Interactive 3D foraminifera specimens and cross-section inspection.",
        },
      },
      {
        to: "/vr-geotime",
        title: { tr: "VR GeoTime", en: "VR GeoTime" },
        desc: {
          tr: "12 jeolojik dönemi 360° sahnelerde, ekranda ya da VR gözlükle gez.",
          en: "Visit 12 geological periods in 360° scenes, on screen or with a VR headset.",
        },
        badge: "NEW",
      },
    ],
  },
  research: {
    label: { tr: "Araştırma", en: "Research" },
    items: [
      {
        to: "/jeoloji",
        title: { tr: "Jeolojik Bağlam & Ortamlar", en: "Geology & Environments" },
        desc: {
          tr: "Tanesiyen–Küiziyen kronostratigrafisi ve çökel derinliği profilleri.",
          en: "Thanetian–Cuisian chronostratigraphy and depositional depth records.",
        },
      },
      {
        to: "/haberler",
        title: { tr: "Haberler ve Etkinlikler", en: "News & Events" },
        desc: {
          tr: "STONE Eskişehir Digital Geo Academy saha ve atölye raporları.",
          en: "STONE Eskişehir Digital Geo Academy field & workshop reports.",
        },
        badge: "NEW",
      },
      {
        to: "/hakkinda",
        title: { tr: "Veriseti ve Ontoloji", en: "Dataset & Ontology" },
        desc: {
          tr: "OWL 2 + Neo4j bilgi grafı mimarisi ve bilimsel doğrulama ilkeleri.",
          en: "OWL 2 + Neo4j knowledge graph architecture and validation rules.",
        },
      },
      {
        to: "/iletisim",
        title: { tr: "İletişim ve İş Birliği", en: "Contact & Collaboration" },
        desc: {
          tr: "ESOGÜ Jeoloji Mühendisliği GeoKnow araştırma grubu ile bağlantı kurun.",
          en: "Connect with the ESOGÜ Geological Engineering GeoKnow research group.",
        },
      },
    ],
  },
};

const ALL_NAV_LINKS = [
  { to: "/", key: "nav.home" },
  { to: "/tani", key: "nav.diagnose", badge: "NEW" },
  { to: "/vr-geotime", key: "nav.vrGeotime", badge: "NEW" },
  { to: "/vlm", key: "nav.vlm" },
  { to: "/jeoloji", key: "nav.geology" },
  { to: "/lab", key: "nav.lab" },
  { to: "/haberler", key: "nav.news" },
  { to: "/hakkinda", key: "nav.about" },
  { to: "/iletisim", key: "nav.contact" },
];

function Icon({ name, ...props }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" {...props}>
      {name === "globe" && <><circle cx="12" cy="12" r="9" /><ellipse cx="12" cy="12" rx="4" ry="9" /><path d="M3 12h18" /></>}
      {name === "close" && <path d="m6 6 12 12M18 6 6 18" />}
      {name === "menu" && <path d="M4 7h16M4 12h16M4 17h16" />}
      {name === "search" && <><circle cx="10.5" cy="10.5" r="7" /><path d="m16 16 5 5" /></>}
    </svg>
  );
}

export default function Navbar() {
  const [isMenuOpen, setIsMenuOpen] = useState(false);
  const [openMega, setOpenMega] = useState(null);
  const [isSearchOpen, setIsSearchOpen] = useState(false);
  const [isScrolled, setIsScrolled] = useState(false);
  const headerRef = useRef(null);
  const sentinelRef = useRef(null);
  const toggleRef = useRef(null);
  const searchRef = useRef(null);
  const location = useLocation();
  const { lang, toggleLanguage, t } = useLanguage();

  function closeAll() {
    setIsMenuOpen(false);
    setOpenMega(null);
    setIsSearchOpen(false);
  }

  function handleBrandClick() {
    closeAll();
    if (location.pathname === "/") {
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  }

  function openSearch() {
    setIsMenuOpen(false);
    setOpenMega(null);
    setIsSearchOpen(true);
  }

  function closeSearch() {
    setIsSearchOpen(false);
    searchRef.current?.focus({ preventScroll: true });
  }

  useEffect(() => {
    setIsMenuOpen(false);
    setOpenMega(null);
    setIsSearchOpen(false);
  }, [location.pathname, location.hash, location.search]);

  useEffect(() => {
    const header = headerRef.current;
    if (!header) return undefined;
    const syncHeight = () => {
      const rect = header.getBoundingClientRect();
      const offset = Math.round(rect.height + 24);
      document.documentElement.style.setProperty("--header-height", `${offset}px`);
    };
    syncHeight();
    if (typeof ResizeObserver === "undefined") {
      window.addEventListener("resize", syncHeight);
      return () => window.removeEventListener("resize", syncHeight);
    }
    const observer = new ResizeObserver(syncHeight);
    observer.observe(header);
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    if (typeof IntersectionObserver !== "undefined" && sentinelRef.current) {
      const observer = new IntersectionObserver(([entry]) => setIsScrolled(!entry.isIntersecting));
      observer.observe(sentinelRef.current);
      return () => observer.disconnect();
    }
    const onScroll = () => setIsScrolled(window.scrollY > 8);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    function onPointerDown(event) {
      if (!headerRef.current?.contains(event.target)) {
        setIsMenuOpen(false);
        setOpenMega(null);
      }
    }
    function onShortcut(event) {
      if (!event.defaultPrevented && (event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setIsMenuOpen(false);
        setOpenMega(null);
        setIsSearchOpen(true);
      }
    }
    document.addEventListener("pointerdown", onPointerDown);
    document.addEventListener("keydown", onShortcut);
    return () => {
      document.removeEventListener("pointerdown", onPointerDown);
      document.removeEventListener("keydown", onShortcut);
    };
  }, []);

  function handleEscape(event) {
    if (event.key !== "Escape" || isSearchOpen) return;
    if (openMega) {
      setOpenMega(null);
    } else if (isMenuOpen) {
      setIsMenuOpen(false);
      toggleRef.current?.focus();
    }
  }

  function isActive(to) {
    if (to === "/") return location.pathname === "/";
    if (to === "/haberler" && location.pathname === "/news") return true;
    return location.pathname === to || location.pathname.startsWith(`${to}/`);
  }

  const activeMegaConfig = openMega ? MEGA_MENUS[openMega] : null;

  return (
    <>
      <div ref={sentinelRef} className="navbar-sentinel" aria-hidden="true" />
      <div className="dk-nav-shell">
        <header
          ref={headerRef}
          className={`dk-nav${isScrolled ? " is-scrolled" : ""}${openMega ? " has-mega" : ""}`}
          onKeyDown={handleEscape}
          onMouseLeave={() => setOpenMega(null)}
        >
          <a className="navbar-skip" href="#main-content">
            {lang === "tr" ? "Ana içeriğe atla" : "Skip to main content"}
          </a>

          <div className="dk-nav-bar">
            {/* Left: Clean GeoKnow Logo Only (routes internally to Home "/") */}
            <Link
              className="dk-nav-brand"
              to="/"
              onClick={handleBrandClick}
              aria-label={lang === "tr" ? "GeoKnow ana sayfa" : "GeoKnow home"}
            >
              <img src={logo} alt="GeoKnow" className="dk-nav-logo" width="138" height="46" />
            </Link>

            {/* Right-Aligned Minimal Links + Actions (Docker minimalism) */}
            <div className="dk-nav-right">
              <nav className="dk-nav-links" aria-label={lang === "tr" ? "Ana gezinme" : "Main navigation"}>
                <Link
                  to="/"
                  className="dk-nav-item"
                  aria-current={isActive("/") ? "page" : undefined}
                  onMouseEnter={() => setOpenMega(null)}
                  onClick={handleBrandClick}
                >
                  {t("nav.home")}
                </Link>

                {Object.entries(MEGA_MENUS).map(([key, menu]) => {
                  const isOpen = openMega === key;
                  return (
                    <button
                      key={key}
                      type="button"
                      className={`dk-nav-item dk-nav-mega-trigger${isOpen ? " is-open" : ""}`}
                      aria-expanded={isOpen}
                      aria-controls={`dk-mega-${key}`}
                      onMouseEnter={() => setOpenMega(key)}
                      onClick={() => setOpenMega(prev => (prev === key ? null : key))}
                    >
                      <span>{menu.label[lang]}</span>
                    </button>
                  );
                })}

                <Link
                  to="/tani"
                  className="dk-nav-item"
                  aria-current={isActive("/tani") ? "page" : undefined}
                  onMouseEnter={() => setOpenMega(null)}
                  onClick={closeAll}
                >
                  {t("nav.diagnose")}
                </Link>
                <Link
                  to="/vr-geotime"
                  className="dk-nav-item"
                  aria-current={isActive("/vr-geotime") ? "page" : undefined}
                  onMouseEnter={() => setOpenMega(null)}
                  onClick={closeAll}
                >
                  {t("nav.vrGeotime")}{" "}
                  <span className="dk-mega-new">NEW</span>
                </Link>
                <Link
                  to="/jeoloji"
                  className="dk-nav-item dk-nav-item-wide"
                  aria-current={isActive("/jeoloji") ? "page" : undefined}
                  onMouseEnter={() => setOpenMega(null)}
                  onClick={closeAll}
                >
                  {t("nav.geology")}
                </Link>
                <Link
                  to="/haberler"
                  className="dk-nav-item dk-nav-item-wide"
                  aria-current={isActive("/haberler") ? "page" : undefined}
                  onMouseEnter={() => setOpenMega(null)}
                  onClick={closeAll}
                >
                  {lang === "tr" ? "Haberler" : "News"}
                </Link>
              </nav>

              <div className="dk-nav-actions">
                <button
                  ref={searchRef}
                  type="button"
                  className="dk-nav-ghost-icon"
                  onClick={openSearch}
                  aria-label={lang === "tr" ? "Sitede ara" : "Search the site"}
                  aria-haspopup="dialog"
                  aria-expanded={isSearchOpen}
                  title={lang === "tr" ? "Sitede ara (Ctrl+K)" : "Search the site (Ctrl+K)"}
                >
                  <Icon name="search" />
                </button>

                <button
                  type="button"
                  className="dk-nav-outline-btn dk-nav-lang-btn"
                  onClick={toggleLanguage}
                  aria-label={lang === "tr" ? "Switch to English" : "Türkçeye geç"}
                  title={lang === "tr" ? "Switch to English" : "Türkçeye geç"}
                >
                  <span>{lang === "tr" ? "TR" : "EN"}</span>
                </button>

                <Link to="/tani?mode=wizard" className="dk-btn dk-nav-primary-btn" onClick={closeAll}>
                  <span>{lang === "tr" ? "Tanı Başlat" : "Start Diagnosis"}</span>
                </Link>

                <button
                  ref={toggleRef}
                  type="button"
                  className="dk-nav-outline-btn dk-nav-menu-btn"
                  onClick={() => {
                    setOpenMega(null);
                    setIsMenuOpen(open => !open);
                  }}
                  aria-label={lang === "tr" ? (isMenuOpen ? "Menüyü kapat" : "Menüyü aç") : (isMenuOpen ? "Close menu" : "Open menu")}
                  aria-expanded={isMenuOpen}
                  aria-controls="site-navigation"
                >
                  <Icon name={isMenuOpen ? "close" : "menu"} />
                </button>
              </div>
            </div>
          </div>

          {/* Clean Borderless Mega Menu Panel (Docker Products dropdown language) */}
          {activeMegaConfig && (
            <div id={`dk-mega-${openMega}`} className="dk-mega-panel" role="region" aria-label={activeMegaConfig.label[lang]}>
              <div className="dk-mega-kicker">{activeMegaConfig.label[lang]}</div>
              <div className="dk-mega-grid">
                {activeMegaConfig.items.map(item => (
                  <Link
                    key={item.to}
                    to={item.to}
                    className={`dk-mega-item${isActive(item.to) ? " is-active" : ""}`}
                    onClick={closeAll}
                  >
                    <div className="dk-mega-head">
                      <span className="dk-mega-title">{item.title[lang]}</span>
                      {item.badge && <span className="dk-mega-new">{item.badge}</span>}
                    </div>
                    <p className="dk-mega-desc">{item.desc[lang]}</p>
                  </Link>
                ))}
              </div>
              <div className="dk-mega-footer">
                <span className="dk-mega-meta">
                  {lang === "tr"
                    ? "PALEOSEN–EOSEN · 75 BENTİK CİNS · CANLI WORMS"
                    : "PALEOCENE–EOCENE · 75 BENTHIC GENERA · LIVE WORMS"}
                </span>
                <Link to="/arama" className="dk-mono-link" onClick={closeAll}>
                  <span>{lang === "tr" ? "Tüm arşivde ara" : "Search full archive"}</span>
                </Link>
              </div>
            </div>
          )}

          {/* Mobile Drawer */}
          {isMenuOpen && (
            <nav id="site-navigation" className="dk-mobile-drawer" aria-label={lang === "tr" ? "Mobil menü" : "Mobile menu"}>
              <ul className="dk-mobile-list">
                {ALL_NAV_LINKS.map(item => (
                  <li key={item.to}>
                    <Link
                      to={item.to}
                      className="dk-mobile-link"
                      aria-current={isActive(item.to) ? "page" : undefined}
                      onClick={closeAll}
                    >
                      <span>{t(item.key)}</span>
                      {item.badge && <span className="dk-mega-new">{item.badge}</span>}
                    </Link>
                  </li>
                ))}
              </ul>
              <div className="dk-mobile-tools">
                <button type="button" className="dk-nav-outline-btn" onClick={openSearch}>
                  <Icon name="search" />
                  <span>{lang === "tr" ? "Sitede Ara" : "Search"}</span>
                </button>
                <button type="button" className="dk-nav-outline-btn" onClick={toggleLanguage}>
                  <Icon name="globe" />
                  <span>{lang === "tr" ? "English" : "Türkçe"}</span>
                </button>
              </div>
            </nav>
          )}
        </header>
      </div>
      {isSearchOpen && <SiteSearchDialog onClose={closeSearch} />}
    </>
  );
}
