
"use strict";

const statusText = document.getElementById("status-text");
const stopButton = document.getElementById("stop-button");
const startButton = document.getElementById("get-started");
const surfScene = document.querySelector(".surf-scene");

let paused = false;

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
      : "Riding into your workflow";
  }
}

if (stopButton) {
  stopButton.addEventListener("click", () => {
    setAnimationPaused(!paused);
  });
}

if (startButton) {
  startButton.addEventListener("click", () => {
    if (statusText) {
      statusText.textContent = "Welcome aboard";
    }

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
  });
}

document.addEventListener("visibilitychange", () => {
  if (document.hidden) {
    if (surfScene) {
      surfScene.classList.add("is-paused");
    }
    return;
  }

  if (surfScene) {
    surfScene.classList.toggle("is-paused", paused);
  }
});

setAnimationPaused(false);
