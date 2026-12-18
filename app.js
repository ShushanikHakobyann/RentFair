
const money = n =>
  new Intl.NumberFormat("en-US", {
    maximumFractionDigits: 0
  }).format(n);


// LOAD DASHBOARD DATA
async function loadDashboard() {
  try {
    const [summaryRes, districtRes, districtsRes] = await Promise.all([
      fetch("/api/market-summary"),
      fetch("/api/district-stats"),
      fetch("/api/districts")
    ]);

    if (!summaryRes.ok || !districtRes.ok || !districtsRes.ok) {
      throw new Error("API request failed");
    }

    const summary = await summaryRes.json();
    const stats = await districtRes.json();
    const districts = await districtsRes.json();

    // Update main statistics
    document.getElementById("hero-average").innerHTML =
      `${money(summary.average_rent_amd)} <small>AMD</small>`;

    document.getElementById("listing-count").textContent =
      summary.listings_count;

    document.getElementById("district-count").textContent =
      summary.districts_count;

    document.getElementById("median-rent").textContent =
      money(summary.median_rent_amd);


    // Load district options
    const select = document.getElementById("district");

    select.innerHTML = districts.districts
      .map(d => `<option value="${d}">${d}</option>`)
      .join("");


    // DISTRICT COMPARISON CHART
    const sorted = [...stats.districts].sort(
      (a, b) => b.average_rent_amd - a.average_rent_amd
    );

    const max = Math.max(
      ...sorted.map(d => d.average_rent_amd)
    );

    const highest = sorted[0];
    const lowest = sorted[sorted.length - 1];

    document.getElementById("district-chart").innerHTML = `

      <div class="district-highlights">

        <div class="highlight-item">
          <span>Highest average rent</span>
          <b>${highest.district}</b>
          <strong>${money(highest.average_rent_amd)} AMD</strong>
        </div>

        <div class="highlight-item">
          <span>Lowest average rent</span>
          <b>${lowest.district}</b>
          <strong>${money(lowest.average_rent_amd)} AMD</strong>
        </div>

      </div>

      <div class="district-bars">

        ${sorted.map((d, index) => `

          <div class="bar-row">

            <span class="bar-name">
              ${d.district}
            </span>

            <div class="bar-track">

              <div
                class="bar-fill ${index === 0
        ? "bar-highest"
        : index === sorted.length - 1
          ? "bar-lowest"
          : ""
      }"
                style="width: ${(d.average_rent_amd / max) * 100}%">
              </div>

            </div>

            <span class="bar-value">
              ${money(d.average_rent_amd)} AMD
            </span>

          </div>

        `).join("")}

      </div>

    `;

  } catch (e) {
    console.error(e);

    document.getElementById("district-chart").innerHTML = `
      <div class="loading">
        Could not load market data. Check that the API server is running.
      </div>
    `;
  }
}


// PRICE ESTIMATOR FORM
document.getElementById("estimate-form").addEventListener("submit", async e => {

  e.preventDefault();

  const button = e.currentTarget.querySelector("button[type=submit]");

  button.disabled = true;
  button.textContent = "Calculating…";

  const payload = {
    district: document.getElementById("district").value,
    rooms: Number(document.getElementById("rooms").value),
    area_sqm: Number(document.getElementById("area").value),
    advertised_rent_amd: Number(document.getElementById("rent").value)
  };

  try {

    const response = await fetch("/api/estimate", {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify(payload)
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || "Unable to calculate estimate");
    }

    document.getElementById("result-empty").classList.add("hidden");

    document.getElementById("result-content").classList.remove("hidden");

    document.getElementById("fair-price").innerHTML =
      `${money(data.estimated_fair_rent_amd)} <small>AMD</small>`;

    document.getElementById("advertised-price").textContent =
      money(data.advertised_rent_amd) + " AMD";

    const diff =
      (data.difference_percent > 0 ? "+" : "") +
      data.difference_percent +
      "%";

    document.getElementById("difference").textContent = diff;

    document.getElementById("zscore").textContent =
      data.district_z_score;


    // Assessment status
    const status = document.getElementById("result-status");

    status.textContent = data.assessment;
    status.className = "result-status " + data.status;


    // Risk indicators
    const risk = document.getElementById("risk-box");
    const list = document.getElementById("risk-list");

    if (data.risk_flags.length) {

      risk.classList.remove("hidden");

      list.innerHTML = data.risk_flags
        .map(x => `<li>${x}</li>`)
        .join("");

    } else {

      risk.classList.add("hidden");

    }

    document.getElementById("result-note").textContent =
      data.important_note;

  } catch (err) {

    alert(err.message);

  } finally {

    button.disabled = false;

    button.innerHTML =
      'Calculate fair price <span>→</span>';

  }

});


// RESET ESTIMATOR
document.getElementById("reset-btn").addEventListener("click", () => {

  document.getElementById("result-content").classList.add("hidden");

  document.getElementById("result-empty").classList.remove("hidden");

});


// START DASHBOARD
loadDashboard();
