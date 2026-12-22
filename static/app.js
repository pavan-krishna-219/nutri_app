const API = "/api";
let currentUser = null;
let foodsCache = [];
let calorieChart = null;
let weightChart = null;

const COMPANION_TIPS = [
  "Pair iron-rich greens or dal with lemon or guava.",
  "Ragi + curd gives steady calcium without heavy cost.",
  "Pace water across classes instead of catching up late.",
  "Whole millets keep energy steadier than refined snacks.",
];
let companionTipIdx = 0;

const PAIRING_TIPS = [
  "Tip: Pair iron-rich greens or dal with lemon or guava to boost absorption.",
  "Tip: Ragi + curd gives a strong calcium & protein combo for students.",
  "Tip: Sip water steadily rather than chugging it right after a heavy meal.",
  "Tip: Whole millets (ragi/jowar) keep energy steadier than refined snacks.",
];

function showToast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(window._toastTimer);
  window._toastTimer = setTimeout(() => el.classList.add("hidden"), 2600);
}

function setCompanion(badge, title, sub) {
  const badgeEl = document.getElementById("companion-badge");
  const titleEl = document.getElementById("companion-title");
  const subEl = document.getElementById("companion-sub");
  if (!badgeEl || !titleEl || !subEl) return;
  badgeEl.textContent = badge;
  titleEl.textContent = title;
  subEl.textContent = sub;
}

function cycleCompanionTip() {
  companionTipIdx = (companionTipIdx + 1) % COMPANION_TIPS.length;
  setCompanion("TIP", "Quick Pairing", COMPANION_TIPS[companionTipIdx]);
}

function syncCompanionForTab(tabName) {
  if (tabName === "dashboard") {
    if (!currentUser) {
      setCompanion("GO", "Set Up Your Thali", "Load Demo Data or tap Profile to start.");
      return;
    }
    const kcal = Number(document.getElementById("ring-kcal")?.textContent || 0);
    const pct = currentUser.calorie_target
      ? Math.round((kcal / currentUser.calorie_target) * 100)
      : 0;
    setCompanion(
      `${pct}%`,
      `${currentUser.name}'s Day`,
      `Hydration: ${currentUser.water_glasses}/8 glasses.`
    );
  } else if (tabName === "meals") {
    setCompanion("LOG", "Prep Mode", "Pick an IFCT item to preview its nutrient hit.");
  } else if (tabName === "plans") {
    setCompanion("PLN", "Budget Swaps", "Compare hostel-friendly plates against gaps.");
  } else if (tabName === "progress") {
    setCompanion("7D", "Momentum Check", "Review calories, weight, and reminders.");
  } else if (tabName === "tips") {
    cycleCompanionTip();
  }
}

function switchTab(tabName) {
  document.querySelectorAll(".tab-panel").forEach((p) => p.classList.add("hidden"));
  document.getElementById(`tab-${tabName}`).classList.remove("hidden");

  document.querySelectorAll(".nav-btn").forEach((b) => {
    const active = b.dataset.tab === tabName;
    b.classList.toggle("text-[#1B5E3B]", active);
    b.classList.toggle("font-bold", active);
    b.classList.toggle("text-slate-500", !active);
  });

  if (tabName === "dashboard") loadDashboard();
  if (tabName === "meals") loadMealsTab();
  if (tabName === "plans") loadMealPlans();
  if (tabName === "progress") loadProgressAndReminders();
  if (tabName === "tips") loadTips();

  syncCompanionForTab(tabName);
}

function toggleProfileModal(show) {
  const modal = document.getElementById("profile-modal");
  modal.classList.toggle("hidden", !show);
  if (show && currentUser) {
    document.getElementById("p-name").value = currentUser.name;
    document.getElementById("p-age").value = currentUser.age;
    document.getElementById("p-sex").value = currentUser.sex;
    document.getElementById("p-height").value = currentUser.height_cm;
    document.getElementById("p-weight").value = currentUser.weight_kg;
    document.getElementById("p-activity").value = currentUser.activity_level;
    document.getElementById("p-goal").value = currentUser.goal;
  }
}

