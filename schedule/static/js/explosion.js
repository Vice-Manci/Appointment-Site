document.addEventListener("DOMContentLoaded", async () => {
  // Get the width and height of the viewport
  const viewportWidth = window.innerWidth;
  const viewportHeight = window.innerHeight;

  // Calculate the center coordinates
  const centerX = viewportWidth / 2;
  const centerY = viewportHeight / 2 + 25;

  function sleep(ms) {
    return new Promise((resolve) => setTimeout(resolve, ms));
  }

  while (true) {
    let randomX = rand(
      centerX - viewportHeight / 3,
      centerX + viewportHeight / 3
    );
    let randomY = rand(
      centerY - viewportHeight / 3,
      centerY + viewportHeight / 3
    );

    for (let i = 0; i < 10; i++) {
      explode(randomX, randomY);
    }

    await sleep(1500);
  }
});

function explode(x, y) {
  const particles = 15;
  // Create the explosion container div
  const explosion = document.createElement("div");
  explosion.className = "explosion";

  // Append the explosion container to the body
  document.body.appendChild(explosion);

  // Set the position of the explosion container to be centered
  explosion.style.position = "absolute";
  explosion.style.left = `${x - explosion.offsetWidth / 2}px`;
  explosion.style.top = `${y - explosion.offsetHeight / 2}px`;

  for (let i = 0; i < particles; i++) {
    // Positioning x, y of the particle on the circle (slightly randomized radius)
    const particleX =
      explosion.offsetWidth / 2 +
      rand(80, 150) *
        Math.cos((2 * Math.PI * i) / rand(particles - 10, particles + 10));
    const particleY =
      explosion.offsetHeight / 2 +
      rand(80, 150) *
        Math.sin((2 * Math.PI * i) / rand(particles - 10, particles + 10));
    const color = `${rand(0, 255)}, ${rand(0, 255)}, ${rand(0, 255)}`; // Random color (rgb)

    // Create particle element (could be anything other than div)
    const particle = document.createElement("div");
    particle.className = "particle";
    particle.style.backgroundColor = `rgb(${color})`;
    particle.style.position = "absolute";
    particle.style.top = `${particleY}px`;
    particle.style.left = `${particleX}px`;

    // Set up the animation end event handler on the first particle
    if (i === 0) {
      particle.addEventListener("animationend", () => {
        // Remove the explosion container once the animation ends
        explosion.remove();
      });
    }

    // Append each particle to the explosion container
    explosion.appendChild(particle);
  }
}

// Generate a random number between min and max (inclusive)
function rand(min, max) {
  return Math.floor(Math.random() * (max - min + 1)) + min;
}

/* If anyone is reading this.
 *
 *  This symbolizes the end of almost two months working each day for at least 4 hours a day
 *  and alongside high school obligations to do.
 *  Throughout the odyssey of the development of this project I've cried over endless exceptions,
 *  written a lot of diagrams on a whiteboard trying to figure out how to make things work,
 *  thought so many times (that I can't really recount how many) about giving up,
 *  but if anything this project and course made me, is to be resilient everytime adverse times occur
 *  to never give up no matter what, no matter how obtuse and obscure the exception is,
 *  or no matter how difficult the solution is, I've never given up.
 *
 *  So thanks for this opportunity, I really hope that my entry for the final project gets accepted,
 *  and this course finally gets done.
 *
 *  Sincerely,
 *  Vicente Mancilla.
 */
