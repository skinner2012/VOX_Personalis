// Recording page of Dataset v2 (S3-M1 T5).
//
// Flow: "Start session" opens the microphone with echo cancellation, noise suppression and
// automatic gain control off, builds ONE AudioContext for the whole session, and tells the
// server what the browser really gave it. Then, one prompt at a time: Record, Stop, the server's
// check result, and a decision (Keep, Re-record or Skip as the check allows). Every state and
// result is written as text on the page; nothing is signalled by sound.
"use strict";

const $ = (id) => document.getElementById(id);

const state = {
  ctx: null, // the AudioContext, created once per session, never per take
  stream: null, // the microphone stream
  source: null, // MediaStreamAudioSourceNode
  worklet: null, // AudioWorkletNode running capture-processor
  sampleRate: 0, // the rate the context actually runs at
  recording: false, // true only between the Record press and the Stop press
  blocks: [], // Float32Array blocks received while recording
  t0: 0, // performance.now() at the Record press
  timerId: null,
  maxDurationS: null, // the session's longest take, from the server; shown beside the timer
  prompt: null, // the prompt being recorded
  take: null, // the number of the take awaiting a decision
  busy: false, // a request is in flight: ignore further clicks
};

const REASON_TEXT = {
  clipped: "The take is clipped (too loud). Re-record, speaking a little softer or farther away.",
  too_quiet: "The take is too quiet. Re-record, a little louder or closer to the microphone.",
  too_short: "The take is too short.",
  // {limit} is replaced by the session's max_duration_s when the message is shown.
  too_long:
    "The take is over {limit} s, the longest a take can be. Re-record a little faster, with " +
    "less silence before and after, or Skip.",
  dropped_audio:
    "Audio was lost between the microphone and the server (the audio does not match the time " +
    "you recorded).",
  duration_short_for_words: "Warning: the take is short for the number of words in the prompt.",
  duration_long_for_words: "Warning: the take is long for the number of words in the prompt.",
};

function setStatus(text, recording = false) {
  const el = $("status");
  el.textContent = text;
  el.className = recording ? "recording" : "";
}

function show(id, visible) {
  $(id).hidden = !visible;
}

// POST that always reports a failure as text; returns the parsed JSON or throws an Error whose
// message is shown on the page.
async function post(url, body, isJson = true) {
  let response;
  try {
    response = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": isJson ? "application/json" : "application/octet-stream" },
      body: isJson ? JSON.stringify(body) : body,
    });
  } catch (e) {
    throw new Error("The server could not be reached (" + e.message + "). Reload the page to resume.");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
    const err = new Error("The server refused (" + response.status + "): " + detail);
    err.status = response.status;
    throw err;
  }
  return data;
}

// Release everything a failed or finished start created. Without this a second Start would run a
// second AudioContext next to the first, and every take would show a gap of the lost seconds.
async function teardown() {
  state.recording = false;
  clearInterval(state.timerId);
  $("timer").textContent = "";
  try {
    if (state.worklet) state.worklet.disconnect();
    if (state.source) state.source.disconnect();
  } catch (e) {
    // already disconnected
  }
  if (state.stream) state.stream.getTracks().forEach((t) => t.stop());
  if (state.ctx) {
    try {
      await state.ctx.close();
    } catch (e) {
      // already closed
    }
  }
  state.ctx = state.stream = state.source = state.worklet = null;
  state.sampleRate = 0;
}

// The same rules the server enforces (it checks again): raw audio from the built-in microphone.
const MIC_LABEL_MATCH = "macbook pro microphone";
function settingsProblems(settings) {
  const problems = [];
  for (const f of ["echoCancellation", "noiseSuppression", "autoGainControl"]) {
    if (settings[f] !== false) problems.push(f + " is " + settings[f] + ", it must be false");
  }
  if (settings.channelCount !== 1) {
    problems.push("channelCount is " + settings.channelCount + ", it must be 1");
  }
  if (!String(settings.label || "").toLowerCase().includes(MIC_LABEL_MATCH)) {
    problems.push('the input is "' + settings.label + '", it must be the MacBook Pro Microphone');
  }
  return problems;
}