async function saveProfile(e) {
  e.preventDefault();
  const payload = {
    name: document.getElementById("p-name").value.trim(),
    age: Number(document.getElementById("p-age").value),
    sex: document.getElementById("p-sex").value,
    height_cm: Number(document.getElementById("p-height").value),
    weight_kg: Number(document.getElementById("p-weight").value),
    activity_level: document.getElementById("p-activity").value,
    goal: document.getElementById("p-goal").value,
  };
  const res = await fetch(`${API}/profile`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) return showToast("Check profile fields and try again.");
  toggleProfileModal(false);
  showToast("Profile & BMI/TDEE updated.");
  await loadDashboard();
}

async function loadDemoData() {
  showToast("Loading 7-day Bengaluru student demo...");
  const res = await fetch(`${API}/demo-seed`, { method: "POST" });
  if (res.ok) {
    showToast("Demo data loaded!");
    await loadDashboard();
    await loadMealPlans();
    await loadProgressAndReminders();
  }
}

function renderCalorieRing(consumed, target) {
  const pct = target > 0 ? Math.min(100, Math.round((consumed / target) * 100)) : 0;
  const ring = document.getElementById("calorie-ring");
  const deg = Math.round((pct / 100) * 360);
  ring.style.background = `conic-gradient(#F28C28 ${deg}deg, #E2EFE8 ${deg}deg)`;
  document.getElementById("ring-kcal").textContent = Math.round(consumed);
  document.getElementById("ring-target").textContent = `of ${Math.round(target)} kcal`;
}

async function loadDashboard() {
  const res = await fetch(`${API}/dashboard`);
  const data = await res.json();

  if (!data.profile_exists) {
    currentUser = null;
    document.getElementById("profile-banner-name").textContent = "No profile yet — tap Edit or Load Demo";
    document.getElementById("bmi-badge").textContent = "BMI: --";
    renderWaterSegments(0);
    renderCalorieRing(0, 2000);
    syncCompanionForTab("dashboard");
    return;
  }

  currentUser = data.user;
  const t = data.totals;
  document.getElementById("profile-banner-name").textContent =
    `${currentUser.name} · ${currentUser.age}y · Goal: ${currentUser.goal}`;
  document.getElementById("bmi-badge").textContent =
    `BMI ${currentUser.bmi} (${currentUser.bmi_category})`;
  document.getElementById("water-count").textContent = `${currentUser.water_glasses} / 8 glasses`;
  renderWaterSegments(currentUser.water_glasses);

  renderCalorieRing(t.energy_kcal, currentUser.calorie_target);
  document.getElementById("macro-carbs").textContent = `${t.carbs_g}g`;
  document.getElementById("macro-protein").textContent = `${t.protein_g}g`;
  document.getElementById("macro-fat").textContent = `${t.fat_g}g`;

  const gapsBox = document.getElementById("gaps-list");
  if (!data.gaps.length) {
    gapsBox.innerHTML = `<p class="text-sm text-[#1B5E3B] font-medium">All tracked micronutrients are on track today.</p>`;
  } else {
    gapsBox.innerHTML = data.gaps
      .map(
        (g) => `
        <div class="p-3 rounded-xl bg-amber-50 border border-amber-200">
          <div class="flex justify-between text-sm font-semibold text-amber-900">
            <span>${g.name} Gap</span>
            <span>${g.actual}/${g.target} ${g.unit} (${g.percent_met}%)</span>
          </div>
          <p class="text-xs text-amber-800 mt-1">${g.suggestion}</p>
        </div>`
      )
      .join("");
  }

  const logsBox = document.getElementById("recent-logs");
  if (!data.logs.length) {
    logsBox.innerHTML = `<p class="text-sm text-slate-500">No meals logged today yet.</p>`;
  } else {
    logsBox.innerHTML = data.logs
      .slice(0, 5)
      .map(
        (l) => `
        <div class="flex items-center justify-between py-2 border-b border-slate-100 last:border-0">
          <div>
            <p class="text-sm font-semibold text-slate-800">${l.food_name}</p>
            <p class="text-xs text-slate-500">${l.meal_type} · ${l.quantity_g}g</p>
          </div>
          <span class="text-sm font-bold text-[#1B5E3B]">${Math.round(l.energy_kcal)} kcal</span>
        </div>`
      )
      .join("");
  }

  syncCompanionForTab("dashboard");
}

