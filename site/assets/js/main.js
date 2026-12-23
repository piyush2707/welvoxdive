
"use strict";

/* WELVOXDIVE WEBSITE INTERACTIONS */

const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => document.querySelectorAll(selector);

/* --------------------------------
   MOBILE NAVIGATION
-------------------------------- */

const menuToggle = $("#menuToggle");
const navigation = $("#navigation");

if (menuToggle && navigation) {
  menuToggle.addEventListener("click", () => {
    const isOpen = navigation.classList.toggle("open");

    menuToggle.setAttribute("aria-expanded", String(isOpen));
    menuToggle.setAttribute(
      "aria-label",
      isOpen ? "Close navigation" : "Open navigation"
    );
  });

  navigation.querySelectorAll("a").forEach((link) => {
    link.addEventListener("click", () => {
      navigation.classList.remove("open");
      menuToggle.setAttribute("aria-expanded", "false");
      menuToggle.setAttribute("aria-label", "Open navigation");
    });
  });
}

/* --------------------------------
   HEADER AND READING PROGRESS
-------------------------------- */

const header = $("#siteHeader");
const progress = $("#readingProgress");

function updatePageProgress() {
  const scrollable =
    document.documentElement.scrollHeight - window.innerHeight;

  const percentage =
    scrollable > 0 ? (window.scrollY / scrollable) * 100 : 0;

  if (progress) {
    progress.style.width = `${Math.min(percentage, 100)}%`;
  }

  if (header) {
    header.classList.toggle("scrolled", window.scrollY > 15);
  }
}

window.addEventListener("scroll", updatePageProgress, {
  passive: true
});

updatePageProgress();

/* --------------------------------
   COPYRIGHT YEAR
-------------------------------- */

const yearElement = $("#year");

if (yearElement) {
  yearElement.textContent = new Date().getFullYear();
}

/* --------------------------------
   INTERACTIVE TASK DEMONSTRATION

   This is a website simulation.
   It does not control the computer.
-------------------------------- */

const taskInput = $("#taskInput");
const sendButton = $("#sendButton");
const stopButton = $("#stopButton");
const approveButton = $("#approveButton");
const denyButton = $("#denyButton");
const resetButton = $("#resetDemo");

const statusTitle = $("#statusTitle");
const statusMessage = $("#statusMessage");
const statusIndicator = $("#statusIndicator");
const approvalPanel = $("#approvalPanel");
const approvalText = $("#approvalText");
const activityLog = $("#activityLog");
const assistantPanel = $("#assistantPanel");

let demoTimer = null;
let demoState = "idle";
let currentTask = "";

function setDemoStatus(state, title, message) {
  demoState = state;

  if (assistantPanel) {
    assistantPanel.dataset.state = state;
  }

  if (statusTitle) {
    statusTitle.textContent = title;
  }

  if (statusMessage) {
    statusMessage.textContent = message;
  }

  if (statusIndicator) {
    const colors = {
      idle: "#7bc79b",
      planning: "#5da9d8",
      approval: "#d8a64d",
      executing: "#5da9d8",
      completed: "#7bc79b",
      denied: "#bd6262",
      stopped: "#bd6262"
    };

    statusIndicator.style.background =
      colors[state] || "#7bc79b";
  }

  if (approvalPanel) {
    approvalPanel.hidden = state !== "approval";
  }

  if (sendButton) {
    sendButton.hidden =
      state === "planning" ||
      state === "executing";
  }

  if (stopButton) {
    stopButton.hidden =
      state !== "planning" &&
      state !== "approval" &&
      state !== "executing";
  }
}

function addActivity(message) {
  if (!activityLog) return;

  const emptyMessage = activityLog.querySelector(".log-empty");

  if (emptyMessage) {
    activityLog.innerHTML = "";
  }

  const entry = document.createElement("span");
  entry.textContent = "• " + message;

  activityLog.appendChild(entry);
  activityLog.scrollTop = activityLog.scrollHeight;
}

function clearDemoTimer() {
  if (demoTimer !== null) {
    window.clearTimeout(demoTimer);
    demoTimer = null;
  }
}

function startDemo() {
  if (!taskInput || demoState === "planning" ||
      demoState === "approval" ||
      demoState === "executing") {
    return;
  }

  const task = taskInput.value.trim();

  if (!task) {
    taskInput.focus();
    taskInput.setAttribute("aria-invalid", "true");
    return;
  }

  taskInput.removeAttribute("aria-invalid");

  currentTask = task;
  clearDemoTimer();

  if (activityLog) {
    activityLog.innerHTML = "";
  }

  addActivity("Task received: " + currentTask);

  setDemoStatus(
    "planning",
    "Preparing your task...",
    "The demonstration is creating a sample action plan."
  );

  demoTimer = window.setTimeout(() => {
    if (demoState !== "planning") return;

    addActivity("Sample plan prepared.");
    addActivity("Waiting for your approval.");

    if (approvalText) {
      approvalText.textContent =
        'Allow the simulated task: "' + currentTask + '"?';
    }

    setDemoStatus(
      "approval",
      "Your approval is needed.",
      "Review the sample action before continuing."
    );

    demoTimer = null;
  }, 1400);
}

