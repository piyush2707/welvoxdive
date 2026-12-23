
"use strict";

const statusText = document.getElementById("status-text");
const stopButton = document.getElementById("stop-button");
const startButton = document.getElementById("get-started");
const surfScene = document.querySelector(".surf-scene");

const toolbarButtons = document.querySelectorAll(
  ".toolbar-actions button"
);

let paused = false;
let activePanel = null;
let runtimeStatus = null;

const activityHistory = ["WelvoxDive popup opened"];

function recordActivity(message) {
  activityHistory.unshift(message);

  if (activityHistory.length > 10) {
    activityHistory.pop();
  }
}

function setStatus(message) {
  if (statusText) {
    statusText.textContent = message;
  }

  recordActivity(message);
}

function setAnimationPaused(shouldPause) {
  paused = shouldPause;

  if (surfScene) {
    surfScene.classList.toggle("is-paused", paused);
  }

  if (stopButton) {
    stopButton.setAttribute(
      "aria-label",
      paused ? "Resume surfer animation" : "Pause surfer animation"
    );

    stopButton.setAttribute("aria-pressed", String(paused));
  }

  if (statusText) {
    statusText.textContent = paused
      ? "Taking a moment by the water"
      : runtimeStatus
        ? `Runtime connected · ${runtimeStatus.state}`
        : "Riding into your workflow";
  }
}

async function connectRuntimeBridge() {
  if (
    !window.pywebview ||
    !window.pywebview.api ||
    typeof window.pywebview.api.get_status !== "function"
  ) {
    return;
  }

  try {
    const status = await window.pywebview.api.get_status();

    if (
      !status ||
      typeof status.state !== "string" ||
      typeof status.supported !== "boolean" ||
      !Array.isArray(status.capabilities)
    ) {
      throw new Error("Invalid runtime status response.");
    }

    runtimeStatus = status;

    if (statusText && !paused) {
      statusText.textContent = `Runtime connected · ${status.state}`;
    }

    recordActivity(`Desktop runtime connected: ${status.state}`);
    recordActivity(
      status.supported
        ? "This platform is supported"
        : "This platform is not currently supported"
    );
  } catch (error) {
    runtimeStatus = null;
    recordActivity("Desktop runtime connection unavailable");
  }
}

function createElement(tag, className, text) {
  const element = document.createElement(tag);

  if (className) {
    element.className = className;
  }

  if (text !== undefined) {
    element.textContent = text;
  }

  return element;
}

function closePanel() {
  if (activePanel) {
    activePanel.remove();
    activePanel = null;
  }

  toolbarButtons.forEach((button) => {
    button.setAttribute("aria-expanded", "false");
  });
}

function openPanel(title, content) {
  closePanel();

  const panel = createElement("section", "interaction-panel");
  panel.setAttribute("role", "dialog");
  panel.setAttribute("aria-label", title);

  const heading = createElement("div", "interaction-panel-heading");
  const headingText = createElement("strong", "", title);
  const closeButton = createElement("button", "interaction-panel-close", "×");

  closeButton.type = "button";
  closeButton.setAttribute("aria-label", "Close panel");
  closeButton.addEventListener("click", closePanel);

  heading.append(headingText, closeButton);
  panel.append(heading, content);

  const popup = document.querySelector(".popup-window");

  if (!popup) {
    return;
  }

  popup.append(panel);
  activePanel = panel;

  const firstControl = panel.querySelector("input, button");

  if (firstControl) {
    firstControl.focus();
  }
}

function openSearch() {
  const content = createElement("div", "interaction-panel-content");
  const input = createElement("input", "interaction-search");
  const result = createElement("p", "interaction-message");

  input.type = "search";
  input.placeholder = "Search your current task...";
  input.setAttribute("aria-label", "Search current task");

  result.textContent = "Type to search the task preview.";

  input.addEventListener("input", () => {
    const query = input.value.trim().toLowerCase();
    const task = document.querySelector(".task-preview");

    if (!query) {
      result.textContent = "Type to search the task preview.";
      return;
    }

    const matches = task &&
      task.textContent.toLowerCase().includes(query);

    result.textContent = matches
      ? "Match found in your current task."
      : "No matching text found in the current task.";
  });

  content.append(input, result);
  openPanel("Search", content);
}

function openHistory() {
  const content = createElement("div", "interaction-panel-content");
  const list = createElement("ul", "interaction-history");

  activityHistory.forEach((activity) => {
    list.append(createElement("li", "", activity));
  });

  content.append(list);
  openPanel("Recent activity", content);
}

function openMenu() {
  const content = createElement("div", "interaction-panel-content");

  const motionButton = createElement(
    "button",
    "interaction-menu-button",
    paused ? "Resume ocean animation" : "Pause ocean animation"
  );

  motionButton.type = "button";

  motionButton.addEventListener("click", () => {
    setAnimationPaused(!paused);
    motionButton.textContent = paused
      ? "Resume ocean animation"
      : "Pause ocean animation";
  });

  const resetButton = createElement(
    "button",
    "interaction-menu-button",
    "Reset welcome screen"
  );

  resetButton.type = "button";

  resetButton.addEventListener("click", () => {
    if (startButton) {
      startButton.disabled = false;
      startButton.textContent = "Get started";
      startButton.setAttribute("aria-label", "Get started");
    }

    const taskPrompt = document.querySelector(".task-prompt");

    if (taskPrompt) {
      taskPrompt.textContent =
        "Organise my Downloads folder by file type";
    }

    const pendingTask = document.querySelector(".pending");

    if (pendingTask) {
      pendingTask.textContent =
        "○ Waiting for your approval to move them";
    }

    setStatus(
      runtimeStatus
        ? `Runtime connected · ${runtimeStatus.state}`
        : "Riding into your workflow"
    );

    closePanel();
  });

  content.append(motionButton, resetButton);
  openPanel("WelvoxDive menu", content);
}

if (stopButton) {
  stopButton.addEventListener("click", () => {
    setAnimationPaused(!paused);
    recordActivity(
      paused ? "Ocean animation paused" : "Ocean animation resumed"
    );
  });
}

if (startButton) {
  startButton.addEventListener("click", () => {
    setStatus("Welcome aboard");

    startButton.textContent = "You're ready";
    startButton.disabled = true;
    startButton.setAttribute(
      "aria-label",
      "WelvoxDive is ready"
    );

    const taskPrompt = document.querySelector(".task-prompt");

    if (taskPrompt) {
      taskPrompt.textContent =
        "WelvoxDive is ready for your first task";
    }

    const pendingTask = document.querySelector(".pending");

    if (pendingTask) {
      pendingTask.textContent =
        "○ Waiting for your first instruction";
    }

    recordActivity("Welcome setup completed");
  });
}

if (toolbarButtons.length >= 3) {
  toolbarButtons[0].addEventListener("click", openSearch);
  toolbarButtons[1].addEventListener("click", openHistory);
  toolbarButtons[2].addEventListener("click", openMenu);

  toolbarButtons.forEach((button) => {
    button.setAttribute("aria-haspopup", "dialog");
    button.setAttribute("aria-expanded", "false");

    button.addEventListener("click", () => {
      button.setAttribute("aria-expanded", "true");
    });
  });
}

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && activePanel) {
    closePanel();
  }
});

document.addEventListener("visibilitychange", () => {
  if (surfScene) {
    surfScene.classList.toggle(
      "is-paused",
      document.hidden || paused
    );
  }
});

window.addEventListener("pywebviewready", connectRuntimeBridge);

if (window.pywebview && window.pywebview.api) {
  connectRuntimeBridge();
}

setAnimationPaused(false);
