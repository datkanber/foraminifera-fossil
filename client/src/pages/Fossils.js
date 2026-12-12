import { useState, useEffect } from "react";
import { useSearchParams } from "react-router-dom";
import PageHero from "../components/ms/PageHero";
import "../styles/pages/fossils.css";
import foram1 from "../assets/images/foram1-cutout.png";
import TaxonProfileCard from "../components/TaxonProfileCard";
import { useLanguage } from "../contexts/LanguageContext";
import characterDictionary from "../../../api/data/characters.json";

const API = process.env.REACT_APP_API_URL + "/api/diagnose";

function WarningSvg() {
  return (
    <svg className="ms-inline-svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" />
      <line x1="12" y1="9" x2="12" y2="13" />
      <line x1="12" y1="17" x2="12.01" y2="17" />
    </svg>
  );
}

function HintSvg() {
  return (
    <svg className="ms-inline-svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <circle cx="12" cy="12" r="10" />
      <line x1="12" y1="16" x2="12" y2="12" />
      <line x1="12" y1="8" x2="12.01" y2="8" />
    </svg>
  );
}

const renderText = (str, lang) => {
  if (!str) return null;
  const clean = lang === 'en' ? str.replace(/\s*\([^)]*\)$/, '') : str;
  return <span dangerouslySetInnerHTML={{ __html: clean.replace(/\*(.*?)\*/g, '<em>$1</em>') }} />;
};

const getAnswerLabel = (answer, lang, t) => {
  let label = lang === 'tr'
    ? (answer.labelTr || answer.labelEn || answer.value || answer.code)
    : (answer.labelEn || answer.value || answer.code);
  if (answer.value === 'YES') label = t("taxon.yes");
  if (answer.value === 'NO') label = t("taxon.no");
  return label;
};

// ─── STATUS / LEVEL META ────────────────────────────────────────────────────
const getStatusMeta = (t) => ({
  CONFIRMED_GENUS:          { label: t("status.confirmed"),      color: "var(--ms-success)",      bg: "var(--ms-success-bg)" },
  PROBABLE_GENUS:           { label: t("status.probable"),       color: "var(--ms-warning)",      bg: "var(--ms-warning-bg)" },
  CANDIDATE_GENUS:          { label: t("status.candidate"),      color: "var(--color-accent-text)", bg: "var(--ms-blue-tint)" },
  INDETERMINATE:            { label: t("status.indeterminate"),  color: "var(--ms-danger)",       bg: "var(--ms-danger-bg)" },
  NO_MATCH_WITHIN_CORE_TAXA:{ label: t("status.nomatch"),        color: "var(--ms-gray-150)",     bg: "var(--ms-gray-30)" },
});

const getLevelLabels = (t) => ({
  M: { label: t("level.m"), color: "var(--ms-danger)",       bg: "var(--ms-danger-bg)" },
  D: { label: t("level.d"), color: "var(--color-accent-text)", bg: "var(--ms-blue-tint)" },
  S: { label: t("level.s"), color: "var(--ms-success)",      bg: "var(--ms-success-bg)" },
  C: { label: t("level.c"), color: "var(--ms-gray-150)",     bg: "var(--ms-gray-30)" },
});

// ─── MODULE MAP ──────────────────────────────────────────────────────────────
const MODULE_VALUE_TO_LABEL = {
  AGGLUTINATED: "Aglütinat",
  PORCELANEOUS: "Porselen",
  HYALINE: "Hyalin",
};

// ═══════════════════════════════════════════════════════════════════════════════
// MAIN PAGE
// ═══════════════════════════════════════════════════════════════════════════════
function Fossils() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialParam = searchParams.get("mode");
  const validInitial = initialParam === "wizard" || initialParam === "scoring" ? initialParam : null;
  const [mode, setMode] = useState(validInitial);
  const { lang, t } = useLanguage();

  useEffect(() => {
    const param = searchParams.get("mode");
    if (param === "wizard" || param === "scoring") {
      setMode(param);
    } else if (param === null && mode !== null) {
      // Keep current mode unless user explicitly cleared via navigation
    }
  }, [searchParams]); // eslint-disable-line

  const openMode = (nextMode) => {
    setMode(nextMode);
    if (nextMode) {
      setSearchParams({ mode: nextMode }, { replace: true });
    } else {
      setSearchParams({}, { replace: true });
    }
  };

  return (
    <main id="fossils" className={`ms-fossils-page${mode ? " is-active-mode" : ""}`} lang={lang}>
      <PageHero
        eyebrow={lang === "tr" ? "Paleontolojik Tanı ve Karar Destek" : "Paleontological Diagnosis & Decision Support"}
        title={t("fossils.title")}
        text={mode === null ? t("fossils.desc") : undefined}
        tone="gray"
        compact
        image={mode === null ? foram1 : undefined}
        imageFit="cutout"
        imageAlt={lang === "tr" ? "Foraminifera morfolojisi" : "Foraminifera morphology"}
        actions={mode === null ? (
          <div className="fossils-hero-actions">
            <button type="button" className="dk-btn dk-btn--lg" onClick={() => openMode("wizard")}>
              <span>{lang === "tr" ? "Adım Adım Tanıya Başla" : "Start Step-by-Step"}</span>
              <span aria-hidden="true">→</span>
            </button>
            <button type="button" className="dk-btn dk-btn--lg dk-btn--outline-dark" onClick={() => openMode("scoring")}>
              <span>{lang === "tr" ? "Karakter Puanlamayı Aç" : "Open Character Scoring"}</span>
              <span aria-hidden="true">→</span>
            </button>
          </div>
        ) : undefined}
      />

      <section className="ms-section ms-fossils-section">
        <div className="ms-container">
          {mode === null && <ModeSelector onSelect={openMode} />}
          {mode === "wizard" && (
            <WizardMode
              onBack={() => openMode(null)}
              onSwitchMode={() => openMode("scoring")}
            />
          )}
          {mode === "scoring" && (
            <ScoringMode
              onBack={() => openMode(null)}
              onSwitchMode={() => openMode("wizard")}
            />
          )}
        </div>
      </section>
    </main>
  );
}

