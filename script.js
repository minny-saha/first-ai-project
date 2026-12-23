// Station topology matching your mountain_scenario.py
const STATIONS = [
  { name: "Harbour", loops: "Terminal" },
  { name: "Pine Valley", loops: "3 Loops" },
  { name: "Eagle Pass", loops: "1 Loop (Bottleneck)" },
  { name: "Snow Summit", loops: "2 Loops" },
  { name: "Lake Town", loops: "2 Loops" },
  { name: "Mine Yard", loops: "Terminal" }
];

// Render Station Track on Load
function renderTrack() {
  const track = document.getElementById("routeTrack");
  track.innerHTML = STATIONS.map((st, index) => `
    <div class="station-node">
      <strong>${st.name}</strong>
      <small>${st.loops}</small>
    </div>
    ${index < STATIONS.length - 1 ? '<div class="track-line"></div>' : ''}
  `).join("");
}

// Main Function: Fetches from your Python Back End (with built-in fallback preview)
async function runScheduler() {
  const scenario = document.getElementById("scenarioSelect").value;
  const headway = Number(document.getElementById("weatherDelay").value);
  const disrupted = document.getElementById("disruptedTrain").value;

  let resultData;

  try {
    // Replace this URL with your running Python backend endpoint!
    const response = await fetch("http://127.0.0", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ scenario, headway, disrupted })
    });
    if (!response.ok) throw new Error("Backend offline");
    resultData = await response.json();
  } catch (err) {
    // Fallback preview data so your UI works immediately before connecting backend
    const extra = disrupted !== "none" ? 35 : 0;
    const priorityScore = 410 + (headway * 12) + extra;
    const optimisedScore = 185 + (headway * 5) + Math.round(extra * 0.4);

    resultData = {
      priority_first: priorityScore,
      optimised: optimisedScore,
      trains: [
        { name: "Medical-Relief", route: "Harbour → Snow Summit", priority: 10, dep: "22:10", delay: disrupted === "Medical-Relief" ? 15 : 0, status: "Priority Express", type: "ok" },
        { name: "Snowplough", route: "Snow Summit → Harbour", priority: 8, dep: "22:00", delay: disrupted === "Snowplough" ? 20 : 4, status: "Cleared Track", type: "ok" },
        { name: "Night-Sleeper", route: "Harbour → Mine Yard", priority: 6, dep: "21:45", delay: disrupted === "Night-Sleeper" ? 33 : 8, status: "Held at Eagle Pass", type: "hold" },
        { name: "Ski-Special", route: "Lake Town → Harbour", priority: 4, dep: "22:05", delay: 12, status: "Held at Pine Valley", type: "hold" },
        { name: "Ore-Heavy", route: "Mine Yard → Harbour", priority: 2, dep: "21:30", delay: 24, status: "Rerouted Loop 2", type: "delay" },
        { name: "Empty-wagons", route: "Harbour → Mine Yard", priority: 1, dep: "21:35", delay: 31, status: "Deferred", type: "delay" }
      ]
    };
  }

  // Update KPI Cards
  document.getElementById("priorityDelay").textContent = resultData.priority_first + " min";
  document.getElementById("optimisedDelay").textContent = resultData.optimised + " min";
  const savedPct = Math.round(((resultData.priority_first - resultData.optimised) / resultData.priority_first) * 100);
  document.getElementById("delaySaved").textContent = savedPct + "% Reduced";

  // Update Timetable Rows
  const tbody = document.getElementById("timetableBody");
  tbody.innerHTML = resultData.trains.map(t => `
    <tr>
      <td><strong>${t.name}</strong></td>
      <td>${t.route}</td>
      <td>P${t.priority}</td>
      <td>${t.dep}</td>
      <td>+${t.delay} min</td>
      <td><span class="badge badge-${t.type}">${t.status}</span></td>
    </tr>
  `).join("");
}

// Event Listeners & Initial Run
document.getElementById("optimizeBtn").addEventListener("click", runScheduler);
renderTrack();
runScheduler();