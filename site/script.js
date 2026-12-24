/* =========================================
   WELVOXDIVE — INTERACTION ENGINE
   Vanilla JavaScript · No dependencies
========================================= */

(() => {
  "use strict";

  const CONFIG = {
    loaderDuration: 950,
    loaderFailsafe: 2200,
    scrollOffset: 100
  };

  const $ = (selector, parent = document) =>
    parent.querySelector(selector);

  const $$ = (selector, parent = document) =>
    Array.from(parent.querySelectorAll(selector));

  const prefersReducedMotion = window.matchMedia(
    "(prefers-reduced-motion: reduce)"
  );

  /* =========================================
     1. CINEMATIC LOADER
  ========================================= */

  function initializeLoader() {
    const loader = $("#loader");

    if (!loader) return;

    let dismissed = false;

    function dismissLoader() {
      if (dismissed) return;
      dismissed = true;

      loader.classList.add("is-hidden");
      loader.style.opacity = "0";
      loader.style.visibility = "hidden";
      loader.style.pointerEvents = "none";

      window.setTimeout(() => {
        loader.hidden = true;
      }, 450);
    }

    const duration = prefersReducedMotion.matches
      ? 0
      : CONFIG.loaderDuration;

    window.setTimeout(dismissLoader, duration);

    window.setTimeout(
      dismissLoader,
      CONFIG.loaderFailsafe
    );
  }

  /* =========================================
     2. MOBILE NAVIGATION
  ========================================= */

  function initializeNavigation() {
    const toggle = $("#menuToggle");
    const navigation = $(".desktop-nav");
    const header = $(".site-header");

    if (!toggle || !navigation) return;

    const navId =
      navigation.id || "welvoxdive-navigation";

    navigation.id = navId;

    toggle.setAttribute("aria-controls", navId);
    toggle.setAttribute("aria-expanded", "false");

    function closeMenu() {
      toggle.setAttribute("aria-expanded", "false");
      toggle.classList.remove("active");
      navigation.classList.remove("active", "is-open");
      header?.classList.remove("menu-open");
    }

    function openMenu() {
      toggle.setAttribute("aria-expanded", "true");
      toggle.classList.add("active");
      navigation.classList.add("active", "is-open");
      header?.classList.add("menu-open");
    }

    toggle.addEventListener("click", () => {
      const open =
        toggle.getAttribute("aria-expanded") === "true";

      if (open) {
        closeMenu();
      } else {
        openMenu();
      }
    });

    $$("a", navigation).forEach((link) => {
      link.addEventListener("click", closeMenu);
    });

    document.addEventListener("click", (event) => {
      if (
        header &&
        !header.contains(event.target)
      ) {
        closeMenu();
      }
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") {
        closeMenu();
        toggle.focus();
      }
    });

    window.addEventListener("resize", () => {
      if (window.innerWidth > 850) {
        closeMenu();
      }
    });
  }

  /* =========================================
     3. SMOOTH SECTION NAVIGATION
  ========================================= */

  function initializeSmoothScroll() {
    $$('a[href^="#"]').forEach((link) => {
      link.addEventListener("click", (event) => {
        const href = link.getAttribute("href");

        if (!href || href === "#") return;

        const target = document.getElementById(
          href.slice(1)
        );

        if (!target) return;

        event.preventDefault();

        const position =
          target.getBoundingClientRect().top +
          window.scrollY -
          CONFIG.scrollOffset;

        window.scrollTo({
          top: Math.max(0, position),
          behavior: prefersReducedMotion.matches
            ? "instant"
            : "smooth"
        });

        if (history.pushState) {
          history.pushState(null, "", href);
        }
      });
    });
  }

  /* =========================================
     4. SCROLL PROGRESS
  ========================================= */

  function initializeScrollProgress() {
    const header = $(".site-header");

    if (!header) return;

    let scheduled = false;

    function update() {
      const scrollTop = window.scrollY;

      const available =
        document.documentElement.scrollHeight -
        window.innerHeight;

      const progress =
        available > 0
          ? Math.min(scrollTop / available, 1)
          : 0;

      document.documentElement.style.setProperty(
        "--scroll-progress",
        String(progress)
      );

      header.classList.toggle(
        "scrolled",
        scrollTop > 30
      );

      scheduled = false;
    }

    window.addEventListener(
      "scroll",
      () => {
        if (scheduled) return;

        scheduled = true;
        window.requestAnimationFrame(update);
      },
      { passive: true }
    );

    update();
  }

  /* =========================================
     5. OPTIONAL REVEAL ANIMATIONS
  ========================================= */

  function initializeReveals() {
    const elements = $$("[data-reveal]");

    if (!elements.length) return;

    if (
      prefersReducedMotion.matches ||
      !("IntersectionObserver" in window)
    ) {
      elements.forEach((element) => {
        element.classList.add("revealed");
      });

      return;
    }

    const observer = new IntersectionObserver(
      (entries, currentObserver) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;

          entry.target.classList.add("revealed");
          currentObserver.unobserve(entry.target);
        });
      },
      {
        threshold: 0.12,
        rootMargin: "0px 0px -35px 0px"
      }
    );

    elements.forEach((element) => {
      observer.observe(element);
    });
  }

  /* =========================================
     6. PRODUCT DEMONSTRATION
     Local simulation only — not live AI
  ========================================= */

  function initializeDemo() {
    const demo = $("#demo");

    if (!demo) return;

    const input = $(
      "[data-demo-input], input, textarea",
      demo
    );

    const output = $(
      "[data-demo-output], [aria-live]",
      demo
    );

    const sendButton = $(
      "[data-demo-send], button[type='submit']",
      demo
    );

    const form = input?.closest("form");

    if (!input || !output) return;

    function generateExample(message) {
      const normalized = message.toLowerCase();

      if (
        normalized.includes("explain") ||
        normalized.includes("understand")
      ) {
        return "Imagine breaking a complicated idea into three simple steps. WelvoxDive is designed to help you explore each step without losing your train of thought.";
      }

      if (
        normalized.includes("write") ||
        normalized.includes("email")
      ) {
        return "Here's a starting point: make your message clear, personal, and focused on the outcome you want. This is an illustrative response.";
      }

      if (
        normalized.includes("idea") ||
        normalized.includes("create")
      ) {
        return "Start with one small experiment. Define the outcome, create a rough version, and improve it from real feedback.";
      }

      return "This is a simulated WelvoxDive response. The website preview demonstrates the interaction without connecting to a live AI model.";
    }

    function submitExample(event) {
      event?.preventDefault();

      const message = input.value.trim();

      if (!message) {
        input.focus();
        return;
      }

      output.textContent = generateExample(message);
      output.setAttribute("aria-live", "polite");
      input.value = "";
    }

    if (form) {
      form.addEventListener("submit", submitExample);
    } else {
      sendButton?.addEventListener(
        "click",
        submitExample
      );

      input.addEventListener("keydown", (event) => {
        if (
          event.key === "Enter" &&
          !event.shiftKey
        ) {
          submitExample(event);
        }
      });
    }
  }

  /* =========================================
     7. CURRENT YEAR
  ========================================= */

  function initializeYear() {
    $$("[data-year]").forEach((element) => {
      element.textContent = new Date().getFullYear();
    });
  }

  /* =========================================
     8. START ENGINE
  ========================================= */

  function initialize() {
    initializeLoader();
    initializeNavigation();
    initializeSmoothScroll();
    initializeScrollProgress();
    initializeReveals();
    initializeDemo();
    initializeYear();

    document.documentElement.classList.add(
      "welvox-ready"
    );
  }

  if (document.readyState === "loading") {
    document.addEventListener(
      "DOMContentLoaded",
      initialize,
      { once: true }
    );
  } else {
    initialize();
  }
})();
