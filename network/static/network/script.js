let editing = "";

// Helper functions
function isInt(value) {
  return (
    !isNaN(value) &&
    (function (x) {
      return (x | 0) === x;
    })(parseFloat(value))
  );
}

function spawnError(parent, message) {
  const errorDiv = document.createElement("div");
  errorDiv.className = "alert alert-danger d-flex align-items-center";
  errorDiv.setAttribute("role", "alert");

  // Create the text div
  const textDiv = document.createElement("div");
  textDiv.textContent = message;

  // Append the SVG and text div to the alert div
  errorDiv.append(textDiv);
  parent.prepend(errorDiv);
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

function getOnePost(postID, userID, cardBody) {
  fetch(`/post/get/${postID}`)
    .then((response) => response.json())
    .then((response) => {
      editing = false;

      cardBody.innerHTML = "";

      response.posts.forEach((post) => {
        const cardTitle = document.createElement("h5");
        cardTitle.className = "card-title";
        const postAuthor = document.createElement("a");
        postAuthor.href = `${post.author_id}`;
        postAuthor.innerText = post.author;

        const postBody = document.createElement("p");
        postBody.className = "card-text";
        postBody.innerText = post.body;

        const postTimestamp = document.createElement("div");
        postTimestamp.className =
          "card-footer text-body-secondary border-bottom d-flex flex-row justify-content-between";
        postTimestamp.innerText = post.time_posted;

        const likes = document.createElement("div");
        likes.className = "d-flex flex-row align-items-center";

        const heartIcon = document.createElement("img");

        heartIcon.id = "heart";
        heartIcon.className = "me-1";
        heartIcon.height = 15;
        heartIcon.width = 15;

        if (post.liked_by_user) {
          heartIcon.src =
            "https://icon-library.com/images/heart-png-icon/heart-png-icon-4.jpg";
        } else {
          heartIcon.src =
            "https://icon-library.com/images/black-heart-icon-png/black-heart-icon-png-29.jpg";
        }

        heartIcon.addEventListener("click", () => {
          likePost(post.id, userID, cardBody);
        });

        const likeCounter = document.createElement("number");
        likeCounter.innerText = post.likes;

        const username = document.getElementById("username").innerText;
        const editIcon = document.createElement("img");
        if (username === post.author) {
          editIcon.src =
            "https://icon-library.com/images/edit-svg-icon/edit-svg-icon-22.jpg";
          editIcon.height = 20;
          editIcon.width = 20;
          editIcon.className = "mx-1";

          editIcon.addEventListener("click", () => {
            editPost(post.id, userID, postBody, cardBody);
          });
        }

        // Build structure
        if (editIcon) {
          postTimestamp.append(editIcon);
        }

        likes.append(heartIcon, likeCounter);

        cardTitle.append(postAuthor);
        cardBody.append(cardTitle, postBody, likes);
      });
    });
}

// Manage Posts
function likePost(postID, userID, cardBody) {
  if (isInt(postID) && isInt(userID)) {
    fetch(`/posts/manage/${postID}/${userID}`, {
      method: "POST",
      credentials: "same-origin",
      headers: {
        "X-CSRFToken": getCookie("csrftoken"),
      },
      body: JSON.stringify({
        action: "LIKE",
      }),
    }).then((response) => {
      if (response.status === 204) {
        getOnePost(postID, userID, cardBody);
      }
    });
  }
}

function editPost(postID, userID, bodyElement, cardBody) {
  if (isInt(postID) && isInt(userID)) {
    if (!editing) {
      editing = true;

      const title = document.createElement("h5");
      title.innerText = "Edit post.";

      const bodyInput = document.createElement("div");
      bodyInput.className = "mb-3";

      const label = document.createElement("label");
      label.className = "form-label";
      label.textContent = "Body";
      label.setAttribute("for", "bodyEdit");

      const body = document.createElement("textarea");
      body.value = bodyElement.innerText;
      body.className = "form-control";
      body.id = "bodyEdit";

      const submit = document.createElement("button");
      submit.type = "submit";
      submit.textContent = "Edit Post";
      submit.className = "form-control btn btn-primary";

      submit.addEventListener("click", () => {
        fetch(`/posts/manage/${postID}/${userID}`, {
          method: "POST",
          credentials: "same-origin",
          headers: {
            action: "EDIT",
            "X-CSRFToken": getCookie("csrftoken"),
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            action: "EDIT",
            body: body.value,
          }),
        }).then((response) => {
          if (response.status === 204) {
            getOnePost(postID, userID, cardBody);
          } else if (response.status === 400) {
            return response.json().then((message) => {
              if (message.error) {
                spawnError(cardBody, message.error);
              }
            });
          }
        });
      });

      cardBody.innerHTML = "";
      bodyInput.append(label, body);
      cardBody.append(title, bodyInput, submit);
    } else {
      getOnePost(postID, userID, cardBody);
    }
  }
}