function renderWaterSegments(glasses) {
  const container = document.getElementById("water-segments");
  if (!container) return;
  const filled = Math.max(0, Math.min(8, Number(glasses) || 0));
  container.innerHTML = Array.from({ length: 8 }, (_, i) => {
    const active = i < filled;
    return `<span class="h-1.5 rounded-full transition-all duration-300 ${
      active ? "bg-[#1B5E3B] shadow-[0_0_8px_rgba(27,94,59,0.35)]" : "bg-slate-200/90"
    }"></span>`;
  }).join("");
}

async function changeWater(delta) {
  if (!currentUser) return showToast("Create a profile or load demo data first.");
  const res = await fetch(`${API}/water`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user_id: currentUser.user_id, delta }),
  });
  if (res.ok) {
    const out = await res.json();
    currentUser.water_glasses = out.water_glasses;
    document.getElementById("water-count").textContent = `${out.water_glasses} / 8 glasses`;
    renderWaterSegments(out.water_glasses);
    syncCompanionForTab("dashboard");
    showToast(`Water updated: ${out.water_glasses} glasses`);
  }
}

async function loadMealsTab() {
  const res = await fetch(`${API}/foods`);
  foodsCache = await res.json();
  renderFoodSelect(foodsCache);
  await loadDashboard();
  syncCompanionForTab("meals");
}

function filterFoods() {
  const q = document.getElementById("food-search").value.toLowerCase();
  const filtered = foodsCache.filter(
    (f) =>
      f.name.toLowerCase().includes(q) ||
      f.local_name.toLowerCase().includes(q) ||
      f.category.toLowerCase().includes(q)
  );
  renderFoodSelect(filtered);
}

function renderFoodSelect(list) {
  const sel = document.getElementById("food-select");
  sel.innerHTML = list
    .map(
      (f) =>
        `<option value="${f.food_id}">${f.name} (${f.local_name}) — ${f.energy_kcal} kcal/100g · ₹${f.approx_price_inr}</option>`
    )
    .join("");
}

