// The page reads and submits without JavaScript. This adds the two interactive demos.

// --- Opening hours grid ---
const hours = document.getElementById("hours");
const cells = [...document.querySelectorAll("#week i")]; // 7 days x 24 hours, in order
hours.hidden = false;
hours.addEventListener("change", () => {
  const open = Number(hours.open.value), close = Number(hours.close.value), days = Number(hours.days.value);
  cells.forEach((cell, index) => {
    const day = Math.floor(index / 24), hour = index % 24;
    cell.classList.toggle("on", day < days && hour >= open && hour < close);
  });
  const staffed = days * (close - open);
  document.getElementById("staffed").textContent = staffed;
  document.getElementById("covered").textContent = 168 - staffed;
});

// --- Chatbot demo ---
const log = document.getElementById("chat-log");
const form = document.getElementById("chat-form");
const input = document.getElementById("chat-input");
document.getElementById("chat-tools").hidden = false;

function addLine(kind, text) {
  const line = document.createElement("p");
  line.className = kind;
  line.textContent = text; // textContent, so nothing typed here can run as HTML
  log.append(line);
  log.scrollTop = log.scrollHeight;
}

async function ask(question) {
  addLine("you", question);
  try {
    const response = await fetch("/api/demo-chat?q=" + encodeURIComponent(question));
    if (!response.ok) throw new Error(response.status);
    addLine("bot", (await response.json()).answer);
  } catch {
    addLine("bot", "The demo isn't responding. Send the form below and a person will reply.");
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const question = input.value.trim();
  if (question) ask(question);
  input.value = "";
});
document.querySelectorAll(".prompts button").forEach((button) => {
  button.addEventListener("click", () => ask(button.textContent));
});
