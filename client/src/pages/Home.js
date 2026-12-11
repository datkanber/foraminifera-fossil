import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { useLanguage } from "../contexts/LanguageContext";
import TypewriterText from "../components/ms/TypewriterText";
import { dayTwoPhotos } from "../data/fieldPhotos";
import workshopPhoto from "../assets/photos/1792745417607.jpg";
import collectionPhoto from "../assets/photos/1792745403944.jpg";
import foram1 from "../assets/images/foram1.jpg";
import thinSectionVisual from "../assets/images/generated/thin-section.jpg";
import shellCutawayVisual from "../assets/images/generated/shell-cutaway.jpg";
import carbonateStrataVisual from "../assets/images/generated/carbonate-strata.jpg";
import decisionSupportVisual from "../assets/images/decision-support.svg";
import amphisteginaImg from "../assets/hyaline/amphistegina.png";
import heterosteginaImg from "../assets/hyaline/heterostegina.png";
import discocyclinaImg from "../assets/hyaline/discocyclina.png";
import lepidocyclinaImg from "../assets/hyaline/lepidocyclina.png";
import orbitoclypeusImg from "../assets/hyaline/orbitoclypeus.png";
import asterocyclinaImg from "../assets/hyaline/asterocyclina.png";
import Reveal from "../components/ms/Reveal";
import "../styles/pages/home.css";

const featuredTaxa = [
  {
    plate: "PL. I",
    name: "Amphistegina",
    img: amphisteginaImg,
    age: { tr: "İlerdiyen – Küiziyen", en: "Ilerdian – Cuisian" },
    zone: { tr: "Sığ Karbonat Rampası", en: "Shallow Carbonate Ramp" },
  },
  {
    plate: "PL. II",
    name: "Heterostegina",
    img: heterosteginaImg,
    age: { tr: "Küiziyen – Orta Eosen", en: "Cuisian – Middle Eocene" },
    zone: { tr: "İç / Orta Şelf", en: "Inner / Middle Shelf" },
  },
  {
    plate: "PL. III",
    name: "Discocyclina",
    img: discocyclinaImg,
    age: { tr: "Tanesiyen – Küiziyen", en: "Thanetian – Cuisian" },
    zone: { tr: "Orta – Dış Şelf", en: "Middle – Outer Shelf" },
  },
  {
    plate: "PL. IV",
    name: "Orbitoclypeus",
    img: orbitoclypeusImg,
    age: { tr: "Tanesiyen – İlerdiyen", en: "Thanetian – Ilerdian" },
    zone: { tr: "Düşük Enerjili Rampa", en: "Low-Energy Ramp" },
  },
  {
    plate: "PL. V",
    name: "Asterocyclina",
    img: asterocyclinaImg,
    age: { tr: "İlerdiyen – Küiziyen", en: "Ilerdian – Cuisian" },
    zone: { tr: "Orta Rampa Fasiyesi", en: "Mid-Ramp Facies" },
  },
  {
    plate: "PL. VI",
    name: "Lepidocyclina",
    img: lepidocyclinaImg,
    age: { tr: "Eosen Geçiş Zonu", en: "Eocene Transition Zone" },
    zone: { tr: "Resif Önü / Şelf", en: "Fore-Reef / Shelf" },
  },
];

const heroSlides = [
  {
    id: "spotlight-1",
    photo: dayTwoPhotos.find(p => p.id === "20261023_150127") || dayTwoPhotos[8],
    tabLabel: {
      tr: "Dijital Keşif",
      en: "Digital Discovery",
    },
    eyebrow: {
      tr: "Dijital Jeoloji ve Fosil Keşfi",
      en: "Digital Geology & Fossil Discovery",
    },
    title: {
      tr: "Dünyanın geçmişini mikroskobik yaşamla okuyun.",
      en: "Read Earth's past through microscopic life.",
    },
    summary: {
      tr: "Foraminiferleri kural tabanlı ontoloji ve görsel yapay zekâ ile tanıyın, jeolojik bağlamı keşfedin ve bilimsel gözlemlerinizi karar desteğine dönüştürün.",
      en: "Identify foraminifera with rule-based ontology and visual AI, explore their geological context, and turn observations into decision support.",
    },
    actionPrimary: {
      to: "/tani",
      tr: "Tanılamayı başlat",
      en: "Start identification",
    },
    actionSecondary: {
      to: "/lab",
      tr: "3D Laboratuvarı Keşfet",
      en: "Explore 3D Lab",
    },
  },
  {
    id: "spotlight-2",
    photo: dayTwoPhotos.find(p => p.id === "20261023_145821") || dayTwoPhotos[6],
    tabLabel: {
      tr: "STONE Saha Mirası",
      en: "STONE Heritage",
    },
    eyebrow: {
      tr: "Erasmus+ STONE Saha Çalışması",
      en: "Erasmus+ STONE Field Study",
    },
    title: {
      tr: "Yazılıkaya ve Frig Vadisi'nde jeolojik miras.",
      en: "Geological heritage in Yazılıkaya and Phrygian Valley.",
    },
    summary: {
      tr: "Türkiye ve İspanya'dan araştırmacılar Eskişehir'de taş mirası ve jeolojik formasyonları yerinde inceledi.",
      en: "Researchers from Türkiye and Spain examined stone heritage and geological formations on-site in Eskişehir.",
    },
    actionPrimary: {
      to: "/haberler",
      tr: "Etkinlik Raporunu Oku",
      en: "Read Event Report",
    },
    actionSecondary: {
      to: "/jeoloji",
      tr: "Jeolojik Bağlam",
      en: "Geological Context",
    },
  },
  {
    id: "spotlight-3",
    photo: {
      id: "visual-ai-thin-section",
      src: thinSectionVisual,
      caption: {
        tr: "İnce kesitte kavkı duvarları ve loca düzeni",
        en: "Test walls and chamber arrangements in thin section",
      },
    },
    tabLabel: {
      tr: "Görsel Yapay Zekâ",
      en: "Visual AI",
    },
    eyebrow: {
      tr: "Görsel Yapay Zekâ & Karar Destek",
      en: "Visual AI & Decision Support",
    },
    title: {
      tr: "Mikroskop kesitlerinden otomatik karakter çıkarımı.",
      en: "Automated character extraction from thin-section imagery.",
    },
    summary: {
      tr: "Görsel YZ modeli foraminifer kesitlerindeki loca dizilimi, duvar yapısı ve kavkı formunu tespit ederek tanı sürecinizi hızlandırır.",
      en: "Our Visual AI model identifies chamber arrangements, wall structures, and test forms from thin sections to accelerate diagnosis.",
    },
    actionPrimary: {
      to: "/vlm",
      tr: "Görsel YZ'yi Dene",
      en: "Try Visual AI",
    },
    actionSecondary: {
      to: "/hakkinda",
      tr: "Proje Hakkında",
      en: "About Project",
    },
  },
];

