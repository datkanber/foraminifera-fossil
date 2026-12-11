import { useEffect, useRef, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { useLanguage } from "../contexts/LanguageContext";
import { useTheme } from "../contexts/ThemeContext";
import logo from "../assets/images/logo.png";
import SiteSearchDialog from "./SiteSearchDialog";
import "../styles/components/navbar.css";

const navigation = [
  { to: "/", key: "nav.home" },
  { to: "/haberler", key: "nav.news" },
  { to: "/tani", key: "nav.diagnose" },
  { to: "/vlm", key: "nav.vlm" },
  { to: "/jeoloji", key: "nav.geology" },
  { to: "/lab", key: "nav.lab" },
  { to: "/vr-geotime", key: "nav.vrGeotime" },
  { to: "/hakkinda", key: "nav.about" },
  { to: "/iletisim", key: "nav.contact" },
];
const primaryNavigation = navigation.slice(0, 6);
const secondaryNavigation = navigation.slice(6);

// Change the ID when publishing a new announcement so it appears again.
const announcement = {
  id: "geoknow:announcement:stone-eskisehir-2026",
  to: "/haberler",
  tr: {
    message: "STONE Eskişehir Digital Geo Academy — Saha ve laboratuvar notları yayımlandı.",
    link: "Raporu oku",
  },
  en: {
    message: "STONE Eskişehir Digital Geo Academy — Field & lab highlights published.",
    link: "Read report",
  },
};

function Icon({ name, ...props }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" {...props}>
      {name === "globe" && <><circle cx="12" cy="12" r="9" /><ellipse cx="12" cy="12" rx="4" ry="9" /><path d="M3 12h18" /></>}
      {name === "chevron" && <path d="m7 10 5 5 5-5" />}
      {name === "close" && <path d="m6 6 12 12M18 6 6 18" />}
      {name === "menu" && <path d="M4 6h16M4 12h16M4 18h16" />}
      {name === "search" && <><circle cx="10.5" cy="10.5" r="7" /><path d="m16 16 5 5" /></>}
      {name === "moon" && <path d="M21 12.8A8.5 8.5 0 1 1 11.2 3a6.5 6.5 0 0 0 9.8 9.8Z" />}
      {name === "sun" && <><circle cx="12" cy="12" r="4" /><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" /></>}
    </svg>
  );
}

function NavbarClock({ lang }) {
  const [now, setNow] = useState(() => new Date());

  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(id);
  }, []);

  const locale = lang === "tr" ? "tr-TR" : "en-GB";
  const timeText = new Intl.DateTimeFormat(locale, {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
  }).format(now);
  const dateText = new Intl.DateTimeFormat(locale, {
    day: "numeric",
    month: "short",
    year: "numeric",
  }).format(now);
  const fullLabel = new Intl.DateTimeFormat(locale, {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
  }).format(now);

  return (
    <time
      className="navbar-clock"
      dateTime={now.toISOString()}
      title={fullLabel}
      aria-label={fullLabel}
    >
      <span className="navbar-clock-date">{dateText}</span>
      <span className="navbar-clock-sep" aria-hidden="true">·</span>
      <span className="navbar-clock-time">{timeText}</span>
    </time>
  );
}