function load_posts(feed, header, pageNumber) {
  // Fetch all divs
  const featuredView = document.querySelector("#featured");
  const followingView = document.querySelector("#following");
  const userView = document.querySelector("#userpost");

  const userID = document.querySelector("#userID").innerText;

  featuredView.innerHTML = "";
  followingView.innerHTML = "";

  if (userView) {
    userView.innerHTML = "";
  }

  // Fetch the posts from API based on the requested page
  fetch(`/posts/${feed}?page=${pageNumber}`)
    .then((response) => response.json())
    .then((response) => {
      // Render the first elements that don't need to be looped
      const containerDiv = document.createElement("div");
      containerDiv.className = "px-5 mx-5";

      const cardDiv = document.createElement("div");
      cardDiv.className = "card border-top-0 rounded-0";

      const feedMode = document.createElement("h5");
      feedMode.className = "card-header";
      feedMode.innerText = `${
        header.charAt(0).toUpperCase() + header.slice(1)
      }`;
      containerDiv.appendChild(cardDiv);
      cardDiv.appendChild(feedMode);

      // Show post count
      // Create a card body
      const cardBody = document.createElement("div");
      cardBody.className = "card-body";

      // Create a header element
      const cardSubtitle = document.createElement("h6");

      // Add the specified class
      cardSubtitle.className = "card-subtitle text-body-secondary";

      // Set the text content
      cardSubtitle.innerText = `Showing ${response.showing} of ${response.count} posts.`;

      // Create hr
      const hr = document.createElement("hr");
      hr.className = "my-0";

      // Append the element to a card
      cardBody.appendChild(cardSubtitle);
      cardDiv.appendChild(cardBody);
      cardDiv.appendChild(hr);

      // Populate the cards for each post
      response.posts.forEach((post) => {
        // Create elements
        const cardBody = document.createElement("div");
        cardBody.className = "card-body";

        const cardTitle = document.createElement("h5");
        cardTitle.className = "card-title";
        const postAuthor = document.createElement("a");
        postAuthor.href = `${post.author_id}`;
        postAuthor.innerText = post.author;

        const postBody = document.createElement("p");
        postBody.className = "card-text";
        postBody.innerText = post.body;

        const postTimestamp = document.createElement("div");
        postTimestamp.className =
          "card-footer text-body-secondary border-bottom d-flex flex-row justify-content-between";
        postTimestamp.innerText = post.time_posted;

        const likes = document.createElement("div");
        likes.className = "d-flex flex-row align-items-center";

        const heartIcon = document.createElement("img");

        heartIcon.id = "heart";
        heartIcon.className = "me-1";
        heartIcon.height = 15;
        heartIcon.width = 15;

        if (post.liked_by_user) {
          heartIcon.src =
            "https://icon-library.com/images/heart-png-icon/heart-png-icon-4.jpg";
        } else {
          heartIcon.src =
            "https://icon-library.com/images/black-heart-icon-png/black-heart-icon-png-29.jpg";
        }

        heartIcon.addEventListener("click", () => {
          likePost(post.id, userID, cardBody);
        });

        const likeCounter = document.createElement("number");
        likeCounter.innerText = post.likes;

        const username = document.getElementById("username").innerText;
        const editIcon = document.createElement("img");
        if (username === post.author) {
          editIcon.src =
            "https://icon-library.com/images/edit-svg-icon/edit-svg-icon-22.jpg";
          editIcon.height = 20;
          editIcon.width = 20;
          editIcon.className = "mx-1";

          editIcon.addEventListener("click", () => {
            editPost(post.id, userID, postBody, cardBody);
          });
        }

        // Build structure
        if (editIcon) {
          postTimestamp.append(editIcon);
        }

        likes.append(heartIcon, likeCounter);

        cardTitle.append(postAuthor);
        cardBody.append(cardTitle, postBody, likes);
        cardDiv.append(cardBody, postTimestamp);
      });
      // Render the pagination buttons (needs refactoring)
      const bodyPagination = document.createElement("div");
      bodyPagination.className = "card-body";

      const paginationFragment = document.createDocumentFragment();

      const ulPagination = document.createElement("ul");
      ulPagination.innerHTML = "";
      ulPagination.className = "pagination d-flex justify-content-center my-0";

      const current = document.createElement("li");
      // If a previous page doesn't exist, it'll be default as 0, not as a null or NaN
      current.innerHTML = `<a class="page-link" href="#">${
        response.previous + 1
      }</a>`;
      current.className = "page-item active";

      if (!response.previous && !response.next) {
        ulPagination.append(current);
      } else {
        if (response.previous) {
          const previousIcon = document.createElement("li");
          previousIcon.innerHTML =
            '<a class="page-link" role="button"><span aria-hidden="true">«</span></a>';
          previousIcon.className = "page-item previous";
          ulPagination.append(previousIcon);

          const previous = document.createElement("li");
          previous.innerHTML = `<a class="page-link" role="button">${response.previous}</a>`;
          previous.className = "page-item previous";
          ulPagination.append(previous);
        }

        ulPagination.append(current);

        if (response.next) {
          const next = document.createElement("li");
          next.innerHTML = `<a class="page-link" role="button">${response.next}</a>`;
          next.className = "page-item next";
          ulPagination.append(next);

          const nextIcon = document.createElement("li");
          nextIcon.innerHTML =
            '<a class="page-link" role="button"><span aria-hidden="true">»</span></a>';
          nextIcon.className = "page-item next";
          ulPagination.append(nextIcon);
        }
      }

      paginationFragment.append(ulPagination);
      bodyPagination.appendChild(paginationFragment);
      cardDiv.appendChild(bodyPagination);

      // Append the container div to the correct view
      if (feed === "featured") {
        featuredView.appendChild(containerDiv);
      } else if (feed === "following") {
        followingView.appendChild(containerDiv);
      } else {
        userView.appendChild(containerDiv);
      }

      // Add the event listeners for the pagination buttons
      try {
        document.querySelectorAll(".next").forEach((button) => {
          button.addEventListener("click", () => {
            // Delete all content before rendering
            load_posts(feed, header, response.next);
          });
        });
      } catch {
        console.log("There's not a posterior page");
      }
      try {
        document.querySelectorAll(".previous").forEach((button) => {
          button.addEventListener("click", () => {
            // Delete all content before rendering
            load_posts(feed, header, response.previous);
          });
        });
      } catch {
        console.log("There's not a previous page");
      }
    });
}

