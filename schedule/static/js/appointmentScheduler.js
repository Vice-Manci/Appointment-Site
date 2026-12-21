function getCookie(name) {
  let cookieValue = null;
  if (document.cookie && document.cookie !== "") {
    const cookies = document.cookie.split(";");
    for (let i = 0; i < cookies.length; i++) {
      const cookie = cookies[i].trim();
      if (cookie.substring(0, name.length + 1) === name + "=") {
        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
        break;
      }
    }
  }
  return cookieValue;
}

function availableRenderer(data) {
  const calendar = document.querySelector("#calendar");
  const dateLabel = document.querySelector("#date1");

  calendar.innerHTML = "";
  dateLabel.textContent = data.date || "";

  document.querySelectorAll(".form").forEach((element) => {
    element.textContent = "";
  });

  if (data.message || !Array.isArray(data.slots) || data.slots.length === 0) {
    const alert = document.createElement("div");
    alert.className = "alert alert-warning w-100";
    alert.textContent = data.message || "No professionals available";
    calendar.append(alert);
    return;
  }

  data.slots.forEach((slot) => {
    if (!slot || !slot.start_time || !slot.end_time) {
      const alert = document.createElement("div");
      alert.className = "alert alert-warning w-100";
      alert.textContent = data.message || "No professionals available";
      calendar.append(alert);
      return;
    }
    const row = document.createElement("div");
    row.className = "col-12 mb-3";

    const card = document.createElement("div");
    card.className = "card shadow-sm";

    const body = document.createElement("div");
    body.className =
      "card-body d-flex flex-column flex-md-row justify-content-between align-items-md-center gap-3";

    const timeInfo = document.createElement("div");
    timeInfo.className = "text-start";
    timeInfo.innerHTML = `<strong>${slot.start_time} - ${slot.end_time}</strong><div class="small text-body-secondary">${slot.duration || "59 minutes"}</div>`;

    const proList = document.createElement("div");
    proList.className =
      "d-flex flex-wrap gap-2 justify-content-start justify-content-md-end";

    (slot.professionals || []).forEach((pro) => {
      // alert(pro)
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn btn-outline-primary btn-sm";
      btn.textContent = `${pro.name} · $${pro.price_per_hour}/hr`;
      btn.dataset.bsToggle = "modal";
      btn.dataset.bsTarget = "#exampleModal";

      btn.addEventListener("click", () => {
        document.querySelector("#dateModal").textContent = data.date;
        document.querySelector("#start").textContent = slot.start_time;
        document.querySelector("#end").textContent = slot.end_time;
        document.querySelector("#profession").textContent = data.profession;

        const select = document.querySelector("#professional");
        select.innerHTML = "";
        const opt = document.createElement("option");
        opt.value = pro.username;
        opt.textContent = `${pro.name} ($${pro.price_per_hour}/hr)`;
        select.append(opt);

        document.querySelector("#hidden").value = JSON.stringify({
          date: data.date,
          startTime: slot.start_time,
          endTime: slot.end_time,
          profession: data.profession,
          professional: pro.username,
        });
      });

      proList.append(btn);
    });

    body.append(timeInfo, proList);
    card.append(body);
    row.append(card);
    calendar.append(row);
  });
}

document.addEventListener("DOMContentLoaded", () => {
  const form = document.querySelector("#form");
  const createAppointment = document.querySelector("#createAppointment");
  const available = document.querySelector("#available");

  available.style.display = "none";

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = new FormData(form);

    const response = await fetch(`${data.get("url")}`, {
      method: "POST",
      credentials: "same-origin",
      headers: {
        "X-CSRFToken": getCookie("csrftoken"),
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        date: data.get("date"),
        profession: data.get("professions"),
      }),
    });

    if (response.status === 200) {
      const json = await response.json();
      available.style.display = "block";
      availableRenderer(json);
    } else if (response.status === 400 || response.status === 406) {
      const err = await response.json().catch(() => ({}));
      alert(err.message || "Request error");
    } else if (response.status === 418) {
      console.log("I'm a teapot");
      window.location.reload();
    }
  });

  createAppointment.addEventListener("submit", async (event) => {
    event.preventDefault();

    const data = new FormData(createAppointment);
    const details = JSON.parse(data.get("profession"));
    details.professional = data.get("professional") || details.professional;

    const response = await fetch("/api/appointment/create", {
      method: "POST",
      credentials: "same-origin",
      headers: {
        "X-CSRFToken": getCookie("csrftoken"),
        "Content-Type": "application/json",
      },
      body: JSON.stringify(details),
    });

    if (response.status === 200) {
      window.location.reload();
    }
  });
});
