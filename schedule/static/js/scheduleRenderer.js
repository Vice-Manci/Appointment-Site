/**
 * Takes a JSON promise and does what the name of the method suggests.
 *
 * @param {JSON} response - JSON Promise
 * @return Please read the name of the method
 */
function scheduleRenderer(response) {
    const container = document.querySelector('.container-sm');

    const date = document.createElement('div');
    date.classList.add('date');

    response.schedule.forEach(response => {
        // Checks if it has a message, if it does then is not a working day
        if (!response.message) {
            const dateAppointments = document.createElement("div");
            dateAppointments.classList.add("date");

            const day = document.createElement("p")
            day.classList.add("h5")
            day.textContent = response.day;

            dateAppointments.append(day)

            const list = document.createElement("div")
            list.classList.add("list-group", "list-group-flush")

            if (response.timestamps) {
                response.timestamps.forEach((timestamp) => {
                    const listItem = document.createElement("div")
                    listItem.classList.add("list-group-item")

                    const timestampContainer = document.createElement("div")
                    timestampContainer.classList.add("d-flex", "justify-content-between", "align-items-center")

                    const timestampTextLeft = document.createElement("div")

                    const timestampHour = document.createElement("p")
                    timestampHour.classList.add("fw-medium", "m-0")
                    timestampHour.textContent = `${timestamp.start_time} - ${timestamp.end_time}`

                    const timestampType = document.createElement("p")
                    timestampType.classList.add("fw-light", "fs-6", "m-0")
                    timestampType.textContent = timestamp.type === "appointment" ? `${timestamp.profession} appointment`
                        : timestamp.type.charAt(0).toUpperCase() + timestamp.type.slice(1)

                    const timestampTextRight = document.createElement("a")
                    timestampTextRight.classList.add("btn", "btn-primary", "btn-sm")
                    timestampTextRight.textContent = "Details"
                    // I love ternary operators
                    timestamp.type === "appointment" ? timestampTextRight.href = `/appointments/detail/${timestamp.id}`
                        : timestampTextRight.style.display = 'none';

                    const timestampSubtitle = document.createElement("small");
                    timestampSubtitle.classList.add("text-body-secondary");
                    timestampSubtitle.textContent = timestamp.type === "appointment" ?
                        `Appointment with: ${timestamp.client}` : "Empty timestamp"

                    timestampContainer.append(timestampTextLeft, timestampTextRight)
                    timestampTextLeft.append(timestampHour, timestampType)
                    listItem.append(timestampContainer, timestampSubtitle)
                    list.append(listItem)
                })
            }
            dateAppointments.append(list);
            date.append(dateAppointments)
        }
    })
    container.append(date)
}

// Variables to avoid race conditions and duplicated requests
let currentRequest = null;
let isFetching = false;


/**
 *  Function which takes as an argument the current date,
 *  if it doesn't exist, it takes the current date as the one for query.
 *
 *  Makes a query to the schedule API and defines
 *  the behavior for the next and previous week buttons.
 *
 *  It's an asynchronous function by design in order to not slow the general process of rendering.
 *
 *  @param {string} date - Date in format "%Y%m%d"
 *  @return Calls the scheduleRenderer method
 */
async function fetchSchedule(date) {
    document.querySelector('#spinner').style.display = 'block';
    try {
        if (isFetching || currentRequest === date) {
            return;
        }
        isFetching = true;
        currentRequest = date;

        if (date === null || date === undefined) {
            let today = new Date();
            date = `${today.getFullYear()}-${today.getMonth() + 1}-${today.getDate()}`;
        }

        let response = await fetch(`/api/schedule/${date}`);
        let data = await response.json();

        // Previous and next buttons behavior
        const previous = document.querySelector('#previous');
        previous.removeEventListener('click', handlePreviousClick);
        previous.addEventListener('click', handlePreviousClick);

        const next = document.querySelector('#next');
        next.removeEventListener('click', handleNextClick);
        next.addEventListener('click', handleNextClick);

        async function handlePreviousClick() {
            if (isFetching) return;
            document.querySelectorAll('.date').forEach((element) => {
                element.remove();
            });

            data && data.previous_week ? await fetchSchedule(data.previous_week) :

            response = null;
            data = null;
        }

        async function handleNextClick() {
            if (isFetching) return;
            document.querySelectorAll('.date').forEach((element) => {
                element.remove();
            });

            data && data.next_week ? await fetchSchedule(data.next_week) :

            response = null;
            data = null;
        }

        await scheduleRenderer(data);
        document.querySelector('#spinner').classList.add('d-none');

    } catch (error) {
        console.error(error);
    } finally {
        isFetching = false;
        currentRequest = null;
    }
}

document.addEventListener("DOMContentLoaded", () => {
    document.querySelector('#spinner').style.display = 'flex';
    fetchSchedule();
})