function showPlateStage(foodName, qty, scaled) {
  const stage = document.getElementById("plate-stage");
  if (!stage) return;

  const kcal = Math.round(scaled?.energy_kcal || 0);
  const pro = scaled?.protein_g ?? 0;
  const iron = scaled?.iron_mg ?? 0;
  const calc = scaled?.calcium_mg ?? 0;
  const tip = PAIRING_TIPS[Math.floor(Math.random() * PAIRING_TIPS.length)];

  document.getElementById("plate-kcal").textContent = `+${kcal}`;
  document.getElementById("plate-title").textContent = `${foodName} (${qty}g) plated!`;
  document.getElementById("plate-macros").textContent =
    `+${pro}g Protein · +${iron}mg Iron · +${calc}mg Calcium`;
  document.getElementById("plate-tip").textContent = tip;

  setCompanion("+KCAL", `${foodName} plated`, `+${kcal} kcal · ${tip.replace(/^Tip:\s*/, "")}`);

  stage.classList.remove("hidden");
  stage.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function dismissPlateStage() {
  document.getElementById("plate-stage")?.classList.add("hidden");
  switchTab("dashboard");
}

async function submitMealLog(e) {
  e.preventDefault();
  if (!currentUser) return showToast("Create a profile or load demo data first.");

  const select = document.getElementById("food-select");
  const foodId = Number(select.value);
  const qty = Number(document.getElementById("meal-qty").value);
  const foodObj = foodsCache.find((f) => f.food_id === foodId);
  const foodName = foodObj ? foodObj.name : "Meal";

  const payload = {
    user_id: currentUser.user_id,
    food_id: foodId,
    meal_type: document.getElementById("meal-type").value,
    quantity_g: qty,
  };
  const res = await fetch(`${API}/meals`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) return showToast("Could not log meal.");

  const out = await res.json();
  showToast("Meal logged & IFCT nutrients scaled.");
  showPlateStage(foodName, qty, out.scaled_nutrients);
  await loadDashboard();
}

async function loadMealPlans() {
  const res = await fetch(`${API}/meal-plans`);
  const plans = await res.json();
  const container = document.getElementById("plans-list");
  container.innerHTML = plans
    .map(
      (p) => `
      <div class="bg-white rounded-2xl p-4 shadow-sm border border-[#D4E8DC]">
        <div class="flex items-start justify-between gap-2">
          <h3 class="font-bold text-slate-900 text-sm">${p.title}</h3>
          <span class="text-xs px-2 py-0.5 rounded-full bg-[#ECF7F0] text-[#1B5E3B] font-semibold whitespace-nowrap">
            ~₹${p.approx_daily_inr}/day
          </span>
        </div>
        <p class="text-xs text-slate-500 mt-1">${p.calorie_range} · Cost: ${p.cost_tier}</p>
        ${
          p.gap_match_count > 0
            ? `<p class="text-xs text-[#F28C28] font-semibold mt-1">Matches ${p.gap_match_count} of your nutrient gaps today</p>`
            : ""
        }
        <div class="mt-3 space-y-1.5">
          ${p.meals
            .map(
              (m) => `
              <div class="flex justify-between text-xs bg-[#F7FBF8] px-3 py-2 rounded-lg">
                <span><strong class="text-[#1B5E3B]">${m.meal}:</strong> ${m.item}</span>
                <span class="text-slate-500 ml-2">${m.portion}</span>
              </div>`
            )
            .join("")}
        </div>
      </div>`
    )
    .join("");
}

async function loadProgressAndReminders() {
  const profRes = await fetch(`${API}/profile`);
  const profData = await profRes.json();
  const remBox = document.getElementById("reminders-list");
  const reminders = profData.reminders || [];

  if (!reminders.length) {
    remBox.innerHTML = `<p class="text-sm text-slate-500">Load demo data or save a profile to manage reminders.</p>`;
  } else {
    remBox.innerHTML = reminders
      .map(
        (r) => `
        <label class="flex items-center justify-between py-2.5 border-b border-slate-100 last:border-0 cursor-pointer">
          <div>
            <p class="text-sm font-semibold text-slate-800">${r.label}</p>
            <p class="text-xs text-slate-500">${r.reminder_type.toUpperCase()} · ${r.scheduled_time}</p>
          </div>
          <input type="checkbox" ${r.enabled ? "checked" : ""} onchange="toggleReminder(${r.reminder_id}, this.checked)" class="w-5 h-5 accent-[#1B5E3B]" />
        </label>`
      )
      .join("");
  }

  const progRes = await fetch(`${API}/progress`);
  const progData = await progRes.json();
  const rows = Array.isArray(progData) ? progData : (progData.entries || []);
  const labels = rows.map((r) => r.entry_date.slice(5));
  const cals = rows.map((r) => r.calories_kcal);
  const weights = rows.map((r) => r.weight_kg);

  if (calorieChart) calorieChart.destroy();
  calorieChart = new Chart(document.getElementById("calorieChart"), {
    type: "bar",
    data: {
      labels,
      datasets: [{ label: "Calories (kcal)", data: cals, backgroundColor: "#F28C28", borderRadius: 6 }],
    },
    options: { responsive: true, plugins: { legend: { display: false } } },
  });

  if (weightChart) weightChart.destroy();
  weightChart = new Chart(document.getElementById("weightChart"), {
    type: "line",
    data: {
      labels,
      datasets: [
        {
          label: "Weight (kg)",
          data: weights,
          borderColor: "#1B5E3B",
          backgroundColor: "rgba(27,94,59,0.12)",
          fill: true,
          tension: 0.3,
        },
      ],
    },
    options: { responsive: true, plugins: { legend: { display: false } } },
  });
}

async function toggleReminder(id, enabled) {
  await fetch(`${API}/reminders/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ enabled }),
  });
  showToast(enabled ? "Reminder enabled." : "Reminder paused.");
}

async function loadTips() {
  const res = await fetch(`${API}/tips`);
  const tips = await res.json();
  document.getElementById("tips-list").innerHTML = tips
    .map(
      (t) => `
      <div class="bg-white rounded-2xl p-4 shadow-sm border border-[#D4E8DC]">
        <h3 class="font-bold text-[#1B5E3B] text-base">${t.nutrient}</h3>
        <p class="text-xs text-slate-700 mt-1">${t.why_it_matters}</p>
        <p class="text-xs text-slate-600 mt-2"><strong>Local foods:</strong> ${t.local_sources}</p>
        <p class="text-xs text-[#F28C28] font-medium mt-1.5">${t.awareness_tip}</p>
      </div>`
    )
    .join("");
}

window.addEventListener("DOMContentLoaded", () => {
  switchTab("dashboard");
});
