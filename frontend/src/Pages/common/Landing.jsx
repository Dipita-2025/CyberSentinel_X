
import { Link } from "react-router-dom";

import {
  ShieldCheck,
  ArrowRight,
  House,
  Info,
  Settings,
  Mail,
  UserRound,
  PlayCircle,
  Users,
  Activity,
  FileText,
} from "lucide-react";

const Landing = () => {
  return (
    <main className="min-h-screen overflow-hidden bg-[#020b1d] text-white">

      {/* HEADER */}
      <header className="
        relative z-20 flex min-h-[82px] flex-wrap
        items-center justify-between gap-3
        border-b border-blue-500/40
        bg-[#020b1d]/95
        px-4 py-3
        sm:px-6
        md:px-8
        lg:px-12
      ">

        <Link to="/" className="flex items-center gap-2 sm:gap-3">
          <img
            src="/logo2.png"
            alt="CyberSentinelX"
            className="h-10 w-10 object-contain sm:h-12 sm:w-12 md:h-14 md:w-14"
          />

          <span className="whitespace-nowrap text-lg font-extrabold tracking-tight sm:text-xl md:text-2xl">
            CyberSentinel<span className="text-cyan-400">X</span>
          </span>
        </Link>

        <nav className="
          order-3 flex w-full items-center justify-between
          gap-0.5
          md:order-none md:w-auto md:gap-2
          lg:gap-5
        ">

          <a
            href="#home"
            className="flex items-center gap-1 rounded-full border border-blue-400 bg-blue-600 px-2.5 py-2 text-xs font-bold shadow-[0_0_18px_rgba(0,120,255,0.5)] sm:gap-2 sm:px-4 md:px-5 md:text-sm"
          >
            <House size={16} />
            Home
          </a>

          <a
            href="#about"
            className="flex items-center gap-1 rounded-full px-2 py-2 text-xs font-semibold text-slate-200 transition hover:text-cyan-400 sm:gap-1.5 sm:px-3 md:text-sm"
          >
            <Info size={16} />
            About
          </a>

          <a
            href="#technology"
            className="flex items-center gap-1 rounded-full px-2 py-2 text-xs font-semibold text-slate-200 transition hover:text-cyan-400 sm:gap-1.5 sm:px-3 md:text-sm"
          >
            <Settings size={16} />
            Technology
          </a>

          <a
            href="#contact"
            className="flex items-center gap-1 rounded-full px-2 py-2 text-xs font-semibold text-slate-200 transition hover:text-cyan-400 sm:gap-1.5 sm:px-3 md:text-sm"
          >
            <Mail size={16} />
            Contact
          </a>

        </nav>

        <Link
          to="/login"
          className="
            flex items-center gap-1.5 rounded-full
            border border-blue-400
            bg-gradient-to-r from-blue-600 to-blue-500
            px-3 py-2 text-xs font-bold
            shadow-[0_0_18px_rgba(0,120,255,0.4)]
            transition hover:-translate-y-0.5
            hover:shadow-[0_0_25px_rgba(0,150,255,0.7)]
            sm:gap-2 sm:px-5 sm:py-2.5 sm:text-sm
            md:px-6
          "
        >
          <UserRound size={17} />
          Login
          <ArrowRight size={16} />
        </Link>

      </header>


      {/* HERO SECTION */}
      <section
        id="home"
        className="
          relative isolate flex min-h-[760px]
          items-center overflow-hidden
          bg-[#020b1d]
          px-5 py-12
          sm:px-8 sm:py-16
          md:min-h-[700px] md:px-10
          lg:min-h-[620px] lg:px-14
          xl:min-h-[680px]
        "
      >

        {/* Background glow */}
        <div className="
          absolute inset-0 -z-20
          bg-[radial-gradient(ellipse_at_78%_55%,rgba(0,100,255,0.22),transparent_55%),linear-gradient(90deg,#020b1d,#03132d)]
        " />


        {/* ORIGINAL CYBERSECURITY IMAGE - RIGHT SIDE */}
        <img
          src="/bg.png"
          alt="CyberSentinelX shield, world map, access control, threat analytics and holographic platform"
          className="
            pointer-events-none
            absolute z-0

            right-[-22%]
            bottom-[-2%]
            h-[42%]
            w-[115%]
            object-contain
            opacity-65

            sm:right-[-18%]
            sm:h-[48%]
            sm:w-[110%]

            md:right-[-12%]
            md:bottom-0
            md:h-[65%]
            md:w-[85%]
            md:opacity-65

            lg:right-[-6%]
            lg:top-1/2
            lg:bottom-auto
            lg:h-[96%]
            lg:w-[68%]
            lg:max-w-[1050px]
            lg:-translate-y-1/2
            lg:object-contain
            lg:object-center
            lg:opacity-95
          "
        />


        {/* Dark gradient to protect text readability */}
        <div
          className="
            pointer-events-none
            absolute inset-y-0 left-0 z-[1]
            w-full
            bg-gradient-to-b
            from-[#020b1d]/80
            via-[#020b1d]/30
            to-[#020b1d]/50

            md:bg-gradient-to-r
            md:from-[#020b1d]
            md:via-[#020b1d]/80
            md:to-transparent

            lg:w-[58%]
          "
        />


        {/* LEFT CONTENT */}
        <div
          id="about"
          className="
            relative z-10
            w-full max-w-[680px]
            -translate-y-4

            sm:-translate-y-6

            md:w-[58%]
            md:-translate-y-8

            lg:w-[48%]
            lg:max-w-[680px]
            lg:-translate-y-8
          "
        >

          {/* Badge */}
          <div className="
            mb-6 inline-flex max-w-full
            flex-wrap items-center gap-2
            rounded-full border border-cyan-400/40
            bg-[#061a38]/90
            px-3 py-2
            text-[11px] font-bold text-white
            shadow-[0_0_15px_rgba(0,190,255,0.15)]
            sm:px-4 sm:text-sm
          ">

            <span className="h-3 w-3 shrink-0 rounded-full bg-emerald-400 shadow-[0_0_12px_#00e9ad]" />

            Smart Security

            <span className="text-cyan-400">•</span>

            Trusted Access

            <span className="text-cyan-400">•</span>

            Safer Tomorrow

          </div>


          {/* Main heading */}
          <h1 className="
            mb-5
            text-4xl font-extrabold
            leading-[1.05] tracking-tight
            sm:text-5xl
            md:text-6xl
            lg:text-[70px]
          ">
            CyberSentinel<span className="text-cyan-400">X</span>
          </h1>


          {/* Subtitle */}
          <h2 className="
            mb-5 max-w-[650px]
            text-xl font-bold
            leading-tight text-slate-100
            sm:text-2xl
            md:text-3xl
            lg:text-[34px]
          ">

            Secure Application Access Control

            <br className="hidden sm:block" />

            using <span className="text-cyan-400">Machine Learning</span>

            {" "}and <span className="text-cyan-400">Trust Rules</span>

          </h2>


          {/* Description */}
          <p className="
            max-w-[570px]
            text-sm leading-6 text-slate-300
            sm:text-base sm:leading-7
            md:text-lg
          ">
            Detect threats, evaluate trust, and control access intelligently —
            for a safer and more secure digital environment.
          </p>


          {/* Buttons */}
          <div className="
            mt-7 flex flex-wrap
            items-center gap-3
            sm:mt-8 sm:gap-5
          ">

            <Link
              to="/login"
              className="
                inline-flex min-h-[52px]
                items-center justify-center gap-2
                rounded-full border border-blue-400
                bg-gradient-to-r from-blue-600 to-blue-500
                px-5 text-sm font-bold text-white
                shadow-[0_0_22px_rgba(0,120,255,0.4)]
                transition hover:-translate-y-1
                hover:shadow-[0_0_30px_rgba(0,150,255,0.7)]
                sm:min-h-[56px] sm:gap-3 sm:px-7 sm:text-base
              "
            >
              <ShieldCheck size={22} />
              Get Started
              <ArrowRight size={20} />
            </Link>


            <a
              href="#technology"
              className="
                inline-flex min-h-[52px]
                items-center justify-center gap-2
                rounded-full border border-slate-300
                px-5 text-sm font-bold text-white
                transition hover:border-cyan-400
                hover:bg-blue-500/10
                sm:min-h-[56px] sm:gap-3 sm:px-7 sm:text-base
              "
            >
              <PlayCircle size={23} />
              Learn More
            </a>

          </div>

        </div>

      </section>


      {/* FEATURE STRIP */}
      <section
        id="technology"
        className="
          relative mx-auto mb-8
          grid w-[94%] grid-cols-2
          items-center overflow-hidden
          rounded-[24px] border border-blue-500
          bg-gradient-to-r from-[#061a38] via-[#020d24] to-[#03132d]
          px-3 py-5
          shadow-[0_0_25px_rgba(0,110,255,0.22)]

          sm:rounded-[28px] sm:px-4 sm:py-6

          md:grid-cols-3 md:px-6

          lg:grid-cols-[1.2fr_1fr_1fr_1fr_1.1fr_1.5fr]
          lg:rounded-[35px] lg:px-5 lg:py-5
        "
      >

        {/* Intro */}
        <div className="
          col-span-2 flex flex-col
          justify-center
          border-b border-blue-300/40
          px-4 py-4 text-center
          text-xl font-semibold italic
          leading-tight
          sm:text-2xl
          md:col-span-1
          md:border-b-0 md:border-r
          md:text-left
          lg:min-h-[100px]
        ">
          <span>Building a</span>
          <span className="text-cyan-400">More Secure</span>
          <span>Digital World</span>
        </div>


        {/* Feature 1 */}
        <div className="
          flex min-h-[120px] flex-col
          items-center justify-center gap-3
          border-b border-blue-300/30
          px-2 py-4 text-center
          md:border-b-0 md:border-r
          lg:min-h-[100px]
        ">
          <ShieldCheck size={40} className="text-blue-400 sm:w-[43px]" />
          <span className="text-xs font-semibold leading-5 sm:text-sm lg:text-base">
            Intelligent
            <br />
            Threat Detection
          </span>
        </div>


        {/* Feature 2 */}
        <div className="
          flex min-h-[120px] flex-col
          items-center justify-center gap-3
          border-b border-blue-300/30
          px-2 py-4 text-center
          md:border-b-0 md:border-r
          lg:min-h-[100px]
        ">
          <Users size={40} className="fill-blue-500 text-blue-400 sm:w-[43px]" />
          <span className="text-xs font-semibold leading-5 sm:text-sm lg:text-base">
            Trust-Based
            <br />
            Access Control
          </span>
        </div>


        {/* Feature 3 */}
        <div className="
          flex min-h-[120px] flex-col
          items-center justify-center gap-3
          border-b border-blue-300/30
          px-2 py-4 text-center
          md:border-b-0 md:border-r
          lg:min-h-[100px]
        ">
          <Activity size={40} className="text-blue-400 sm:w-[43px]" />
          <span className="text-xs font-semibold leading-5 sm:text-sm lg:text-base">
            Real-Time
            <br />
            Monitoring
          </span>
        </div>


        {/* Feature 4 */}
        <div className="
          flex min-h-[120px] flex-col
          items-center justify-center gap-3
          px-2 py-4 text-center
          lg:min-h-[100px]
          lg:border-r lg:border-blue-300/30
        ">
          <FileText size={40} className="text-blue-400 sm:w-[43px]" />
          <span className="text-xs font-semibold leading-5 sm:text-sm lg:text-base">
            Comprehensive
            <br />
            Audit Logs
          </span>
        </div>


        {/* Tagline */}
        <div className="
          col-span-2 flex flex-col
          items-center justify-center
          py-5 text-center
          text-xl font-bold italic
          leading-relaxed
          md:col-span-3
          lg:col-span-1 lg:text-2xl
        ">
          <span>Secure Access.</span>
          <span className="text-cyan-400">Smarter Control.</span>
        </div>

      </section>


      {/* FOOTER */}
      <footer
        id="contact"
        className="
          flex flex-wrap items-center
          justify-between gap-5
          border-t border-blue-500/40
          bg-[#020b1d]
          px-5 py-6
          sm:px-6
          md:px-10
          lg:px-12
        "
      >

        {/* Logo */}
        <Link to="/" className="flex items-center gap-3">
          <img
            src="/logo2.png"
            alt=""
            className="h-11 w-11 object-contain"
          />

          <span className="text-lg font-extrabold">
            CyberSentinel<span className="text-cyan-400">X</span>
          </span>
        </Link>


        <div className="hidden h-10 w-px bg-blue-300/60 md:block" />


        {/* Copyright */}
        <p className="w-full text-center text-sm text-slate-300 md:w-auto">
          © {new Date().getFullYear()} CyberSentinelX. All rights reserved.
        </p>


        {/* Social Links */}
        <div className="mx-auto flex items-center gap-3 md:mx-0 md:ml-auto">

          <a
            href="https://github.com"
            target="_blank"
            rel="noreferrer"
            aria-label="GitHub"
            className="flex h-10 w-10 items-center justify-center rounded-full bg-slate-800 text-lg font-bold transition hover:bg-blue-600"
          >
            GH
          </a>

          <a
            href="https://www.linkedin.com"
            target="_blank"
            rel="noreferrer"
            aria-label="LinkedIn"
            className="flex h-10 w-10 items-center justify-center rounded-full bg-slate-800 text-lg font-bold transition hover:bg-blue-600"
          >
            in
          </a>

          <a
            href="https://www.youtube.com"
            target="_blank"
            rel="noreferrer"
            aria-label="YouTube"
            className="flex h-10 w-10 items-center justify-center rounded-full bg-slate-800 text-lg font-bold transition hover:bg-blue-600"
          >
            ▶
          </a>

        </div>

      </footer>

    </main>
  );
};

export default Landing;
