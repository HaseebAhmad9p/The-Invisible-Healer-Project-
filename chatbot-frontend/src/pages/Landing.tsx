import { useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowDown, ArrowRight, ArrowUpRight, BookOpen, Check, ChevronDown,
  HeartPulse, History, Menu, MessageSquare, Plus, ShieldCheck, Sparkles, X,
} from "lucide-react";
import { useAuth } from "@/features/auth/context/AuthContext";
import "./Landing.css";

const navigation = [
  ["About", "about"], ["Why Invisible Healer", "features"],
  ["How it works", "how-it-works"], ["FAQs", "faq"],
];

const features = [
  { icon: MessageSquare, title: "A conversation with direction", text: "Thoughtful questions help you organise what you're feeling, one answer at a time." },
  { icon: BookOpen, title: "Information with a source", text: "Explore plain-language explanations drawn from our health library, with citations when available." },
  { icon: History, title: "Pick up where you left off", text: "Return to saved conversations and continue your guided interview at your own pace." },
];

const steps = [
  { title: "Share your concern", text: "Start with a symptom, a condition, or a health question. Put it in your own words.", type: "concern" },
  { title: "Build a clearer picture", text: "Answer 10–20 focused questions about your concern and relevant health background.", type: "progress" },
  { title: "Explore your next step", text: "Review relevant source information and prepare questions for a healthcare professional.", type: "summary" },
];

const faqs = [
  ["What is The Invisible Healer?", "A health guidance platform that combines guided interviews, educational AI answers and a source library to help you understand information and organise your concerns."],
  ["How do I get started?", "Choose Get Started to open your chat directly. Share a symptom, condition or educational question. You can also sign in with an existing account."],
  ["How many questions will I answer?", "A guided symptom or condition interview contains 10–20 questions, presented one at a time. The questions depend on your concern and the available source material."],
  ["Can I come back to my conversation?", "Yes. Guest conversations are saved for this browser while your session remains active. Clearing cookies or using another browser starts a separate guest session. Use your existing account to return through sign-in."],
  ["Where does the information come from?", "The platform uses its supplied health documents and structured content library. AI answers include citations when available so you can review the source material."],
  ["Does it diagnose conditions or prescribe treatment?", "No. The Invisible Healer provides educational information and helps you collect relevant details. Discuss documented product or remedy options with a qualified healthcare professional before use."],
];

function Brand() {
  return <Link to="/" className="ih-brand" aria-label="The Invisible Healer home">
    <span className="ih-mark" aria-hidden="true"><i /><i /><i /><i /></span>
    <span>The Invisible Healer</span>
  </Link>;
}

function StartLink({ children = "Get Started", className = "" }: { children?: React.ReactNode; className?: string }) {
  return <Link className={`ih-button ih-button-primary ${className}`} to="/chat">
    {children}<ArrowUpRight size={17} aria-hidden="true" />
  </Link>;
}

function SectionLabel({ number, children }: { number: string; children: React.ReactNode }) {
  return <p className="ih-section-label"><span>[ {number} / 07 ]</span><span aria-hidden="true">·</span>{children}</p>;
}

function Horizon() {
  return <div className="ih-horizon" aria-hidden="true">
    <div className="ih-horizon-glow" />
    <svg viewBox="0 0 1200 300" preserveAspectRatio="xMidYMid slice">
      <defs>
        <pattern id="ih-stars" width="26" height="22" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="1" fill="currentColor" /></pattern>
        <radialGradient id="ih-halo"><stop offset="0" stopColor="#a39dff" stopOpacity=".7" /><stop offset=".4" stopColor="#6555fc" stopOpacity=".2" /><stop offset="1" stopColor="#6555fc" stopOpacity="0" /></radialGradient>
        <linearGradient id="ih-orbit"><stop stopColor="#8171ff" stopOpacity="0" /><stop offset=".5" stopColor="#b4a9ff" /><stop offset="1" stopColor="#8171ff" stopOpacity="0" /></linearGradient>
      </defs>
      <ellipse cx="600" cy="205" rx="480" ry="100" fill="url(#ih-halo)" />
      <path d="M-100 320 Q600 2 1300 320" stroke="url(#ih-orbit)" strokeWidth="1.5" fill="none" />
      <path d="M-200 350 Q600 -45 1400 350" stroke="url(#ih-orbit)" strokeWidth=".5" fill="none" opacity=".35" />
      <path d="M0 175 Q600 310 1200 175 L1200 300 L0 300Z" fill="url(#ih-stars)" opacity=".45" />
    </svg>
  </div>;
}