// ─── MODE SELECTOR ──────────────────────────────────────────────────────────
function WizardPreviewGraphic({ lang }) {
  return (
    <svg className="mode-visual-svg" viewBox="0 0 380 124" fill="none" aria-hidden="true">
      {/* Planispiral foraminifera specimen on left */}
      <g transform="translate(56, 62)">
        <circle cx="0" cy="0" r="34" fill="rgba(255,255,255,0.03)" stroke="rgba(255,255,255,0.16)" strokeWidth="1" />
        <path
          d="M 0 0 C 4 -4, 10 -3, 10 3 C 10 10, 1 14, -6 12 C -15 9, -19 -2, -14 -12 C -8 -23, 8 -27, 19 -19 C 30 -10, 32 9, 22 22 C 11 33, -10 34, -24 22"
          stroke="#FFFFFF"
          strokeWidth="1.6"
          strokeLinecap="round"
        />
        <path d="M 10 3 L 24 8 M -6 12 L -14 26 M -14 -12 L -28 -16 M 19 -19 L 26 -24" stroke="rgba(255,255,255,0.45)" strokeWidth="1" strokeLinecap="round" />
        <circle cx="0" cy="0" r="2.6" fill="#3FCF8E" />
      </g>

      {/* Branching dichotomous paths */}
      <path d="M 96 62 H 134 C 146 62, 146 34, 162 34 H 184" stroke="#5065F6" strokeWidth="1.6" />
      <path d="M 134 62 C 146 62, 146 90, 162 90 H 184" stroke="rgba(255,255,255,0.22)" strokeWidth="1.2" strokeDasharray="3 3" />
      <path d="M 254 34 H 286" stroke="#3FCF8E" strokeWidth="1.6" />

      {/* Active decision node 1 */}
      <rect x="184" y="20" width="70" height="28" rx="6" fill="rgba(80,101,246,0.18)" stroke="#5065F6" strokeWidth="1.2" />
      <text x="219" y="38" textAnchor="middle" fill="#FFFFFF" fontFamily="Geist Mono, monospace" fontSize="9.5" fontWeight="600">
        {lang === "tr" ? "SARILIM" : "COILING"}
      </text>

      {/* Neutral branch node */}
      <rect x="184" y="76" width="70" height="28" rx="6" fill="rgba(255,255,255,0.03)" stroke="rgba(255,255,255,0.18)" strokeWidth="1" />
      <text x="219" y="94" textAnchor="middle" fill="rgba(255,255,255,0.52)" fontFamily="Geist Mono, monospace" fontSize="9.5">
        {lang === "tr" ? "NÖTR / ?" : "NEUTRAL"}
      </text>

      {/* Confirmed genus outcome pill */}
      <rect x="286" y="18" width="78" height="32" rx="7" fill="rgba(63,207,142,0.16)" stroke="#3FCF8E" strokeWidth="1.25" />
      <circle cx="299" cy="34" r="3.5" fill="#3FCF8E" />
      <text x="331" y="38" textAnchor="middle" fill="#FFFFFF" fontFamily="Geist Mono, monospace" fontSize="9.5" fontWeight="600">
        {lang === "tr" ? "CİNS ✓" : "GENUS ✓"}
      </text>
    </svg>
  );
}

function ScoringPreviewGraphic({ lang }) {
  return (
    <svg className="mode-visual-svg" viewBox="0 0 380 124" fill="none" aria-hidden="true">
      {/* Chambered discoid/fusiform foraminifera specimen on left */}
      <g transform="translate(56, 62)">
        <circle cx="0" cy="0" r="32" fill="rgba(255,255,255,0.03)" stroke="rgba(255,255,255,0.22)" strokeWidth="1.2" />
        <circle cx="0" cy="0" r="21" stroke="#FFFFFF" strokeWidth="1.4" />
        <circle cx="0" cy="0" r="10" stroke="rgba(255,255,255,0.7)" strokeWidth="1.2" />
        <circle cx="0" cy="0" r="3.5" fill="#C7CCFF" />
        <path d="M 0 -32 V -21 M 0 21 V 32 M -32 0 H -21 M 21 0 H 32 M -22 -22 L -15 -15 M 15 15 L 22 22 M 22 -22 L 15 -15 M -15 15 L -22 22" stroke="rgba(255,255,255,0.48)" strokeWidth="1" />
      </g>

      {/* Evidence-weighted M / D / S scoring bars */}
      <g transform="translate(114, 22)">
        {/* Row M */}
        <rect x="0" y="0" width="24" height="18" rx="4" fill="rgba(63,207,142,0.2)" stroke="#3FCF8E" strokeWidth="1" />
        <text x="12" y="12.5" textAnchor="middle" fill="#3FCF8E" fontFamily="Geist Mono, monospace" fontSize="9.5" fontWeight="700">M</text>
        <rect x="34" y="5" width="176" height="8" rx="4" fill="rgba(255,255,255,0.08)" />
        <rect x="34" y="5" width="154" height="8" rx="4" fill="#3FCF8E" />
        <text x="220" y="12.5" fill="#FFFFFF" fontFamily="Geist Mono, monospace" fontSize="10" fontWeight="600">+5</text>

        {/* Row D */}
        <rect x="0" y="30" width="24" height="18" rx="4" fill="rgba(80,101,246,0.24)" stroke="#8F9EFF" strokeWidth="1" />
        <text x="12" y="42.5" textAnchor="middle" fill="#C7CCFF" fontFamily="Geist Mono, monospace" fontSize="9.5" fontWeight="700">D</text>
        <rect x="34" y="35" width="176" height="8" rx="4" fill="rgba(255,255,255,0.08)" />
        <rect x="34" y="35" width="136" height="8" rx="4" fill="#5065F6" />
        <text x="220" y="42.5" fill="#FFFFFF" fontFamily="Geist Mono, monospace" fontSize="10" fontWeight="600">+8</text>

        {/* Row S */}
        <rect x="0" y="60" width="24" height="18" rx="4" fill="rgba(255,255,255,0.08)" stroke="rgba(255,255,255,0.28)" strokeWidth="1" />
        <text x="12" y="72.5" textAnchor="middle" fill="#FFFFFF" fontFamily="Geist Mono, monospace" fontSize="9.5" fontWeight="600">S</text>
        <rect x="34" y="65" width="176" height="8" rx="4" fill="rgba(255,255,255,0.08)" />
        <rect x="34" y="65" width="108" height="8" rx="4" fill="rgba(255,255,255,0.68)" />
        <text x="220" y="72.5" fill="rgba(255,255,255,0.75)" fontFamily="Geist Mono, monospace" fontSize="10">
          {lang === "tr" ? "+6" : "+6"}
        </text>
      </g>
    </svg>
  );
}

