const PREFS_KEY = "erazzle_setup_prefs";
const LANGUAGE = "en";
const TOPIC_MIN_LENGTH = 3;
const TOPIC_MAX_LENGTH = 120;
const TOPIC_DEBOUNCE_MS = 250;

function normalizeTopic(rawTopic) {
  if (typeof rawTopic !== "string") {
    return null;
  }
  const cleaned = rawTopic.trim().replace(/\s+/g, " ");
  return cleaned.length > 0 ? cleaned : null;
}

function readPreferences() {
  try {
    const raw = window.localStorage.getItem(PREFS_KEY);
    if (!raw) {
      return null;
    }
    const parsed = JSON.parse(raw);
    return parsed && typeof parsed === "object" ? parsed : null;
  } catch {
    return null;
  }
}

function writePreferences(prefs) {
  try {
    window.localStorage.setItem(PREFS_KEY, JSON.stringify(prefs));
  } catch {
    // Ignore storage errors (private mode, quota, disabled storage).
  }
}

function getCheckedValue(form, name) {
  const checked = form.querySelector(`input[name="${name}"]:checked`);
  return checked ? checked.value : "";
}

function selectRadioValue(form, name, value) {
  if (value === null || value === undefined) {
    return false;
  }
  const target = String(value);
  const radios = form.querySelectorAll(`input[name="${name}"]`);
  for (const radio of radios) {
    if (radio.value === target) {
      radio.checked = true;
      return true;
    }
  }
  return false;
}

function formatAvailabilityMessage(count) {
  if (count === 0) {
    return "0 saved questions match these settings yet.";
  }
  if (count === 1) {
    return "1 saved question matches these settings.";
  }
  return `${count} saved questions match these settings.`;
}