const galleryPhotos = [
  ...dayTwoPhotos
    .filter(photo => ["20261023_150127", "20261023_145547"].includes(photo.id))
    .map(photo => ({ ...photo, href: "/haberler#day-2" })),
  {
    id: "workshop",
    src: workshopPhoto,
    width: 1152,
    height: 1536,
    href: "/haberler#day-1",
    caption: { tr: "Laboratuvarda bilgi paylaşımı", en: "Sharing knowledge in the laboratory" },
  },
  {
    id: "collections",
    src: collectionPhoto,
    width: 1152,
    height: 1536,
    href: "/haberler#day-1",
    caption: { tr: "Jeoloji koleksiyonlarının ziyareti", en: "Visiting the geological collections" },
  },
];

function QuickIcon({ name }) {
  if (name === "diagnose") {
    return (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
        <path d="M12 2a10 10 0 1 0 10 10A10 10 0 0 0 12 2zm0 18a8 8 0 1 1 8-8 8 8 0 0 1-8 8z" />
        <path d="M12 6a6 6 0 1 0 6 6 6 6 0 0 0-6-6zm0 10a4 4 0 1 1 4-4 4 4 0 0 1-4 4z" />
        <circle cx="12" cy="12" r="1.5" />
      </svg>
    );
  }
  if (name === "vlm") {
    return (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
        <rect x="3" y="3" width="18" height="18" rx="2" />
        <circle cx="8.5" cy="8.5" r="1.5" />
        <path d="m21 15-5-5L5 21" />
        <path d="m15 11 2-2 4 4" />
      </svg>
    );
  }
  if (name === "lab") {
    return (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
        <path d="m12 2 9 5v10l-9 5-9-5V7l9-5z" />
        <path d="m12 12 9-5" />
        <path d="M12 12v10" />
        <path d="m12 12-9-5" />
      </svg>
    );
  }
  if (name === "geology") {
    return (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
        <path d="M2 18h20" />
        <path d="M2 12h20" />
        <path d="M2 6h20" />
        <path d="m6 6 4 6-4 6" />
        <path d="m14 6 4 6-4 6" />
      </svg>
    );
  }
  if (name === "news") {
    return (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
        <rect x="3" y="4" width="18" height="16" rx="2" />
        <line x1="7" y1="8" x2="17" y2="8" />
        <line x1="7" y1="12" x2="17" y2="12" />
        <line x1="7" y1="16" x2="13" y2="16" />
      </svg>
    );
  }
  return null;
}

const SLIDE_DURATION_MS = 7000;

