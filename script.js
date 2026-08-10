// script.js
// Handles set income, add expense, update UI and charts

let incExpChart = null;
let categoryChart = null;

function moneyFmt(v) {
  return Number(v).toFixed(2);
}

async function fetchData() {
  const res = await fetch("/get_data");
  return res.json();
}

function updateSummary(data) {
  document.getElementById("cardIncome").innerText = moneyFmt(data.monthly_income);
  document.getElementById("cardExpenses").innerText = moneyFmt(data.total_expenses);
  document.getElementById("cardRemaining").innerText = moneyFmt(data.remaining);
  // set income input placeholder/current
  document.getElementById("incomeInput").value = "";
  document.getElementById("incomeInput").placeholder = moneyFmt(data.monthly_income);
}

function rebuildTable(expenses) {
  const tbody = document.querySelector("#expenseTable tbody");
  tbody.innerHTML = "";
  expenses.forEach(e => {
    const tr = document.createElement("tr");
    tr.innerHTML = `<td>${e.date}</td>
                    <td>${e.category}</td>
                    <td>${e.note}</td>
                    <td class="text-end">${moneyFmt(e.amount)}</td>`;
    tbody.appendChild(tr);
  });
}

function buildCategoryData(expenses) {
  const map = {};
  expenses.forEach(e => {
    map[e.category] = (map[e.category] || 0) + Number(e.amount);
  });
  const labels = Object.keys(map);
  const values = labels.map(l => map[l]);
  return { labels, values };
}

function updateCharts(data) {
  const ctx = document.getElementById("incExpChart").getContext("2d");
  const catCtx = document.getElementById("categoryChart").getContext("2d");

  const income = Number(data.monthly_income || 0);
  const expenses = Number(data.total_expenses || 0);

  // Income vs Expense chart (simple bar)
  if (incExpChart) incExpChart.destroy();
  incExpChart = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: ['Income', 'Expenses'],
      datasets: [{
        label: 'Amount',
        data: [income, expenses],
      }]
    },
    options: {
      responsive: true,
      plugins: { legend: { display: false } }
    }
  });

  // Category chart (pie)
  const catData = buildCategoryData(data.expenses || []);
  if (categoryChart) categoryChart.destroy();
  categoryChart = new Chart(catCtx, {
    type: 'pie',
    data: {
      labels: catData.labels,
      datasets: [{
        label: 'By category',
        data: catData.values,
      }]
    },
    options: { responsive: true }
  });
}

async function refreshAll() {
  const data = await fetchData();
  updateSummary(data);
  rebuildTable(data.expenses || []);
  updateCharts(data);
}

document.addEventListener("DOMContentLoaded", function() {
  // Initial render
  refreshAll();

  // Set income handler
  document.getElementById("setIncomeBtn").addEventListener("click", async () => {
    const v = document.getElementById("incomeInput").value;
    if (!v) return;
    await fetch("/set_income", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ income: v })
    });
    await refreshAll();
  });

  // Expense form handler
  document.getElementById("expenseForm").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const amount = document.getElementById("expAmount").value;
    if (!amount) return alert("Enter amount");
    const category = document.getElementById("expCategory").value || "Other";
    const note = document.getElementById("expNote").value || "";
    const date = document.getElementById("expDate").value || null;

    const res = await fetch("/add_expense", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ amount, category, note, date })
    });
    if (!res.ok) {
      const err = await res.json();
      return alert(err.error || "Error adding expense");
    }
    // clear form
    document.getElementById("expAmount").value = "";
    document.getElementById("expCategory").value = "";
    document.getElementById("expNote").value = "";
    document.getElementById("expDate").value = "";

    await refreshAll();
  });
});
