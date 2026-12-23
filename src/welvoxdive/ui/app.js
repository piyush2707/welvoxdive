
"use strict";

const statusText = document.getElementById("status-text");
const stopButton = document.getElementById("stop-button");
const startButton = document.getElementById("get-started");
const surfScene = document.querySelector(".surf-scene");

let paused = false;

stopButton.addEventListener("click", () => {
  paused = !paused;

  surfScene.classList.toggle("is-paused", paused);
  stopButton.setAttribute(
    "aria-label",
    paused ? "Resume surfer animation" : "Pause surfer animation"
  );

  statusText.textContent = paused
    ? "Taking a moment by the water"
    : "Riding into your workflow";
});

startButton.addEventListener("click", () => {
  statusText.textContent = "Welcome aboard";
  startButton.textContent = "You're ready";
  startButton.disabled = true;
  startButton.setAttribute("aria-label", "WelvoxDive is ready");

  document.querySelector(".task-prompt").textContent =
    "WelvoxDive is ready for your first task";

  document.querySelector(".pending").innerHTML =
    "<span>○</span> Waiting for your first instruction";
});