export default function Home() {
  const { lang } = useLanguage();
  const [slideIndex, setSlideIndex] = useState(0);
  const swipeStart = useRef(null);
  const [isHovered, setIsHovered] = useState(false);
  const [isUserPaused, setIsUserPaused] = useState(() => window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  const [hasFocus, setHasFocus] = useState(false);
  const [isDocumentVisible, setIsDocumentVisible] = useState(() => !document.hidden);
  const [persona, setPersona] = useState("researchers");

  const activeSlide = heroSlides[slideIndex];
  const isPaused = isHovered || hasFocus || isUserPaused || !isDocumentVisible;

  useEffect(() => {
    const preference = window.matchMedia("(prefers-reduced-motion: reduce)");
    const onPreferenceChange = event => { if (event.matches) setIsUserPaused(true); };
    const onVisibilityChange = () => setIsDocumentVisible(!document.hidden);
    preference.addEventListener("change", onPreferenceChange);
    document.addEventListener("visibilitychange", onVisibilityChange);
    return () => {
      preference.removeEventListener("change", onPreferenceChange);
      document.removeEventListener("visibilitychange", onVisibilityChange);
    };
  }, []);

  useEffect(() => {
    if (isPaused) return;
    const timer = window.setInterval(() => {
      setSlideIndex(prev => (prev + 1) % heroSlides.length);
    }, SLIDE_DURATION_MS);
    return () => window.clearInterval(timer);
  }, [isPaused, slideIndex]);

  useEffect(() => {
    heroSlides.forEach(slide => {
      if (slide.photo?.src) {
        const img = new Image();
        img.src = slide.photo.src;
      }
    });
  }, []);

  function navigateTabs(event, keys, select) {
    if (!["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "Home", "End"].includes(event.key)) return;
    const tabs = Array.from(event.currentTarget.querySelectorAll('[role="tab"]'));
    const current = tabs.indexOf(document.activeElement);
    if (current < 0) return;
    event.preventDefault();
    const isNext = event.key === "ArrowRight" || event.key === "ArrowDown";
    const index = event.key === "Home" ? 0 : event.key === "End" ? tabs.length - 1
      : (current + (isNext ? 1 : -1) + tabs.length) % tabs.length;
    select(keys[index]);
    tabs[index].focus();
  }

  const personaGuides = {
    researchers: {
      num: "01",
      label: { tr: "Araştırmacılar için", en: "For Researchers" },
      title: { tr: "Şeffaf Karakter Kuralları ve WoRMS Entegrasyonu", en: "Transparent Character Rules & WoRMS Integration" },
      desc: {
        tr: "İnce kesit fotoğraflarından Görsel YZ ile karakter çıkarımı yapın, kural matrisinde aday cinsleri daraltın ve her eşleşmenin stratigrafik dayanağını görün.",
        en: "Extract diagnostic traits from thin sections with Visual AI, narrow candidates through the rule matrix, and inspect each match's stratigraphic rationale.",
      },
      cta: { to: "/vlm", tr: "Görsel YZ Stüdyosunu Aç", en: "Open Visual AI Studio" },
    },
    students: {
      num: "02",
      label: { tr: "Öğrenciler ve Eğitim", en: "For Students & Education" },
      title: { tr: "3D Sanal Laboratuvarda Etkileşimli Kavkı İnceleme", en: "Interactive Shell Inspection in the 3D Virtual Lab" },
      desc: {
        tr: "Hiyalin, porselen ve aglütinat kavkı örneklerini 3D kesit modunda döndürün, ölçüm cetveliyle karşılaştırın ve kısa tanı testiyle bilginizi sınayın.",
        en: "Inspect hyaline, porcelaneous, and agglutinated tests in 3D cross-section mode, compare sizes on the logarithmic ruler, and test yourself in the lab quiz.",
      },
      cta: { to: "/lab", tr: "3D Laboratuvara Gir", en: "Enter 3D Lab" },
    },
    fieldwork: {
      num: "03",
      label: { tr: "Saha ve Taş Mirası", en: "Fieldwork & Heritage" },
      title: { tr: "Paleosen–Eosen Zaman Çizelgesi ve STONE Raporları", en: "Paleocene–Eocene Timeline & STONE Field Reports" },
      desc: {
        tr: "Tanesiyen'den Küiziyen'e çökelme derinliklerini filtreleyin ve Yazılıkaya Frig Vadisi ile ESOGÜ'de yürütülen uluslararası saha belgelerine erişin.",
        en: "Filter depositional depth zones from Thanetian to Cuisian and browse international field documentation from Yazılıkaya and ESOGÜ.",
      },
      cta: { to: "/jeoloji", tr: "Jeolojik Bağlamı Keşfet", en: "Explore Geological Context" },
    },
  };
  const personaKeys = Object.keys(personaGuides);
  const slideIds = heroSlides.map((_, index) => index);

  const quickItems = [
    {
      num: "01",
      to: "/tani",
      icon: "diagnose",
      title: lang === "tr" ? "Tanı Yap" : "Diagnose",
      sub: lang === "tr" ? "Karar ağacı ve puanlama" : "Decision tree & scoring",
    },
    {
      num: "02",
      to: "/vlm",
      icon: "vlm",
      title: lang === "tr" ? "Görsel YZ" : "Visual AI",
      sub: lang === "tr" ? "İnce kesit karakter çıkarımı" : "Thin-section extraction",
    },
    {
      num: "03",
      to: "/lab",
      icon: "lab",
      title: lang === "tr" ? "3D Laboratuvar" : "3D Lab",
      sub: lang === "tr" ? "Etkileşimli kavkı modelleri" : "Interactive shell models",
    },
    {
      num: "04",
      to: "/jeoloji",
      icon: "geology",
      title: lang === "tr" ? "Jeoloji" : "Geology",
      sub: lang === "tr" ? "Paleosen–Eosen ortamları" : "Paleocene–Eocene zones",
    },
    {
      num: "05",
      to: "/haberler",
      icon: "news",
      title: lang === "tr" ? "Haberler" : "News",
      sub: lang === "tr" ? "STONE Geo Academy arşivi" : "STONE Geo Academy archive",
    },
  ];

  const [leadPhoto, ...stripPhotos] = galleryPhotos;

  const handlePrev = () => {
    setSlideIndex(prev => (prev - 1 + heroSlides.length) % heroSlides.length);
  };

  const handleNext = () => {
    setSlideIndex(prev => (prev + 1) % heroSlides.length);
  };

  const handleSwipeStart = event => {
    if (event.pointerType === "mouse") return;
    swipeStart.current = { x: event.clientX, y: event.clientY };
  };

  const handleSwipeEnd = event => {
    if (!swipeStart.current || event.pointerType === "mouse") return;
    const dx = event.clientX - swipeStart.current.x;
    const dy = event.clientY - swipeStart.current.y;
    swipeStart.current = null;
    if (Math.abs(dx) < 48 || Math.abs(dx) < Math.abs(dy) * 1.2) return;
    if (dx < 0) handleNext();
    else handlePrev();
  };

  return (
    <main className="gk-home" lang={lang}>
      {/* ── 1. FULL-BLEED CINEMATIC GEOLOGICAL COVER ── */}
      <section
        className={`gk-hero${isPaused ? " is-paused" : ""}`}
        aria-roledescription="carousel"
        aria-label={lang === "tr" ? "Öne Çıkanlar" : "Featured Highlights"}
        onMouseEnter={() => setIsHovered(true)}
        onMouseLeave={() => setIsHovered(false)}
        onFocusCapture={() => setHasFocus(true)}
        onBlurCapture={event => {
          if (!event.currentTarget.contains(event.relatedTarget)) {
            setHasFocus(false);
          }
        }}
        onPointerDown={handleSwipeStart}
        onPointerUp={handleSwipeEnd}
        onPointerCancel={() => { swipeStart.current = null; }}
      >
        <div className="gk-hero-backdrop" key={`bg-${activeSlide.id}`} aria-hidden="true">
          <img
            src={activeSlide.photo.src}
            alt=""
            className="gk-hero-bg-img"
            decoding="async"
            fetchPriority="high"
          />
          <div className="gk-hero-scrim" />
          <div className="gk-hero-grid-overlay" />
        </div>

        <div className="ms-container gk-hero-inner">
          <div className="gk-hero-top-ledger">
            <span className="gk-hero-coord">
              {lang === "tr"
                ? "MONOGRAFİ ARŞİVİ // PALEOSEN–EOSEN BENTİK FORAMİNİFERA"
                : "MONOGRAPH ARCHIVE // PALEOCENE–EOCENE BENTHIC FORAMINIFERA"}
            </span>
            <div className="gk-hero-top-right">
              <span className="gk-hero-counter" aria-live="polite">
                {String(slideIndex + 1).padStart(2, "0")} / {String(heroSlides.length).padStart(2, "0")}
              </span>
              <div className="gk-hero-controls">
                <button
                  type="button"
                  className="gk-hero-ctrl"
                  onClick={handlePrev}
                  aria-label={lang === "tr" ? "Önceki slayt" : "Previous slide"}
                >
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" aria-hidden="true">
                    <path d="m15 18-6-6 6-6" />
                  </svg>
                </button>
                <button
                  type="button"
                  className="gk-hero-ctrl"
                  onClick={handleNext}
                  aria-label={lang === "tr" ? "Sonraki slayt" : "Next slide"}
                >
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" aria-hidden="true">
                    <path d="m9 6 6 6-6 6" />
                  </svg>
                </button>
                <button
                  type="button"
                  className="gk-hero-ctrl"
                  onClick={() => setIsUserPaused(p => !p)}
                  aria-pressed={isUserPaused}
                  aria-label={isUserPaused ? (lang === "tr" ? "Otomatik geçişi başlat" : "Play slideshow") : (lang === "tr" ? "Otomatik geçişi duraklat" : "Pause slideshow")}
                >
                  {isUserPaused ? (
                    <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
                      <path d="M8 5v14l11-7z" />
                    </svg>
                  ) : (
                    <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
                      <rect x="6" y="5" width="4" height="14" rx="1" />
                      <rect x="14" y="5" width="4" height="14" rx="1" />
                    </svg>
                  )}
                </button>
              </div>
            </div>
          </div>

          <div
            className="gk-hero-stage"
            id={`gk-slide-panel-${activeSlide.id}`}
            role="tabpanel"
            aria-labelledby={`gk-slide-tab-${activeSlide.id}`}
          >
            <div className="gk-hero-copy" key={`copy-${activeSlide.id}`}>
              <p className="ms-eyebrow gk-hero-eyebrow">{activeSlide.eyebrow[lang]}</p>
              <h1 className="gk-hero-title">
                <TypewriterText text={activeSlide.title[lang]} />
              </h1>
              <p className="gk-hero-lead">{activeSlide.summary[lang]}</p>
              <div className="gk-hero-actions">
                <Link className="gk-hero-btn-primary" to={activeSlide.actionPrimary.to}>
                  <span>{activeSlide.actionPrimary[lang]}</span>
                  <span className="gk-arrow" aria-hidden="true">→</span>
                </Link>
                <Link className="gk-hero-btn-secondary" to={activeSlide.actionSecondary.to}>
                  <span>{activeSlide.actionSecondary[lang]}</span>
                  <span aria-hidden="true">↗</span>
                </Link>
              </div>
            </div>

            <aside
              className="gk-hero-dossier"
              aria-label={lang === "tr" ? "Ontoloji kapsam özeti" : "Ontology scope summary"}
            >
              <div className="gk-dossier-head">
                <span>{lang === "tr" ? "ONTOLOJİ SPEC · v33" : "ONTOLOGY SPEC · v33"}</span>
                <span>OWL 2 / NEO4J</span>
              </div>
              <dl className="gk-dossier-stats">
                <div>
                  <dt>{lang === "tr" ? "Bentik Cins" : "Benthic Genera"}</dt>
                  <dd>75</dd>
                </div>
                <div>
                  <dt>{lang === "tr" ? "Kural Kartı" : "Rule Cards"}</dt>
                  <dd>708</dd>
                </div>
                <div>
                  <dt>{lang === "tr" ? "Karakter" : "Characters"}</dt>
                  <dd>21</dd>
                </div>
              </dl>
              <p className="gk-dossier-modules">
                {lang === "tr"
                  ? "Aglütinat (25) · Porselen (25) · Hiyalin (25) · Canlı WoRMS doğrulaması"
                  : "Agglutinated (25) · Porcelaneous (25) · Hyaline (25) · Live WoRMS validation"}
              </p>
              <div className="gk-dossier-caption">
                <span className="gk-dossier-fig">FIG. {String(slideIndex + 1).padStart(2, "0")}</span>
                <span>{activeSlide.photo.caption?.[lang] || activeSlide.tabLabel[lang]}</span>
              </div>
            </aside>
          </div>

          {/* Integrated Architectural Chapter Rail inside the Cover */}
          <div className="gk-hero-rail">
            <div
              className="gk-hero-tabs"
              role="tablist"
              aria-label={lang === "tr" ? "Öne çıkan başlıklar" : "Featured slides"}
              onKeyDown={event => navigateTabs(event, slideIds, setSlideIndex)}
            >
              {heroSlides.map((slide, index) => (
                <button
                  key={slide.id}
                  id={`gk-slide-tab-${slide.id}`}
                  type="button"
                  role="tab"
                  className={`gk-hero-tab${index === slideIndex ? " is-active" : ""}`}
                  aria-selected={index === slideIndex}
                  aria-controls={`gk-slide-panel-${slide.id}`}
                  tabIndex={index === slideIndex ? 0 : -1}
                  onClick={() => setSlideIndex(index)}
                >
                  <span className="gk-hero-tab-num">0{index + 1}</span>
                  <span className="gk-hero-tab-label">{slide.tabLabel[lang]}</span>
                  {index === slideIndex && (
                    <span
                      key={`progress-${slideIndex}`}
                      className="gk-hero-tab-progress"
                      aria-hidden="true"
                    />
                  )}
                </button>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* ── 2. SWISS BORDER-TO-BORDER EDITORIAL INDEX STRIP ── */}
      <section className="gk-index-strip" aria-label={lang === "tr" ? "Hızlı Erişim Dizini" : "Quick Access Index"}>
        <div className="ms-container">
          <div className="gk-index-grid">
            {quickItems.map((item) => (
              <Link key={item.to} to={item.to} className="gk-index-cell">
                <div className="gk-index-top">
                  <span className="gk-index-num">{item.num}</span>
                  <span className="gk-index-icon"><QuickIcon name={item.icon} /></span>
                </div>
                <span className="gk-index-title">{item.title}</span>
                <span className="gk-index-sub">{item.sub}</span>
                <span className="gk-index-arrow" aria-hidden="true">↗</span>
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* ── 3. ASYMMETRIC MONOGRAPH WORKBENCH & AUDIENCE LEDGER ── */}
      <section className="ms-section gk-workbench" aria-labelledby="home-bento-title">
        <div className="ms-container">
          <div className="gk-workbench-grid">
            <div className="gk-workbench-left">
              <Reveal>
                <span className="ms-eyebrow">
                  {lang === "tr" ? "Platform Mimarisi ve Kapasite" : "Platform Architecture & Capacity"}
                </span>
                <h2 id="home-bento-title" className="gk-section-heading">
                  {lang === "tr"
                    ? "Ontoloji, Görsel Yapay Zekâ ve 3D Analiz Tek Yapıda"
                    : "Ontology, Visual AI & 3D Analysis in One Architecture"}
                </h2>
                <p className="gk-section-intro">
                  {lang === "tr"
                    ? "Kural tabanlı mikro-fosil tanısından 3D morfolojik incelemeye kadar tüm araştırma araçları şeffaf bilimsel kanıt zinciriyle birleşir."
                    : "From rule-based micro-fossil identification to 3D morphological inspection, every research tool connects through a transparent evidence chain."}
                </p>
              </Reveal>

              <div
                className="gk-ledger-list"
                role="tablist"
                aria-orientation="vertical"
                aria-label={lang === "tr" ? "Kullanıcı çalışma akışları" : "User workflows"}
                onKeyDown={event => navigateTabs(event, personaKeys, setPersona)}
              >
                {personaKeys.map(key => {
                  const guide = personaGuides[key];
                  const active = persona === key;
                  return (
                    <div key={key} className={`gk-ledger-row${active ? " is-active" : ""}`}>
                      <button
                        type="button"
                        role="tab"
                        id={`persona-tab-${key}`}
                        aria-selected={active}
                        aria-controls={`persona-panel-${key}`}
                        tabIndex={active ? 0 : -1}
                        className="gk-ledger-trigger"
                        onClick={() => setPersona(key)}
                      >
                        <span className="gk-ledger-num">{guide.num}</span>
                        <span className="gk-ledger-label">{guide.label[lang]}</span>
                        <span className="gk-ledger-indicator" aria-hidden="true">{active ? "−" : "+"}</span>
                      </button>
                      {active && (
                        <div
                          id={`persona-panel-${key}`}
                          role="tabpanel"
                          aria-labelledby={`persona-tab-${key}`}
                          className="gk-ledger-body"
                        >
                          <h3>{guide.title[lang]}</h3>
                          <p>{guide.desc[lang]}</p>
                          <Link className="ms-link" to={guide.cta.to}>
                            {guide.cta[lang]}
                          </Link>
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>

            <div className="gk-workbench-right">
              <Reveal className="gk-monograph-plate" delay={80}>
                <div className="gk-plate-bar">
                  <span>{lang === "tr" ? "LEVHA A · ETKİLEŞİMLİ LABORATUVAR" : "PLATE A · INTERACTIVE LABORATORY"}</span>
                  <span>3D / VLM</span>
                </div>
                <div className="gk-plate-content">
                  <div className="gk-plate-visual">
                    <img
                      src={shellCutawayVisual}
                      alt={lang === "tr" ? "İç loca düzenini gösteren temsili üç boyutlu kavkı modeli" : "Illustrative three-dimensional test model showing internal chamber partitions"}
                      loading="lazy"
                    />
                  </div>
                  <div className="gk-plate-copy">
                    <h3>
                      {lang === "tr"
                        ? "İnce Kesitten 3D Morfolojiye Kesintisiz İş Akışı"
                        : "Seamless Workflow from Thin Section to 3D Morphology"}
                    </h3>
                    <p>
                      {lang === "tr"
                        ? "Görsel YZ ince kesit fotoğrafından duvar ve loca niteliklerini çıkarır; 3D Laboratuvar ise kavkı geometrisini her açıdan incelemenizi sağlar."
                        : "Visual AI extracts wall and chamber traits from thin-section imagery while the 3D Lab lets you inspect shell geometry from every angle."}
                    </p>
                    <div className="gk-plate-tags" aria-hidden="true">
                      <span>{lang === "tr" ? "Hiyalin duvar" : "Hyaline wall"}</span>
                      <span>Planispiral</span>
                      <span>Trokoispiral</span>
                    </div>
                    <div className="gk-plate-actions">
                      <Link className="ms-btn" to="/vlm">
                        <span>{lang === "tr" ? "Görsel YZ Başlat" : "Launch Visual AI"}</span>
                        <span aria-hidden="true">→</span>
                      </Link>
                      <Link className="ms-btn ms-btn--secondary" to="/lab">
                        {lang === "tr" ? "3D Laboratuvar" : "3D Lab"}
                      </Link>
                    </div>
                  </div>
                </div>
                <div className="gk-plate-metrics">
                  <div className="gk-plate-metric">
                    <strong>75</strong>
                    <span>{lang === "tr" ? "Bentik Cins" : "Benthic Genera"}</span>
                  </div>
                  <div className="gk-plate-metric">
                    <strong>708</strong>
                    <span>{lang === "tr" ? "Kural Kartı" : "Rule Cards"}</span>
                  </div>
                  <div className="gk-plate-metric">
                    <strong>3D</strong>
                    <span>{lang === "tr" ? "Kavkı Modeli" : "Shell Models"}</span>
                  </div>
                  <div className="gk-plate-metric">
                    <strong>AI</strong>
                    <span>{lang === "tr" ? "İnce Kesit YZ" : "Thin-Section AI"}</span>
                  </div>
                </div>
              </Reveal>
            </div>
          </div>
        </div>
      </section>

      {/* ── 4. OBSIDIAN NATURAL HISTORY SPECIMEN ATLAS (PETROGRAPHIC VITRINE) ── */}
      <section className="gk-atlas" aria-labelledby="home-taxa-title">
        <div className="ms-container">
          <Reveal className="gk-atlas-header">
            <div>
              <span className="ms-eyebrow gk-eyebrow-dark">
                {lang === "tr" ? "Takson Vitrini · Numune Atlası" : "Taxon Showcase · Specimen Atlas"}
              </span>
              <h2 id="home-taxa-title" className="gk-atlas-title">
                {lang === "tr" ? "Öne Çıkan Hiyalin Bentik Cinsler" : "Featured Hyaline Benthic Genera"}
              </h2>
              <p className="gk-atlas-lead">
                {lang === "tr"
                  ? "Paleosen–Eosen karbonat rampalarını karakterize eden seçili cinslerin stratigrafik ve ortamsal profillerine doğrudan erişin."
                  : "Jump straight into stratigraphic and paleoenvironmental profiles of index genera across Paleocene–Eocene carbonate ramps."}
              </p>
            </div>
            <Link className="gk-atlas-all" to="/jeoloji">
              <span>{lang === "tr" ? "Tüm taksonları görüntüle" : "View all taxa"}</span>
              <span aria-hidden="true">↗</span>
            </Link>
          </Reveal>

          <div className="gk-atlas-grid">
            {featuredTaxa.map((taxon, index) => (
              <Reveal key={taxon.name} className="gk-atlas-cell-wrap" delay={index * 45}>
                <Link
                  to={`/jeoloji?taxon=${encodeURIComponent(taxon.name)}`}
                  className="gk-atlas-cell"
                >
                  <div className="gk-atlas-cell-top">
                    <span className="gk-atlas-plate-id">{taxon.plate}</span>
                    <span className="gk-atlas-arrow" aria-hidden="true">↗</span>
                  </div>
                  <div className="gk-atlas-lens">
                    <img src={taxon.img} alt={taxon.name} loading="lazy" />
                  </div>
                  <div className="gk-atlas-meta">
                    <h3 className="gk-atlas-genus">{taxon.name}</h3>
                    <span className="gk-atlas-age">{taxon.age[lang]}</span>
                    <span className="gk-atlas-zone">{taxon.zone[lang]}</span>
                  </div>
                </Link>
              </Reveal>
            ))}
          </div>
        </div>
      </section>

      {/* ── 5. ASYMMETRIC MAGAZINE FIELD DISPATCH (STONE ACADEMY) ── */}
      <section className="ms-section gk-dispatch" aria-labelledby="home-event-title">
        <div className="ms-container">
          <Reveal className="gk-dispatch-head">
            <div>
              <span className="ms-eyebrow">
                {lang === "tr" ? "Uluslararası Etkinlik ve Saha Mirası" : "International Event & Field Heritage"}
              </span>
              <h2 id="home-event-title" className="gk-section-heading">
                STONE Eskişehir Digital Geo Academy
              </h2>
            </div>
            <Link className="ms-link" to="/haberler">
              {lang === "tr" ? "Tüm haberler ve fotoğraflar" : "All news & photos"}
            </Link>
          </Reveal>

          <div className="gk-dispatch-spread">
            <div className="gk-dispatch-media">
              <Reveal as="figure" className="gk-dispatch-lead-fig">
                <Link to={leadPhoto.href} className="gk-dispatch-lead-link">
                  <img
                    src={leadPhoto.src}
                    alt={leadPhoto.caption[lang]}
                    width={leadPhoto.width}
                    height={leadPhoto.height}
                    loading="lazy"
                    decoding="async"
                  />
                  <figcaption className="gk-dispatch-lead-cap">
                    <span className="gk-dispatch-fig-tag">
                      {lang === "tr" ? "SAHA KAYDI · YAZILIKAYA" : "FIELD RECORD · YAZILIKAYA"}
                    </span>
                    <span>{leadPhoto.caption[lang]}</span>
                  </figcaption>
                </Link>
              </Reveal>

              <div className="gk-dispatch-strip">
                {stripPhotos.map((photo, index) => (
                  <Reveal as="figure" className="gk-dispatch-thumb" delay={(index + 1) * 60} key={photo.id}>
                    <Link to={photo.href} className="gk-dispatch-thumb-link">
                      <img
                        src={photo.src}
                        alt={photo.caption[lang]}
                        width={photo.width}
                        height={photo.height}
                        loading="lazy"
                        decoding="async"
                      />
                      <figcaption>{photo.caption[lang]}</figcaption>
                    </Link>
                  </Reveal>
                ))}
              </div>
            </div>

            <Reveal as="article" className="gk-dispatch-editorial" delay={100}>
              <span className="gk-dispatch-stamp">
                {lang === "tr" ? "22–24 EKİM 2026 · ESOGÜ & YAZILIKAYA" : "22–24 OCT 2026 · ESOGÜ & YAZILIKAYA"}
              </span>
              <h3 className="gk-dispatch-title">
                {lang === "tr" ? "Taş Mirası ve Dijital Jeoloji" : "Stone Heritage & Digital Geology"}
              </h3>
              <p className="gk-dispatch-prose">
                {lang === "tr"
                  ? "Türkiye ve İspanya'dan akademisyenler, eğitimciler ve öğrenciler ESOGÜ Jeoloji Mühendisliği laboratuvarlarında mikroskop incelemeleri gerçekleştirdi ve Yazılıkaya Frig Vadisi açık hava sahasında jeolojik formasyonları yerinde fotoğrafladı."
                  : "Academics, educators, and students from Türkiye and Spain conducted microscope sessions at ESOGÜ Geological Engineering laboratories and documented geological formations on-site in Yazılıkaya Phrygian Valley."}
              </p>
              <dl className="gk-dispatch-facts">
                <div>
                  <dt>{lang === "tr" ? "Program" : "Programme"}</dt>
                  <dd>Erasmus+ STONE Digital Geo Academy</dd>
                </div>
                <div>
                  <dt>{lang === "tr" ? "Ev Sahibi" : "Host"}</dt>
                  <dd>{lang === "tr" ? "Eskişehir Osmangazi Üniversitesi" : "Eskişehir Osmangazi University"}</dd>
                </div>
              </dl>
              <Link className="ms-btn" to="/haberler">
                <span>{lang === "tr" ? "Detaylı Haberi İncele" : "Explore Full Report"}</span>
                <span aria-hidden="true">→</span>
              </Link>
            </Reveal>
          </div>
        </div>
      </section>

      {/* ── 6. NUMBERED SCIENTIFIC JOURNAL COLUMNS ── */}
      <section className="ms-section gk-framework" id="about">
        <div className="ms-container">
          <Reveal className="gk-framework-head">
            <div>
              <span className="ms-eyebrow">
                {lang === "tr" ? "Bilimsel Çerçeve" : "Scientific Framework"}
              </span>
              <h2 className="gk-section-heading">
                {lang === "tr" ? "Foraminifera ve Paleontoloji" : "Foraminifera and Paleontology"}
              </h2>
            </div>
            <Link className="ms-link" to="/hakkinda">
              {lang === "tr" ? "Proje ve ontoloji hakkında" : "About project and ontology"}
            </Link>
          </Reveal>

          <div className="gk-journal-columns">
            <Reveal as="article" className="gk-journal-col" delay={0}>
              <span className="gk-journal-roman" aria-hidden="true">I.</span>
              <div className="gk-journal-media">
                <img src={foram1} alt={lang === "tr" ? "Foraminifera Kavkısı" : "Foraminifera Test"} loading="lazy" />
              </div>
              <h3>{lang === "tr" ? "Foraminifera Nedir?" : "What are Foraminifera?"}</h3>
              <p>
                {lang === "tr"
                  ? "Foraminiferler, farklı şekillere, loca dizilimlerine ve mineralojik duvar yapılarına sahip kabuklu mikroorganizmalardır. Biyolojik ve jeolojik sınıflandırmada temel referans olarak kabul edilirler."
                  : "Foraminifera are shelled microorganisms with distinctive shapes, chamber arrangements, and mineral wall structures. They are primary references in geological classification."}
              </p>
              <Link className="ms-link" to="/tani">
                {lang === "tr" ? "Tanılamayı keşfedin" : "Explore diagnosis"}
              </Link>
            </Reveal>

            <Reveal as="article" className="gk-journal-col" delay={80}>
              <span className="gk-journal-roman" aria-hidden="true">II.</span>
              <div className="gk-journal-media">
                <img src={carbonateStrataVisual} alt={lang === "tr" ? "Jeolojik kaydı temsil eden katmanlı karbonat kayaç illüstrasyonu" : "Illustration of layered carbonate rocks representing the geological record"} loading="lazy" />
              </div>
              <h3>{lang === "tr" ? "Jeolojik Önemi" : "Geological Importance"}</h3>
              <p>
                {lang === "tr"
                  ? "Fosil foraminiferler, biyostratigrafi ve paleo-ortamsal yorumlama için kullanılır. Kayaç ve tortul örneklerindeki varlıkları, çökel ortamları, su derinliği ve tuzluluk hakkında kritik bilgiler sağlar."
                  : "Fossil foraminifera are used for biostratigraphy and paleoenvironmental interpretation. Their occurrence in rock records indicates depositional depth, salinity, and climate."}
              </p>
              <Link className="ms-link" to="/jeoloji">
                {lang === "tr" ? "Ortam verilerini inceleyin" : "Review environment data"}
              </Link>
            </Reveal>

            <Reveal as="article" className="gk-journal-col" delay={160}>
              <span className="gk-journal-roman" aria-hidden="true">III.</span>
              <div className="gk-journal-media">
                <img src={decisionSupportVisual} alt={lang === "tr" ? "Fosil gözlemlerini karakter analizi ve aday taksonlarla ilişkilendiren karar ağı" : "Decision network linking fossil observations to character analysis and candidate taxa"} loading="lazy" />
              </div>
              <h3>{lang === "tr" ? "Fosil Verileri ve Karar Destek" : "Fossil Data & Decision Support"}</h3>
              <p>
                {lang === "tr"
                  ? "Sistemimiz taksonomi, jeolojik yaş, derinlik, morfoloji, loca sayısı ve kabuk yapısını ontolojik kurallarla işleyerek araştırmacının kesin tür teşhisini destekler."
                  : "Our system processes taxonomy, geological age, depth, morphology, chamber counts, and shell structure through ontological rules to support researcher diagnosis."}
              </p>
              <Link className="ms-link" to="/hakkinda">
                {lang === "tr" ? "Ontoloji detayları" : "Ontology details"}
              </Link>
            </Reveal>
          </div>
        </div>
      </section>

      {/* ── 7. FULL-BLEED ARCHITECTURAL CLOSING BAND ── */}
      <section className="gk-closing">
        <div className="ms-container gk-closing-inner">
          <div className="gk-closing-copy">
            <span className="ms-eyebrow gk-eyebrow-dark">
              {lang === "tr" ? "Araştırma Çalışma Alanı" : "Research Workspace"}
            </span>
            <h2>
              {lang === "tr"
                ? "Mikro-fosil tanı sürecinizi bilimsel karar desteğiyle hızlandırın."
                : "Accelerate your micro-fossil diagnosis with scientific decision support."}
            </h2>
            <p>
              {lang === "tr"
                ? "Numunelerinizi kural tabanlı tanı sihirbazıyla inceleyin veya görsel yapay zekâ modelimize ince kesit görseli yükleyin."
                : "Examine specimens using the rule-based wizard or upload thin-section imagery to our Visual AI model."}
            </p>
          </div>
          <div className="gk-closing-actions">
            <Link className="gk-hero-btn-primary" to="/tani">
              <span>{lang === "tr" ? "Tanı Yapmaya Başla" : "Start Identification"}</span>
              <span className="gk-arrow" aria-hidden="true">→</span>
            </Link>
            <Link className="gk-hero-btn-secondary" to="/vlm">
              <span>{lang === "tr" ? "Görsel YZ Analizi" : "Visual AI Analysis"}</span>
              <span aria-hidden="true">↗</span>
            </Link>
          </div>
        </div>
      </section>
    </main>
  );
}