function LedgerFossilIcon({ kind }) {
  return (
    <svg className="mode-ledger-icon" viewBox="0 0 28 28" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {kind === "agg" && (
        <path d="M 14 14 C 15.8 12.2, 18.5 13, 18.5 15.5 C 18.5 18.8, 14.2 20.5, 11 19.2 C 7.2 17.6, 6.2 12.4, 8.6 8.8 C 11.4 4.8, 17.6 4.4, 21.4 8.2 C 25 11.8, 24.8 18.4, 20.4 22.2" />
      )}
      {kind === "porc" && (
        <>
          <path d="M 4 14 Q 14 5, 24 14 Q 14 23, 4 14 Z" />
          <path d="M 7 14 Q 14 10, 21 14 M 7 14 Q 14 18, 21 14" strokeWidth="1.1" />
        </>
      )}
      {kind === "hya" && (
        <>
          <circle cx="14" cy="14" r="9.5" />
          <circle cx="14" cy="14" r="5.5" />
          <circle cx="14" cy="14" r="2" fill="currentColor" stroke="none" />
        </>
      )}
      {kind === "rules" && (
        <>
          <rect x="4.5" y="5.5" width="19" height="17" rx="3" />
          <path d="M 9 11 H 19 M 9 15 H 16 M 9 19 H 13" />
        </>
      )}
    </svg>
  );
}

