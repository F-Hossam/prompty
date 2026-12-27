"use client";

import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import { classifyEmail, type Classification } from "@/lib/api";
import { ArrowDownIcon, ArrowRightIcon, ArrowUpRightIcon, CheckIcon, CodeIcon, CopyIcon, CreditCardIcon, EnvelopeSimpleIcon, FileTextIcon, LightbulbIcon, SparkleIcon, TextAlignLeftIcon, UserCircleIcon, WrenchIcon, XIcon } from "@phosphor-icons/react";

const examples = [
  {
    category: "billing", label: "Billing", title: "A charge that doesn’t add up",
    description: "Payments, invoices & refunds", icon: CreditCardIcon,
    email: "Hi there,\n\nI noticed two charges of $49 on my card statement for this month, but I only have one subscription. Could you look into this and refund the duplicate payment?\n\nThanks for your help,\nAlex",
    reason: "Payments, invoices, subscriptions, and refund requests.",
  },
  {
    category: "technical", label: "Technical", title: "Something isn’t working",
    description: "Bugs, errors & troubleshooting", icon: WrenchIcon,
    email: "Hello,\n\nEvery time I try to export a report, the page displays a 500 error. I’ve tried refreshing and switching browsers, but the same thing happens. Can you help me get the export working?\n\nThanks,\nSam",
    reason: "Bugs, errors, outages, and product functionality problems.",
  },
  {
    category: "account", label: "Account", title: "Getting back into an account",
    description: "Access, profiles & security", icon: UserCircleIcon,
    email: "Hi support,\n\nI recently changed my phone and no longer have access to my authenticator app. I can’t get past the two-factor authentication screen. How can I recover access to my account?\n\nBest,\nJordan",
    reason: "Login, account recovery, profile changes, and authentication.",
  },
  {
    category: "general", label: "General", title: "An idea worth sharing",
    description: "Feedback, questions & ideas", icon: LightbulbIcon,
    email: "Hello team,\n\nI’ve been enjoying the product and wanted to suggest a dark mode. It would make working in the evenings much more comfortable. Is this something you would consider?\n\nThank you,\nCasey",
    reason: "Feedback, feature suggestions, and other general inquiries.",
  },
] as const;

export function EmailWorkbench() {
  const [selected, setSelected] = useState<number | null>(null);
  const [email, setEmail] = useState("");
  const [result, setResult] = useState<Classification | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const pendingRequest = useRef<AbortController | null>(null);
  const [view, setView] = useState<"overview" | "json">("overview");
  const [copyStatus, setCopyStatus] = useState("");
  const isExample = selected !== null && email === examples[selected].email;
  const resultCategory = examples.find((example) => example.category === result?.category);
  const resultJson = result ? JSON.stringify(result, null, 2) : "";
  const CategoryIcon = resultCategory?.icon ?? EnvelopeSimpleIcon;

  useEffect(() => () => pendingRequest.current?.abort(), []);

  function updateEmail(value: string) {
    pendingRequest.current?.abort();
    pendingRequest.current = null;
    setLoading(false);
    setEmail(value);
    setResult(null);
    setError("");
    setCopyStatus("");
  }

  function selectExample(index: number) {
    setSelected(index);
    updateEmail(examples[index].email);
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!email.trim() || pendingRequest.current) return;
    const controller = new AbortController();
    pendingRequest.current = controller;
    setLoading(true);
    setResult(null);
    setError("");
    setCopyStatus("");
    try {
      const classification = await classifyEmail(email.trim(), controller.signal);
      if (!controller.signal.aborted) setResult(classification);
    } catch (error) {
      if (!controller.signal.aborted) {
        setError(error instanceof Error ? error.message : "Classification failed. Please try again.");
      }
    } finally {
      if (pendingRequest.current === controller) {
        pendingRequest.current = null;
        setLoading(false);
      }
    }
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
          <form className="input-content" onSubmit={submit}>
            <div className="field-heading"><label htmlFor="email-body">Email body</label><button type="button" className="text-button" disabled={!email} onClick={() => updateEmail("")}><XIcon size={14} aria-hidden="true" /> Clear</button></div>
            <div className="editor">
              <textarea id="email-body" value={email} maxLength={20000} required spellCheck={false} aria-describedby={error ? "email-hint classification-error" : "email-hint"} placeholder="Paste an email you’d like to classify…" onChange={(event) => updateEmail(event.target.value)} />
              <div className="editor-footer"><span><TextAlignLeftIcon size={14} aria-hidden="true" /> Plain text</span><span>{email.length.toLocaleString("en-US")} / 20,000</span></div>
            </div>
            <div className="input-actions"><p id="email-hint">{isExample ? "Sample email loaded. Classify it to see the result." : "Paste an email or choose an example below."}</p><button className="primary-button" type="submit" disabled={!email.trim() || loading}><SparkleIcon size={18} aria-hidden="true" /> {loading ? "Classifying…" : "Classify email"} <ArrowRightIcon size={17} aria-hidden="true" /></button></div>
            {error && <p id="classification-error" className="classification-error" role="alert">{error}</p>}
          </form>
          <div className="panel-footnote"><span className="small-dot" /> Email text is sent for classification when you submit.</div>
        </section>

        <section className="panel result-panel" aria-labelledby="result-heading">
          <div className="panel-heading"><div className="panel-title"><span className="step-number">02</span><h2 id="result-heading">Classification</h2></div><span className="example-badge">{loading ? "Processing" : result ? "Result" : "Ready"}</span></div>
          <div className="result-tabs" role="group" aria-label="Result display"><button type="button" aria-pressed={view === "overview"} className={view === "overview" ? "active" : ""} onClick={() => setView("overview")}><FileTextIcon size={16} aria-hidden="true" /> Overview</button><button type="button" aria-pressed={view === "json"} className={view === "json" ? "active" : ""} onClick={() => setView("json")}><CodeIcon size={16} aria-hidden="true" /> JSON</button></div>
          <div className="result-content" aria-live="polite" aria-atomic="true" aria-busy={loading}>
            {result && resultCategory ? view === "overview" ? <div className="overview" key={result.category}>
              <div className={`result-category ${result.category}`}><span className="category-symbol"><CategoryIcon size={27} weight="duotone" aria-hidden="true" /></span><div><span className="result-label">CATEGORY</span><h3>{resultCategory.label}</h3></div><CheckIcon size={19} aria-hidden="true" /></div>
              <div className="summary-block"><span className="result-label">SUMMARY</span><p>{result.summary}</p></div>
              <div className="category-note"><span className="small-dot" /><p>{resultCategory.reason}</p></div>
            </div> : <pre className="json-output"><code>{resultJson}</code></pre> : <div className="empty-result"><span><EnvelopeSimpleIcon size={30} aria-hidden="true" /></span><h3>{loading ? "Reading your email…" : "A little clarity, right here."}</h3><p>{loading ? "Finding the category and summarizing the main request." : "Submit an email to see its category and summary."}</p>{!loading && <a href="#examples">Browse examples <ArrowDownIcon size={14} aria-hidden="true" /></a>}</div>}
          </div>
          <div className="result-footer"><span className="copy-status" role="status">{copyStatus || "Category + summary"}</span><button type="button" className="copy-button" disabled={!result} onClick={copyResult}><CopyIcon size={16} aria-hidden="true" /> Copy JSON</button></div>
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
