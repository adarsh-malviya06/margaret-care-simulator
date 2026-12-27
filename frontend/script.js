const messages = document.querySelector("#messages");
const chatForm = document.querySelector("#chat-form");
const messageInput = document.querySelector("#message-input");
const sendButton = document.querySelector("#send-button");
const micButton = document.querySelector("#mic-button");
const voiceStatus = document.querySelector("#voice-status");
const endButton = document.querySelector("#end-button");
const newButton = document.querySelector("#new-button");
const alertBox = document.querySelector("#alert");
const feedbackPanel = document.querySelector("#feedback-panel");
const feedbackContent = document.querySelector("#feedback-content");
const sessionLabel = document.querySelector("#session-label");
const residentAvatar = document.querySelector(".resident-avatar");

let sessionId = crypto.randomUUID();
let waiting = false;
let paused = false;
let ended = false;
let recording = false;
let speaking = false;
let recognition = null;
let activeUtterance = null;

function updateControls() {
  const locked = waiting || paused || ended;
  messageInput.disabled = locked;
  sendButton.disabled = locked || !messageInput.value.trim();
  micButton.disabled = locked || !recognition || speaking;
  endButton.disabled = waiting || ended;
  newButton.disabled = waiting;
}

function addMessage(role, text) {
  const row = document.createElement("div");
  row.className = `message-row ${role === "student" ? "student-row" : "margaret-row"}`;

  if (role === "margaret") {
    const avatar = document.createElement("div");
    avatar.className = "message-avatar";
    avatar.setAttribute("aria-hidden", "true");
    avatar.textContent = "M";
    row.append(avatar);
  }

  const bubble = document.createElement("p");
  bubble.className = `bubble ${role === "student" ? "student-bubble" : "margaret-bubble"}`;
  bubble.textContent = text;
  row.append(bubble);
  messages.append(row);
  messages.scrollTop = messages.scrollHeight;
}

function showAlert(text, isWarning = false) {
  alertBox.textContent = text;
  alertBox.hidden = !text;
  alertBox.classList.toggle("warning-alert", isWarning);
}

async function readResponse(response) {
  let body;
  try {
    body = await response.json();
  } catch {
    throw new Error("The server returned an unreadable response. Please try again.");
  }
  if (!response.ok) {
    throw new Error(body.detail || "Something went wrong. Please try again.");
  }
  return body;
}

function stopRecognition() {
  if (recognition && recording) {
    recording = false;
    try {
      recognition.stop();
    } catch {
      // The browser may already have stopped listening.
    }
  }
  micButton.classList.remove("recording");
  micButton.setAttribute("aria-label", "Start voice input");
  micButton.title = "Start voice input";
}

function cancelSpeech() {
  if ("speechSynthesis" in window) window.speechSynthesis.cancel();
  activeUtterance = null;
  speaking = false;
  residentAvatar.classList.remove("talking");
}

function finishSpeech(utterance, failed = false) {
  if (activeUtterance !== utterance) return;
  activeUtterance = null;
  speaking = false;
  residentAvatar.classList.remove("talking");
  if (failed) voiceStatus.textContent = "Voice playback is unavailable; you can keep typing.";
  else if (recognition) voiceStatus.textContent = "Voice input ready";
  updateControls();
}

function speakReply(text) {
  if (!("speechSynthesis" in window) || !("SpeechSynthesisUtterance" in window)) return;
  stopRecognition();
  cancelSpeech();
  const utterance = new SpeechSynthesisUtterance(text);
  activeUtterance = utterance;
  utterance.lang = "en-IN";
  utterance.onstart = () => {
    if (activeUtterance !== utterance) return;
    speaking = true;
    residentAvatar.classList.add("talking");
    voiceStatus.textContent = "Margaret is speaking";
    updateControls();
  };
  utterance.onend = () => finishSpeech(utterance);
  utterance.onerror = () => finishSpeech(utterance, true);
  window.speechSynthesis.speak(utterance);
}

async function sendMessage(text = messageInput.value) {
  const content = text.trim();
  if (!content || waiting || paused || ended) return;

  stopRecognition();
  showAlert("");
  waiting = true;
  updateControls();
  try {
    const response = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: sessionId, message: content }),
    });
    const result = await readResponse(response);
    addMessage("student", content);
    addMessage("margaret", result.response);
    messageInput.value = "";

    if (result.escalated) {
      paused = true;
      cancelSpeech();
      showAlert(result.response, true);
      voiceStatus.textContent = "Roleplay paused. Start a new session to continue.";
    } else {
      speakReply(result.response);
    }
  } catch (error) {
    showAlert(error.message || "Could not reach the server. Please try again.");
  } finally {
    waiting = false;
    updateControls();
  }
}

function appendTextList(parent, heading, items) {
  const title = document.createElement("h3");
  title.textContent = heading;
  parent.append(title);
  if (!items.length) {
    const empty = document.createElement("p");
    empty.className = "feedback-suggestion";
    empty.textContent = "None noted.";
    parent.append(empty);
    return;
  }
  const list = document.createElement("ul");
  list.className = "feedback-list";
  for (const item of items) {
    const entry = document.createElement("li");
    entry.textContent = item;
    list.append(entry);
  }
  parent.append(list);
}