function ModeSelector({ onSelect }) {
  const { lang, t } = useLanguage();
  return (
    <div className="mode-workbench">
      <div className="mode-workbench-head">
        <h2>{lang === "tr" ? "Başlamak için bir tanı yöntemi seçin" : "Choose a diagnostic method to begin"}</h2>
        <p>
          {lang === "tr"
            ? "Aşağıdaki araçlardan birine tıklayarak doğrudan soru-cevap veya karakter puanlama ekranına geçebilirsiniz."
            : "Click either instrument below to enter the interactive step-by-step key or 21-character scoring engine."}
        </p>
      </div>

      <div className="mode-selector">
        <button type="button" className="mode-card mode-card--primary" onClick={() => onSelect("wizard")}>
          <span className="mode-card-visual" aria-hidden="true">
            <span className="mode-card-bar">
              <span className="mode-card-kicker">
                {lang === "tr" ? "01 · DİKOTOMİK ANAHTAR" : "01 · DICHOTOMOUS KEY"}
              </span>
              <span className="mode-card-pill mode-card-pill--green">
                {lang === "tr" ? "78 DÜĞÜM" : "78 NODES"}
              </span>
            </span>
            <WizardPreviewGraphic lang={lang} />
          </span>
          <span className="mode-card-body">
            <span className="mode-card-title-row">
              <strong>{t("mode.wizard.title")}</strong>
              <span className="mode-recommended-badge">
                {lang === "tr" ? "ÖNERİLEN" : "RECOMMENDED"}
              </span>
            </span>
            <span className="mode-card-description">{t("mode.wizard.desc")}</span>
            <span className="mode-card-steps-preview" aria-hidden="true">
              <span>{lang === "tr" ? "Duvar Bileşimi" : "Wall Composition"}</span>
              <span>→</span>
              <span>{lang === "tr" ? "Sarılım & Loca" : "Coiling & Chambers"}</span>
              <span>→</span>
              <span>{lang === "tr" ? "Kural Kartları & WoRMS" : "Rule Cards & WoRMS"}</span>
            </span>
            <span className="mode-card-cta-btn mode-card-cta-btn--primary">
              <span>{lang === "tr" ? "Adım Adım Tanıya Başla" : "Start Step-by-Step Diagnosis"}</span>
              <span className="mode-cta-arrow" aria-hidden="true">→</span>
            </span>
          </span>
        </button>

        <button type="button" className="mode-card" onClick={() => onSelect("scoring")}>
          <span className="mode-card-visual" aria-hidden="true">
            <span className="mode-card-bar">
              <span className="mode-card-kicker">
                {lang === "tr" ? "02 · KANIT AĞIRLIKLI MATRİS" : "02 · EVIDENCE MATRIX"}
              </span>
              <span className="mode-card-pill mode-card-pill--lavender">
                {lang === "tr" ? "21 KARAKTER" : "21 CHARS"}
              </span>
            </span>
            <ScoringPreviewGraphic lang={lang} />
          </span>
          <span className="mode-card-body">
            <span className="mode-card-title-row">
              <strong>{t("mode.scoring.title")}</strong>
            </span>
            <span className="mode-card-description">{t("mode.scoring.desc")}</span>
            <span className="mode-card-steps-preview" aria-hidden="true">
              <span>{lang === "tr" ? "21 Karakter" : "21 Characters"}</span>
              <span>→</span>
              <span>{lang === "tr" ? "Zorunlu Eleme (M)" : "Mandatory Filter (M)"}</span>
              <span>→</span>
              <span>{lang === "tr" ? "Aday Sıralaması" : "Candidate Ranking"}</span>
            </span>
            <span className="mode-card-cta-btn mode-card-cta-btn--dark">
              <span>{lang === "tr" ? "Karakter Puanlamayı Aç" : "Open Character Scoring"}</span>
              <span className="mode-cta-arrow" aria-hidden="true">→</span>
            </span>
          </span>
        </button>
      </div>

      <dl className="mode-scope-ledger" aria-label={lang === "tr" ? "Tanı ontolojisi kapsamı" : "Diagnostic ontology scope"}>
        <div>
          <span className="mode-ledger-head">
            <LedgerFossilIcon kind="agg" />
            <dt>{lang === "tr" ? "Aglütinat Modülü" : "Agglutinated Module"}</dt>
          </span>
          <dd>
            <span className="mode-ledger-num">25</span>
            <span className="mode-ledger-unit">{lang === "tr" ? "Cins" : "Genera"}</span>
          </dd>
        </div>
        <div>
          <span className="mode-ledger-head">
            <LedgerFossilIcon kind="porc" />
            <dt>{lang === "tr" ? "Porselen Modülü" : "Porcelaneous Module"}</dt>
          </span>
          <dd>
            <span className="mode-ledger-num">25</span>
            <span className="mode-ledger-unit">{lang === "tr" ? "Cins" : "Genera"}</span>
          </dd>
        </div>
        <div>
          <span className="mode-ledger-head">
            <LedgerFossilIcon kind="hya" />
            <dt>{lang === "tr" ? "Hiyalin Modülü" : "Hyaline Module"}</dt>
          </span>
          <dd>
            <span className="mode-ledger-num">25</span>
            <span className="mode-ledger-unit">{lang === "tr" ? "Cins" : "Genera"}</span>
          </dd>
        </div>
        <div>
          <span className="mode-ledger-head">
            <LedgerFossilIcon kind="rules" />
            <dt>{lang === "tr" ? "Kural & Sözlük" : "Rules & Vocabulary"}</dt>
          </span>
          <dd>
            <span className="mode-ledger-num">708</span>
            <span className="mode-ledger-unit">{lang === "tr" ? "Kural · 21 CHR" : "Rules · 21 CHR"}</span>
          </dd>
        </div>
      </dl>
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════════════════
// WIZARD MODE — step-by-step decision tree
// ═══════════════════════════════════════════════════════════════════════════════
function WizardMode({ onBack, onSwitchMode }) {
  // Stack of {nodeType, node} — history of visited nodes
  const [stack, setStack] = useState([]); // previous states
  const [current, setCurrent] = useState(null);
  const [result, setResult]   = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError]     = useState(null);
  const { lang, t } = useLanguage();
  // Human-readable breadcrumb: [{q, a}]
  const [crumbs, setCrumbs]   = useState([]);

  // ── Fetch composition question on mount ──────────────────────────────────
  useEffect(() => {
    fetchStart();
  }, []); // eslint-disable-line

  const fetchStart = async () => {
    setLoading(true); setError(null);
    try {
      const res  = await fetch(`${API}/question`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({}),
      });
      const data = await res.json();
      if (!res.ok || data.success === false) throw new Error(data.error || "Sunucu hatası");
      setCurrent(data);
    } catch (e) { setError("API bağlantısı kurulamadı: " + e.message); }
    finally  { setLoading(false); }
  };

  // ── User picks an answer ─────────────────────────────────────────────────
  const handleAnswer = async (answer) => {
    setLoading(true); setError(null);

    // Push current to stack (for back navigation)
    setStack((s) => [...s, { current, result }]);

    const qText = lang === 'tr' ? (current.node?.textTr || "Kavkı bileşimi nedir?") : (current.node?.textEn || "What is the test composition?");
    const aLabel = getAnswerLabel(answer, lang, t);

    try {
      // ── Step A: CHR_01 composition chosen → fetch module entry question ──
      if (current.nodeType === "module_select") {
        const moduleCode = answer.code || answer.value; // e.g. "AGGLUTINATED"
        if (moduleCode === "NOT_OBSERVABLE" || moduleCode === "UNCERTAIN") {
          const res = await fetch(`${API}/question`, {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ nodeId: "START", answerValue: moduleCode }),
          });
          const data = await res.json();
          if (!res.ok || data.success === false) throw new Error(data.error || "Sunucu hatası");
          setCrumbs((c) => [...c, { q: qText, a: aLabel }]);
          setResult(data); setCurrent(null);
          return;
        }
        const res  = await fetch(`${API}/question/entry`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ module: moduleCode }),
        });
        const data = await res.json();
        if (!res.ok || data.success === false) throw new Error(data.error || "Sunucu hatası");
        setCurrent(data); setResult(null);
        setCrumbs((c) => [...c, { q: qText, a: aLabel }]);
        return;
      }

      // ── Step B: Normal question → walk ANSWER edge by answerKey ──────────
      const requestBody = answer.answerKey
        ? { nodeId: current.node.id, answerKey: answer.answerKey }
        : { nodeId: current.node.id, answerValue: answer.value };
      const res  = await fetch(`${API}/question`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(requestBody),
      });
      const data = await res.json();
      if (!res.ok || data.success === false) throw new Error(data.error || "Sunucu hatası");
      
      // Always record the label of the answer the user selected, never a server-returned edge label.
      setCrumbs((c) => [...c, { q: qText, a: aLabel }]);

      if (data.nodeType === "genus" || data.nodeType === "outcome") {
        setResult(data); setCurrent(null);
      } else {
        setCurrent(data); setResult(null);
      }
    } catch (e) { 
      setError("Hata: " + e.message); 
      // Revert stack and crumbs on error
      setStack((s) => s.slice(0, -1));
    }
    finally { setLoading(false); }
  };

  // ── Go back one step ─────────────────────────────────────────────────────
  const handleBack = () => {
    if (stack.length === 0) return;
    const prev = stack[stack.length - 1];
    setStack((s) => s.slice(0, -1));
    setCrumbs((c) => c.slice(0, -1));
    setCurrent(prev.current);
    setResult(prev.result);
    setError(null);
  };

  // ── Restart ──────────────────────────────────────────────────────────────
  const reset = () => {
    setStack([]); setCrumbs([]); setCurrent(null); setResult(null);
    fetchStart();
  };

  const progressPct = result ? 100 : Math.min(92, Math.max(10, crumbs.length * 14));

  return (
    <div className="wizard-layout">
      <div className="wizard-topbar">
        <div className="wizard-topbar-row">
          <div className="wizard-topbar-left">
            <button className="back-link" onClick={onBack}>{t("btn.back")}</button>
            <span className="wizard-mode-sep" aria-hidden="true">/</span>
            <span className="wizard-mode-current">{t("mode.wizard.title")}</span>
          </div>
          <div className="wizard-topbar-right">
            <span className="wizard-step-pill">
              {lang === 'tr' ? `Adım ${crumbs.length + (result ? 0 : 1)}` : `Step ${crumbs.length + (result ? 0 : 1)}`}
              {" · "}
              {result ? (lang === 'tr' ? "Tamamlandı" : "Complete") : `${progressPct}%`}
            </span>
            {onSwitchMode && (
              <button type="button" className="mode-switch-link" onClick={onSwitchMode}>
                {t("mode.scoring.title")} →
              </button>
            )}
          </div>
        </div>
        <div className="wizard-progress-track" aria-label={lang === 'tr' ? "Tanılama ilerlemesi" : "Diagnosis progress"}>
          <div className="wizard-progress-fill" style={{ width: `${progressPct}%` }} />
        </div>
        {crumbs.length > 0 && (
          <div className="wizard-breadcrumb-inline">
            {crumbs.map((c, i) => (
              <span key={i} className="breadcrumb-step">
                {i > 0 && <span className="breadcrumb-sep">›</span>}
                <span className="breadcrumb-q">{c.q.length > 28 ? c.q.slice(0,28)+"…" : c.q}</span>
                <span className="breadcrumb-a">→ {c.a}</span>
              </span>
            ))}
          </div>
        )}
      </div>

      <div className="wizard-body">
        {/* Sidebar: step log */}
        <div className="wizard-steps">
          <div className="steps-header">{lang === 'tr' ? "Yol" : "Path"} ({crumbs.length} {lang === 'tr' ? "adım" : "steps"})</div>
          {crumbs.length === 0 && <div className="steps-empty">{lang === 'tr' ? "Henüz adım atılmadı." : "No steps taken yet."}</div>}
          {crumbs.map((c, i) => (
            <div key={i} className="step-item">
              <span className="step-num">{i + 1}</span>
              <div>
                <div className="step-q">{c.q.length > 36 ? c.q.slice(0,36)+"…" : c.q}</div>
                <div className="step-a">▶ {c.a}</div>
              </div>
            </div>
          ))}
        </div>

        {/* Main panel */}
        <div className="wizard-main">
          {loading && <div className="wizard-loading"><span className="spinner" /> {lang === 'tr' ? "Yükleniyor..." : "Loading..."}</div>}
          {error   && <div className="wizard-error">{error}</div>}

          {!loading && !error && current && !result && (
            <QuestionCard
              current={current}
              onAnswer={handleAnswer}
              onBack={stack.length > 0 ? handleBack : null}
            />
          )}

          {!loading && !error && result && (
            <ResultCard result={result} onReset={reset} onBack={handleBack} />
          )}
        </div>
      </div>
    </div>
  );
}

