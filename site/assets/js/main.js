
(function () {
  "use strict";

  const $ = (selector, root = document) =>
    root.querySelector(selector);

  const $$ = (selector, root = document) =>
    Array.from(root.querySelectorAll(selector));

  const reduceMotion = window.matchMedia(
    "(prefers-reduced-motion: reduce)"
  ).matches;

  /* YEAR */

  $("#year").textContent = new Date().getFullYear();

  /* MOBILE NAVIGATION */

  const menuToggle = $("#menuToggle");
  const navigation = $("#navigation");

  menuToggle.addEventListener("click", function () {
    const isOpen = navigation.classList.toggle("open");

    menuToggle.classList.toggle("active", isOpen);
    menuToggle.setAttribute("aria-expanded", String(isOpen));
    menuToggle.setAttribute(
      "aria-label",
      isOpen ? "Close navigation" : "Open navigation"
    );
  });

  $$("a", navigation).forEach(function (link) {
    link.addEventListener("click", function () {
      navigation.classList.remove("open");
      menuToggle.classList.remove("active");
      menuToggle.setAttribute("aria-expanded", "false");
      menuToggle.setAttribute("aria-label", "Open navigation");
    });
  });

  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") {
      navigation.classList.remove("open");
      menuToggle.classList.remove("active");
      menuToggle.setAttribute("aria-expanded", "false");
    }
  });

  /* SCROLL PROGRESS AND HEADER */

  const progress = $("#readingProgress");
  const header = $("#siteHeader");

  let scrollPending = false;

  function updateScroll() {
    scrollPending = false;

    const scrollable =
      document.documentElement.scrollHeight - window.innerHeight;

    const amount = scrollable > 0
      ? window.scrollY / scrollable
      : 0;

    progress.style.transform =
      "scaleX(" + Math.min(1, Math.max(0, amount)) + ")";

    header.classList.toggle("scrolled", window.scrollY > 25);
  }

  window.addEventListener("scroll", function () {
    if (!scrollPending) {
      scrollPending = true;
      window.requestAnimationFrame(updateScroll);
    }
  }, { passive: true });

  updateScroll();

  /* SCROLL REVEALS */

  const revealTargets = $$(".section-heading, .section-top, .feature-item, .process-item, .safety-layout, .download-panel, .docs-links, .demo-shell");

  if ("IntersectionObserver" in window && !reduceMotion) {
    const revealObserver = new IntersectionObserver(
      function (entries, observer) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("visible");
            observer.unobserve(entry.target);
          }
        });
      },
      {
        threshold: 0.08,
        rootMargin: "0px 0px -35px 0px"
      }
    );

    revealTargets.forEach(function (element) {
      element.classList.add("reveal");
      revealObserver.observe(element);
    });
  }

  /* INTERACTIVE DEMONSTRATION */

  const panel = $("#assistantPanel");
  const taskInput = $("#taskInput");
  const sendButton = $("#sendButton");
  const stopButton = $("#stopButton");
  const approveButton = $("#approveButton");
  const denyButton = $("#denyButton");
  const approvalPanel = $("#approvalPanel");
  const approvalText = $("#approvalText");
  const statusTitle = $("#statusTitle");
  const statusMessage = $("#statusMessage");
  const activityLog = $("#activityLog");
  const resetButton = $("#resetDemo");

  let timers = [];
  let running = false;
  let currentTask = "";

  function clearTimers() {
    timers.forEach(function (timer) {
      clearTimeout(timer);
    });

    timers = [];
  }

  function later(callback, delay) {
    timers.push(setTimeout(callback, delay));
  }

  function addLog(message) {
    const empty = $(".log-empty", activityLog);

    if (empty) {
      empty.remove();
    }

    const line = document.createElement("div");
    line.textContent = message;

    activityLog.appendChild(line);
    activityLog.scrollTop = activityLog.scrollHeight;
  }

  function setStatus(state, title, message) {
    panel.dataset.state = state;
    statusTitle.textContent = title;
    statusMessage.textContent = message;

    const waiting = state === "approval";
    const busy = [
      "thinking",
      "planning",
      "executing",
      "approval"
    ].includes(state);

    approvalPanel.hidden = !waiting;
    sendButton.hidden = busy;
    stopButton.hidden = !busy;
  }

  function resetDemo() {
    clearTimers();

    running = false;
    currentTask = "";

    panel.dataset.state = "idle";
    taskInput.value = "";

    activityLog.innerHTML =
      '<span class="log-empty">Your activity will appear here.</span>';

    approvalPanel.hidden = true;
    sendButton.hidden = false;
    stopButton.hidden = true;

    setStatus(
      "idle",
      "Ready when you are.",
      "Enter a task to begin the simulation."
    );
  }

  function startDemo() {
    if (running) return;

    currentTask = taskInput.value.trim();

    if (!currentTask) {
      taskInput.focus();
      taskInput.setAttribute(
        "placeholder",
        "Enter a task first..."
      );
      return;
    }

    clearTimers();
    running = true;

    addLog("Your request: " + currentTask);

    setStatus(
      "thinking",
      "Thinking...",
      "Understanding your request."
    );

    later(function () {
      setStatus(
        "planning",
        "Planning the task",
        "Breaking the request into steps."
      );

      addLog("Plan created: inspect, organise and verify.");
    }, 1100);

    later(function () {
      setStatus(
        "executing",
        "Reviewing the task",
        "Preparing a proposed action."
      );

      addLog("Step 1: Review the requested operation.");
    }, 2300);

    later(function () {
      running = false;

      setStatus(
        "approval",
        "Approval required",
        "Waiting for your decision."
      );

      approvalText.textContent =
        "Allow this simulated action: " + currentTask + "?";

      addLog("The demonstration is waiting for approval.");
    }, 3500);
  }

  function approveDemo() {
    if (panel.dataset.state !== "approval") return;

    clearTimers();
    running = true;

    approvalPanel.hidden = true;

    setStatus(
      "executing",
      "Executing simulation",
      "Showing the next demonstration step."
    );

    addLog("You approved the simulated action.");

    later(function () {
      running = false;

      setStatus(
        "completed",
        "Demonstration completed",
        "No real files or computer actions were changed."
      );

      addLog("Finished. This was only a website simulation.");
    }, 1400);

    later(function () {
      if (panel.dataset.state === "completed") {
        resetDemo();
      }
    }, 6000);
  }

  function denyDemo() {
    if (panel.dataset.state !== "approval") return;

    clearTimers();
    running = false;

    approvalPanel.hidden = true;

    addLog("You denied the simulated action.");

    setStatus(
      "denied",
      "Action denied",
      "The simulated operation was skipped."
    );

    later(resetDemo, 3500);
  }

  function stopDemo() {
    if (!running && panel.dataset.state !== "approval") {
      return;
    }

    clearTimers();
    running = false;

    addLog("Stopped by you.");

    setStatus(
      "stopped",
      "Stopped",
      "The demonstration has been stopped."
    );

    later(resetDemo, 3000);
  }

  sendButton.addEventListener("click", startDemo);

  taskInput.addEventListener("keydown", function (event) {
    if (event.key === "Enter") {
      event.preventDefault();
      startDemo();
    }
  });

  approveButton.addEventListener("click", approveDemo);
  denyButton.addEventListener("click", denyDemo);
  stopButton.addEventListener("click", stopDemo);
  resetButton.addEventListener("click", resetDemo);

  resetDemo();

  /* PERMISSION LEVEL SELECTOR */

  const permissionLevels = [
    {
      title: "Level 0: Chat only",
      description:
        "Answers questions. It cannot see or control your computer.",
      values: ["Allowed", "Not allowed", "Not allowed", "Not allowed"]
    },
    {
      title: "Level 1: Observe",
      description:
        "Can inspect the screen when requested, but does not perform computer actions.",
      values: ["Allowed", "Allowed", "Not allowed", "Not allowed"]
    },
    {
      title: "Level 2: Ask first",
      description:
        "Proposes actions and waits for your approval before carrying them out.",
      values: ["Allowed", "Allowed", "Approval required", "Approval required"]
    },
    {
      title: "Level 3: Trusted tasks",
      description:
        "Can perform permitted low-risk tasks while sensitive actions still require approval.",
      values: ["Allowed", "Allowed", "Allowed for permitted tasks", "Approval required"]
    }
  ];

  const permissionNames = [
    "Answer questions",
    "Read the screen",
    "Low-risk computer actions",
    "Sensitive actions"
  ];

  const levelButtons = $$(".safety-level");
  const safetyTitle = $("#safetyTitle");
  const safetyDescription = $("#safetyDescription");
  const permissionRows = $("#permissionRows");

  function showPermissionLevel(level) {
    const selected = permissionLevels[level];

    if (!selected) return;

    levelButtons.forEach(function (button) {
      const active = Number(button.dataset.level) === level;

      button.classList.toggle("active", active);
      button.setAttribute("aria-pressed", String(active));
    });

    safetyTitle.textContent = selected.title;
    safetyDescription.textContent = selected.description;

    permissionRows.innerHTML = "";

    selected.values.forEach(function (value, index) {
      const row = document.createElement("div");
      row.className = "permission-row";

      const name = document.createElement("span");
      name.textContent = permissionNames[index];

      const result = document.createElement("strong");
      result.className = "permission-value";
      result.textContent = value;

      if (value === "Not allowed") {
        result.classList.add("no");
      }

      row.appendChild(name);
      row.appendChild(result);

      permissionRows.appendChild(row);
    });
  }

  levelButtons.forEach(function (button) {
    button.addEventListener("click", function () {
      showPermissionLevel(Number(button.dataset.level));
    });
  });

  showPermissionLevel(0);

})();
