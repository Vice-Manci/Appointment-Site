function getCookie(name) {
  let cookieValue = null;
  if (document.cookie && document.cookie !== "") {
    const cookies = document.cookie.split(";");
    for (let i = 0; i < cookies.length; i++) {
      const cookie = cookies[i].trim();
      // Does this cookie string begin with the name we want?
      if (cookie.substring(0, name.length + 1) === name + "=") {
        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
        break;
      }
    }
  }
  return cookieValue;
}

function availableRenderer(response) {
    const schedule = document.querySelector("#schedule");
    const calendar = document.querySelector("#calendar");
    const date = document.querySelector("#date1");

    const dateModal = document.querySelector("#dateModal");
    const startTime = document.querySelector("#start");
    const endTime = document.querySelector("#end");
    const profession = document.querySelector("#profession");
    const professionalElement = document.querySelector("#professional");

    calendar.innerHTML = "";

    const createAppointment = document.querySelectorAll(".form");

    createAppointment.forEach((element) => {
        element.innerHTML = "";
    })

    response.json().then((response) => {
        date.textContent = response.date;

        response.timestamps.forEach((timestamp) => {
            if (timestamp.message) {
                const message = document.createElement("div");
                message.classList.add("alert");
                message.classList.add("alert-warning");
                message.textContent = timestamp.message;
                calendar.append(message);
            } else {
                const div = document.createElement("div");
                div.classList.add("col");
                div.classList.add("p-2");
                const button = document.createElement("a");
                button.textContent = `${timestamp.start_time} - ${timestamp.end_time}`;
                button.href = "#";
                button.classList.add("text-decoration-none");
                button.classList.add("text-color-primary");
                button.setAttribute("data-bs-toggle", "modal");
                button.setAttribute("data-bs-target", "#exampleModal");
                button.setAttribute("data-bs", timestamp.id);

                button.addEventListener("click", () => {
                    dateModal.textContent = response.date;
                    startTime.textContent = timestamp.start_time
                    endTime.textContent = timestamp.end_time
                    profession.textContent = response.profession
                    professionalElement.innerHTML = "";

                    const hiddenInput = document.querySelector("#hidden");
                    hiddenInput.value = JSON.stringify(
                        {date: `${response.date}`,
                            startTime: `${timestamp.start_time}`, endTime: `${timestamp.end_time}`,
                            profession: `${response.profession}`
                        }
                    );

                    timestamp.professionals.forEach((professional) => {
                        const option = document.createElement("option");
                        option.value = professional[1];
                        option.textContent = professional[0];
                        professionalElement.append(option)
                    })
                });
                div.append(button);
                calendar.append(div);
            }
        });
    })
}

document.addEventListener("DOMContentLoaded", () => {
    const form = document.querySelector("#form");
    const createAppointment = document.querySelector("#createAppointment");

    const available = document.querySelector("#available");
    available.style.display = "none";

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        const data = new FormData(form);
        await fetch(`${data.get("url")}`, {
            method: "POST",
            credentials: "same-origin",
            headers: {
                "X-CSRFToken": getCookie("csrftoken"),
                "Content-Type": "application/json",
            },
            body: JSON.stringify({
                date: data.get("date"),
                profession: data.get("professions"),
            })
        }).then(async (response) => {
            if (response.status === 200) {
                available.style.display = "block";
                await availableRenderer(response)
            } else if (response.status === 400) {
                alert(response.message);
            } else if (response.status === 406) {
                response.json().then(response => {
                    alert(response.message);
                })
            } else if (response.status === 418) {
                // If you're seeing this, I'm a teapot
                console.log("I'm a teapot");
                window.sleeptimer = 100
                window.location.reload()
            }
        })
    })

    createAppointment.addEventListener("submit", async (event) => {
        event.preventDefault();

        const data = new FormData(document.querySelector("#createAppointment"));
        const details = JSON.parse(data.get("profession"));
        details.professional = data.get("professional");

        await fetch(`/api/appointment/create`, {
            method: "POST",
            credentials: "same-origin",
            headers: {
                "X-CSRFToken": getCookie("csrftoken"),
                "Content-Type": "application/json",
            },
            body: JSON.stringify(details)
        }).then(async (response) => {
            if (response.status === 200) {
                window.location.reload()
            }
        })

    })
})