async function startSession() {
  if (state.busy) return;
  state.busy = true;
  $("start-btn").disabled = true;
  try {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      throw new Error(
        "This page has no microphone access. Open it at http://localhost (through ssh -L)."
      );
    }
    setStatus("Asking for the microphone...");
    state.stream = await navigator.mediaDevices.getUserMedia({
      audio: {
        echoCancellation: false,
        noiseSuppression: false,
        autoGainControl: false,
        channelCount: 1,
      },
    });
    const track = state.stream.getAudioTracks()[0];
    // The label is only readable after permission; the server stores it with the settings.
    const settings = Object.assign({}, track.getSettings(), { label: track.label });

    // The context runs at the track's reported rate, so the stream is never resampled; the
    // server writes that rate into the WAV. Read back from the context, not assumed.
    const options = { latencyHint: "interactive" };
    if (typeof settings.sampleRate === "number") options.sampleRate = settings.sampleRate;
    state.ctx = new AudioContext(options);
    state.sampleRate = state.ctx.sampleRate;
    showSettings(settings);
    const problems = settingsProblems(settings);
    if (typeof settings.sampleRate === "number" && state.sampleRate !== settings.sampleRate) {
      problems.push(
        "the AudioContext runs at " + state.sampleRate + " Hz but the microphone reports " +
          settings.sampleRate + " Hz"
      );
    }
    if (problems.length) throw new Error("Session not started: " + problems.join("; ") + ".");

    await state.ctx.audioWorklet.addModule("/static/recorder-worklet.js");
    state.source = state.ctx.createMediaStreamSource(state.stream);
    state.worklet = new AudioWorkletNode(state.ctx, "capture-processor", {
      numberOfInputs: 1,
      numberOfOutputs: 1,
      channelCount: 1,
      channelCountMode: "explicit",
    });
    state.worklet.port.onmessage = (event) => {
      // Only blocks that arrive between the Record press and the Stop press belong to a take.
      if (state.recording) state.blocks.push(event.data);
    };
    // The worklet is only pulled by the engine if it reaches the destination; a gain of 0
    // keeps the microphone from being played back.
    const mute = state.ctx.createGain();
    mute.gain.value = 0;
    state.source.connect(state.worklet);
    state.worklet.connect(mute);
    mute.connect(state.ctx.destination);
    await state.ctx.resume();

    setStatus("Starting the session on the server...");
    const reply = await post("/session/start", {
      track_settings: settings,
      sample_rate: state.sampleRate,
    });
    const how = reply.resumed
      ? "Session " + reply.session_id + " resumed" +
        (reply.interrupted_takes
          ? "; " + reply.interrupted_takes + " unfinished take(s) will be recorded again."
          : ".")
      : "Session " + reply.session_id + " started.";
    show("start-btn", false);
    show("end-box", true);
    handleProgress(reply, how);
  } catch (e) {
    await teardown();
    setStatus(e.message);
    $("start-btn").disabled = false;
  } finally {
    state.busy = false;
  }
}

function showSettings(settings) {
  const flags = ["echoCancellation", "noiseSuppression", "autoGainControl"];
  const lines = [
    "Input: " + settings.label,
    "Sample rate: " + state.sampleRate + " Hz",
    "Channels: " + settings.channelCount,
    ...flags.map((f) => f + ": " + settings[f]),
  ];
  $("settings").textContent = lines.join(" | ");
  // The browser may ignore a constraint; the recording would then not be raw audio.
  const wrong = flags.filter((f) => settings[f] !== false);
  $("settings-warning").textContent = wrong.length
    ? "WARNING: the browser did not switch off: " + wrong.join(", ") +
      ". These takes would not be raw microphone audio."
    : "";
  show("settings-box", true);
}

// Show the prompt that the server says is next, or finish when none is left.
function handleProgress(reply, note) {
  show("result", false);
  state.take = null;
  state.prompt = reply.next_prompt;
  if (reply.max_duration_s != null) state.maxDurationS = reply.max_duration_s;
  if (reply.done || !reply.next_prompt) {
    show("prompt-box", false);
    endSession("All prompts are decided. ");
    return;
  }
  const p = reply.next_prompt;
  show("prompt-box", true);
  $("prompt-meta").textContent =
    "Prompt " + p.order + " of " + reply.total + " | kept " + reply.kept +
    " | skipped " + reply.skipped;
  $("prompt-text").textContent = p.text;
  show("record-btn", true);
  $("record-btn").disabled = false;
  show("stop-btn", false);
  setStatus((note ? note + " " : "") + "Ready. Press Record, then read the prompt.");
}

function startRecording() {
  if (state.busy || state.recording || !state.ctx) return;
  state.blocks = [];
  state.recording = true;
  state.t0 = performance.now(); // elapsed_ms starts at the Record press
  show("record-btn", false);
  show("stop-btn", true);
  $("stop-btn").disabled = false;
  setStatus("RECORDING - read the prompt, then press Stop.", true);
  state.timerId = setInterval(() => {
    $("timer").textContent =
      "Recording: " + ((performance.now() - state.t0) / 1000).toFixed(1) + " s" +
      (state.maxDurationS != null ? " (limit " + state.maxDurationS + " s)" : "");
  }, 100);
}