export default function Navbar() {
  const [isMenuOpen, setIsMenuOpen] = useState(false);
  const [isSearchOpen, setIsSearchOpen] = useState(false);
  const [isScrolled, setIsScrolled] = useState(false);
  const [isAnnouncementVisible, setIsAnnouncementVisible] = useState(() => {
    try {
      return sessionStorage.getItem(announcement.id) !== "dismissed";
    } catch {
      return true;
    }
  });
  const headerRef = useRef(null);
  const sentinelRef = useRef(null);
  const brandRef = useRef(null);
  const toggleRef = useRef(null);
  const exploreRef = useRef(null);
  const searchRef = useRef(null);
  const location = useLocation();
  const { lang, toggleLanguage, t } = useLanguage();
  const { theme, toggleTheme } = useTheme();
  const isDark = theme === "dark";
  const text = announcement[lang];

  function closeMenus() {
    setIsMenuOpen(false);
    setIsSearchOpen(false);
    exploreRef.current?.removeAttribute("open");
  }

  function openSearch() {
    setIsMenuOpen(false);
    exploreRef.current?.removeAttribute("open");
    setIsSearchOpen(true);
  }

  function closeSearch() {
    setIsSearchOpen(false);
    searchRef.current?.focus({ preventScroll: true });
  }

  useEffect(() => {
    setIsMenuOpen(false);
    setIsSearchOpen(false);
    exploreRef.current?.removeAttribute("open");
  }, [location.pathname, location.hash, location.search]);

  useEffect(() => {
    const header = headerRef.current;
    if (!header) return undefined;
    const syncHeight = () => document.documentElement.style.setProperty("--header-height", `${header.getBoundingClientRect().height}px`);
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
    if (typeof IntersectionObserver !== "undefined") {
      const observer = new IntersectionObserver(([entry]) => setIsScrolled(!entry.isIntersecting));
      observer.observe(sentinelRef.current);
      return () => observer.disconnect();
    }
    function onScroll() {
      setIsScrolled(window.scrollY > 4);
    }
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    function onPointerDown(event) {
      if (!headerRef.current?.contains(event.target)) {
        setIsMenuOpen(false);
        exploreRef.current?.removeAttribute("open");
      }
    }
    function onShortcut(event) {
      if (!event.defaultPrevented && (event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setIsMenuOpen(false);
        exploreRef.current?.removeAttribute("open");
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
    if (exploreRef.current?.open) {
      exploreRef.current.removeAttribute("open");
      exploreRef.current.querySelector("summary").focus();
    } else if (isMenuOpen) {
      setIsMenuOpen(false);
      toggleRef.current?.focus();
    }
  }

  function dismissAnnouncement() {
    setIsAnnouncementVisible(false);
    try {
      sessionStorage.setItem(announcement.id, "dismissed");
    } catch {
      // Dismissal still works when browser storage is unavailable.
    }
    brandRef.current?.focus({ preventScroll: true });
  }

  function isActive(to) {
    if (to === "/") return location.pathname === "/";
    if (to === "/haberler" && location.pathname === "/news") return true;
    return location.pathname === to || location.pathname.startsWith(`${to}/`);
  }

  function navigationLink(item, className = "") {
    return (
      <Link key={item.to} to={item.to} className={`navbar-link${className ? ` ${className}` : ""}`} aria-current={isActive(item.to) ? "page" : undefined} onClick={closeMenus}>
        {t(item.key)}
      </Link>
    );
  }

  return (
    <>
      <div ref={sentinelRef} className="navbar-sentinel" aria-hidden="true" />
      <header className={`navbar${isScrolled ? " is-scrolled" : ""}`} ref={headerRef} onKeyDown={handleEscape}>
        <a className="navbar-skip" href="#main-content">{lang === "tr" ? "Ana içeriğe atla" : "Skip to main content"}</a>

        {/* Tier 1: Institutional Observatory Utility Strip */}
        <div className="navbar-masthead-bar">
          <div className="navbar-masthead-inner">
            <div className="navbar-masthead-left">
              <span className="navbar-inst-tag">
                <span className="navbar-inst-dot" aria-hidden="true" />
                <span>{lang === "tr" ? "ESOGÜ · Paleosen–Eosen Ontoloji Arşivi" : "ESOGÜ · Paleocene–Eocene Ontology Archive"}</span>
              </span>
              {isAnnouncementVisible && (
                <aside className="navbar-masthead-notice" aria-label={lang === "tr" ? "GeoKnow duyurusu" : "GeoKnow announcement"}>
                  <span className="navbar-masthead-sep" aria-hidden="true">/</span>
                  <span className="navbar-masthead-notice-text">{text.message}</span>
                  <Link to={announcement.to} onClick={closeMenus} className="navbar-masthead-link">
                    {text.link} <span aria-hidden="true">↗</span>
                  </Link>
                  <button
                    type="button"
                    className="navbar-announcement-close"
                    onClick={dismissAnnouncement}
                    aria-label={lang === "tr" ? "Duyuruyu kapat" : "Dismiss announcement"}
                  >
                    <Icon name="close" />
                  </button>
                </aside>
              )}
            </div>

            <div className="navbar-masthead-right">
              <button
                ref={searchRef}
                type="button"
                className="navbar-util-btn"
                onClick={openSearch}
                aria-label={lang === "tr" ? "Sitede ara" : "Search the site"}
                aria-haspopup="dialog"
                aria-expanded={isSearchOpen}
                title={lang === "tr" ? "Sitede ara (Ctrl+K)" : "Search the site (Ctrl+K)"}
              >
                <Icon name="search" />
                <span>{lang === "tr" ? "Ara" : "Search"}</span>
                <kbd className="navbar-kbd">Ctrl K</kbd>
              </button>
              <button
                type="button"
                className="navbar-util-btn"
                onClick={toggleLanguage}
                aria-label={lang === "tr" ? "Switch to English" : "Türkçeye geç"}
                title={lang === "tr" ? "Switch to English" : "Türkçeye geç"}
              >
                <Icon name="globe" />
                <span>{lang === "tr" ? "TR" : "EN"}</span>
              </button>
              <button
                type="button"
                className="navbar-util-btn navbar-util-icon"
                onClick={toggleTheme}
                aria-pressed={isDark}
                aria-label={
                  lang === "tr"
                    ? (isDark ? "Açık temaya geç" : "Koyu temaya geç")
                    : (isDark ? "Switch to light mode" : "Switch to dark mode")
                }
                title={
                  lang === "tr"
                    ? (isDark ? "Açık mod" : "Koyu mod")
                    : (isDark ? "Light mode" : "Dark mode")
                }
              >
                <Icon name={isDark ? "sun" : "moon"} />
              </button>
              <NavbarClock lang={lang} />
            </div>
          </div>
        </div>

        {/* Tier 2: Main Architectural Navigation Bar */}
        <div className="navbar-container">
          <button
            ref={toggleRef}
            type="button"
            className="navbar-toggle"
            onClick={() => setIsMenuOpen(open => !open)}
            aria-label={lang === "tr" ? (isMenuOpen ? "Menüyü kapat" : "Menüyü aç") : (isMenuOpen ? "Close menu" : "Open menu")}
            aria-expanded={isMenuOpen}
            aria-controls="site-navigation"
          >
            <Icon name={isMenuOpen ? "close" : "menu"} />
          </button>

          <Link ref={brandRef} className="navbar-brand" to="/" onClick={closeMenus} aria-label={lang === "tr" ? "GeoKnow ana sayfa" : "GeoKnow home"}>
            <img src={logo} alt="GeoKnow" className="navbar-logo" width="120" height="50" />
            <span className="navbar-brand-meta" aria-hidden="true">
              <span className="navbar-brand-wordmark">GEOKNOW</span>
              <span className="navbar-brand-sub">{lang === "tr" ? "Mikropaleontoloji" : "Micropaleontology"}</span>
            </span>
          </Link>

          <nav id="site-navigation" className={`navbar-menu${isMenuOpen ? " navbar-menu-open" : ""}`} aria-label={lang === "tr" ? "Ana gezinme" : "Main navigation"}>
            {primaryNavigation.map(item => navigationLink(item))}
            {secondaryNavigation.map(item => navigationLink(item, "navbar-secondary-link"))}
          </nav>

          <div className="navbar-actions">
            <details className="navbar-explore" ref={exploreRef}>
              <summary>{lang === "tr" ? "Dizin" : "Index"}<Icon name="chevron" /></summary>
              <nav className="navbar-explore-panel" data-heading={lang === "tr" ? "GeoKnow Dizini" : "GeoKnow Directory"} aria-label={lang === "tr" ? "Tüm GeoKnow sayfaları" : "All GeoKnow pages"}>
                {navigation.map(item => navigationLink(item))}
              </nav>
            </details>

            <Link to="/tani" className="navbar-cta" onClick={closeMenus}>
              <span>{lang === "tr" ? "Tanı Başlat" : "Diagnose"}</span>
              <span aria-hidden="true">↗</span>
            </Link>
          </div>
        </div>
      </header>
      {isSearchOpen && <SiteSearchDialog onClose={closeSearch} />}
    </>
  );
}