function StepIllustration({ type }: { type: string }) {
  return <div className="ih-step-visual" aria-hidden="true">
    {type === "concern" && <div className="ih-connected">
      <span><HeartPulse /></span><span><MessageSquare /></span>
      <div className="ih-connected-center"><Sparkles /></div>
      <span><BookOpen /></span><span><ShieldCheck /></span>
    </div>}
    {type === "progress" && <div className="ih-mini-panel">
      <span className="ih-mini-label">YOUR GUIDED INTERVIEW</span>
      <div className="ih-mini-progress"><strong>04<span>/ 20</span></strong><span>One step at a time</span></div>
      <div className="ih-progress-track"><span /></div>
      <div className="ih-mini-bottom"><Check size={13} /> Answers saved<span>EXAMPLE</span></div>
    </div>}
    {type === "summary" && <div className="ih-mini-panel ih-summary-panel">
      <span className="ih-mini-label">READY FOR A CLEARER CONVERSATION</span>
      {["Your concerns, organised", "Relevant source references", "Questions for your clinician"].map(text => <div key={text}><Check size={14} /><span>{text}</span></div>)}
    </div>}
  </div>;
}

const Landing = () => {
  const { isAuthenticated } = useAuth();
  const [menuOpen, setMenuOpen] = useState(false);

  return <div className="ih-landing">
    <a className="ih-skip" href="#main-content">Skip to content</a>
    <div className="ih-page-frame">
      <header className="ih-header">
        <div className="ih-nav-bar">
          <Brand />
          <nav className="ih-desktop-nav" aria-label="Main navigation">
            {navigation.map(([text, id]) => <a key={id} href={`#${id}`}>{text}</a>)}
          </nav>
          <div className="ih-nav-actions">
            <Link className="ih-login" to={isAuthenticated ? "/chat" : "/login"}>{isAuthenticated ? "My chat" : "Log in"}</Link>
            <StartLink />
            <button className="ih-menu-toggle" type="button" aria-label={menuOpen ? "Close navigation" : "Open navigation"} aria-expanded={menuOpen} aria-controls="ih-mobile-nav" onClick={() => setMenuOpen(!menuOpen)}>
              {menuOpen ? <X size={22} /> : <Menu size={22} />}
            </button>
          </div>
        </div>
        {menuOpen && <nav id="ih-mobile-nav" className="ih-mobile-nav" aria-label="Mobile navigation">
          {navigation.map(([text, id]) => <a key={id} href={`#${id}`} onClick={() => setMenuOpen(false)}>{text}<ArrowUpRight size={16} /></a>)}
          <Link to={isAuthenticated ? "/chat" : "/login"}>{isAuthenticated ? "My chat" : "Log in"}<ArrowUpRight size={16} /></Link>
        </nav>}
      </header>

      <main id="main-content">
        <section className="ih-hero" aria-labelledby="ih-hero-title">
          <div className="ih-hero-content">
            <div className="ih-eyebrow"><span /> <p>AI-ASSISTED HEALTH GUIDANCE</p> <span /></div>
            <h1 id="ih-hero-title">Turn health questions into<br className="ih-wide-break" /> <span>clearer understanding.</span></h1>
            <p className="ih-hero-description">A thoughtful space to explore what you're feeling.<br className="ih-wide-break" /> Guided questions, source-backed information, and a clearer next step.</p>
            <div className="ih-hero-buttons"><StartLink /><a className="ih-button ih-button-outline" href="#how-it-works">How it works<ArrowDown size={16} aria-hidden="true" /></a></div>
            <p className="ih-hero-note"><ShieldCheck size={13} aria-hidden="true" /> Educational guidance. At your own pace.</p>
          </div>
          <Horizon />
          <div className="ih-principles">
            <p>A LITTLE MORE CLARITY. ONE CONVERSATION AT A TIME.</p>
            <div><span><MessageSquare /> Thoughtful questions</span><span><BookOpen /> Source-backed answers</span><span><History /> Saved conversations</span><span><HeartPulse /> A whole-person perspective</span></div>
          </div>
        </section>

        <section className="ih-section ih-about" id="about" aria-labelledby="ih-about-title">
          <SectionLabel number="02">WHO WE ARE</SectionLabel>
          <div className="ih-about-copy">
            <h2 id="ih-about-title">Health questions can feel complicated.<span> Finding a place to start shouldn't.</span></h2>
            <p>The Invisible Healer helps you put your concerns into words. Share a symptom or a condition, answer thoughtful questions, and explore information from our health library — all in one calm conversation.</p>
            <a className="ih-text-link" href="#features">Discover a different kind of guidance <ArrowUpRight size={17} aria-hidden="true" /></a>
          </div>
          <div className="ih-about-bottom">
            <div className="ih-vision"><span className="ih-brace-label">&#123; OUR APPROACH &#125;</span><p>Technology that helps you understand.<br />Space to move at your own pace.</p></div>
            <div className="ih-fact"><strong>10–20</strong><span>Focused questions in a guided interview</span></div>
            <div className="ih-fact"><strong>One at a time.</strong><span>A conversation that gives each answer space</span></div>
          </div>
        </section>

        <section id="features" className="ih-section" aria-labelledby="ih-features-title">
          <div className="ih-section-top"><SectionLabel number="03">WHY INVISIBLE HEALER</SectionLabel><div><h2 id="ih-features-title">Thoughtful guidance.<br /><span>A more human experience.</span></h2><p>Bring your questions. Find context. Build a clearer picture of what matters to you.</p><span className="ih-brace-label">&#123; UNDERSTANDING, WITH CONTEXT &#125;</span></div></div>
          <div className="ih-question-demo">
            <div className="ih-question-orbit" aria-hidden="true"><span /><span /><span /><Sparkles /></div>
            <div className="ih-prompt-box"><span>EVERY CONVERSATION STARTS SOMEWHERE</span><p>“I have a health concern. Where do I begin?”</p><div><Plus size={16} aria-hidden="true" /><span>A space for your questions</span><ArrowUpRight size={16} aria-hidden="true" /></div></div>
          </div>
          <div className="ih-feature-grid">{features.map(({ icon: Icon, title, text }) => <article key={title}><Icon size={26} strokeWidth={1.3} aria-hidden="true" /><h3>{title}</h3><p>{text}</p></article>)}</div>
        </section>

        <section className="ih-section ih-experience" aria-labelledby="ih-experience-title">
          <SectionLabel number="04">YOUR SPACE FOR CLARITY</SectionLabel>
          <div className="ih-split-heading"><h2 id="ih-experience-title">A clearer picture.<br /><span>One answer at a time.</span></h2><p>From your first concern to the details that matter, the guided interview helps you organise your health story.</p></div>
          <div className="ih-session-stage">
            <div className="ih-session-window">
              <aside className="ih-session-sidebar" aria-hidden="true"><span className="ih-session-logo"><Sparkles size={21} /></span><MessageSquare size={18} /><History size={18} /><BookOpen size={18} /><HeartPulse size={18} /></aside>
              <div className="ih-session-main">
                <div className="ih-session-top"><span><span className="ih-status-dot" /> Guided health interview</span><span>ILLUSTRATIVE PREVIEW</span></div>
                <div className="ih-session-conversation"><p className="ih-chat-user">I have diabetes and want to understand my symptoms.</p><div className="ih-chat-assistant"><span className="ih-chat-avatar"><Sparkles size={17} /></span><div><strong>The Invisible Healer</strong><p>Let's take this one question at a time.<br />What age group are you in?</p></div></div><div className="ih-preview-answers"><span>Under 18</span><span>18–39</span><span>40–59</span><span>60 or over</span></div></div>
                <div className="ih-preview-input"><span>Your next step starts with a conversation</span><ArrowUpRight size={17} aria-hidden="true" /></div>
              </div>
            </div>
          </div>
          <div className="ih-experience-grid"><div><span>01</span><h3>Start with your concern</h3><p>Speak in your own words. You don't need to know where to begin.</p></div><div><span>02</span><h3>Keep the context</h3><p>Your answers build a health story you can return to and reflect on.</p></div><div><span>03</span><h3>Prepare for care</h3><p>Bring better-organised questions to a qualified healthcare professional.</p></div></div>
        </section>

        <section className="ih-section" id="how-it-works" aria-labelledby="ih-process-title">
          <div className="ih-section-top"><SectionLabel number="05">HOW IT WORKS</SectionLabel><div><h2 id="ih-process-title">From uncertainty to context.<br /><span>A simple place to begin.</span></h2><p>Three steps to organise your concerns and explore relevant information.</p><span className="ih-brace-label">&#123; YOUR GUIDED CONVERSATION &#125;</span></div></div>
          <div className="ih-step-grid">{steps.map((step, i) => <article key={step.title}><StepIllustration type={step.type} /><div className="ih-step-description"><span className="ih-step-number">0{i + 1}</span><div><h3>{step.title}</h3><p>{step.text}</p></div></div></article>)}</div>
        </section>

        <section id="faq" className="ih-section ih-faq" aria-labelledby="ih-faq-title">
          <div><SectionLabel number="06">GOOD QUESTIONS</SectionLabel><h2 id="ih-faq-title">A little more<br /><span>understanding.</span></h2><p>Before your first conversation,<br />here are a few things to know.</p></div>
          <div className="ih-faq-list">{faqs.map(([question, answer], i) => <details key={question} name="ih-questions" open={i === 0 ? true : undefined}><summary>{question}<ChevronDown size={18} aria-hidden="true" /></summary><p>{answer}</p></details>)}</div>
        </section>

        <section className="ih-section ih-final" aria-labelledby="ih-final-title"><SectionLabel number="07">YOUR NEXT STEP</SectionLabel><h2 id="ih-final-title">Start with what's<br /><span>on your mind.</span></h2><p>You don't need to have every answer.<br />Begin with one concern. We'll take it one question at a time.</p><StartLink /><div className="ih-final-glow" aria-hidden="true" /></section>
      </main>

      <footer className="ih-footer"><div className="ih-footer-top"><div><Brand /><p>Thoughtful questions.<br />Clearer understanding.</p></div><nav aria-label="Footer navigation">{navigation.map(([text, id]) => <a key={id} href={`#${id}`}>{text}</a>)}<Link to="/chat">Get Started <ArrowRight size={14} aria-hidden="true" /></Link></nav></div><p className="ih-medical-note">Educational information only. The Invisible Healer does not provide a diagnosis or replace professional medical care. Discuss documented options with a qualified healthcare professional before use. For a medical emergency, contact your local emergency service.</p><div className="ih-footer-bottom"><span>© {new Date().getFullYear()} The Invisible Healer</span><a href="#main-content">Back to top <ArrowUpRight size={14} aria-hidden="true" /></a></div></footer>
    </div>
  </div>;
};

export default Landing;
