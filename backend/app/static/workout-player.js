/**
 * Workout Player Module
 * Interactive workout player with timers, block progression, RPE prompts,
 * pace calculator, and real session logging.
 */

/**
 * Offline DB utilities for queuing sessions when offline.
 */
const OfflineDB = (() => {
  function open() {
    return new Promise((resolve, reject) => {
      const req = indexedDB.open("upa-offline", 1);
      req.onupgradeneeded = () => {
        const db = req.result;
        if (!db.objectStoreNames.contains("pendingSessions")) {
          db.createObjectStore("pendingSessions", { keyPath: "id", autoIncrement: true });
        }
        if (!db.objectStoreNames.contains("cachedWorkouts")) {
          db.createObjectStore("cachedWorkouts", { keyPath: "id" });
        }
      };
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error);
    });
  }

  async function queueSession(sessionData) {
    const db = await open();
    const tx = db.transaction("pendingSessions", "readwrite");
    tx.objectStore("pendingSessions").add({ data: sessionData, timestamp: Date.now() });
    await new Promise((res, rej) => { tx.oncomplete = res; tx.onerror = rej; });
    if ("serviceWorker" in navigator && "sync" in window.SyncManager.prototype) {
      const reg = await navigator.serviceWorker.ready;
      await reg.sync.register("sync-sessions");
    }
  }

  async function cacheWorkout(workout) {
    const db = await open();
    const tx = db.transaction("cachedWorkouts", "readwrite");
    tx.objectStore("cachedWorkouts").put({ id: "today", ...workout, cachedAt: Date.now() });
    await new Promise((res, rej) => { tx.oncomplete = res; tx.onerror = rej; });
  }

  async function getCachedWorkout() {
    const db = await open();
    const tx = db.transaction("cachedWorkouts", "readonly");
    return new Promise((resolve) => {
      const req = tx.objectStore("cachedWorkouts").get("today");
      req.onsuccess = () => resolve(req.result || null);
      req.onerror = () => resolve(null);
    });
  }

  return { queueSession, cacheWorkout, getCachedWorkout };
})();

