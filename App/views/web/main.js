let bridge = null;

function initializeNavigation() {
  document.querySelectorAll("[data-view]").forEach((button) => {
    button.addEventListener("click", (event) => {
      event.preventDefault();
      setView(button.dataset.view);
    });
  });

  document.getElementById("settings-button")?.addEventListener("click", (event) => {
    event.preventDefault();
    setView("advanced");
  });
}

initializeNavigation();

function setView(name) {
  if (!["watch", "session", "advanced"].includes(name)) {
    return;
  }
  document.querySelectorAll(".view").forEach((view) => {
    view.classList.toggle("active", view.id === `${name}-view`);
  });
  document.querySelectorAll(".nav-button").forEach((button) => {
    button.classList.toggle("active", button.dataset.view === name);
  });

  const width = name === "watch" ? 400 : 560;
  const height = name === "watch" ? 520 : 620;
  try {
    if (bridge) {
      bridge.resize(width, height);
    } else {
      window.resizeTo(width, height);
    }
  } catch (_) {}
}

function setStatus(status) {
  const statusElement = document.getElementById("status");
  statusElement.querySelector("b").textContent = status;
  statusElement.classList.toggle("listening", status === "Listening");

  const button = document.getElementById("start-button");
  const listening = status === "Listening";
  button.classList.toggle("listening", listening);
  button.querySelector(".action-icon").textContent = listening ? "■" : "▶";
  button.querySelector("span:last-child").textContent =
    listening ? "Stop listening" : "Start listening";
  button.dataset.listening = String(listening);
}

function populateSnapshot(snapshot) {
  const language = document.getElementById("language");
  language.innerHTML = snapshot.languages
    .map((item) => `<option value="${item.code}" ${item.code === snapshot.language ? "selected" : ""}>${item.name}</option>`)
    .join("");

  const model = document.getElementById("model");
  model.innerHTML = snapshot.models
    .map((item) => `<option value="${item.name}" ${item.name === snapshot.model ? "selected" : ""}>${item.name} — ${item.description}</option>`)
    .join("");

  const device = document.getElementById("device");
  device.innerHTML = snapshot.devices.length
    ? snapshot.devices.map((item) => `<option value="${item.id}" ${item.id === snapshot.device ? "selected" : ""}>${item.name}</option>`).join("")
    : '<option value="">No loopback device found</option>';

  document.getElementById("english-toggle").checked = snapshot.english;
  document.getElementById("gpu-toggle").checked = snapshot.gpu;
  document.getElementById("wav-toggle").checked = snapshot.save_wav;
  setStatus(snapshot.status);
}

function bindWebBridge(channel) {
  bridge = channel.objects.bridge;

  bridge.status_changed.connect(setStatus);
  bridge.snapshot_changed.connect((payload) => {
    populateSnapshot(JSON.parse(payload));
  });
  bridge.captions_changed.connect((text) => {
    document.getElementById("source-caption").textContent = text || "Listening...";
  });
  bridge.translation_changed.connect((text) => {
    document.getElementById("translated-caption").textContent = text;
  });
  bridge.transcript_changed.connect((text) => {
    document.getElementById("transcript").textContent = text || "Nothing captured yet.";
  });

  const snapshotResult = bridge.snapshot();
  if (snapshotResult && typeof snapshotResult.then === "function") {
    snapshotResult
      .then((snapshot) => populateSnapshot(JSON.parse(snapshot)))
      .catch((error) => console.error("Could not load application snapshot", error));
  } else {
    populateSnapshot(JSON.parse(snapshotResult));
  }

  document.getElementById("start-button").addEventListener("click", () => {
    if (document.getElementById("start-button").dataset.listening === "true") {
      bridge.stop();
    } else {
      bridge.start();
    }
  });

  document.getElementById("clear-button").addEventListener("click", () => bridge.clear());
  document.getElementById("load-button").addEventListener("click", () => bridge.load());
  document.getElementById("unload-button").addEventListener("click", () => bridge.unload());

  document.getElementById("language").addEventListener("change", (event) => {
    bridge.update_setting(JSON.stringify({ language: event.target.value }));
  });

  document.getElementById("model").addEventListener("change", (event) => {
    bridge.update_setting(JSON.stringify({ model: event.target.value }));
  });

  document.getElementById("device").addEventListener("change", (event) => {
    if (event.target.value) {
      bridge.update_setting(JSON.stringify({ device: Number(event.target.value) }));
    }
  });

  document.getElementById("gpu-toggle").addEventListener("change", (event) => {
    bridge.update_setting(JSON.stringify({ gpu: event.target.checked }));
  });

  document.getElementById("wav-toggle").addEventListener("change", (event) => {
    bridge.update_setting(JSON.stringify({ save_wav: event.target.checked }));
  });

  document.getElementById("english-toggle").addEventListener("change", (event) => {
    bridge.update_setting(JSON.stringify({ translation: event.target.checked }));
  });

}

if (typeof QWebChannel !== "undefined" && window.qt && window.qt.webChannelTransport) {
  try {
    new QWebChannel(qt.webChannelTransport, bindWebBridge);
  } catch (error) {
    console.error("Could not initialize Qt WebChannel", error);
  }
}
