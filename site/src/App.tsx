import { useEffect } from 'react';
import { AiRun } from './pages/AiRun';
import { AssessmentMap } from './pages/AssessmentMap';
import { HowItWorks } from './pages/HowItWorks';
import { LogicExplorer } from './pages/LogicExplorer';
import { Overview } from './pages/Overview';
import { SideBySide } from './pages/SideBySide';
import { Validation } from './pages/Validation';
import { useRoute } from './lib/router';

const PAGES = [
  { path: '/', name: 'How it works', el: <HowItWorks /> },
  { path: '/overview', name: 'Overview', el: <Overview /> },
  { path: '/explorer', name: 'Logic explorer', el: <LogicExplorer /> },
  { path: '/side-by-side', name: 'Side by side', el: <SideBySide /> },
  { path: '/validation', name: 'Validation', el: <Validation /> },
  { path: '/ai-run', name: 'AI run', el: <AiRun /> },
  { path: '/assessment', name: 'Assessment map', el: <AssessmentMap /> },
];

export const FOOTER = 'Prepared by LowCodeMinds for discussion. Source: public NASA report; not Regal Rexnord code.';

export function App() {
  const route = useRoute();
  const page = PAGES.find((p) => p.path === route.path) ?? PAGES[0];
  useEffect(() => { window.scrollTo(0, 0); }, [page.path]);
  return (
    <>
      <header className="topbar">
        <span className="brand">Fortran logic recovery: worked example</span>
        <nav>
          {PAGES.map((p) => (
            <a key={p.path} href={`#${p.path}`} className={p === page ? 'active' : ''} aria-current={p === page ? 'page' : undefined}>{p.name}</a>
          ))}
        </nav>
      </header>
      <main key={page.path}>{page.el}</main>
      <footer className="footer">{FOOTER}</footer>
    </>
  );
}
