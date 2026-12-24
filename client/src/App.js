import { Suspense } from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import "./styles/global.css";
import Navbar from "./components/Navbar";
import Footer from "./components/Footer";
import SiteChatbot from "./components/SiteChatbot";
import PageError from "./components/PageError";
import PageTransition, { RouteProgress } from "./components/ms/PageTransition";
import lazyPage from "./utils/lazyPage";
import Home from "./pages/Home";
import About from "./pages/About";
import Geology from "./pages/Geology";
import Fossils from "./pages/Fossils";
import Contact from "./pages/Contact";
import Vlm from "./pages/Vlm";
// -jr Loaded on demand: the lab and VR GeoTime bring three.js (~600 KB), which
// no other page needs.
const Lab = lazyPage(() => import("./pages/Lab"));
const VRGeoTime = lazyPage(() => import("./pages/VRGeoTime"));
const News = lazyPage(() => import("./pages/News"));
const Search = lazyPage(() => import("./pages/Search"));
import { LanguageProvider } from "./contexts/LanguageContext";
import { ThemeProvider } from "./contexts/ThemeContext";

function App() {
  return (
    <ThemeProvider>
      <LanguageProvider>
      <BrowserRouter>
        <div className="app-layout">
          <Navbar />

          <div className="app-main" id="main-content" tabIndex={-1}>
            <PageTransition>
              <PageError>
                <Suspense fallback={<RouteProgress />}>
                  <Routes>
                    <Route path="/" element={<Home />} />
                    <Route path="/tani" element={<Fossils />} />
                    <Route path="/vlm" element={<Vlm />} />
                    <Route path="/hakkinda" element={<About />} />
                    <Route path="/jeoloji" element={<Geology />} />
                    <Route path="/lab" element={<Lab />} />
                    <Route path="/vr-geotime" element={<VRGeoTime />} />
                    <Route path="/iletisim" element={<Contact />} />
                    <Route path="/haberler/:slug?" element={<News />} />
                    <Route path="/news" element={<News />} />
                    <Route path="/arama" element={<Search />} />
                    <Route path="*" element={<Navigate to="/" replace />} />
                  </Routes>
                </Suspense>
              </PageError>
            </PageTransition>
          </div>

          <Footer />
          <SiteChatbot />
        </div>
      </BrowserRouter>
    </LanguageProvider>
    </ThemeProvider>
  );
}

export default App;
