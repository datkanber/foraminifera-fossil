import { Component } from "react";
import { useLanguage } from "../contexts/LanguageContext";
import { loadAgain } from "../utils/lazyPage";
import "../styles/components/page-error.css";

const TEXT = {
  tr: { title: "Sayfa açılamadı", advice: "Bağlantını denetle, sonra sayfayı yeniden yükle.", again: "Yeniden yükle" },
  en: { title: "The page did not open", advice: "Check your connection, then load the page again.", again: "Load again" },
};

function Message({ error }) {
  const { lang } = useLanguage();
  const t = TEXT[lang];
  return (
    <section className="page-error" role="alert">
      <h1>{t.title}</h1>
      <p>{t.advice}</p>
      <button type="button" className="dk-btn" onClick={() => loadAgain(error)}>{t.again}</button>
    </section>
  );
}

/** Keeps the menu and the footer when a page fails. Without it React would leave an empty window. */
export default class PageError extends Component {
  state = { error: null };

  static getDerivedStateFromError(error) {
    return { error: error || new Error("unknown") };
  }

  render() {
    return this.state.error ? <Message error={this.state.error} /> : this.props.children;
  }
}
