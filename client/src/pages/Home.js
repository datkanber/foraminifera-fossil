import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { useLanguage } from "../contexts/LanguageContext";
import HeroParticleCanvas from "../components/dk/HeroParticleCanvas";
import AnimatedCounter from "../components/dk/AnimatedCounter";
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
import "../styles/pages/home.css";

const PARTNER_STANDARDS = [
  "ESOGÜ GEOLOGY",
  "ERASMUS+ STONE",
  "WORMS APHIA",
  "TETHYS CARBONATES",
  "PALEOCENE · EOCENE",
];

const CAROUSEL_ITEMS = [
  {
    id: "stone-field",
    to: "/haberler#day-2",
    img: (dayTwoPhotos.find(p => p.id === "20261023_150127") || dayTwoPhotos[8]).src,
    fit: "cover",
    date: { tr: "22–24 EKİM 2026", en: "22–24 OCT 2026" },
    title: {
      tr: "Yazılıkaya ve Frig Vadisi Saha Çalışması",
      en: "Yazılıkaya & Phrygian Valley Field Study",
    },
    meta: { tr: "STONE Geo Academy · Eskişehir", en: "STONE Geo Academy · Eskişehir" },
    initials: "ST",
  },
  {
    id: "stone-lab",
    to: "/haberler#day-1",
    img: workshopPhoto,
    fit: "cover",
    date: { tr: "ESOGÜ ATÖLYE", en: "ESOGÜ WORKSHOP" },
    title: {
      tr: "Laboratuvarda İnce Kesit ve Taş Mirası Oturumu",
      en: "Thin-Section & Stone Heritage Lab Session",
    },
    meta: { tr: "Türkiye · İspanya Ortaklığı", en: "Türkiye · Spain Partnership" },
    initials: "ES",
  },
  {
    id: "amphistegina",
    to: "/jeoloji?taxon=Amphistegina",
    img: amphisteginaImg,
    fit: "contain",
    date: { tr: "İLERDİYEN – KÜİZİYEN", en: "ILERDIAN – CUISIAN" },
    title: { tr: "Amphistegina · Sığ Karbonat Rampası", en: "Amphistegina · Shallow Carbonate Ramp" },
    meta: { tr: "Hiyalin Modülü · Takson Profili", en: "Hyaline Module · Taxon Profile" },
    initials: "Am",
  },
  {
    id: "discocyclina",
    to: "/jeoloji?taxon=Discocyclina",
    img: discocyclinaImg,
    fit: "contain",
    date: { tr: "TANESİYEN – KÜİZİYEN", en: "THANETIAN – CUISIAN" },
    title: { tr: "Discocyclina · Orta – Dış Şelf", en: "Discocyclina · Middle – Outer Shelf" },
    meta: { tr: "Hiyalin Modülü · Takson Profili", en: "Hyaline Module · Taxon Profile" },
    initials: "Di",
  },
  {
    id: "heterostegina",
    to: "/jeoloji?taxon=Heterostegina",
    img: heterosteginaImg,
    fit: "contain",
    date: { tr: "KÜİZİYEN – ORTA EOSEN", en: "CUISIAN – MID EOCENE" },
    title: { tr: "Heterostegina · İç / Orta Şelf", en: "Heterostegina · Inner / Middle Shelf" },
    meta: { tr: "Hiyalin Modülü · Takson Profili", en: "Hyaline Module · Taxon Profile" },
    initials: "He",
  },
  {
    id: "orbitoclypeus",
    to: "/jeoloji?taxon=Orbitoclypeus",
    img: orbitoclypeusImg,
    fit: "contain",
    date: { tr: "TANESİYEN – İLERDİYEN", en: "THANETIAN – ILERDIAN" },
    title: { tr: "Orbitoclypeus · Düşük Enerjili Rampa", en: "Orbitoclypeus · Low-Energy Ramp" },
    meta: { tr: "Hiyalin Modülü · Takson Profili", en: "Hyaline Module · Taxon Profile" },
    initials: "Or",
  },
  {
    id: "asterocyclina",
    to: "/jeoloji?taxon=Asterocyclina",
    img: asterocyclinaImg,
    fit: "contain",
    date: { tr: "İLERDİYEN – KÜİZİYEN", en: "ILERDIAN – CUISIAN" },
    title: { tr: "Asterocyclina · Orta Rampa Fasiyesi", en: "Asterocyclina · Mid-Ramp Facies" },
    meta: { tr: "Hiyalin Modülü · Takson Profili", en: "Hyaline Module · Taxon Profile" },
    initials: "As",
  },
  {
    id: "lepidocyclina",
    to: "/jeoloji?taxon=Lepidocyclina",
    img: lepidocyclinaImg,
    fit: "contain",
    date: { tr: "EOSEN GEÇİŞ ZONU", en: "EOCENE TRANSITION" },
    title: { tr: "Lepidocyclina · Resif Önü / Şelf", en: "Lepidocyclina · Fore-Reef / Shelf" },
    meta: { tr: "Hiyalin Modülü · Takson Profili", en: "Hyaline Module · Taxon Profile" },
    initials: "Le",
  },
];