const WorkoutPlayer = (() => {
  let currentWorkout = null;
  let currentBlockIndex = 0;
  let timerInterval = null;
  let timerSeconds = 0;
  let timerRunning = false;
  let timerDirection = "up"; // "up" or "down"
  let blockResults = [];
  let workoutStartTime = null;
  let painFlag = false;

  function formatTime(seconds) {
    const m = Math.floor(seconds / 60);
    const s = seconds % 60;
    return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
  }

  function formatPace(secondsPerKm) {
    const m = Math.floor(secondsPerKm / 60);
    const s = Math.round(secondsPerKm % 60);
    return `${m}:${String(s).padStart(2, "0")}/km`;
  }

  function startWorkout(workout) {
    currentWorkout = workout;
    currentBlockIndex = 0;
    blockResults = [];
    workoutStartTime = Date.now();
    painFlag = false;
    renderCurrentBlock();
  }

  function renderCurrentBlock() {
    const root = document.getElementById("workout-player");
    if (!root) return;

    if (currentBlockIndex >= currentWorkout.blocks.length) {
      renderPostWorkout();
      return;
    }

    const block = currentWorkout.blocks[currentBlockIndex];
    const totalBlocks = currentWorkout.blocks.length;
    const progress = ((currentBlockIndex) / totalBlocks) * 100;

    root.innerHTML = `
      <div class="card workout-active">
        <div class="workout-progress-bar">
          <div class="workout-progress-fill" style="width:${progress}%"></div>
        </div>
        <p class="subtle">${currentWorkout.title} · Block ${currentBlockIndex + 1}/${totalBlocks}</p>
        <h2 class="mission-title">${block.name}</h2>
        <span class="workout-badge badge-${block.category}">${block.category.toUpperCase()}</span>
        <p>${block.description}</p>
        <div class="timer-display" id="timer-display">${formatTime(0)}</div>
        <div class="timer-controls">
          <button class="btn btn-sm" id="timer-start">${block.category === "main" ? "Start Timer" : "Start"}</button>
          <button class="btn btn-sm btn-outline" id="timer-reset">Reset</button>
        </div>
        ${block.duration_minutes > 0 ? `
          <p class="small">Target: ${block.duration_minutes} min</p>
          <button class="btn btn-sm btn-outline" id="timer-countdown">Countdown ${block.duration_minutes}:00</button>
        ` : ""}
        <div class="pace-calc" id="pace-section" style="display:none">
          <h4>Pace Calculator</h4>
          <div class="grid">
            <label>Distance (m) <input type="number" id="pace-distance" value="800" /></label>
            <label>Time (sec) <input type="number" id="pace-time" value="0" /></label>
          </div>
          <p id="pace-result" class="small"></p>
        </div>
        ${block.category === "main" ? `<button class="btn btn-sm btn-outline" id="show-pace" style="margin-top:8px">Pace Calculator</button>` : ""}
        <hr style="border-color:#25402a;margin:12px 0"/>
        <button class="btn" id="complete-block">Complete Block</button>
      </div>
    `;

    stopTimer();

    document.getElementById("timer-start").onclick = () => {
      if (timerRunning) {
        pauseTimer();
        document.getElementById("timer-start").textContent = "Resume";
      } else {
        startTimer(timerDirection);
        document.getElementById("timer-start").textContent = "Pause";
      }
    };

    document.getElementById("timer-reset").onclick = () => {
      stopTimer();
      timerSeconds = 0;
      document.getElementById("timer-display").textContent = formatTime(0);
      document.getElementById("timer-start").textContent = "Start";
    };

    const countdownBtn = document.getElementById("timer-countdown");
    if (countdownBtn) {
      countdownBtn.onclick = () => {
        stopTimer();
        timerSeconds = block.duration_minutes * 60;
        timerDirection = "down";
        document.getElementById("timer-display").textContent = formatTime(timerSeconds);
        document.getElementById("timer-start").textContent = "Start Countdown";
      };
    }

    const showPace = document.getElementById("show-pace");
    if (showPace) {
      showPace.onclick = () => {
        const section = document.getElementById("pace-section");
        section.style.display = section.style.display === "none" ? "block" : "none";
      };
    }

    const distInput = document.getElementById("pace-distance");
    const timeInput = document.getElementById("pace-time");
    if (distInput && timeInput) {
      const calcPace = () => {
        const dist = Number(distInput.value);
        const time = Number(timeInput.value) || timerSeconds;
        if (dist > 0 && time > 0) {
          const pacePerKm = (time / dist) * 1000;
          document.getElementById("pace-result").textContent = `Pace: ${formatPace(pacePerKm)}`;
        }
      };
      distInput.oninput = calcPace;
      timeInput.oninput = calcPace;
    }

    document.getElementById("complete-block").onclick = () => {
      stopTimer();
      blockResults.push({
        block_name: block.name,
        category: block.category,
        duration_seconds: timerDirection === "down"
          ? (block.duration_minutes * 60) - timerSeconds
          : timerSeconds,
        target_duration_minutes: block.duration_minutes,
      });
      timerSeconds = 0;
      timerDirection = "up";
      currentBlockIndex++;
      renderCurrentBlock();
    };
  }

  function renderPostWorkout() {
    const root = document.getElementById("workout-player");
    const totalDuration = Math.round((Date.now() - workoutStartTime) / 60000);

    root.innerHTML = `
      <div class="card">
        <h2>Workout Complete</h2>
        <p class="subtle">${currentWorkout.title}</p>
        <p><strong>Total Time:</strong> ${totalDuration} min</p>
        <div class="card" style="margin:8px 0">
          <h4>Block Summary</h4>
          ${blockResults.map(b => `
            <p class="small">${b.block_name}: ${formatTime(b.duration_seconds)} (target: ${b.target_duration_minutes}min)</p>
          `).join("")}
        </div>
        <h3>Rate Your Effort</h3>
        <div class="rpe-selector" id="rpe-selector">
          ${[1,2,3,4,5,6,7,8,9,10].map(n => `
            <button class="rpe-btn" data-rpe="${n}">${n}</button>
          `).join("")}
        </div>
        <p id="rpe-label" class="small">Select RPE (1=very easy, 10=maximal)</p>
        <label class="check" style="margin-top:10px">
          <input type="checkbox" id="pain-checkbox" ${painFlag ? "checked" : ""} />
          Pain or injury during workout
        </label>
        <textarea id="workout-notes" placeholder="Notes (optional)..." rows="3"
          style="width:100%;padding:10px;border-radius:12px;border:1px solid #25402a;background:#081108;color:var(--text);margin-top:8px;resize:vertical"></textarea>
        <button class="btn" id="log-workout" disabled>Log Workout</button>
      </div>
    `;

    let selectedRpe = 0;

    document.querySelectorAll(".rpe-btn").forEach(btn => {
      btn.onclick = () => {
        selectedRpe = Number(btn.dataset.rpe);
        document.querySelectorAll(".rpe-btn").forEach(b => b.classList.remove("rpe-active"));
        btn.classList.add("rpe-active");
        const labels = ["", "Very easy", "Easy", "Light", "Moderate", "Somewhat hard", "Hard", "Very hard", "Very very hard", "Near maximal", "Maximal"];
        document.getElementById("rpe-label").textContent = `RPE ${selectedRpe}: ${labels[selectedRpe]}`;
        document.getElementById("log-workout").disabled = false;
      };
    });

    document.getElementById("pain-checkbox").onchange = (e) => {
      painFlag = e.target.checked;
    };

    document.getElementById("log-workout").onclick = async () => {
      const notes = document.getElementById("workout-notes").value || "";
      const sessionData = {
        user_id: window._upaUserId,
        workout_type: currentWorkout.title,
        duration_minutes: Math.max(5, totalDuration),
        rpe: selectedRpe,
        pain_flag: painFlag,
        notes: notes,
      };
      try {
        const res = await fetch("/api/v1/session", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(sessionData),
        });
        if (!res.ok) throw new Error("Failed to log session");
        root.innerHTML = `
          <div class="card" style="text-align:center">
            <h2>Session Logged</h2>
            <p class="subtle">Great work. Recovery starts now.</p>
            <button class="btn" id="back-to-command">Back to Command Center</button>
          </div>
        `;
        document.getElementById("back-to-command").onclick = () => {
          showTab("command-center");
        };
      } catch (err) {
        try {
          await OfflineDB.queueSession(sessionData);
          root.innerHTML = `
            <div class="card" style="text-align:center">
              <h2>Session Saved Offline</h2>
              <p class="subtle">Will sync when back online.</p>
              <button class="btn" id="back-to-command">Back to Command Center</button>
            </div>
          `;
          document.getElementById("back-to-command").onclick = () => { showTab("command-center"); };
          return;
        } catch {
          alert("Failed to log workout: " + err.message);
        }
      }
    };
  }

  function startTimer(direction) {
    timerRunning = true;
    timerDirection = direction;
    timerInterval = setInterval(() => {
      if (direction === "up") {
        timerSeconds++;
      } else {
        timerSeconds--;
        if (timerSeconds <= 0) {
          timerSeconds = 0;
          stopTimer();
          const display = document.getElementById("timer-display");
          if (display) display.classList.add("timer-done");
        }
      }
      const display = document.getElementById("timer-display");
      if (display) display.textContent = formatTime(timerSeconds);
    }, 1000);
  }

  function pauseTimer() {
    timerRunning = false;
    if (timerInterval) clearInterval(timerInterval);
    timerInterval = null;
  }

  function stopTimer() {
    pauseTimer();
  }

  return { startWorkout };
})();