function approveDemo() {
  if (demoState !== "approval") return;

  clearDemoTimer();

  addActivity("Approval granted in this simulation.");

  setDemoStatus(
    "executing",
    "Working on your task...",
    "Simulating the approved workflow."
  );

  demoTimer = window.setTimeout(() => {
    if (demoState !== "executing") return;

    addActivity("Sample task completed.");
    addActivity("No real computer actions were performed.");

    setDemoStatus(
      "completed",
      "Demonstration completed!",
      "Your sample workflow has finished successfully."
    );

    demoTimer = null;
  }, 2200);
}

function denyDemo() {
  if (demoState !== "approval") return;

  clearDemoTimer();

  addActivity("Approval denied.");
  addActivity("The simulated task was not executed.");

  setDemoStatus(
    "denied",
    "Action denied.",
    "Your decision was respected. Nothing was executed."
  );
}

function stopDemo() {
  if (
    demoState !== "planning" &&
    demoState !== "approval" &&
    demoState !== "executing"
  ) {
    return;
  }

  clearDemoTimer();

  addActivity("Demonstration stopped by user.");

  setDemoStatus(
    "stopped",
    "Demonstration stopped.",
    "The simulated workflow has been cancelled."
  );
}

function resetDemo() {
  clearDemoTimer();

  currentTask = "";

  if (taskInput) {
    taskInput.value = "";
    taskInput.removeAttribute("aria-invalid");
  }

  if (activityLog) {
    activityLog.innerHTML =
      '<span class="log-empty">Your activity will appear here.</span>';
  }

  setDemoStatus(
    "idle",
    "Ready when you are.",
    "Enter a task to begin the simulation."
  );
}

if (sendButton) {
  sendButton.addEventListener("click", startDemo);
}

if (taskInput) {
  taskInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      startDemo();
    }
  });

  taskInput.addEventListener("input", () => {
    taskInput.removeAttribute("aria-invalid");
  });
}

if (approveButton) {
  approveButton.addEventListener("click", approveDemo);
}

if (denyButton) {
  denyButton.addEventListener("click", denyDemo);
}

if (stopButton) {
  stopButton.addEventListener("click", stopDemo);
}

if (resetButton) {
  resetButton.addEventListener("click", resetDemo);
}

/* --------------------------------
   SAFETY LEVEL SELECTOR

   These are illustrative website
   descriptions, not live runtime
   permission controls.
-------------------------------- */

const safetyData = {
  0: {
    title: "Level 0: Chat only",
    description:
      "Answers questions. It cannot see or control your computer.",
    permissions: [
      ["Chat", "Allowed"],
      ["Screen access", "Disabled"],
      ["Computer actions", "Disabled"],
      ["Approval", "Not applicable"]
    ]
  },

  1: {
    title: "Level 1: Observe",
    description:
      "Allows observation capabilities where supported, without performing computer actions.",
    permissions: [
      ["Chat", "Allowed"],
      ["Screen observation", "Illustrative"],
      ["Computer actions", "Disabled"],
      ["Approval", "Required for changes"]
    ]
  },

  2: {
    title: "Level 2: Ask first",
    description:
      "Actions are presented for your review before they can proceed.",
    permissions: [
      ["Chat", "Allowed"],
      ["Screen observation", "If permitted"],
      ["Computer actions", "Approval required"],
      ["Approval", "Before action"]
    ]
  },

  3: {
    title: "Level 3: Trusted tasks",
    description:
      "A conceptual mode for predefined trusted tasks, subject to runtime safeguards and permission boundaries.",
    permissions: [
      ["Chat", "Allowed"],
      ["Screen observation", "If permitted"],
      ["Trusted tasks", "Configured actions"],
      ["Sensitive actions", "Explicit approval"]
    ]
  }
};

const safetyLevels = $$("#safetyLevels .safety-level");
const safetyTitle = $("#safetyTitle");
const safetyDescription = $("#safetyDescription");
const permissionRows = $("#permissionRows");

function selectSafetyLevel(level) {
  const data = safetyData[level];

  if (!data) return;

  safetyLevels.forEach((button) => {
    const isActive = button.dataset.level === String(level);

    button.classList.toggle("active", isActive);
    button.setAttribute("aria-pressed", String(isActive));
  });

  if (safetyTitle) {
    safetyTitle.textContent = data.title;
  }

  if (safetyDescription) {
    safetyDescription.textContent = data.description;
  }

  if (permissionRows) {
    permissionRows.innerHTML = "";

    data.permissions.forEach(([name, value]) => {
      const row = document.createElement("div");
      row.className = "permission-row";

      const label = document.createElement("span");
      label.textContent = name;

      const status = document.createElement("strong");
      status.textContent = value;

      row.append(label, status);
      permissionRows.appendChild(row);
    });
  }
}

safetyLevels.forEach((button) => {
  button.addEventListener("click", () => {
    selectSafetyLevel(button.dataset.level);
  });
});

selectSafetyLevel(0);

/* --------------------------------
   EXTERNAL LINK SAFETY
-------------------------------- */

$$('a[target="_blank"]').forEach((link) => {
  link.setAttribute("rel", "noopener noreferrer");
});

/* --------------------------------
   INITIALISE
-------------------------------- */

resetDemo();