function renderFeedback(feedback) {
  feedbackContent.replaceChildren();
  const ratings = document.createElement("dl");
  ratings.className = "feedback-grid";
  for (const key of ["communication", "consent", "dignity", "empathy"]) {
    const item = document.createElement("div");
    item.className = "rating";
    const label = document.createElement("dt");
    label.textContent = key;
    const value = document.createElement("dd");
    value.textContent = feedback[key];
    item.append(label, value);
    ratings.append(item);
  }
  feedbackContent.append(ratings);
  appendTextList(feedbackContent, "Strengths", feedback.strengths || []);
  appendTextList(feedbackContent, "Things to improve", feedback.improvements || []);
  const suggestionHeading = document.createElement("h3");
  suggestionHeading.textContent = "Try next time";
  const suggestion = document.createElement("p");
  suggestion.className = "feedback-suggestion";
  suggestion.textContent = feedback.suggestion;
  feedbackContent.append(suggestionHeading, suggestion);
  feedbackPanel.hidden = false;
  feedbackPanel.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

async function endSession() {
  if (waiting || ended) return;
  stopRecognition();
  cancelSpeech();
  waiting = true;
  updateControls();
  showAlert("");
  try {
    const response = await fetch("/feedback", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: sessionId }),
    });
    renderFeedback(await readResponse(response));
    ended = true;
    paused = true;
    sessionLabel.textContent = "Session ended";
  } catch (error) {
    showAlert(error.message || "Could not load feedback. Please try again.");
  } finally {
    waiting = false;
    updateControls();
  }
}

function newSession() {
  if (waiting) return;
  stopRecognition();
  cancelSpeech();
  sessionId = crypto.randomUUID();
  waiting = false;
  paused = false;
  ended = false;
  speaking = false;
  messages.replaceChildren();
  addMessage("margaret", "Oh, hello. I’m not sure about having a shower just now. The water can feel so cold.");
  messageInput.value = "";
  feedbackContent.replaceChildren();
  feedbackPanel.hidden = true;
  showAlert("");
  sessionLabel.textContent = "Session active";
  voiceStatus.textContent = recognition ? "Voice input ready" : voiceStatus.textContent;
  updateControls();
  messageInput.focus();
}

function setupVoiceInput() {
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!Recognition) {
    micButton.disabled = true;
    voiceStatus.textContent = "Voice input is not supported here; type your message instead.";
    return;
  }

  recognition = new Recognition();
  recognition.lang = "en-IN";
  recognition.interimResults = false;
  recognition.continuous = false;

  recognition.onstart = () => {
    recording = true;
    micButton.classList.add("recording");
    micButton.setAttribute("aria-label", "Stop voice input");
    micButton.title = "Stop voice input";
    voiceStatus.textContent = "Listening… speak now";
    updateControls();
  };
  recognition.onresult = (event) => {
    let transcript = "";
    for (let index = event.resultIndex; index < event.results.length; index += 1) {
      const result = event.results[index];
      if (result.isFinal) transcript += result[0].transcript;
    }
    if (transcript.trim()) {
      messageInput.value = transcript.trim();
      messageInput.dispatchEvent(new Event("input", { bubbles: true }));
      stopRecognition();
      sendMessage(messageInput.value);
    }
  };
  recognition.onerror = (event) => {
    recording = false;
    micButton.classList.remove("recording");
    if (event.error === "not-allowed" || event.error === "service-not-allowed") {
      voiceStatus.textContent = "Microphone permission denied; type your message instead.";
    } else if (event.error === "no-speech") {
      voiceStatus.textContent = "No speech heard. You can try again or type instead.";
    } else {
      voiceStatus.textContent = "Voice input unavailable; type your message instead.";
    }
    updateControls();
  };
  recognition.onend = () => {
    recording = false;
    micButton.classList.remove("recording");
    micButton.setAttribute("aria-label", "Start voice input");
    micButton.title = "Start voice input";
    if (!speaking && !paused && !ended) voiceStatus.textContent = "Voice input ready";
    updateControls();
  };
  updateControls();
}

chatForm.addEventListener("submit", (event) => {
  event.preventDefault();
  sendMessage();
});
messageInput.addEventListener("input", updateControls);
messageInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
    event.preventDefault();
    sendMessage();
  }
});
micButton.addEventListener("click", () => {
  if (!recognition || waiting || paused || ended || speaking) return;
  residentAvatar.classList.remove("talking");
  if (recording) stopRecognition();
  else {
    voiceStatus.textContent = "Starting microphone…";
    try {
      recognition.start();
    } catch {
      voiceStatus.textContent = "Microphone unavailable; type your message instead.";
    }
  }
});
endButton.addEventListener("click", endSession);
newButton.addEventListener("click", newSession);

setupVoiceInput();
updateControls();
