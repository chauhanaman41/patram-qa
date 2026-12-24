import { useEffect, useState } from "react";
import { AboutPage } from "./pages/AboutPage";
import { DocsPage } from "./pages/DocsPage";
import { EvalPage } from "./pages/EvalPage";
import { GetStartedPage } from "./pages/GetStartedPage";
import { LandingPage } from "./pages/LandingPage";
import { WorkbenchPage } from "./pages/WorkbenchPage";

export function App() {
  const [path, setPath] = useState(() => window.location.pathname);
  const [theme, setTheme] = useState<"dark" | "light">("dark");

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
  }, [theme]);

  useEffect(() => {
    const onPop = () => setPath(window.location.pathname);
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, []);

  const navigate = (next: string) => {
    window.history.pushState({}, "", next);
    setPath(next.split("?")[0]);
    window.scrollTo(0, 0);
  };

  const toggleTheme = () => setTheme((t) => (t === "dark" ? "light" : "dark"));

  if (path.startsWith("/about")) {
    return <AboutPage onNavigate={navigate} />;
  }
  if (path.startsWith("/get-started")) {
    return <GetStartedPage theme={theme} onToggleTheme={toggleTheme} onNavigate={navigate} />;
  }
  if (path.startsWith("/eval") || path.startsWith("/app/eval")) {
    return <EvalPage theme={theme} onToggleTheme={toggleTheme} onNavigate={navigate} />;
  }
  if (path.startsWith("/app")) {
    return <WorkbenchPage theme={theme} onToggleTheme={toggleTheme} onNavigate={navigate} />;
  }
  if (path.startsWith("/docs")) {
    return <DocsPage theme={theme} onToggleTheme={toggleTheme} onNavigate={navigate} />;
  }
  return <LandingPage onNavigate={navigate} />;
}
