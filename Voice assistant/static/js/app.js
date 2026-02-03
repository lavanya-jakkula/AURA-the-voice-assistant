const micBtn = document.getElementById("mic-btn");
const stopBtn = document.getElementById("stop-btn");
const statusText = document.getElementById("status");
const output = document.getElementById("output");

const SpeechRecognition =
  window.SpeechRecognition || window.webkitSpeechRecognition;

const synth = window.speechSynthesis;
let recognition;
let isListening = false;

// Speak function
function speak(text) {
  synth.cancel(); // stop previous speech
  const utter = new SpeechSynthesisUtterance(text);
  utter.lang = "en-IN";
  synth.speak(utter);
}

// INIT speech recognition
if (SpeechRecognition) {
  recognition = new SpeechRecognition();
  recognition.lang = "en-IN";
  recognition.interimResults = false;
}

// 🎤 START LISTENING
micBtn.onclick = () => {
  if (!recognition || isListening) return;

  recognition.start();
  isListening = true;
  statusText.textContent = "🎧 Listening...";
};

// ⛔ STOP EVERYTHING
stopBtn.onclick = () => {
  if (recognition && isListening) {
    recognition.stop();
  }

  synth.cancel(); // stop speaking
  isListening = false;
  statusText.textContent = "⛔ Stopped";
};

// 🎧 RESULT RECEIVED
if (recognition) {
  recognition.onresult = (event) => {
    const command = event.results[0][0].transcript;
    output.textContent = command;

    // Mood UI
    if (command.includes("tired")) {
      document.body.style.background =
        "linear-gradient(135deg,#1e3c72,#2a5298)";
    }

    if (command.includes("motivate")) {
      document.body.style.background =
        "linear-gradient(135deg,#f7971e,#ffd200)";
    }

    fetch("/process", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ command })
    })
      .then(res => res.json())
      .then(data => {
        speak(data.response);
        statusText.textContent = "✅ Done";
      });
  };

  recognition.onend = () => {
    isListening = false;
  };

  recognition.onerror = () => {
    isListening = false;
    statusText.textContent = "❌ Error";
  };
}
