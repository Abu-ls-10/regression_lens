import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { ArrowUpRight, ScanLine } from "lucide-react";
import type { Catalog } from "./types";
import { Home } from "./Home";
import { Playground } from "./Playground";
import { Explorer } from "./Explorer";
import { Research } from "./Research";
import { loadCatalog } from "./catalog";
import "./style.css";
import "./showcase.css";

const routes = [
  ["home", "Overview"],
  ["playground", "Playground"],
  ["explorer", "Benchmark"],
  ["research", "Research"],
] as const;

function currentPage() {
  const path = location.pathname.split("/")[1] || "home";
  return routes.some(([route]) => route === path) ? path : "home";
}

function App() {
  const [page, setPage] = useState(currentPage),
    [catalog, setCatalog] = useState<Catalog | null>(null),
    [dataError, setDataError] = useState("");
  const reduce = useReducedMotion();
  useEffect(() => {
    const label = routes.find(([route]) => route === page)?.[1] || "Overview";
    document.title =
      page === "home"
        ? "Regression Lens — see what changed."
        : `${label} | Regression Lens`;
  }, [page]);
  useEffect(() => {
    loadCatalog()
      .then(setCatalog)
      .catch((e) => setDataError(String(e.message)));
    const onpop = () => setPage(currentPage());
    addEventListener("popstate", onpop);
    return () => removeEventListener("popstate", onpop);
  }, []);
  const navigate = (to: string) => {
    history.pushState({}, "", to === "home" ? "/" : `/${to}`);
    setPage(to);
    scrollTo(0, 0);
  };
  return (
    <>
      <header className="site-header">
        <a
          className="brand"
          href="/"
          onClick={(e) => {
            e.preventDefault();
            navigate("home");
          }}
        >
          <span className="brand-icon">
            <ScanLine size={20} />
          </span>
          regression<span className="brand-light">lens</span>
        </a>
        <nav aria-label="Main navigation">
          {routes.map(([id, name]) => (
            <a
              key={id}
              href={id === "home" ? "/" : `/${id}`}
              className={page === id ? "active" : ""}
              aria-current={page === id ? "page" : undefined}
              onClick={(e) => {
                if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
                e.preventDefault();
                navigate(id);
              }}
            >
              {name}
            </a>
          ))}
        </nav>
      </header>
      <AnimatePresence mode="wait">
        <motion.main
          key={page}
          initial={{ opacity: 0, y: reduce ? 0 : 10 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0 }}
          transition={{ duration: reduce ? 0 : 0.25 }}
        >
          {page === "home" ? (
            <Home navigate={navigate} />
          ) : page === "playground" ? (
            <Playground />
          ) : page === "explorer" ? (
            <Explorer catalog={catalog} error={dataError} />
          ) : (
            <Research />
          )}
        </motion.main>
      </AnimatePresence>
      <footer className="site-footer">
        <span>Regression Lens / University of Toronto · CSC490</span>
        <a
          href="https://github.com/realdevvora/csc490-project"
          target="_blank"
          rel="noreferrer"
        >
          Project repository <ArrowUpRight size={13} />
        </a>
      </footer>
    </>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