// ─── QUESTION CARD ─────────────────────────────────────────────────────────
function QuestionCard({ current, onAnswer, onBack }) {
  const { nodeType, node } = current;
  const { lang, t } = useLanguage();
  // module_select uses node.values; question uses node.answers
  const answers = nodeType === "module_select" ? node.values : (node.answers || []);

  return (
    <div className="question-card">
      {node.sectionSensitive && (
        <div className="section-warning">
          <WarningSvg /> <strong>{lang === 'tr' ? "Kesit Yönü Kontrolü:" : "Section Orientation:"}</strong> {lang === 'tr' ? "Bu soru kesit yönüne duyarlıdır. Aksiyal veya ekvatoryal kesit olduğundan emin olun" : "This question is sensitive to section orientation. Make sure you are using an axial or equatorial section"} (CHR_21).
        </div>
      )}

      <div className="question-code">{node.code || "CHR_01"}</div>
      <div className="question-text">{lang === 'tr' ? (node.textTr || "Kavkı bileşimi nedir?") : (node.textEn || "What is the test composition?")}</div>

      {node.character && (
        <div className="question-chr-badge">
          <span className="chr-id">{node.character.id}</span>
          <span className="chr-name">{lang === 'tr' ? node.character.nameTr : (node.character.nameEn || node.character.nameTr)}</span>
        </div>
      )}

      {node.observationHint && (
        <div className="observation-hint">
          <HintSvg /> {lang === 'tr' ? "Gözlem ipucu" : "Observation hint"}:{" "}
          {Array.isArray(node.observationHint)
            ? node.observationHint.join(", ")
            : node.observationHint}
        </div>
      )}

      <div className="answer-grid">
        {answers.map((a, i) => (
          <button key={a.answerKey || a.code || a.value || i} className="answer-btn" onClick={() => onAnswer(a)}>
            <span className="answer-label">
              {getAnswerLabel(a, lang, t)}
            </span>
            {a.nextType === "genus"   && <span className="answer-tag genus-tag">→ Genus</span>}
            {a.nextType === "outcome" && <span className="answer-tag outcome-tag">→ Outcome</span>}
          </button>
        ))}
      </div>

      <div className="question-nav">
        {onBack && <button className="nav-btn back-btn" onClick={onBack}>← Back</button>}
        <button
          type="button"
          className="nav-btn skip-btn not-observable-btn"
          onClick={() => onAnswer({ value: "NOT_OBSERVABLE", labelTr: "Gözlenemiyor", labelEn: "Not Observable" })}
        >
          {t("btn.not_observable")}
        </button>
        <button
          type="button"
          className="nav-btn skip-btn uncertain-btn"
          onClick={() => onAnswer({ value: "UNCERTAIN", labelTr: "Emin değilim", labelEn: "Uncertain" })}
        >
          {t("btn.uncertain")}
        </button>
      </div>
    </div>
  );
}

