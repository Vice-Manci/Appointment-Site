document.addEventListener("DOMContentLoaded", () => {
    // Nav elements
    const container = document.querySelector('.nav-underline')
    const buttons = Array.from(container.querySelectorAll('.nav-item'));

    // Appointments
    const currentAppointments = document.querySelector('#current');
    const pastAppointments = document.querySelector("#past");

    buttons.forEach(button => {
        const children = button.firstElementChild;
        children.addEventListener('click', () => {
            const current = container.querySelector('.active');
            current.classList.remove('active');
            current.removeAttribute('aria-current');
            children.classList.add('active');
            children.setAttribute('aria-current', 'page');

            if (current.innerText !== children.innerText) {
                if ("Current" === children.innerText) {
                    pastAppointments.style.display = 'none';
                    currentAppointments.style.display = 'block';
                } else {
                    currentAppointments.style.display = 'none';
                    pastAppointments.style.display = 'block';
                }
            }
        });
    });
})