function initSetupForm() {
  const form = document.getElementById("setup-form");
  if (!form) {
    return;
  }

  const topicInput = document.getElementById("topic-input");
  const topicDetails = topicInput ? topicInput.closest("details") : null;
  const availabilityStatus = document.getElementById("availability-status");
  const setupFeedback = document.getElementById("setup-feedback");
  const startGameBtn = document.getElementById("start-game-btn");
  const defaultButtonText = startGameBtn ? startGameBtn.textContent : "Start Game";

  let availabilityTimer = null;
  let availabilityController = null;
  let availabilityRequestId = 0;
  let isSubmitting = false;

  function showFeedback(message) {
    if (!setupFeedback) {
      return;
    }
    setupFeedback.textContent = message;
    setupFeedback.hidden = false;
  }

  function clearFeedback() {
    if (!setupFeedback) {
      return;
    }
    setupFeedback.textContent = "";
    setupFeedback.hidden = true;
  }

  function setAvailabilityText(message) {
    if (availabilityStatus) {
      availabilityStatus.textContent = message;
    }
  }

  function getCurrentSettings() {
    const roundCountRaw = getCheckedValue(form, "round_count");
    const roundCount = Number.parseInt(roundCountRaw, 10);
    return {
      mode: getCheckedValue(form, "mode"),
      category: getCheckedValue(form, "category"),
      difficulty: getCheckedValue(form, "difficulty"),
      round_count: Number.isNaN(roundCount) ? 10 : roundCount,
      topic: normalizeTopic(topicInput ? topicInput.value : ""),
    };
  }

  function saveCurrentPreferences() {
    const settings = getCurrentSettings();
    writePreferences({
      mode: settings.mode,
      category: settings.category,
      difficulty: settings.difficulty,
      round_count: settings.round_count,
      topic: settings.topic ?? "",
    });
  }

  function restorePreferences() {
    const saved = readPreferences();
    if (!saved) {
      return;
    }

    const searchParams = new URLSearchParams(window.location.search);
    if (!searchParams.has("mode") && typeof saved.mode === "string") {
      selectRadioValue(form, "mode", saved.mode);
    }

    if (typeof saved.category === "string") {
      selectRadioValue(form, "category", saved.category);
    }

    if (typeof saved.difficulty === "string") {
      selectRadioValue(form, "difficulty", saved.difficulty);
    }

    if (typeof saved.round_count === "number" || typeof saved.round_count === "string") {
      selectRadioValue(form, "round_count", saved.round_count);
    }

    if (topicInput && typeof saved.topic === "string") {
      const normalized = normalizeTopic(saved.topic);
      if (normalized) {
        topicInput.value = normalized;
        if (topicDetails) {
          topicDetails.open = true;
        }
      }
    }
  }

  async function refreshAvailability() {
    if (availabilityTimer !== null) {
      window.clearTimeout(availabilityTimer);
      availabilityTimer = null;
    }

    if (availabilityController) {
      availabilityController.abort();
      availabilityController = null;
    }

    const requestId = ++availabilityRequestId;
    const settings = getCurrentSettings();

    if (settings.topic !== null && settings.topic.length < TOPIC_MIN_LENGTH) {
      setAvailabilityText("Enter at least 3 characters for a custom topic.");
      return;
    }

    if (settings.topic !== null && settings.topic.length > TOPIC_MAX_LENGTH) {
      setAvailabilityText("Custom topic must be 120 characters or fewer.");
      return;
    }

    const params = new URLSearchParams({
      mode: settings.mode,
      category: settings.category,
      difficulty: settings.difficulty,
      language: LANGUAGE,
    });
    if (settings.topic !== null) {
      params.set("topic", settings.topic);
    }

    const controller = new AbortController();
    availabilityController = controller;
    setAvailabilityText("Checking saved questions...");

    try {
      const response = await fetch(`/api/content/availability?${params.toString()}`, {
        method: "GET",
        headers: { Accept: "application/json" },
        signal: controller.signal,
      });

      if (requestId !== availabilityRequestId) {
        return;
      }

      if (!response.ok) {
        setAvailabilityText("Unable to check saved questions right now.");
        return;
      }

      const data = await response.json();
      if (requestId !== availabilityRequestId) {
        return;
      }

      const total = Number(data?.available_total);
      if (Number.isFinite(total) && total >= 0) {
        setAvailabilityText(formatAvailabilityMessage(total));
      } else {
        setAvailabilityText("Unable to check saved questions right now.");
      }
    } catch (error) {
      if (error && error.name === "AbortError") {
        return;
      }
      if (requestId === availabilityRequestId) {
        setAvailabilityText("Unable to check saved questions right now.");
      }
    } finally {
      if (availabilityController === controller) {
        availabilityController = null;
      }
    }
  }

  function scheduleTopicAvailability() {
    if (availabilityTimer !== null) {
      window.clearTimeout(availabilityTimer);
    }
    availabilityTimer = window.setTimeout(() => {
      availabilityTimer = null;
      refreshAvailability();
    }, TOPIC_DEBOUNCE_MS);
  }

  form.addEventListener("change", (event) => {
    clearFeedback();
    saveCurrentPreferences();
    if (event.target === topicInput) {
      return;
    }
    refreshAvailability();
  });

  if (topicInput) {
    topicInput.addEventListener("input", () => {
      clearFeedback();
      saveCurrentPreferences();
      scheduleTopicAvailability();
    });
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (isSubmitting) {
      return;
    }

    clearFeedback();
    const settings = getCurrentSettings();

    if (
      settings.topic !== null &&
      (settings.topic.length < TOPIC_MIN_LENGTH || settings.topic.length > TOPIC_MAX_LENGTH)
    ) {
      showFeedback("Custom topic must be between 3 and 120 characters.");
      if (topicDetails) {
        topicDetails.open = true;
      }
      if (topicInput) {
        topicInput.focus();
      }
      return;
    }

    saveCurrentPreferences();
    isSubmitting = true;
    let redirecting = false;
    if (startGameBtn) {
      startGameBtn.disabled = true;
      startGameBtn.textContent = "Starting...";
    }

    try {
      const response = await fetch("/api/games", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
        },
        body: JSON.stringify({
          mode: settings.mode,
          category: settings.category,
          topic: settings.topic,
          difficulty: settings.difficulty,
          round_count: settings.round_count,
          language: LANGUAGE,
        }),
      });

      let data = null;
      try {
        data = await response.json();
      } catch {
        data = null;
      }

      if (response.ok && data && typeof data.game_id === "string" && data.game_id.length > 0) {
        redirecting = true;
        window.location.assign(`/games/${encodeURIComponent(data.game_id)}`);
        return;
      }

      const errorMessage =
        typeof data?.error?.message === "string" && data.error.message.trim().length > 0
          ? data.error.message
          : "Could not start the game. Please try again.";
      showFeedback(errorMessage);
    } catch {
      showFeedback("Could not reach the server. Please check your connection and try again.");
    } finally {
      if (!redirecting) {
        isSubmitting = false;
        if (startGameBtn) {
          startGameBtn.disabled = false;
          startGameBtn.textContent = defaultButtonText;
        }
      }
    }
  });

  restorePreferences();
  refreshAvailability();
}

initSetupForm();