// ─── RESULT CARD ───────────────────────────────────────────────────────────
function ResultCard({ result, onReset, onBack }) {
  const { nodeType, node } = result;
  const { lang, t } = useLanguage();

  if (nodeType === "outcome") {
    const isIndet = node.kind === "INDETERMINATE";
    const neutralState =
      result.neutralState ||
      node.neutralState ||
      (node.kind === "NOT_OBSERVABLE" || node.kind === "UNCERTAIN" ? node.kind : null);
    const isNeutral = Boolean(neutralState);
    const isUncertain = neutralState === "UNCERTAIN";

    return (
      <div className="result-card outcome-card">
        <div
          className="result-status"
          style={{
            background: isNeutral ? "var(--ms-warning-bg)" : "var(--ms-danger-bg)",
            color: isNeutral ? "var(--ms-warning)" : "var(--ms-danger)",
          }}
        >
          {isNeutral
            ? isUncertain
              ? (lang === 'tr' ? "EMİN DEĞİLİM" : "UNCERTAIN")
              : (lang === 'tr' ? "GÖZLENEMİYOR" : "NOT OBSERVABLE")
            : isIndet
              ? (lang === 'tr' ? "BELİRSİZ SONUÇ" : "INDETERMINATE RESULT")
              : (lang === 'tr' ? "YÖNLENDİRME" : "FORWARDING")}
        </div>

        <h3 className="result-genus" style={{ fontSize: "20px" }}>
          {isNeutral
            ? isUncertain
              ? (lang === 'tr' ? "Bu karakterden emin olunamadı" : "This character state is uncertain")
              : (lang === 'tr' ? "Bu karakter gözlenemedi" : "This character could not be observed")
            : node.id.replace(/_/g, " ")}
        </h3>

        <p style={{ color: "var(--color-text-muted)", fontSize: "14px", lineHeight: "1.6", marginBottom: "16px" }}>
          {isNeutral
            ? (node.message || (isUncertain
              ? (lang === 'tr' ? "Bu karakterden emin olunamadığından karar ağacında ilerlenemiyor." : "Cannot proceed in decision tree because this character state is uncertain.")
              : (lang === 'tr' ? "Bu karakter gözlenemediğinden karar ağacında ilerlenemiyor." : "Cannot proceed in decision tree because this character is not observable.")))
            : isIndet
              ? (lang === 'tr' ? "Bu kesitte yeterli tanı bilgisi elde edilemedi. Farklı kesit yönü veya ek gözlem deneyin." : "Insufficient diagnostic information in this section. Try a different section or observation.")
              : (lang === 'tr' ? "Karar ağacı bu noktada başka bir dala yönlendiriyor." : "The decision tree forwards to another branch here.")}
        </p>

        {/* Neutral state: show reachable genera */}
        {isNeutral && node.reachableGenera && node.reachableGenera.length > 0 && (
          <div style={{ marginBottom: "16px" }}>
            <div style={{ fontSize: "14px", fontWeight: "600", marginBottom: "8px", color: "var(--color-text)" }}>
              {lang === 'tr' ? "Bu daldan erişilebilir olası cinsler" : "Reachable candidate genera from this branch"} ({node.reachableGenera.length}):
            </div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: "6px" }}>
              {node.reachableGenera.map((g) => (
                <span
                  key={g.name}
                  style={{
                    display: "inline-block",
                    padding: "4px 10px",
                    fontSize: "13px",
                    background: "var(--ms-blue-tint)",
                    border: "1px solid var(--ms-blue-tint-strong)",
                    borderRadius: "var(--radius-md)",
                    color: "var(--color-accent-text)",
                    fontStyle: "italic",
                    fontWeight: "600",
                  }}
                >
                  {g.name}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Neutral state: show available branches for re-selection */}
        {isNeutral && node.availableBranches && node.availableBranches.length > 0 && (
          <div style={{
            background: "var(--ms-info-bg)",
            border: "1px solid var(--ms-blue-tint-strong)",
            borderRadius: "var(--radius-lg)",
            padding: "12px 16px",
            marginBottom: "16px",
            fontSize: "14px",
          }}>
            <strong style={{ color: "var(--color-text)" }}><HintSvg /> {lang === 'tr' ? "İpucu:" : "Hint:"}</strong>{" "}
            <span style={{ color: "var(--color-accent-text)" }}>
              {lang === 'tr' ? "Geri gidip bu soru için mevcut cevaplardan birini seçebilirsiniz:" : "You can go back and choose one of the available answers for this question:"}{" "}
              {node.availableBranches.map((b) => (lang === 'tr' ? b.labelTr : b.labelEn) || b.value).join(", ")}
            </span>
          </div>
        )}

        <div className="result-actions">
          <button className="nav-btn back-btn" onClick={onBack}>← Back</button>
          <button className="nav-btn reset-btn" onClick={onReset}>{t("btn.reset")}</button>
        </div>
      </div>
    );
  }

  // Genus result
  const { name, module, flag, taxonomicReviewRequired, rules = {}, closestComparisons = [] } = node;

  return (
    <div className="result-card genus-result">
      <div className="result-status" style={{ background: "var(--ms-success-bg)", color: "var(--ms-success)" }}>
        ✓ {t("genus.found")}
      </div>
      <h3 className="result-genus"><em>{name}</em></h3>
      <div className="result-module-badge">{module}</div>

      {flag && <div className="flag-warning"><WarningSvg /> {flag}</div>}
      {taxonomicReviewRequired && (
        <div className="flag-warning"><WarningSvg /> {t("warning.taxonomic")}</div>
      )}

      <div className="flag-warning" style={{ marginTop: "12px" }}>
        <strong>{lang === 'tr' ? "Uyarı:" : "Warning:"}</strong> {t("warning.disclaimer")}
      </div>

      <div className="rules-section">
        {Object.entries(rules).map(([level, items]) =>
          !items || items.length === 0 ? null : (
            <div key={level} className="rule-group">
              <div
                className="rule-group-header"
                style={{
                  background: getLevelLabels(t)[level[0]]?.bg,
                  color: getLevelLabels(t)[level[0]]?.color,
                }}
              >
                [{level[0]}] {getLevelLabels(t)[level[0]]?.label || level}
              </div>
              <ul className="rule-list">
                {items.map((r, i) => (
                  <li key={i} className="rule-item">
                    {r.code && <span className="rule-code">{r.code}</span>}
                    {renderText(r.text, lang)}
                  </li>
                ))}
              </ul>
            </div>
          )
        )}
      </div>

      {closestComparisons.length > 0 && (
        <div className="comparisons">
          <strong>{t("genus.closest")}</strong>
          {closestComparisons.map((c, i) => (
            <span key={i} className="comparison-chip"><em>{c}</em></span>
          ))}
        </div>
      )}

      <TaxonProfileCard scientificName={name} />

      <div className="result-actions">
        <button className="nav-btn back-btn" onClick={onBack}>← Back</button>
        <button className="nav-btn reset-btn" onClick={onReset}>{t("btn.reset")}</button>
      </div>
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════════════════
// SCORING MODE
// ═══════════════════════════════════════════════════════════════════════════════
const CHR_LIST = characterDictionary.characters.map(c=>({
  id:c.id,nameTr:c.name_tr,nameEn:c.name_en,
  values:c.values.filter(v=>!['NOT_OBSERVABLE','UNCERTAIN'].includes(v)).map(code=>({
    code,labelTr:c.value_labels_tr?.[code]||c.value_labels_en?.[code]||code,
    labelEn:c.value_labels_en?.[code]||code
  }))
}));

function ScoringMode({ onBack, onSwitchMode }) {
  const [observations, setObservations] = useState({});
  const [scoreResult, setScoreResult]   = useState(null);
  const [loading, setLoading]           = useState(false);
  const [error, setError]               = useState(null);
  const { lang, t } = useLanguage();

  const toggleObs = (chrId, value) => {
    setObservations((prev) => {
      const cur = prev[chrId];
      if (value === "__NOT_OBS__" || value === "__UNCERTAIN__") {
        const neutralState=value === '__UNCERTAIN__' ? 'UNCERTAIN' : 'NOT_OBSERVABLE';
        // Toggle NOT_OBSERVABLE
        if (cur?.state === neutralState) {
          const next = { ...prev }; delete next[chrId]; return next;
        }
        return { ...prev, [chrId]: { value: null, state: neutralState } };
      }
      if (cur?.value === value && cur?.state === "PRESENT") {
        const next = { ...prev }; delete next[chrId]; return next;
      }
      return { ...prev, [chrId]: { value, state: "PRESENT" } };
    });
  };

  const handleScore = async () => {
    setLoading(true); setError(null);
    try {
      const res  = await fetch(`${API}/score`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ observations }),
      });
      const data = await res.json();
      if (data.success) setScoreResult(data);
      else setError(data.error);
    } catch { setError("API bağlantısı kurulamadı."); }
    finally   { setLoading(false); }
  };

  const reset = () => { setObservations({}); setScoreResult(null); setError(null); };

  return (
    <div className="scoring-layout">
      <div className="wizard-topbar scoring-topbar">
        <div className="wizard-topbar-row">
          <div className="wizard-topbar-left">
            <button className="back-link" onClick={onBack}>{t("btn.back")}</button>
            <span className="wizard-mode-sep" aria-hidden="true">/</span>
            <span className="wizard-mode-current">{t("mode.scoring.title")}</span>
          </div>
          {onSwitchMode && (
            <button type="button" className="mode-switch-link" onClick={onSwitchMode}>
              {t("mode.wizard.title")} →
            </button>
          )}
        </div>
      </div>

      <div className="scoring-body">
        {/* Left: character selector */}
        <div className="scoring-form">
          <div className="scoring-form-header">{lang === 'tr' ? "Morfolojik Gözlemler" : "Morphological Observations"}</div>
          <p className="scoring-hint">
            {lang === 'tr' ? "Gözlemlediğiniz değerleri seçin. Belirsizse \"Gözlenemiyor\"u işaretleyin." : "Select the values you observed. If uncertain, check \"Not Observable\"."}
          </p>

          {CHR_LIST.map((chr) => {
            const obs = observations[chr.id];
            return (
              <div key={chr.id} className="chr-block">
                <div className="chr-block-header">
                  <span className="chr-id-badge">{chr.id}</span>
                  <span className="chr-name-text">{lang === 'tr' ? chr.nameTr : (chr.nameEn || chr.nameTr)}</span>
                  {obs && (
                    <button className="chr-clear" onClick={() => {
                      setObservations((p) => { const n={...p}; delete n[chr.id]; return n; });
                    }}>✕</button>
                  )}
                </div>
                <div className="chr-values">
                  {chr.values.map((v) => {
                    const sel = obs?.value === v.code && obs?.state === "PRESENT";
                    return (
                      <button
                        key={v.code}
                        className={`chr-value-btn${sel ? " selected" : ""}`}
                        onClick={() => toggleObs(chr.id, v.code)}
                      >
                        {lang === 'tr' ? v.labelTr : (v.labelEn || v.labelTr || v.code)}
                      </button>
                    );
                  })}
                  <button
                    className={`chr-value-btn not-obs-btn${obs?.state === "NOT_OBSERVABLE" ? " selected" : ""}`}
                    onClick={() => toggleObs(chr.id, "__NOT_OBS__")}
                  >
                    {t("btn.not_observable")}
                  </button>
                  <button className={`chr-value-btn not-obs-btn${obs?.state === 'UNCERTAIN' ? ' selected' : ''}`}
                    onClick={() => toggleObs(chr.id, '__UNCERTAIN__')}>
                    {t("btn.uncertain")}
                  </button>
                </div>
              </div>
            );
          })}

          <button className="diagnose-button" onClick={handleScore} disabled={loading}>
            {loading ? t("btn.scoring") : t("btn.score")}
          </button>
          {Object.keys(observations).length > 0 && (
            <button className="nav-btn reset-btn" onClick={reset} style={{ marginTop: "6px", width: "100%" }}>
              {t("btn.reset")}
            </button>
          )}
        </div>

        {/* Right: results */}
        <div className="scoring-results">
          {!scoreResult && !loading && !error && (() => {
            const totalSelected = Object.keys(observations).length;
            const activeCount = Object.keys(observations).filter(
              (k) => k !== "CHR_01" && k !== "CHR_21" && (observations[k]?.state === "PRESENT" || observations[k]?.state === "ABSENT")
            ).length;
            return (
              <div className="no-results scoring-guide-card">
                <div className="scoring-guide-banner">
                  <span className="scoring-guide-kicker">
                    {lang === "tr" ? "KANIT AĞIRLIKLI PUANLAMA MOTORU" : "EVIDENCE-WEIGHTED SCORING ENGINE"}
                  </span>
                  <span className={`scoring-guide-count${totalSelected > 0 ? " is-active" : ""}`}>
                    {totalSelected} / {CHR_LIST.length} {lang === "tr" ? "SEÇİLDİ" : "SELECTED"}
                  </span>
                </div>

                <div className="scoring-guide-body">
                  <h3>
                    {totalSelected === 0
                      ? (lang === "tr" ? "Gözlemlerinizi soldan seçerek başlayın" : "Select morphological traits on the left to begin")
                      : (lang === "tr"
                        ? `${activeCount} aktif gözlem hazır — puanlamayı çalıştırabilirsiniz`
                        : `${activeCount} active observations ready — run scoring`)}
                  </h3>
                  <p>
                    {lang === "tr"
                      ? "75 bentik foraminifer cinsi; zorunlu (M), tanısal (D) ve destekleyici (S) kurallarla değerlendirilir. Gözlenemeyen veya emin olunmayan karakterler ceza puanı üretmez."
                      : "All 75 benthic foraminifera genera are evaluated across mandatory (M), diagnostic (D), and supporting (S) rules. Unobservable or uncertain traits remain neutral."}
                  </p>

                  <div className="scoring-weight-grid">
                    <div className="scoring-weight-pill">
                      <span className="sw-badge sw-badge--m">M</span>
                      <div>
                        <strong>{lang === "tr" ? "Zorunlu Kural" : "Mandatory"}</strong>
                        <span>{lang === "tr" ? "+5 puan · çelişkide eler" : "+5 pts · excludes on conflict"}</span>
                      </div>
                    </div>
                    <div className="scoring-weight-pill">
                      <span className="sw-badge sw-badge--d">D</span>
                      <div>
                        <strong>{lang === "tr" ? "Tanısal Kural" : "Diagnostic"}</strong>
                        <span>{lang === "tr" ? "+8 puan · yüksek ayırt edicilik" : "+8 pts · high specificity"}</span>
                      </div>
                    </div>
                    <div className="scoring-weight-pill">
                      <span className="sw-badge sw-badge--s">S</span>
                      <div>
                        <strong>{lang === "tr" ? "Destekleyici" : "Supporting"}</strong>
                        <span>{lang === "tr" ? "+6 puan · ek doğrulama" : "+6 pts · corroborating"}</span>
                      </div>
                    </div>
                  </div>

                  {totalSelected > 0 && (
                    <button type="button" className="dk-btn scoring-guide-run" onClick={handleScore} disabled={loading}>
                      <span>{t("btn.score")}</span>
                      <span aria-hidden="true">→</span>
                    </button>
                  )}
                </div>
              </div>
            );
          })()}
          {loading && <div className="wizard-loading"><span className="spinner" /> {lang === 'tr' ? "Puanlanıyor..." : "Scoring..."}</div>}
          {error   && <div className="wizard-error">{error}</div>}
          {scoreResult && !loading && <ScoreResult data={scoreResult} />}
        </div>
      </div>
    </div>
  );
}

// ─── SCORE RESULT ──────────────────────────────────────────────────────────
function ScoreResult({ data }) {
  const { status, identification, confidenceNote, ranking = [], excluded = [], observedCharacterCount } = data;
  const { lang, t } = useLanguage();
  const meta = getStatusMeta(t)[status] || {};

  return (
    <div className="score-result">
      <div
        className="score-status-banner"
        style={{ background: meta.bg, color: meta.color, border: `1px solid ${meta.color}` }}
      >
        <strong>{meta.label || status}</strong>
        {identification && <span className="score-id-name"> — <em>{identification}</em></span>}
      </div>

      <div className="confidence-note">
        <strong>{lang === 'tr' ? "Uyarı:" : "Warning:"}</strong> {t("warning.disclaimer")}
      </div>

      {confidenceNote && <div className="confidence-note">{t(confidenceNote)}</div>}
      {data.sectionWarning && <div className="section-warning" role="status">
        {lang === 'tr' ? 'Kesit yönüne duyarlı gözlemleri uygun eksenel veya ekvatoryal kesitte kontrol edin: ' : 'Verify section-sensitive observations in an appropriate axial or equatorial section: '}
        {data.sectionWarning.characters.join(', ')}
      </div>}
      <div className="obs-count">
        {t("score.obs_count")}: <strong>{observedCharacterCount}</strong>
      </div>

      {identification && <TaxonProfileCard scientificName={identification} />}

      {ranking.length > 0 && (
        <div className="ranking-section">
          <div className="ranking-header">{t("score.ranking")}</div>
          <div className="ranking-table-scroll" role="region" aria-label={t("score.ranking")} tabIndex={0}>
          <table className="ranking-table">
            <thead>
              <tr>
                <th>#</th><th>{lang === 'tr' ? "Cins" : "Genus"}</th><th>{lang === 'tr' ? "Mod." : "Mod."}</th>
                <th>{lang === 'tr' ? "Puan" : "Score"}</th><th>M.</th><th>D.</th><th>C.</th>
              </tr>
            </thead>
            <tbody>
              {ranking.map((r, i) => (
                <tr key={r.genus} className={i === 0 ? "top-row" : ""}>
                  <td>{i + 1}</td>
                  <td><em>{r.genus}</em>{r.flag ? <> <WarningSvg /></> : ""}</td>
                  <td><span className="module-chip">{r.module?.slice(0, 3)}</span></td>
                  <td><strong>{r.score}</strong></td>
                  <td>{r.mandatoryMatched}/{r.mandatoryTotal}</td>
                  <td>{r.diagnosticMatched?.length || 0}</td>
                  <td style={{ color: r.contradictions?.length > 0 ? "var(--ms-danger)" : "inherit" }}>
                    {r.contradictions?.length || 0}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          </div>

          {/* Evidence for top candidate */}
          {ranking[0]?.matchedEvidence?.length > 0 && (
            <div className="evidence-section">
              <div className="evidence-header">
                {lang === 'tr' ? "Eşleşen kanıtlar" : "Matched evidence"} — <em>{ranking[0].genus}</em>
              </div>
              {ranking[0].matchedEvidence.map((e, i) => {
                const lm = getLevelLabels(t)[e.level] || {};
                return (
                  <div
                    key={i}
                    className="evidence-item"
                    style={{ borderLeft: `3px solid ${lm.color || "var(--ms-gray-60)"}` }}
                  >
                    <span
                      className="evidence-level-badge"
                      style={{ background: lm.bg, color: lm.color }}
                    >
                      [{e.level}]
                    </span>
                    <span className="evidence-text">{renderText(e.text, lang)}</span>
                    <span className="evidence-detail">{e.detail}</span>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      {excluded.length > 0 && (
        <details className="excluded-section">
          <summary>{t("score.excluded")} ({excluded.length})</summary>
          <ul className="excluded-list">
            {excluded.map((r) => (
              <li key={r.genus}>
                <em>{r.genus}</em>:{" "}
                <span className="excluded-reason">{r.exclusionReason}</span>
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}

export default Fossils;
