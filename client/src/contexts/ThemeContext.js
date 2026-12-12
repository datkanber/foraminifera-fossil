import { createContext, useContext, useEffect } from "react";

const ThemeContext = createContext({
  theme: "light",
  setTheme: () => {},
  toggleTheme: () => {},
});

export function ThemeProvider({ children }) {
  useEffect(() => {
    document.documentElement.setAttribute("data-theme", "light");
    const metaTheme = document.querySelector('meta[name="theme-color"]');
    if (metaTheme) {
      metaTheme.setAttribute("content", "#0B0B0C");
    }
    try {
      localStorage.removeItem("geoknow_theme");
    } catch {
      // Ignore storage errors in restricted contexts.
    }
  }, []);

  const noop = () => {};

  return (
    <ThemeContext.Provider value={{ theme: "light", setTheme: noop, toggleTheme: noop }}>
      {children}
    </ThemeContext.Provider>
  );
}

export const useTheme = () => useContext(ThemeContext);
