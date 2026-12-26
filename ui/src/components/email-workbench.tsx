"use client";

import { useState } from "react";
import { ArrowDownIcon, ArrowRightIcon, ArrowUpRightIcon, CheckIcon, CodeIcon, CopyIcon, CreditCardIcon, EnvelopeSimpleIcon, FileTextIcon, LightbulbIcon, SparkleIcon, TextAlignLeftIcon, UserCircleIcon, WrenchIcon, XIcon } from "@phosphor-icons/react";

const examples = [
  {
    category: "billing", label: "Billing", title: "A charge that doesn’t add up",
    description: "Payments, invoices & refunds", icon: CreditCardIcon,
    email: "Hi there,\n\nI noticed two charges of $49 on my card statement for this month, but I only have one subscription. Could you look into this and refund the duplicate payment?\n\nThanks for your help,\nAlex",
    summary: "The customer was charged twice for a single subscription and is requesting a refund for the duplicate $49 payment.",
    reason: "Payments, invoices, subscriptions, and refund requests.",
  },
  {
    category: "technical", label: "Technical", title: "Something isn’t working",
    description: "Bugs, errors & troubleshooting", icon: WrenchIcon,
    email: "Hello,\n\nEvery time I try to export a report, the page displays a 500 error. I’ve tried refreshing and switching browsers, but the same thing happens. Can you help me get the export working?\n\nThanks,\nSam",
    summary: "The customer cannot export a report because of a persistent 500 error, even after refreshing and changing browsers.",
    reason: "Bugs, errors, outages, and product functionality problems.",
  },
  {
    category: "account", label: "Account", title: "Getting back into an account",
    description: "Access, profiles & security", icon: UserCircleIcon,
    email: "Hi support,\n\nI recently changed my phone and no longer have access to my authenticator app. I can’t get past the two-factor authentication screen. How can I recover access to my account?\n\nBest,\nJordan",
    summary: "The customer lost access to their authenticator after changing phones and needs help recovering their account.",
    reason: "Login, account recovery, profile changes, and authentication.",
  },
  {
    category: "general", label: "General", title: "An idea worth sharing",
    description: "Feedback, questions & ideas", icon: LightbulbIcon,
    email: "Hello team,\n\nI’ve been enjoying the product and wanted to suggest a dark mode. It would make working in the evenings much more comfortable. Is this something you would consider?\n\nThank you,\nCasey",
    summary: "The customer is sharing positive feedback and suggesting a dark mode for more comfortable evening use.",
    reason: "Feedback, feature suggestions, and other general inquiries.",
  },
] as const;

