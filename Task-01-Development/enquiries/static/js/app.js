// Small conveniences only. Every page works without JavaScript.

// Stop double submissions, and show that a slow AI request is running.
document.querySelectorAll("form[data-busy]").forEach((form) => {
  form.addEventListener("submit", () => {
    const button = form.querySelector("button:not([name])");
    if (!button) return;
    button.dataset.label = button.textContent;
    button.textContent = form.dataset.busy;
    button.disabled = true;
  });
});
// The browser can restore a page with its button still disabled when someone presses Back.
window.addEventListener("pageshow", () => {
  document.querySelectorAll("button[data-label]").forEach((button) => {
    button.textContent = button.dataset.label;
    button.disabled = false;
  });
});

const copyButton = document.querySelector("[data-copy]");
if (copyButton) {
  copyButton.hidden = false;
  copyButton.addEventListener("click", async () => {
    const source = document.getElementById(copyButton.dataset.copy);
    try {
      await navigator.clipboard.writeText(source.value);
      copyButton.textContent = "Copied";
    } catch {
      source.select();
      copyButton.textContent = "Press Ctrl+C to copy";
    }
  });
}

const message = document.querySelector("textarea[data-count]");
if (message) {
  const counter = document.getElementById(message.dataset.count);
  const update = () => { counter.textContent = `${message.value.length.toLocaleString("en-GB")} of 3,000 characters`; };
  message.addEventListener("input", update);
  update();
}