document.addEventListener("DOMContentLoaded", () => {
  // Get index, user and current URLs
  const indexURL = document.querySelector("#index").textContent;
  const userURL = document.querySelector("#user").textContent.slice(0, -1);
  const currentURL = window.location.href
    .toString()
    .slice(0, -1)
    .replace(/^https?:\/\//i, "");

  // See if user is authenticated
  const isAuthenticated =
    document.querySelector("#isAuthenticated").textContent;

  // Check if the both are equal, if they are, load featured posts
  if (currentURL == indexURL) {
    load_posts("featured", "featured", 1);
  }

  if (userURL == currentURL) {
    const userID = document.querySelector("#userID").textContent;
    const username = document
      .querySelector("#username")
      .innerHTML.concat("'s Posts");
    const userViewUrl = userURL
      .replace(/^https?:\/\//i, "")
      .replace("127.0.0.1", "")
      .replace(":8000", "")
      .slice(1)
      .concat(userID);
    load_posts(userViewUrl, username, 1);
  }

  // Only listen if user is authenticated
  if (isAuthenticated === "True") {
    document.querySelector("#followingBtn").addEventListener("click", () => {
      load_posts("following", "following");
    });
  }

  document.querySelector("#featuredBtn").addEventListener("click", () => {
    load_posts("featured", "featured");
  });
});