export function EmailWorkbench() {
  const [selected, setSelected] = useState(0);
  const [email, setEmail] = useState<string>(examples[0].email);
  const [showResult, setShowResult] = useState(true);
  const [view, setView] = useState<"overview" | "json">("overview");
  const [copyStatus, setCopyStatus] = useState("");
  const sample = examples[selected];
  const isExample = email === sample.email;
  const hasResult = showResult && isExample;
  const resultJson = JSON.stringify({ category: sample.category, summary: sample.summary }, null, 2);
  const CategoryIcon = sample.icon;

  function selectExample(index: number) {
    setSelected(index);
    setEmail(examples[index].email);
    setShowResult(true);
    setCopyStatus("");
  }

  async function copyResult() {
    try {
      await navigator.clipboard.writeText(resultJson);
      setCopyStatus("JSON copied to clipboard.");
    } catch {
      setCopyStatus("Could not copy. Open the JSON view to select the result.");
    }
  }

  return (
    <>
      <div className="workbench">
        <section className="panel input-panel" aria-labelledby="input-heading">
          <div className="panel-heading">
            <div className="panel-title"><span className="step-number">01</span><h2 id="input-heading">Your email</h2></div>
            <span className="subtle-tag">Input</span>
          </div>
          <div className="input-content">
            <div className="field-heading"><label htmlFor="email-body">Email body</label><button type="button" className="text-button" disabled={!email} onClick={() => { setEmail(""); setShowResult(false); setCopyStatus(""); }}><XIcon size={14} aria-hidden="true" /> Clear</button></div>
            <div className="editor">
              <textarea id="email-body" value={email} maxLength={20000} spellCheck={false} aria-describedby="email-hint" placeholder="Paste an email you’d like to classify…" onChange={(event) => { setEmail(event.target.value); setShowResult(false); setCopyStatus(""); }} />
              <div className="editor-footer"><span><TextAlignLeftIcon size={14} aria-hidden="true" /> Plain text</span><span>{email.length.toLocaleString("en-US")} / 20,000</span></div>
            </div>
            <div className="input-actions"><p id="email-hint">{isExample ? "You’re viewing a sample email." : "Choose an example below to preview its result."}</p><button className="primary-button" type="button" disabled={!isExample} onClick={() => { setShowResult(true); setCopyStatus(""); }}><SparkleIcon size={18} aria-hidden="true" /> Preview example <ArrowRightIcon size={17} aria-hidden="true" /></button></div>
          </div>
          <div className="panel-footnote"><span className="small-dot" /> Static preview. No emails are sent or processed.</div>
        </section>

        <section className="panel result-panel" aria-labelledby="result-heading">
          <div className="panel-heading"><div className="panel-title"><span className="step-number">02</span><h2 id="result-heading">Classification</h2></div><span className="example-badge">Example output</span></div>
          <div className="result-tabs" role="group" aria-label="Result display"><button type="button" aria-pressed={view === "overview"} className={view === "overview" ? "active" : ""} onClick={() => setView("overview")}><FileTextIcon size={16} aria-hidden="true" /> Overview</button><button type="button" aria-pressed={view === "json"} className={view === "json" ? "active" : ""} onClick={() => setView("json")}><CodeIcon size={16} aria-hidden="true" /> JSON</button></div>
          <div className="result-content" aria-live="polite" aria-atomic="true">
            {hasResult ? view === "overview" ? <div className="overview" key={sample.category}>
              <div className={`result-category ${sample.category}`}><span className="category-symbol"><CategoryIcon size={27} weight="duotone" aria-hidden="true" /></span><div><span className="result-label">CATEGORY</span><h3>{sample.label}</h3></div><CheckIcon size={19} aria-hidden="true" /></div>
              <div className="summary-block"><span className="result-label">SUMMARY</span><p>{sample.summary}</p></div>
              <div className="category-note"><span className="small-dot" /><p>{sample.reason}</p></div>
            </div> : <pre className="json-output"><code>{resultJson}</code></pre> : <div className="empty-result"><span><EnvelopeSimpleIcon size={30} aria-hidden="true" /></span><h3>A little clarity, right here.</h3><p>Select a sample email to explore its category and summary.</p><a href="#examples">Browse examples <ArrowDownIcon size={14} aria-hidden="true" /></a></div>}
          </div>
          <div className="result-footer"><span className="copy-status" role="status">{copyStatus || "Category + summary"}</span><button type="button" className="copy-button" disabled={!hasResult} onClick={copyResult}><CopyIcon size={16} aria-hidden="true" /> Copy JSON</button></div>
        </section>
      </div>

      <section className="examples-section" id="examples" aria-labelledby="examples-heading">
        <div className="examples-heading"><div><h2 id="examples-heading">A few emails to get you started</h2><p>Explore what each category looks like.</p></div><span className="sample-caption">SAMPLE EMAILS</span></div>
        <div className="example-grid">{examples.map((example, index) => {
          const Icon = example.icon;
          const active = selected === index && isExample;
          return <button type="button" key={example.category} className={`example-card ${example.category} ${active ? "selected" : ""}`} aria-pressed={active} onClick={() => selectExample(index)}><span className="example-card-top"><span className="example-icon"><Icon size={20} weight="duotone" aria-hidden="true" /></span><span className="example-label">{example.label}</span>{active ? <CheckIcon size={16} className="example-arrow" aria-hidden="true" /> : <ArrowUpRightIcon size={16} className="example-arrow" aria-hidden="true" />}</span><strong>{example.title}</strong><span className="example-description">{example.description}</span></button>;
        })}</div>
      </section>
    </>
  );
}
