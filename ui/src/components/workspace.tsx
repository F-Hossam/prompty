import { ArrowUpRightIcon, CaretRightIcon, EnvelopeSimpleIcon, SparkleIcon } from "@phosphor-icons/react/dist/ssr";

export function Workspace({ children }: { children: React.ReactNode }) {
  return (
    <div className="workspace">
      <a href="#main-content" className="skip-link">Skip to content</a>
      <aside className="sidebar">
        <a className="brand" href="/" aria-label="Prompty home">
          <span className="brand-mark"><SparkleIcon size={25} weight="fill" aria-hidden="true" /></span>
          prompty<span className="brand-period">.</span>
        </a>
        <nav aria-label="Feature navigation" className="feature-nav">
          <p className="nav-label">YOUR WORKSPACE</p>
          <a href="/email-classification/" className="nav-item" aria-current="page">
            <EnvelopeSimpleIcon size={20} aria-hidden="true" />
            <span>Email classification</span>
            <span className="nav-active-dot" />
          </a>
        </nav>
        <div className="sidebar-bottom">
          <a href="#examples" className="sidebar-tip">
            <span className="tip-icon"><EnvelopeSimpleIcon size={21} aria-hidden="true" /></span>
            <span><strong>Start with an example</strong><span>Explore the four categories</span></span>
            <ArrowUpRightIcon size={16} aria-hidden="true" />
          </a>
          <div className="sidebar-caption"><span className="status-dot" /> Static interface preview</div>
        </div>
      </aside>
      <div className="workspace-main">
        <header className="topbar">
          <div className="breadcrumb"><EnvelopeSimpleIcon size={18} aria-hidden="true" /><span>Workspace</span><CaretRightIcon size={13} aria-hidden="true" /><strong>Email classification</strong></div>
          <span className="preview-label">UI preview</span>
        </header>
        <main id="main-content" tabIndex={-1}>{children}</main>
      </div>
    </div>
  );
}
