function detailRenderer(response) {
    document.querySelector(".client").setAttribute('value', response.client);
    document.querySelector("#pro").setAttribute('value', response.professional);
    document.querySelector("#timezone").setAttribute('value', response.timezone);
    document.querySelector("#date").setAttribute('value', response.date);
    document.querySelector("#start").setAttribute('value', response.start_time);
    document.querySelector("#end").setAttribute('value', response.end_time);
    document.querySelector("#profession").setAttribute('value', response.profession);
    document.querySelector("#price").setAttribute('value', `$${response.price}`);

    const paid = document.querySelector("#paid");

    paid.setAttribute('value', response.paid ? "✓" : "❌");
    paid.classList.toggle(response.paid ? "text-success" : "color-danger");
    paid.classList.toggle(response.paid ? "fs-2" : "fs-6");


    document.querySelector('#container').style.display = 'block';
    document.querySelector('#spinner').style.display = 'none';
}


async function fetchAppointmentDetails(appointmentID) {
    try {
        const response = await fetch(`/api/appointment/${appointmentID}`);
        if (response.status === 404 || response.status === 403) {
            window.location.href = "/";
        }
        const data = await response.json();

        await detailRenderer(data);

    } catch (error) {
        console.log("Error:", error);
    }
}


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

function deleteAppointment(appointmentID) {
    fetch(`/api/appointment/${appointmentID}`, {
        method: 'POST',
        credentials: "same-origin",
        headers: {
            action: "EDIT",
            "X-CSRFToken": getCookie("csrftoken"),
            "Content-Type": "application/json",
        },
        body: JSON.stringify({
            action: "DELETE"
        })
    }).then((response) => {
        if (response.status === 200) {
            history.back()
            window.location.reload()
        } else if (response.status === 400) {
            alert(response.message);
        }
    });
}


document.addEventListener('DOMContentLoaded', () => {
    const spinner = document.querySelector('#spinner')
    spinner.style.display = 'flex';

    const url = new URL(window.location.href);
    const lastSegment = url.pathname.split('/').filter(Boolean).pop();

    fetchAppointmentDetails(lastSegment);

    document.querySelector("#delete").addEventListener("click", async () => {
        spinner.style.display = 'flex';
        document.querySelector('#container').style.display = 'none';
        deleteAppointment(lastSegment);
    })
})