async function stopRecording() {
  if (!state.recording) return;
  const elapsedMs = performance.now() - state.t0; // ... and ends at the Stop press
  state.recording = false;
  clearInterval(state.timerId);
  $("timer").textContent = "";
  show("stop-btn", false);
  state.busy = true;
  setStatus("Uploading the take...");
  try {
    const total = state.blocks.reduce((n, b) => n + b.length, 0);
    // Raw little-endian float32, written byte by byte so the byte order never depends on the
    // browser's platform.
    const buffer = new ArrayBuffer(total * 4);
    const view = new DataView(buffer);
    let offset = 0;
    for (const block of state.blocks) {
      for (let i = 0; i < block.length; i++, offset += 4) view.setFloat32(offset, block[i], true);
    }
    state.blocks = [];
    const query = new URLSearchParams({
      prompt_id: state.prompt.prompt_id,
      sample_rate: String(state.sampleRate),
      elapsed_ms: String(elapsedMs),
    });
    const reply = await post("/take?" + query.toString(), buffer, false);
    state.take = reply.take;
    showResult(reply.check);
  } catch (e) {
    if (e.status === 409 && e.message.includes("previous take")) {
      // The reply to an earlier upload was lost, so the server still holds that take.
      setStatus(
        e.message + " Reload this page and press Start session: the unfinished take is marked " +
          "interrupted and you continue with the same prompt."
      );
    } else {
      setStatus(e.message + " The take was not stored. Press Record to try again.");
      show("record-btn", true);
    }
  } finally {
    state.busy = false;
  }
}

function showResult(check) {
  const verdictText = {
    pass: "PASS: the take passed every check.",
    warn: "WARNING: the take can be kept, but check the note below.",
    fail: "FAIL: this take cannot be kept.",
  }[check.check];
  $("result").className = "box " + check.check;
  $("verdict").textContent = verdictText;
  $("reasons").replaceChildren(
    ...check.reasons.map((r) => {
      const p = document.createElement("p");
      // Every progress reply carries max_duration_s, so it is set before the first take.
      p.textContent = (REASON_TEXT[r] || r).replace("{limit}", String(state.maxDurationS));
      return p;
    })
  );
  const numbers = [
    ["Duration", check.duration_s.toFixed(2) + " s"],
    ["Elapsed", (check.elapsed_ms / 1000).toFixed(2) + " s"],
    ["Audio lost (gap)", check.gap_ms === null ? "not checked" : check.gap_ms.toFixed(0) + " ms"],
    ["Peak", check.peak.toFixed(3)],
    ["Level (RMS)", check.rms_dbfs.toFixed(1) + " dBFS"],
  ];
  const dl = $("numbers");
  dl.replaceChildren();
  for (const [name, value] of numbers) {
    const dt = document.createElement("dt");
    dt.textContent = name;
    const dd = document.createElement("dd");
    dd.textContent = value;
    dl.append(dt, dd);
  }
  // pass and warn: Keep or Re-record. fail: Re-record or Skip only.
  $("keep-btn").hidden = check.check === "fail";
  $("skip-btn").hidden = check.check !== "fail";
  show("result", true);
  setStatus(
    "Take " + state.take + " of this prompt is recorded. Choose what to do with it. " +
      "(The audio is stored only if you press Keep.)"
  );
}

async function decide(decision) {
  if (state.busy || state.take === null) return;
  state.busy = true;
  try {
    const reply = await post("/decision", {
      prompt_id: state.prompt.prompt_id,
      take: state.take,
      decision: decision,
    });
    const note = {
      keep: "Kept.",
      rerecord: "Take discarded. Record the same prompt again.",
      skip: "Skipped.",
    }[decision];
    handleProgress(reply, note);
  } catch (e) {
    setStatus(e.message);
  } finally {
    state.busy = false;
  }
}

async function endSession(prefix = "") {
  if (state.busy && !prefix) return;
  state.busy = true;
  try {
    const reply = await post("/session/end", {});
    const s = reply.summary;
    show("prompt-box", false);
    show("result", false);
    show("end-box", false);
    await teardown();
    setStatus(
      prefix + "Session " + s.session_id + " ended. Kept " + s.kept + " of " + s.prompts_planned +
        " (" + s.kept_with_warning + " with a warning), skipped " + s.skipped +
        ", not reached " + s.not_reached + ". You can close this page."
    );
  } catch (e) {
    setStatus(prefix + e.message);
  } finally {
    state.busy = false;
  }
}

$("start-btn").addEventListener("click", startSession);
$("record-btn").addEventListener("click", startRecording);
$("stop-btn").addEventListener("click", stopRecording);
$("keep-btn").addEventListener("click", () => decide("keep"));
$("rerecord-btn").addEventListener("click", () => decide("rerecord"));
$("skip-btn").addEventListener("click", () => decide("skip"));
// Stop a recording in progress without uploading it: no more blocks, no timer.
function cancelRecording() {
  state.recording = false;
  state.blocks = [];
  clearInterval(state.timerId);
  $("timer").textContent = "";
  show("stop-btn", false);
}

$("end-btn").addEventListener("click", () => {
  if (!confirm("End the session now? Prompts not kept go back to the pool.")) return;
  cancelRecording();
  endSession();
});