export default function Home() {
  const { lang } = useLanguage();
  const [activeSticky, setActiveSticky] = useState(0);
  const [apiTab, setApiTab] = useState("score");
  const [copiedKey, setCopiedKey] = useState(null);
  const [carouselIndex, setCarouselIndex] = useState(0);
  const cardRefs = useRef([]);
  const heroRunwayRef = useRef(null);
  const heroStageRef = useRef(null);
  const heroProgressRef = useRef(0);

  const stickyFeatures = [
    {
      id: "decision-engine",
      num: "01",
      title: { tr: "Karar Ağacı ve 21 Karakterli Puanlama", en: "Decision Tree & 21-Character Scoring" },
      desc: {
        tr: "78 karar düğümü ve 708 derecelendirilmiş kural kartı (M/D/S/C) ile aday cinsleri şeffaf biçimde eleyin; gözlenemeyen veya belirsiz karakterleri cezalandırmadan izleyin.",
        en: "Narrow candidate genera transparently across 78 decision nodes and 708 graded rule cards (M/D/S/C) while handling unobservable or uncertain states safely.",
      },
      cta: { to: "/tani", tr: "Tanı motorunu aç", en: "Open diagnosis engine" },
    },
    {
      id: "visual-ai",
      num: "02",
      title: { tr: "Görsel Yapay Zekâ İnce Kesit Çıkarımı", en: "Visual AI Thin-Section Extraction" },
      desc: {
        tr: "Optik mikroskop ince kesit görüntülerinden duvar bileşimi, sarılım ve loca karakterlerini kontrollü CHR sözlüğüne normalize ederek karar motoruna bağlayın.",
        en: "Extract wall composition, coiling, and chamber traits from optical thin-section imagery normalized directly to the controlled CHR vocabulary.",
      },
      cta: { to: "/vlm", tr: "Görsel YZ stüdyosu", en: "Visual AI studio" },
    },
    {
      id: "virtual-lab",
      num: "03",
      title: { tr: "3D Sanal Müze ve Kavkı Kesitleri", en: "3D Virtual Museum & Shell Cross-Sections" },
      desc: {
        tr: "Üç boyutlu foraminifer modellerini tarayıcıda döndürün, kesit sürgüsüyle iç loca mimarisini inceleyin ve logaritmik cetvel üzerinde karşılaştırın.",
        en: "Inspect interactive 3D foraminifera models in the browser, slice internal chambers with the section slider, and compare scale on a logarithmic ruler.",
      },
      cta: { to: "/lab", tr: "3D laboratuvara gir", en: "Enter 3D laboratory" },
    },
    {
      id: "worms-geology",
      num: "04",
      title: { tr: "Paleo-Ortam ve Canlı WoRMS Doğrulaması", en: "Paleo-Environments & Live WoRMS Validation" },
      desc: {
        tr: "Tanesiyen'den Küiziyen'e çökelme derinliği kayıtlarını inceleyin; her cins için canlı WoRMS AphiaID kabul durumu ve eşanlamlılık kayıtlarını anında doğrulayın.",
        en: "Explore Thanetian–Cuisian depositional depth records and verify live WoRMS AphiaID acceptance status and synonymy for every genus.",
      },
      cta: { to: "/jeoloji", tr: "Jeolojik bağlam", en: "Geological context" },
    },
  ];

  const apiTabs = {
    score: {
      label: { tr: "SKOR API", en: "SCORE API" },
      desc: {
        tr: "21 kontrollü karakter üzerinden kanıt ağırlıklı sıralama ve zorunlu (M) kural elemesi yapın.",
        en: "Run evidence-weighted ranking and mandatory (M) rule exclusions across 21 controlled characters.",
      },
      cmd: `curl -X POST https://foraminifera-fossil.onrender.com/api/diagnose/score -H "Content-Type: application/json" -d '{"observations":{"CHR_01":{"value":"AGGLUTINATED","state":"PRESENT"}}}'`,
      primary: { to: "/tani", tr: "Puanlamayı dene", en: "Try scoring" },
      secondary: { to: "/hakkinda", tr: "Ontoloji şeması", en: "Ontology schema" },
    },
    tree: {
      label: { tr: "KARAR AĞACI", en: "DECISION TREE" },
      desc: {
        tr: "Duvar bileşimiyle başlayarak 78 morfolojik soru düğümü üzerinden adım adım cins teşhisi yürütün.",
        en: "Start from wall composition and step through 78 morphological diagnostic questions to reach candidate genera.",
      },
      cmd: `curl https://foraminifera-fossil.onrender.com/api/diagnose/start`,
      primary: { to: "/tani", tr: "Karar ağacına geç", en: "Launch decision tree" },
      secondary: { to: "/iletisim", tr: "Araştırma ekibi", en: "Research team" },
    },
    worms: {
      label: { tr: "CANLI WORMS", en: "LIVE WORMS" },
      desc: {
        tr: "Fosil kayıtlarını da kapsayan extant_only=false sorgusuyla taksonomik kabul durumunu çekin.",
        en: "Query live WoRMS taxonomic acceptance including extinct fossil genera via extant_only=false.",
      },
      cmd: `curl https://foraminifera-fossil.onrender.com/api/taxa/Rhabdammina/profile`,
      primary: { to: "/jeoloji", tr: "Takson profilleri", en: "Taxon profiles" },
      secondary: { to: "/lab", tr: "3D örnekleri aç", en: "Open 3D specimens" },
    },
  };

  useEffect(() => {
    const reducedMotion =
      typeof window !== "undefined" &&
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    let rafId = 0;

    const updateScrollChoreography = () => {
      rafId = 0;

      // 1. Hero sticky runway progress (0 -> 1 drives 3D ASCII dispersion + text/chip fade)
      const runway = heroRunwayRef.current;
      const stage = heroStageRef.current;
      if (runway && stage) {
        if (reducedMotion || window.innerWidth < 768) {
          heroProgressRef.current = 0;
          stage.style.setProperty("--hero-p", "0");
        } else {
          const rect = runway.getBoundingClientRect();
          const travel = Math.max(1, rect.height - window.innerHeight);
          const rawP = Math.max(0, Math.min(1, -rect.top / travel));
          heroProgressRef.current = rawP;
          stage.style.setProperty("--hero-p", rawP.toFixed(4));
        }
      }

      // 2. Layer 3 continuous card-deck stacking (scale + blur + opacity + accordion sync)
      const cards = cardRefs.current.filter(Boolean);
      if (cards.length > 0) {
        let topActiveIdx = 0;
        const focusY = Math.min(260, window.innerHeight * 0.34);

        for (let i = 0; i < cards.length; i += 1) {
          const card = cards[i];
          const rect = card.getBoundingClientRect();
          if (rect.top <= focusY + 48) {
            topActiveIdx = i;
          }

          if (reducedMotion || window.innerWidth < 960) {
            card.style.setProperty("--card-depth", "0");
            continue;
          }

          const nextCard = cards[i + 1];
          if (!nextCard) {
            card.style.setProperty("--card-depth", "0");
            continue;
          }

          const nextRect = nextCard.getBoundingClientRect();
          const gap = nextRect.top - rect.top;
          const span = Math.max(180, rect.height);
          // As nextCard rises from (rect.top + span) up to (rect.top + 16), depth goes 0 -> 1
          const depth = Math.max(0, Math.min(1, 1 - (gap - 16) / span));
          card.style.setProperty("--card-depth", depth.toFixed(4));
        }

        setActiveSticky((prev) => (prev === topActiveIdx ? prev : topActiveIdx));
      }
    };

    const onScroll = () => {
      if (!rafId) {
        rafId = window.requestAnimationFrame(updateScrollChoreography);
      }
    };

    updateScrollChoreography();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll, { passive: true });
    return () => {
      if (rafId) window.cancelAnimationFrame(rafId);
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
    };
  }, []);

  const handleSelectSticky = (idx) => {
    setActiveSticky(idx);
    const target = cardRefs.current[idx];
    if (target) {
      target.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  };

  const handleCopy = (key, text) => {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).catch(() => {});
    }
    setCopiedKey(key);
    window.setTimeout(() => setCopiedKey(null), 1800);
  };

  const maxCarousel = CAROUSEL_ITEMS.length - 1;
  const prevSlide = () => setCarouselIndex((i) => (i <= 0 ? maxCarousel : i - 1));
  const nextSlide = () => setCarouselIndex((i) => (i >= maxCarousel ? 0 : i + 1));

  const visibleCarousel = [
    CAROUSEL_ITEMS[carouselIndex % CAROUSEL_ITEMS.length],
    CAROUSEL_ITEMS[(carouselIndex + 1) % CAROUSEL_ITEMS.length],
    CAROUSEL_ITEMS[(carouselIndex + 2) % CAROUSEL_ITEMS.length],
  ];

  const currentApi = apiTabs[apiTab];

  return (
    <main className="dk-home" lang={lang}>
      {/* ══════════════════════════════════════════════════════════════════
          LAYER 1 · PINNED HERO RUNWAY (#0B0B0C Obsidian + 3D ASCII Ribbon + Scroll Dispersion)
          ══════════════════════════════════════════════════════════════════ */}
      <section ref={heroRunwayRef} className="dk-hero-runway" aria-labelledby="dk-hero-title">
        <div ref={heroStageRef} className="dk-hero-stage" style={{ "--hero-p": 0 }}>
          <HeroParticleCanvas className="dk-hero-canvas" progressRef={heroProgressRef} />

          {/* 6 Soft-Aura Paleontological Taxon & Wall-Group Nodes (disperse outward on scroll) */}
          <div className="dk-hero-nodes" aria-hidden="true">
            <span className="dk-node dk-node--green dk-node-1">
              <span className="dk-node-dot" />
              <span>AGGLUTINATED</span>
              <i className="dk-node-ptr" />
            </span>
            <span className="dk-node dk-node--green dk-node-2">
              <i className="dk-node-ptr dk-node-ptr--left" />
              <span className="dk-node-dot" />
              <span>PORCELANEOUS</span>
            </span>
            <span className="dk-node dk-node--coral dk-node-3">
              <span className="dk-node-dot" />
              <span>NUMMULITES</span>
              <i className="dk-node-ptr" />
            </span>
            <span className="dk-node dk-node--green dk-node-4">
              <i className="dk-node-ptr dk-node-ptr--left" />
              <span className="dk-node-dot" />
              <span>HYALINE</span>
            </span>
            <span className="dk-node dk-node--coral dk-node-5">
              <span className="dk-node-dot" />
              <span>ALVEOLINA</span>
              <i className="dk-node-ptr" />
            </span>
            <span className="dk-node dk-node--green dk-node-6">
              <i className="dk-node-ptr dk-node-ptr--left" />
              <span className="dk-node-dot" />
              <span>DISCOCYCLINA</span>
            </span>
          </div>

          <div className="ms-container dk-hero-inner">
            <div className="dk-hero-copy-layer">
              <div className="dk-hero-announce-row">
                <Link to="/haberler" className="dk-announce">
                  <span className="dk-announce-new">NEW</span>
                  <span className="dk-announce-text">
                    {lang === "tr"
                      ? "STONE Eskişehir Digital Geo Academy — Saha ve atölye raporu yayında"
                      : "STONE Eskişehir Digital Geo Academy — Field & workshop report live"}
                  </span>
                  <span className="dk-announce-arrow" aria-hidden="true">↗</span>
                </Link>
              </div>

              <div className="dk-hero-grid">
                <div className="dk-hero-headline-col">
                  <h1 id="dk-hero-title" className="dk-hero-h1 dk-two-tone">
                    <span className="dk-stagger-line dk-stagger-1">
                      {lang === "tr" ? "Dünyanın geçmişini" : "Read Earth's past"}
                    </span>
                    <span className="dk-stagger-line dk-stagger-2 dk-two-tone-muted">
                      {lang === "tr" ? "mikroskobik yaşamla okuyun." : "through microscopic life."}
                    </span>
                  </h1>
                </div>

                <div className="dk-hero-aside-col dk-stagger-line dk-stagger-3">
                  <p className="dk-hero-desc">
                    {lang === "tr"
                      ? "GeoKnow; Paleosen–Eosen bentik foraminiferlerini şeffaf kural ontolojisi ve 21 karakterli puanlama ile güvenle tanımlamanızı sağlar."
                      : "GeoKnow transparently models Paleocene–Eocene benthic foraminifera so you can identify, score, and verify genera on evidence."}
                  </p>
                  <div className="dk-hero-subtle-links">
                    <Link to="/tani" className="dk-hero-inline-link">
                      <span>{lang === "tr" ? "Tanılamayı başlat" : "Start diagnosis"}</span>
                      <span aria-hidden="true">→</span>
                    </Link>
                    <Link to="/lab" className="dk-hero-inline-link dk-hero-inline-link--muted">
                      <span>{lang === "tr" ? "3B Laboratuvar" : "3D Lab"}</span>
                      <span aria-hidden="true">↗</span>
                    </Link>
                  </div>
                </div>
              </div>
            </div>

            {/* Minimal borderless monochrome institutional & standards bar */}
            <div className="dk-hero-logos" aria-label={lang === "tr" ? "Kurumsal standartlar" : "Institutional standards"}>
              {PARTNER_STANDARDS.map((item) => (
                <span key={item} className="dk-hero-logo-item">{item}</span>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* ══════════════════════════════════════════════════════════════════
          LAYER 2 · NEDEN BİZ (#FDFCF9 Cream · 48px Rounded Sheet · Bordered 3-Col Grid)
          ══════════════════════════════════════════════════════════════════ */}
      <section className="dk-sheet dk-sheet--cream dk-why" id="about" aria-labelledby="dk-why-title">
        <div className="ms-container">
          <div className="dk-split-header">
            <div>
              <span className="dk-eyebrow">
                {lang === "tr" ? "BİLİMSEL ÇERÇEVE" : "SCIENTIFIC FRAMEWORK"}
              </span>
              <h2 id="dk-why-title" className="dk-section-h2 dk-two-tone">
                {lang === "tr" ? "Foraminifera ve paleontoloji," : "Foraminifera and paleontology,"}
                <span className="dk-two-tone-muted">
                  {lang === "tr" ? "ölçülebilir karar desteğine dönüşür." : "structured into transparent evidence."}
                </span>
              </h2>
            </div>
            <p className="dk-split-desc">
              {lang === "tr"
                ? "Mikroskobik kalkerli ve aglütinat kavkılar, jeolojik yaşlandırma ve paleo-ortam yorumlaması için en hassas biyo-indikatörlerdir."
                : "Microscopic calcareous and agglutinated tests serve as the highest-resolution bio-indicators for chronostratigraphy and paleoenvironmental analysis."}
            </p>
          </div>

          <div className="dk-bordered-grid">
            <article className="dk-bordered-card dk-why-card">
              <div className="dk-window-stack" aria-hidden="true">
                <div className="dk-window-back">
                  <span>THIN_SECTION · 40X</span>
                </div>
                <div className="dk-window-front">
                  <div className="dk-window-bar">
                    <span className="dk-win-dots"><i /><i /><i /></span>
                    <span>FORAMINIFERA · MORPHOLOGY</span>
                  </div>
                  <img src={foram1} alt="" loading="lazy" />
                </div>
              </div>
              <div className="dk-why-card-body">
                <h3>{lang === "tr" ? "Foraminifera Nedir?" : "What are Foraminifera?"}</h3>
                <p>
                  {lang === "tr"
                    ? "Farklı kavkı geometrilerine, loca dizilimlerine ve mineralojik duvar yapılarına sahip tek hücreli denizel organizmalar."
                    : "Single-celled marine organisms bearing diagnostic chamber arrangements, test geometries, and mineralogical wall structures."}
                </p>
                <Link to="/tani" className="dk-mono-link">
                  {lang === "tr" ? "Tanılamayı keşfedin" : "Explore diagnosis"}
                </Link>
              </div>
            </article>

            <article className="dk-bordered-card dk-why-card">
              <div className="dk-window-stack" aria-hidden="true">
                <div className="dk-window-back">
                  <span>TETHYS · 59.2–47.8 MA</span>
                </div>
                <div className="dk-window-front">
                  <div className="dk-window-bar">
                    <span className="dk-win-dots"><i /><i /><i /></span>
                    <span>THANETIAN → CUISIAN</span>
                  </div>
                  <img src={carbonateStrataVisual} alt="" loading="lazy" />
                </div>
              </div>
              <div className="dk-why-card-body">
                <h3>{lang === "tr" ? "Jeolojik Önemi" : "Geological Importance"}</h3>
                <p>
                  {lang === "tr"
                    ? "Kayaç ve tortul kesitlerindeki dağılımları; çökelme derinliği, tuzluluk, karbonat platform fasiyesleri ve paleo-iklimi doğrudan gösterir."
                    : "Their stratigraphic occurrence reconstructs depositional depth, salinity gradients, carbonate ramp facies, and ancient climate."}
                </p>
                <Link to="/jeoloji" className="dk-mono-link">
                  {lang === "tr" ? "Ortam verilerini inceleyin" : "Review environment data"}
                </Link>
              </div>
            </article>

            <article className="dk-bordered-card dk-why-card">
              <div className="dk-window-stack" aria-hidden="true">
                <div className="dk-window-back">
                  <span>DIAGNOSTIC_KEYS · 21 CHR</span>
                </div>
                <div className="dk-window-front">
                  <div className="dk-window-bar">
                    <span className="dk-win-dots"><i /><i /><i /></span>
                    <span>708 GRADED RULES · M/D/S/C</span>
                  </div>
                  <img src={decisionSupportVisual} alt="" loading="lazy" className="dk-window-contain" />
                </div>
              </div>
              <div className="dk-why-card-body">
                <h3>{lang === "tr" ? "Fosil Verileri & Karar Destek" : "Fossil Data & Decision Support"}</h3>
                <p>
                  {lang === "tr"
                    ? "Kara kutu tahminler yerine zorunlu eleme (M), tanısal (D) ve destekleyici (S) kurallarla her adımı kanıtlayan şeffaf karar mimarisi."
                    : "Instead of black-box guesses, every candidate is scored via explicit mandatory (M), diagnostic (D), and supporting (S) ontological rules."}
                </p>
                <Link to="/hakkinda" className="dk-mono-link">
                  {lang === "tr" ? "Ontoloji detayları" : "Ontology details"}
                </Link>
              </div>
            </article>
          </div>
        </div>
      </section>

      {/* ══════════════════════════════════════════════════════════════════
          LAYER 3 · STICKY SCROLL (#F5F4F1 Sand · 48px Sheet · Sticky Accordion + Dark Dot-Grid Feature Cards)
          ══════════════════════════════════════════════════════════════════ */}
      <section className="dk-sheet dk-sheet--sand dk-sticky-section" aria-labelledby="dk-sticky-title">
        <div className="ms-container dk-sticky-layout">
          <div className="dk-sticky-left">
            <span className="dk-eyebrow">
              {lang === "tr" ? "PLATFORM İŞ AKIŞI" : "PLATFORM WORKFLOW"}
            </span>
            <h2 id="dk-sticky-title" className="dk-section-h2 dk-two-tone">
              {lang === "tr" ? "Gözlemden doğrulanmış" : "From observation to"}
              <span className="dk-two-tone-muted">
                {lang === "tr" ? "taksona kadar her adım." : "verified genus, step by step."}
              </span>
            </h2>

            <div className="dk-accordion" role="tablist" aria-orientation="vertical">
              {stickyFeatures.map((feat, idx) => {
                const isActive = activeSticky === idx;
                return (
                  <div key={feat.id} className={`dk-acc-item${isActive ? " is-active" : ""}`}>
                    <button
                      type="button"
                      role="tab"
                      aria-selected={isActive}
                      className="dk-acc-trigger"
                      onClick={() => handleSelectSticky(idx)}
                    >
                      <span className="dk-acc-num">{feat.num}</span>
                      <span className="dk-acc-title">{feat.title[lang]}</span>
                    </button>
                    {isActive && (
                      <div className="dk-acc-panel">
                        <p>{feat.desc[lang]}</p>
                        <Link to={feat.cta.to} className="dk-btn dk-btn--sm">
                          <span>{feat.cta[lang]}</span>
                          <span aria-hidden="true">↳</span>
                        </Link>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          <div className="dk-sticky-right">
            {/* Dark Feature Card 01: Live Rule & Scoring Demo */}
            <article
              ref={(el) => { cardRefs.current[0] = el; }}
              data-sticky-idx="0"
              style={{ "--card-idx": 0, "--card-depth": 0 }}
              className={`dk-dark-card dk-feat-card${activeSticky === 0 ? " is-focused" : ""}`}
            >
              <div className="dk-feat-head">
                <div>
                  <span className="dk-feat-kicker">01 · DECISION ENGINE</span>
                  <h3>{stickyFeatures[0].title[lang]}</h3>
                </div>
                <Link to="/tani" className="dk-btn dk-btn--sm dk-btn--outline-dark">
                  {lang === "tr" ? "İncele ↳" : "Learn more ↳"}
                </Link>
              </div>
              <div className="dk-demo-surface">
                <div className="dk-demo-chips">
                  <span className="dk-chip dk-chip--dark">CHR_01: AGGLUTINATED</span>
                  <span className="dk-chip dk-chip--dark">CHR_02: TUBULAR</span>
                  <span className="dk-chip dk-chip--dark">CHR_06: PLANISPIRAL</span>
                </div>
                <div className="dk-demo-log">
                  <div className="dk-log-row">
                    <span className="dk-chip dk-tag--green">M · MATCH</span>
                    <span className="dk-log-name">Ammodiscus_M1</span>
                    <span className="dk-log-score">+5 pts</span>
                  </div>
                  <div className="dk-log-row">
                    <span className="dk-chip dk-tag--lavender">D · MATCH</span>
                    <span className="dk-log-name">Ammodiscus_D1 · Planispiral tubular</span>
                    <span className="dk-log-score">+8 pts</span>
                  </div>
                  <div className="dk-log-row">
                    <span className="dk-chip dk-tag--mint">S · MATCH</span>
                    <span className="dk-log-name">Ammodiscus_S1 · Fine agglutinated</span>
                    <span className="dk-log-score">+6 pts</span>
                  </div>
                  <div className="dk-log-row">
                    <span className="dk-chip dk-tag--coral">EXCLUDED</span>
                    <span className="dk-log-name">18 genera · Mandatory conflict</span>
                    <span className="dk-log-score">CONFIRMED (19)</span>
                  </div>
                </div>
              </div>
            </article>

            {/* Dark Feature Card 02: Visual AI Demo */}
            <article
              ref={(el) => { cardRefs.current[1] = el; }}
              data-sticky-idx="1"
              style={{ "--card-idx": 1, "--card-depth": 0 }}
              className={`dk-dark-card dk-feat-card${activeSticky === 1 ? " is-focused" : ""}`}
            >
              <div className="dk-feat-head">
                <div>
                  <span className="dk-feat-kicker">02 · VISUAL AI STUDIO</span>
                  <h3>{stickyFeatures[1].title[lang]}</h3>
                </div>
                <Link to="/vlm" className="dk-btn dk-btn--sm dk-btn--outline-dark">
                  {lang === "tr" ? "İncele ↳" : "Learn more ↳"}
                </Link>
              </div>
              <div className="dk-demo-surface dk-demo-split">
                <div className="dk-demo-thumb">
                  <img src={thinSectionVisual} alt={lang === "tr" ? "İnce kesit örneği" : "Thin section specimen"} loading="lazy" />
                  <span className="dk-demo-img-tag">THIN_SECTION_40X.JPG</span>
                </div>
                <div className="dk-demo-bars">
                  <div className="dk-bar-item">
                    <div className="dk-bar-head"><span>CHR_01 · WALL</span><span className="dk-chip dk-tag--green">PRESENT</span></div>
                    <div className="dk-bar-track"><span style={{ width: "94%" }} /></div>
                  </div>
                  <div className="dk-bar-item">
                    <div className="dk-bar-head"><span>CHR_03 · COILING</span><span className="dk-chip dk-tag--lavender">PLANISPIRAL</span></div>
                    <div className="dk-bar-track"><span style={{ width: "86%" }} /></div>
                  </div>
                  <div className="dk-bar-item">
                    <div className="dk-bar-head"><span>CHR_11 · CHAMBERLETS</span><span className="dk-chip dk-tag--mint">OBSERVED</span></div>
                    <div className="dk-bar-track"><span style={{ width: "78%" }} /></div>
                  </div>
                </div>
              </div>
            </article>

            {/* Dark Feature Card 03: 3D Virtual Lab */}
            <article
              ref={(el) => { cardRefs.current[2] = el; }}
              data-sticky-idx="2"
              style={{ "--card-idx": 2, "--card-depth": 0 }}
              className={`dk-dark-card dk-feat-card${activeSticky === 2 ? " is-focused" : ""}`}
            >
              <div className="dk-feat-head">
                <div>
                  <span className="dk-feat-kicker">03 · 3D VIRTUAL MUSEUM</span>
                  <h3>{stickyFeatures[2].title[lang]}</h3>
                </div>
                <Link to="/lab" className="dk-btn dk-btn--sm dk-btn--outline-dark">
                  {lang === "tr" ? "İncele ↳" : "Learn more ↳"}
                </Link>
              </div>
              <div className="dk-demo-surface dk-demo-split">
                <div className="dk-demo-thumb dk-demo-thumb--cutaway">
                  <img src={shellCutawayVisual} alt={lang === "tr" ? "3B kavkı kesit modeli" : "3D shell cutaway model"} loading="lazy" />
                  <span className="dk-demo-img-tag">GLB · SECTION SLIDER</span>
                </div>
                <div className="dk-demo-chart-wrap">
                  <div className="dk-demo-chips">
                    <span className="dk-chip dk-chip--dark">HYALINE</span>
                    <span className="dk-chip dk-chip--dark">PLANISPIRAL</span>
                    <span className="dk-chip dk-chip--dark">LOG RULER</span>
                  </div>
                  <svg className="dk-sparkline" viewBox="0 0 220 76" fill="none" aria-hidden="true">
                    <path d="M8 62 C 42 58, 64 26, 98 30 C 132 34, 152 14, 212 12" stroke="#5065F6" strokeWidth="2.2" />
                    <path d="M8 68 C 44 62, 74 44, 114 42 C 154 40, 178 28, 212 24" stroke="#3FCF8E" strokeWidth="1.6" strokeDasharray="3 3" />
                    <circle cx="98" cy="30" r="3.5" fill="#C7CCFF" />
                    <circle cx="212" cy="12" r="3.5" fill="#3FCF8E" />
                  </svg>
                  <span className="dk-chart-cap">CHAMBER PROGRESSION · 0.2mm → 4.8mm</span>
                </div>
              </div>
            </article>

            {/* Dark Feature Card 04: Live WoRMS + Stratigraphy */}
            <article
              ref={(el) => { cardRefs.current[3] = el; }}
              data-sticky-idx="3"
              style={{ "--card-idx": 3, "--card-depth": 0 }}
              className={`dk-dark-card dk-feat-card${activeSticky === 3 ? " is-focused" : ""}`}
            >
              <div className="dk-feat-head">
                <div>
                  <span className="dk-feat-kicker">04 · WORMS & STRATIGRAPHY</span>
                  <h3>{stickyFeatures[3].title[lang]}</h3>
                </div>
                <Link to="/jeoloji" className="dk-btn dk-btn--sm dk-btn--outline-dark">
                  {lang === "tr" ? "İncele ↳" : "Learn more ↳"}
                </Link>
              </div>
              <div className="dk-demo-surface">
                <div className="dk-demo-chips">
                  <span className="dk-chip dk-chip--dark">EXTANT_ONLY=FALSE</span>
                  <span className="dk-chip dk-chip--dark">70 ACCEPTED</span>
                  <span className="dk-chip dk-chip--dark">3 SYNONYMS</span>
                </div>
                <div className="dk-demo-log">
                  <div className="dk-log-row">
                    <span className="dk-chip dk-tag--green">ACCEPTED</span>
                    <span className="dk-log-name">Rhabdammina · AphiaID 112315</span>
                    <span className="dk-log-score">WORMS OK</span>
                  </div>
                  <div className="dk-log-row">
                    <span className="dk-chip dk-tag--green">ACCEPTED</span>
                    <span className="dk-log-name">Idalina · AphiaID 520932</span>
                    <span className="dk-log-score">FOSSIL OK</span>
                  </div>
                  <div className="dk-log-row">
                    <span className="dk-chip dk-tag--lavender">SYNONYM</span>
                    <span className="dk-log-name">Planocamerinoides → Nummulites</span>
                    <span className="dk-log-score">RESOLVED</span>
                  </div>
                </div>
              </div>
            </article>
          </div>
        </div>
      </section>

      {/* ══════════════════════════════════════════════════════════════════
          LAYER 4 · KANIT & KAPSAM (#5065F6 FULL-WIDTH BLUE · Bento + Badges + Giant Marquee + Ticker)
          ══════════════════════════════════════════════════════════════════ */}
      <section className="dk-sheet dk-sheet--blue dk-proof" aria-labelledby="dk-proof-title">
        <div className="ms-container">
          <div className="dk-split-header">
            <div>
              <span className="dk-eyebrow">
                {lang === "tr" ? "PALEONTOLOJİK KAPSAM" : "PALEONTOLOGICAL SCOPE"}
              </span>
              <h2 id="dk-proof-title" className="dk-section-h2 dk-two-tone">
                {lang === "tr" ? "Bilimsel tekrarlanabilirlik için" : "Built for scientific"}
                <span className="dk-two-tone-muted">
                  {lang === "tr" ? "kanıt temelli bilgi grafı." : "reproducibility and clarity."}
                </span>
              </h2>
            </div>
            <p className="dk-split-desc">
              {lang === "tr"
                ? "Paleosen–Eosen dönemine ait 75 bentik cins, 104 tanı yolu ve literatür tip kesitleriyle yapılandırılmış açık paleontolojik bilgi tabanı."
                : "An open paleontological knowledge base structured around 75 Paleocene–Eocene benthic genera, 104 diagnostic paths, and literature type sections."}
            </p>
          </div>

          {/* Bento Grid: 2 Testimonials + 3 Thin Oversized Counters + 1 Visual */}
          <div className="dk-bento-grid">
            <div className="dk-bento-card dk-bento-quote-1">
              <blockquote className="dk-quote">
                {lang === "tr"
                  ? "Kara kutu tahminler yerine tip kesiti literatürüne, zorunlu karakter kurallarına ve canlı WoRMS kayıtlarına dayanan şeffaf karar desteği."
                  : "Transparent decision support grounded in type-section literature, mandatory morphological rules, and live WoRMS taxonomy rather than black-box guesses."}
              </blockquote>
              <div className="dk-quote-author">
                <span className="dk-avatar">EG</span>
                <div>
                  <strong>{lang === "tr" ? "GeoKnow Araştırma Grubu" : "GeoKnow Research Group"}</strong>
                  <span>{lang === "tr" ? "ESOGÜ · Jeoloji Mühendisliği Bölümü" : "ESOGÜ · Dept. of Geological Engineering"}</span>
                </div>
              </div>
            </div>

            <div className="dk-bento-card dk-bento-stat">
              <AnimatedCounter value={75} />
              <span className="dk-stat-label">
                {lang === "tr" ? "BENTİK FORAMİNİFER CİNSİ" : "BENTHIC FORAMINIFERA GENERA"}
              </span>
            </div>

            <div className="dk-bento-card dk-bento-stat">
              <AnimatedCounter value={708} />
              <span className="dk-stat-label">
                {lang === "tr" ? "DERECELİ KURAL KARTI (M/D/S/C)" : "GRADED RULE CARDS (M/D/S/C)"}
              </span>
            </div>

            <div className="dk-bento-card dk-bento-stat">
              <AnimatedCounter value={21} />
              <span className="dk-stat-label">
                {lang === "tr" ? "KONTROLLÜ KARAKTER SÖZLÜĞÜ" : "CONTROLLED MORPHOLOGICAL CHARS"}
              </span>
            </div>

            <div className="dk-bento-card dk-bento-photo">
              <img
                src={collectionPhoto}
                alt={lang === "tr" ? "Jeoloji koleksiyonları incelemesi" : "Geological collection inspection"}
                loading="lazy"
              />
              <span className="dk-bento-photo-cap">ESOGÜ · STONE ACADEMY ARCHIVE</span>
            </div>

            <div className="dk-bento-card dk-bento-quote-2">
              <blockquote className="dk-quote">
                {lang === "tr"
                  ? "Gözlenemeyen veya belirsiz ince kesit özelliklerini hata olarak cezalandırmayan, paleontoloğun sahadaki gerçek belirsizliğine uyumlu bir model."
                  : "A diagnostic model aligned with real thin-section uncertainty—preserving unobservable and uncertain states neutrally without false exclusions."}
              </blockquote>
              <div className="dk-quote-author">
                <span className="dk-avatar">ST</span>
                <div>
                  <strong>STONE Digital Geo Academy</strong>
                  <span>{lang === "tr" ? "Türkiye & İspanya Akademik İş Birliği" : "Türkiye & Spain Academic Collaboration"}</span>
                </div>
              </div>
            </div>
          </div>

          {/* Paleontological Wall Groups & Taxonomic Standards Row */}
          <div className="dk-cert-row" aria-label={lang === "tr" ? "Taksonomik kapsam" : "Taxonomic scope"}>
            {[
              { code: "AGGLUTINATED", sub: lang === "tr" ? "25 Bentik Cins" : "25 Benthic Genera" },
              { code: "PORCELANEOUS", sub: lang === "tr" ? "25 Bentik Cins" : "25 Benthic Genera" },
              { code: "HYALINE", sub: lang === "tr" ? "25 Bentik Cins" : "25 Benthic Genera" },
              { code: "WORMS APHIA", sub: lang === "tr" ? "Canlı Takson Kaydı" : "Live Taxon Registry" },
              { code: "OWL 2 · NEO4J", sub: lang === "tr" ? "Şeffaf Kural Grafı" : "Transparent Rule Graph" },
            ].map((item) => (
              <div key={item.code} className="dk-cert-cell">
                <svg className="dk-cert-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
                  <path d="M12 2 4 6v6c0 5 3.4 9.3 8 10 4.6-.7 8-5 8-10V6l-8-4Z" />
                  <path d="m9 12 2 2 4-4" />
                </svg>
                <strong>{item.code}</strong>
                <span>{item.sub}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Giant 900-Weight Infinite Marquee + Mono Stats Ticker */}
        <div className="dk-marquee-wrap" aria-hidden="true">
          <div className="dk-marquee-track">
            <span>PALEOCENE · EOCENE · FORAMINIFERA · ONTOLOGY · GEOKNOW · </span>
            <span>PALEOCENE · EOCENE · FORAMINIFERA · ONTOLOGY · GEOKNOW · </span>
          </div>
        </div>
        <div className="dk-ticker-bar">
          <div className="ms-container dk-ticker-inner">
            <span>AGGLUTINATED: 25 GENERA</span>
            <span>PORCELANEOUS: 25 GENERA</span>
            <span>HYALINE: 25 GENERA</span>
            <span>DIAGNOSTIC PATHS: 104</span>
            <span>STRATIGRAPHY: 59.2 – 47.8 MA</span>
          </div>
        </div>
      </section>

      {/* ══════════════════════════════════════════════════════════════════
          LAYER 5 · ÜRÜN / KURULUM & API (#111111 Ink · 48px Sheet · Segmented Tabs + Code Snippet + Isometric SVG)
          ══════════════════════════════════════════════════════════════════ */}
      <section className="dk-sheet dk-sheet--ink dk-product" aria-labelledby="dk-product-title">
        <div className="ms-container dk-product-grid">
          <div className="dk-product-copy">
            <span className="dk-eyebrow">
              {lang === "tr" ? "AÇIK API & ENTEGRASYON" : "OPEN API & INTEGRATION"}
            </span>
            <h2 id="dk-product-title" className="dk-section-h2 dk-two-tone">
              {lang === "tr" ? "Web arayüzünden veya" : "Query via web workbench"}
              <span className="dk-two-tone-muted">
                {lang === "tr" ? "doğrudan REST API ile sorgulayın." : "or straight from the REST API."}
              </span>
            </h2>

            <div className="dk-segmented dk-segmented--dark dk-product-tabs" role="tablist">
              {Object.entries(apiTabs).map(([key, cfg]) => (
                <button
                  key={key}
                  type="button"
                  role="tab"
                  aria-selected={apiTab === key}
                  className={`dk-segmented-btn${apiTab === key ? " is-active" : ""}`}
                  onClick={() => setApiTab(key)}
                >
                  {cfg.label[lang]}
                </button>
              ))}
            </div>

            <p className="dk-product-desc">{currentApi.desc[lang]}</p>

            <div className="dk-snippet">
              <code>
                <span className="dk-snippet-prompt">$</span>
                {currentApi.cmd}
              </code>
              <button
                type="button"
                className="dk-snippet-copy"
                onClick={() => handleCopy(apiTab, currentApi.cmd)}
              >
                {copiedKey === apiTab
                  ? (lang === "tr" ? "KOPYALANDI ✓" : "COPIED ✓")
                  : (lang === "tr" ? "KOPYALA" : "COPY")}
              </button>
            </div>

            <div className="dk-product-actions">
              <Link to={currentApi.primary.to} className="dk-btn">
                <span>{currentApi.primary[lang]}</span>
                <span aria-hidden="true">→</span>
              </Link>
              <Link to={currentApi.secondary.to} className="dk-btn dk-btn--outline-dark">
                <span>{currentApi.secondary[lang]}</span>
                <span aria-hidden="true">↗</span>
              </Link>
            </div>
          </div>

          {/* Right: Isometric Line Architecture Diagram with Mono Labels */}
          <div className="dk-iso-stage" aria-hidden="true">
            <svg viewBox="0 0 460 390" fill="none" className="dk-iso-svg">
              {/* Top isometric slab: Observation Input */}
              <g transform="translate(0, 12)">
                <polygon points="230,24 392,94 230,164 68,94" fill="rgba(80,101,246,0.12)" stroke="#5065F6" strokeWidth="1.2" />
                <polygon points="68,94 230,164 230,180 68,110" fill="rgba(80,101,246,0.08)" stroke="rgba(255,255,255,0.22)" strokeWidth="1" />
                <polygon points="392,94 230,164 230,180 392,110" fill="rgba(80,101,246,0.18)" stroke="rgba(255,255,255,0.22)" strokeWidth="1" />
                <circle cx="230" cy="94" r="4" fill="#C7CCFF" />
                <text x="230" y="76" textAnchor="middle" fill="#FFFFFF" fontFamily="Geist Mono, monospace" fontSize="10.5" letterSpacing="1.2">01 · OBSERVATIONS</text>
                <text x="230" y="116" textAnchor="middle" fill="rgba(255,255,255,0.62)" fontFamily="Geist Mono, monospace" fontSize="9.5">21 CHR · PRESENT / NEUTRAL</text>
              </g>

              {/* Connecting vertical signal rays */}
              <line x1="230" y1="192" x2="230" y2="216" stroke="#3FCF8E" strokeWidth="1.2" strokeDasharray="3 3" />

              {/* Middle isometric slab: Ontology & Rule Engine */}
              <g transform="translate(0, 114)">
                <polygon points="230,24 392,94 230,164 68,94" fill="rgba(255,255,255,0.04)" stroke="rgba(255,255,255,0.34)" strokeWidth="1.2" />
                <polygon points="68,94 230,164 230,180 68,110" fill="rgba(255,255,255,0.03)" stroke="rgba(255,255,255,0.2)" strokeWidth="1" />
                <polygon points="392,94 230,164 230,180 392,110" fill="rgba(255,255,255,0.07)" stroke="rgba(255,255,255,0.2)" strokeWidth="1" />
                <circle cx="158" cy="94" r="3.5" fill="#3FCF8E" />
                <circle cx="302" cy="94" r="3.5" fill="#E46374" />
                <text x="230" y="78" textAnchor="middle" fill="#FFFFFF" fontFamily="Geist Mono, monospace" fontSize="10.5" letterSpacing="1.2">02 · NEO4J + OWL 2 ENGINE</text>
                <text x="230" y="114" textAnchor="middle" fill="rgba(255,255,255,0.62)" fontFamily="Geist Mono, monospace" fontSize="9.5">708 RULES · M / D / S / C</text>
              </g>

              <line x1="230" y1="294" x2="230" y2="316" stroke="#C7CCFF" strokeWidth="1.2" strokeDasharray="3 3" />

              {/* Bottom output badge plane */}
              <g transform="translate(0, 212)">
                <polygon points="230,24 392,94 230,164 68,94" fill="rgba(63,207,142,0.08)" stroke="#3FCF8E" strokeWidth="1.2" />
                <text x="230" y="88" textAnchor="middle" fill="#3FCF8E" fontFamily="Geist Mono, monospace" fontSize="10.5" letterSpacing="1.2">03 · VERIFIED GENUS + WORMS</text>
                <text x="230" y="108" textAnchor="middle" fill="rgba(255,255,255,0.68)" fontFamily="Geist Mono, monospace" fontSize="9.5">VERIFIED GENUS · APHIAID · PALEO-DEPTH</text>
              </g>
            </svg>
          </div>
        </div>
      </section>

      {/* ══════════════════════════════════════════════════════════════════
          LAYER 6 · İÇERİK / SAHA & TAKSON KARUSELİ (#FDFCF9 Cream · 48px Sheet)
          ══════════════════════════════════════════════════════════════════ */}
      <section className="dk-sheet dk-sheet--cream dk-content" aria-labelledby="dk-content-title">
        <div className="ms-container">
          <div className="dk-content-header">
            <div>
              <span className="dk-eyebrow">
                {lang === "tr" ? "SAHA RAPORLARI & TAKSON VİTRİNİ" : "FIELD DISPATCHES & TAXON SHOWCASE"}
              </span>
              <h2 id="dk-content-title" className="dk-section-h2 dk-two-tone">
                {lang === "tr" ? "STONE Eskişehir ve" : "STONE Eskişehir and"}
                <span className="dk-two-tone-muted">
                  {lang === "tr" ? "öne çıkan hiyalin cinsler." : "featured hyaline genera."}
                </span>
              </h2>
            </div>
            <Link to="/haberler" className="dk-mono-link">
              {lang === "tr" ? "Tümünü gör" : "See all"}
            </Link>
          </div>

          <div className="dk-post-grid">
            {visibleCarousel.map((item) => (
              <article key={item.id} className="dk-post-card">
                <Link to={item.to} className="dk-post-visual">
                  <div className={`dk-post-media${item.fit === "contain" ? " is-specimen" : ""}`}>
                    <img src={item.img} alt={item.title[lang]} loading="lazy" />
                  </div>
                  <span className="dk-post-date">{item.date[lang]}</span>
                </Link>
                <div className="dk-post-body">
                  <div className="dk-post-top">
                    <h3>
                      <Link to={item.to}>{item.title[lang]}</Link>
                    </h3>
                    <Link to={item.to} className="dk-btn dk-btn--sm dk-btn--outline">
                      {lang === "tr" ? "İncele" : "Read post"}
                    </Link>
                  </div>
                  <div className="dk-post-footer">
                    <span className="dk-post-avatar" aria-hidden="true">{item.initials}</span>
                    <span>{item.meta[lang]}</span>
                  </div>
                </div>
              </article>
            ))}
          </div>

          {/* Left bordered progress box (active line + dots), right square ← → buttons */}
          <div className="dk-carousel-controls">
            <div className="dk-carousel-indicator" role="tablist" aria-label={lang === "tr" ? "Karusel konumu" : "Carousel position"}>
              {CAROUSEL_ITEMS.map((item, idx) => (
                <button
                  key={item.id}
                  type="button"
                  role="tab"
                  aria-selected={carouselIndex === idx}
                  aria-label={`${idx + 1} / ${CAROUSEL_ITEMS.length}`}
                  className={`dk-carousel-dot${carouselIndex === idx ? " is-active" : ""}`}
                  onClick={() => setCarouselIndex(idx)}
                />
              ))}
            </div>
            <div className="dk-carousel-arrows">
              <button
                type="button"
                className="dk-carousel-arrow-btn"
                onClick={prevSlide}
                aria-label={lang === "tr" ? "Önceki kart" : "Previous card"}
              >
                ←
              </button>
              <button
                type="button"
                className="dk-carousel-arrow-btn"
                onClick={nextSlide}
                aria-label={lang === "tr" ? "Sonraki kart" : "Next card"}
              >
                →
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* ══════════════════════════════════════════════════════════════════
          LAYER 7 · KAPANIŞ CTA (#F5F4F1 Sand · 48px Sheet · flows into #1D1D1D Footer)
          ══════════════════════════════════════════════════════════════════ */}
      <section className="dk-sheet dk-sheet--sand dk-closing-cta" aria-labelledby="dk-cta-title">
        <div className="ms-container dk-closing-grid">
          <h2 id="dk-cta-title" className="dk-closing-h2 dk-two-tone">
            {lang === "tr" ? "Mikro-fosil tanı sürecinizi" : "Accelerate your micro-fossil"}
            <span className="dk-two-tone-muted">
              {lang === "tr" ? "bilimsel karar desteğiyle hızlandırın." : "diagnosis with open ontology."}
            </span>
          </h2>
          <div className="dk-closing-right">
            <p>
              {lang === "tr"
                ? "Numunelerinizi 78 soruluk karar ağacıyla adım adım değerlendirin veya 21 kontrollü karakteri puanlama motorunda çalıştırın."
                : "Walk through the 78-question dichotomous key or evaluate specimens across all 21 controlled morphological characters."}
            </p>
            <div className="dk-closing-btns">
              <Link to="/tani" className="dk-btn dk-btn--lg">
                <span>{lang === "tr" ? "Tanı Yapmaya Başla" : "Start Identification"}</span>
                <span aria-hidden="true">→</span>
              </Link>
              <Link to="/vlm" className="dk-btn dk-btn--lg dk-btn--outline">
                <span>{lang === "tr" ? "Görsel YZ Analizi" : "Visual AI Analysis"}</span>
                <span aria-hidden="true">↗</span>
              </Link>
            </div>
          </div>
        </div>
      </section>
    </main>
  );
}
