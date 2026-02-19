const api = "/api/v1";
let userId = Number(localStorage.getItem("upa_user_id") || 0);
window._upaUserId = userId;

const tabs = document.querySelectorAll(".panel");
const navBtns = document.querySelectorAll(".bottom-nav button");
navBtns.forEach((btn) => btn.addEventListener("click", () => showTab(btn.dataset.tab)));

function showTab(tabId) {
  tabs.forEach((tab) => {
    const isActive = tab.id === tabId;
    tab.classList.toggle("active", isActive);
    tab.setAttribute("aria-hidden", !isActive);
  });
  navBtns.forEach((btn) => {
    const isActive = btn.dataset.tab === tabId;
    btn.classList.toggle("active", isActive);
    btn.setAttribute("aria-selected", isActive);
  });
  if (tabId === "command-center") renderMission();
  if (tabId === "readiness") renderReadiness();
}

function el(id) { return document.getElementById(id); }

async function apiJson(path, options = {}) {
  const res = await fetch(`${api}${path}`, options);
  let data = {};
  try { data = await res.json(); } catch (_) {}
  if (!res.ok) {
    const message = data.detail || `Request failed (${res.status})`;
    throw new Error(message);
  }
  return data;
}

function renderOnboarding() {
  const root = el("onboarding");
  root.innerHTML = `
    <h1>Tactical Profile</h1>
    <p class="subtle">Fast onboarding + baseline assessment. Safety-first progression.</p>
    <div class="card">
      <label>Nickname <input id="nickname" placeholder="Ari" /></label>
      <div class="grid">
        <label>Age <input id="age" type="number" min="16" max="30" value="17" /></label>
        <label>Track
          <select id="track">
            <option value="matkal">Sayeret Matkal</option>
            <option value="shayetet13">Shayetet 13</option>
            <option value="hovlim">Hovlim</option>
            <option value="yom_sayerot">Yom Sayerot</option>
          </select>
        </label>
      </div>
      <div class="grid">
        <label>3K Run (sec) <input id="run" type="number" value="765" /></label>
        <label>Push-ups <input id="pushups" type="number" value="35" /></label>
        <label>Pull-ups <input id="pullups" type="number" value="6" /></label>
        <label>30m Crawl (sec) <input id="crawl" type="number" value="35" /></label>
      </div>
      <button class="btn" id="init-btn">Initialize Protocol</button>
      <p class="small">Training targets only. Not official IDF cutoff or guarantee.</p>
    </div>`;

  el("init-btn").onclick = async () => {
    try {
      const payload = {
        nickname: el("nickname").value || "Candidate",
        age: Number(el("age").value),
        track_id: el("track").value,
        target_date: new Date(Date.now() + 90 * 86400000).toISOString().split("T")[0],
        constraints: ["none"],
        baseline: {
          run_3k_seconds: Number(el("run").value),
          pushups_max: Number(el("pushups").value),
          pullups_max: Number(el("pullups").value),
          crawl_30m_seconds: Number(el("crawl").value),
        },
      };
      const data = await apiJson("/onboarding", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      userId = data.user_id;
      window._upaUserId = userId;
      localStorage.setItem("upa_user_id", String(userId));
      showTab("command-center");
    } catch (err) {
      alert(`Could not initialize profile: ${err.message}`);
    }
  };
}

async function renderMission() {
  const root = el("command-center");
  if (!userId) {
    root.innerHTML = `<h1>Command Center</h1><p class="subtle">Create your Tactical Profile first.</p>`;
    return;
  }

  try {
    const [mission, checklist] = await Promise.all([
      apiJson(`/mission/${userId}`),
      apiJson(`/checklist/${userId}`),
    ]);

    root.innerHTML = `
      <h1>Command Center</h1>
      <div class="card">
        <p class="subtle">Phase: ${mission.phase} · Day ${mission.day}/90</p>
        <h2 class="mission-title">${mission.title}</h2>
        <p><strong>Status:</strong> ${mission.operational_status}</p>
        <p><strong>Intensity:</strong> ${mission.intensity} · Pace ${mission.target_pace} · Rest ${mission.rest_seconds}s</p>
        ${mission.safety_note ? `<p class="small">⚠️ ${mission.safety_note}</p>` : ""}
        <button class="btn" id="start-workout">Start Workout</button>
      </div>
      <div class="card">
        <h3>Daily Briefing</h3>
        ${["sleep", "hydration", "mobility", "nutrition"].map((item) =>
          `<label class="check"><input type="checkbox" id="${item}" ${checklist[`${item}_done`] ? "checked" : ""} /> ${item[0].toUpperCase() + item.slice(1)}</label>`).join("")}
        <button class="btn" id="save-checklist">Save Checklist</button>
      </div>`;

    el("save-checklist").onclick = async () => {
      try {
        await apiJson("/checklist", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            user_id: userId,
            sleep_done: el("sleep").checked,
            hydration_done: el("hydration").checked,
            mobility_done: el("mobility").checked,
            nutrition_done: el("nutrition").checked,
          }),
        });
        alert("Checklist updated");
      } catch (err) {
        alert(`Checklist update failed: ${err.message}`);
      }
    };

    el("start-workout").onclick = async () => {
      try {
        const weekPlan = await apiJson(`/plan/${userId}/week`);
        const todayIdx = new Date().getDay();
        const dayMap = [6, 0, 1, 2, 3, 4, 5];
        const dayWorkout = weekPlan.days[dayMap[todayIdx]] || weekPlan.days[0];
        WorkoutPlayer.startWorkout({
          title: dayWorkout.title,
          workout_type: dayWorkout.workout_type,
          blocks: dayWorkout.blocks,
        });
        showTab("workout-player");
      } catch (err) {
        alert(`Could not start workout: ${err.message}`);
      }
    };
  } catch (err) {
    root.innerHTML = `<h1>Command Center</h1><p class="subtle">${err.message}</p>`;
  }
}

async function renderReadiness() {
  const root = el("readiness");
  if (!userId) {
    root.innerHTML = `<h1>Operational Readiness</h1><p class="subtle">Complete onboarding first.</p>`;
    return;
  }
  try {
    const readiness = await apiJson(`/readiness/${userId}`);
    root.innerHTML = `
      <h1>Operational Readiness</h1>
      <div class="card">
        <div class="ring" style="--score:${readiness.score}">
          <div class="ring-inner">${readiness.score}%</div>
        </div>
        <p><strong>Top ${readiness.rank_percentile}%</strong> · Weekly delta +${readiness.delta_week}%</p>
        <p class="small">Recommended intensity: ${readiness.recommended_intensity}${readiness.fatigue_flag ? " (fatigue flag active)" : ""}</p>
      </div>
      <div class="grid">
        ${Object.entries(readiness.subscores).map(([k,v]) => `<div class="card"><strong>${k}</strong><br/>${v === null ? "n/a" : `${v}%`}</div>`).join("")}
      </div>`;
  } catch (err) {
    root.innerHTML = `<h1>Operational Readiness</h1><p class="subtle">${err.message}</p>`;
  }
}

renderOnboarding();
showTab(userId ? "command-center" : "onboarding");
