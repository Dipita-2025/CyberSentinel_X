
import { Link } from "react-router-dom";
import {
  ShieldCheck,
  ArrowRight,
  LockKeyhole,
  BrainCircuit,
  Activity,
  FileText,
} from "lucide-react";

import "./Landing.css";

const Landing = () => {
  return (
    <main className="landing-page" id="home">

      {/* ================= HEADER ================= */}

      <header className="landing-header">

        <Link to="/" className="landing-brand">
          <img src="/logo2.png" alt="CyberSentinelX Logo" />

          <div className="landing-brand-name">
            CyberSentinel<span>X</span>
          </div>
        </Link>

        <nav className="landing-nav">
          <a href="#home" className="active">Home</a>
          <a href="#about">About</a>
          <a href="#technology">Technology</a>
          <a href="#contact">Contact</a>
        </nav>

        <Link to="/login" className="landing-login">
          Login
        </Link>

      </header>


      {/* ================= HERO SECTION ================= */}

      <section className="landing-hero">

        {/* LEFT CONTENT */}

        <div className="landing-hero-content" id="about">

          <div className="landing-eyebrow">
            <span className="landing-eyebrow-dot"></span>
            SMART SECURITY
          </div>

          <h1>
            Smart Security.
            <span>Trusted Access.</span>
            Safer Tomorrow.
          </h1>

          <p className="landing-hero-description">
            CyberSentinelX is an intelligent application access
            control platform that combines Machine Learning,
            trust-based security rules, and real-time threat
            monitoring to protect your digital environment.
          </p>

          <div className="landing-hero-actions">

            <Link to="/login" className="landing-primary-btn">
              Get Started
              <ArrowRight size={18} />
            </Link>

            <a href="#technology" className="landing-secondary-btn">
              Learn More
            </a>

          </div>

        </div>


        {/* RIGHT CYBERSECURITY ILLUSTRATION */}

        <div className="landing-hero-visual">

          <div className="landing-hero-artwork"></div>

          {/* FEATURE LABEL 1 */}

          <div className="landing-visual-label landing-label-one">
            <span>
              <LockKeyhole size={17} />
            </span>
            Access Control
          </div>

          {/* FEATURE LABEL 2 */}

          <div className="landing-visual-label landing-label-two">
            <span>
              <Activity size={18} />
            </span>
            Threat Analytics
          </div>

          {/* FEATURE LABEL 3 */}

          <div className="landing-visual-label landing-label-three">
            <span>
              <BrainCircuit size={18} />
            </span>
            ML Detection
          </div>

          {/* FEATURE LABEL 4 */}

          <div className="landing-visual-label landing-label-four">
            <span>
              <ShieldCheck size={18} />
            </span>
            Trust Score
          </div>

        </div>

      </section>


      {/* ================= BOTTOM FEATURE STRIP ================= */}

      <section
        className="landing-feature-strip"
        id="technology"
      >

        <div className="landing-feature-intro">
          Building a More Secure Digital World
        </div>

        <div className="landing-feature-item">
          <div className="landing-feature-icon">
            <ShieldCheck size={21} />
          </div>
          <span>Intelligent Threat Detection</span>
        </div>

        <div className="landing-feature-item">
          <div className="landing-feature-icon">
            <LockKeyhole size={21} />
          </div>
          <span>Trust-Based Access Control</span>
        </div>

        <div className="landing-feature-item">
          <div className="landing-feature-icon">
            <Activity size={21} />
          </div>
          <span>Real-Time Monitoring</span>
        </div>

        <div className="landing-feature-item">
          <div className="landing-feature-icon">
            <FileText size={21} />
          </div>
          <span>Comprehensive Audit Logs</span>
        </div>

        <div className="landing-feature-ending">
          Secure Access.
          <br />
          Smarter Control.
        </div>

      </section>


      {/* ================= FOOTER ================= */}

      <footer className="landing-footer" id="contact">

        <Link to="/" className="landing-footer-brand">
          <img src="/logo2.png" alt="" />
          CyberSentinelX
        </Link>

        <p className="landing-footer-copy">
          © {new Date().getFullYear()} CyberSentinelX.
          All Rights Reserved.
        </p>

        <div className="landing-socials">
  <a href="https://github.com" target="_blank" rel="noreferrer" aria-label="GitHub">
    GitHub
  </a>

  <a href="https://www.linkedin.com" target="_blank" rel="noreferrer" aria-label="LinkedIn">
    LinkedIn
  </a>

  <a href="https://www.youtube.com" target="_blank" rel="noreferrer" aria-label="YouTube">
    YouTube
  </a>
</div>

      </footer>

    </main>
  );
};

export default Landing;
