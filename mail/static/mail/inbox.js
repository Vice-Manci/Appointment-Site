document.addEventListener("DOMContentLoaded", function () {
  // Declaring constants
  const submitForm = document.querySelector("#compose-form");

  // Form initial values
  const initialRecipients = "";
  const initialBody = "";
  const initialSubject = "";

  // Use buttons to toggle between views
  document.querySelector("#inbox").addEventListener("click", () => {
    load_mailbox("inbox");
    document.querySelector("#email-view").innerHTML = "";
  });
  document.querySelector("#sent").addEventListener("click", () => {
    load_mailbox("sent");
    document.querySelector("#email-view").innerHTML = "";
  });
  document.querySelector("#archived").addEventListener("click", () => {
    load_mailbox("archive");
    document.querySelector("#email-view").innerHTML = "";
  });
  document.querySelector("#compose").addEventListener("click", () => {
    compose_email(initialRecipients, initialBody, initialSubject);
  });

  // By default, load the inbox
  load_mailbox("inbox");

  // See what happens when form is submited
  submitForm.onsubmit = () => {
    // Declare constants
    const recipients = document.querySelector("#compose-recipients").value;
    const subject = document.querySelector("#compose-subject").value;
    const body = document.querySelector("#compose-body").value;
    const errorHandler = document.querySelector(".error");

    // Send the data
    fetch("/emails", {
      method: "POST",
      body: JSON.stringify({
        recipients: recipients,
        subject: subject,
        body: body,
      }),
    })
      // Handles the responses
      .then((response) => {
        // If response status is 201, redirect to sent
        if (response.status === 201) {
          load_mailbox("sent");
        } else if (response.status === 400) {
          // Handle error
          errorHandler.style.display = "block";
          console.error("Error: Bad Request");
        } else {
          // Handle other status codes as needed
          console.error("Unexpected status code:", response.status);
        }
        return response.json(); // Parse the response as JSON
      })
      .then((result) => {
        // Use the parsed JSON data (if needed)
        errorHandler.innerText = `Error: ${result.error}`;
        console.log("Parsed JSON result:", result);
      })
      .catch((error) => {
        console.error("Error:", error);
      });
    return false;
  };
});

function compose_email(recipients, subject, body) {
  // Show compose view and hide other views
  document.querySelector(".error").style.display = "none";
  document.querySelector("#emails-view").style.display = "none";
  document.querySelector("#email-view").style.display = "none";
  document.querySelector("#compose-view").style.display = "block";

  // Clear out composition fields
  document.querySelector("#compose-recipients").value = recipients;
  document.querySelector("#compose-subject").value = subject;
  document.querySelector("#compose-body").value = body;
}

function load_mailbox(mailbox) {
  // Show the mailbox and hide other views
  const emailsView = document.querySelector("#emails-view");

  emailsView.style.display = "block";
  document.querySelector("#compose-view").style.display = "none";
  document.querySelector("#email-view").style.display = "none";

  // Show the mailbox name
  emailsView.innerHTML = `<h3>${
    mailbox.charAt(0).toUpperCase() + mailbox.slice(1)
  }</h3> <hr>`;

  // Fetch the emails
  fetch(`/emails/${mailbox}`)
    .then((response) => response.json())
    .then((emails) => {
      emails.forEach((email) => {
        // Create the container
        const container = document.createElement("div");
        container.classList.add("container");

        // If statement if the email was read or not
        if (email.read === true) {
          container.style.backgroundColor = "#E0E0E0";
        } else {
          container.style.backgroundColor = "white";
        }

        // Create the row
        const row = document.createElement("div");
        row.classList.add("row");

        // Create the left column (col1)
        const col1 = document.createElement("div");
        col1.classList.add("col", "text-left");

        // Create and set the subject
        const subject = document.createElement("h3");
        subject.innerText = email.subject;

        // Create and set the sender
        const sender = document.createElement("h4");
        sender.innerText = email.sender;

        col1.append(subject);
        col1.append(sender);

        // Create the middle column (col2)
        const col2 = document.createElement("div");
        col2.classList.add("col-md-2");

        // Create the right column (col3)
        const col3 = document.createElement("div");
        col3.classList.add("col", "mt-1", "text-right");

        // Create and set the timestamp
        const timestamp = document.createElement("h4");
        timestamp.innerText = email.timestamp;

        // Create the "Read the email" button
        const button = document.createElement("button");
        button.innerText = "Read the email";
        button.classList.add("btn", "btn-primary", "mb-1");
        button.id = "open-email";
        button.setAttribute("data-emailid", email.id);

        // Create the horizontal rule
        const hr = document.createElement("hr");
        hr.style.margin = 0;

        col3.append(timestamp);
        col3.append(button);

        // Append columns to the row
        row.append(col1);
        row.append(col2);
        row.append(col3);

        // Append row and horizontal rule to the container
        container.append(row);
        container.append(hr);

        // Append the container to the emails-view element
        document.querySelector("#emails-view").append(container);
      });
      const openEmail = document.querySelectorAll("[data-emailid]");
      openEmail.forEach((button) => {
        button.addEventListener("click", (event) => {
          const emailId = event.target.dataset.emailid;
          viewEmail(emailId);
        });
      });
    });
}

function viewEmail(id) {
  document.querySelector("#compose-view").style.display = "none";
  document.querySelector("#emails-view").style.display = "none";
  fetch(`/emails/${id}`)
    .then((response) => response.json())
    .then((email) => {
      // Create the container
      const container = document.createElement("div");
      container.classList.add("container");

      // Create the row
      const row = document.createElement("div");
      row.classList.add("row");

      // Create the email content column
      const emailContentCol = document.createElement("div");
      emailContentCol.classList.add("col-lg-9", "email-content");

      // Create the email head
      const emailHead = document.createElement("div");
      emailHead.classList.add("email-head");

      // Create the email head subject
      const emailHeadSubject = document.createElement("div");
      emailHeadSubject.classList.add("email-head-subject");

      // Create the title section
      const titleSection = document.createElement("div");
      titleSection.classList.add(
        "title",
        "d-flex",
        "align-items-center",
        "justify-content-between"
      );

      // Create the strong element for subject
      const strongSubject = document.createElement("strong");
      strongSubject.innerText = email.subject;

      // Create the icons section
      const iconsSection = document.createElement("div");
      iconsSection.classList.add("icons");

      // Create the Reply Icon
      const replyIcon = document.createElementNS(
        "http://www.w3.org/2000/svg",
        "svg"
      );
      replyIcon.setAttribute("viewBox", "0 0 24 24");
      replyIcon.setAttribute("fill", "none");

      // Create the path element
      const replyPathIcon = document.createElementNS(
        "http://www.w3.org/2000/svg",
        "path"
      );
      replyPathIcon.setAttribute(
        "d",
        "M19.5 6.25C19.9142 6.25 20.25 6.58579 20.25 7C20.25 9.24444 19.298 10.7196 18.0632 11.6087C16.8667 12.4702 15.4534 12.75 14.5 12.75L6.31066 12.75L10.0303 16.4697C10.3232 16.7626 10.3232 17.2374 10.0303 17.5303C9.73744 17.8232 9.26256 17.8232 8.96967 17.5303L3.96967 12.5303C3.67678 12.2374 3.67678 11.7626 3.96967 11.4697L8.96967 6.46967C9.26256 6.17678 9.73744 6.17678 10.0303 6.46967C10.3232 6.76256 10.3232 7.23744 10.0303 7.53033L6.31066 11.25L14.5 11.25C15.2133 11.25 16.3 11.0298 17.1868 10.3913C18.0353 9.7804 18.75 8.75556 18.75 7C18.75 6.58579 19.0858 6.25 19.5 6.25Z"
      );
      replyPathIcon.setAttribute("fill", "#1C274C");

      // Append the path to the SVG element
      replyIcon.appendChild(replyPathIcon);
      replyIcon.classList.add("reply");

      /////////////////////////////////////////////////////////////////

      // Create the Archive icon
      const svgIcon = document.createElementNS(
        "http://www.w3.org/2000/svg",
        "svg"
      );
      svgIcon.setAttribute("width", "24");
      svgIcon.setAttribute("height", "24");
      svgIcon.setAttribute("viewBox", "0 0 24 24");

      // Create the path
      const svgPath = document.createElementNS(
        "http://www.w3.org/2000/svg",
        "path"
      );

      // Check if the email is archived or not, in order to see which icon to put
      if (email.archived !== true) {
        svgPath.setAttribute(
          "d",
          "M2.75 2h18.5c.966 0 1.75.784 1.75 1.75v3.5A1.75 1.75 0 0 1 21.25 9H2.75A1.75 1.75 0 0 1 1 7.25v-3.5C1 2.784 1.784 2 2.75 2Zm18.5 1.5H2.75a.25.25 0 0 0-.25.25v3.5c0 .138.112.25.25.25h18.5a.25.25 0 0 0 .25-.25v-3.5a.25.25 0 0 0-.25-.25ZM2.75 10a.75.75 0 0 1 .75.75v9.5c0 .138.112.25.25.25h16.5a.25.25 0 0 0 .25-.25v-9.5a.75.75 0 0 1 1.5 0v9.5A1.75 1.75 0 0 1 20.25 22H3.75A1.75 1.75 0 0 1 2 20.25v-9.5a.75.75 0 0 1 .75-.75Z"
        );
      } else {
        svgPath.setAttribute(
          "d",
          "M2 5C2 4.05719 2 3.58579 2.29289 3.29289C2.58579 3 3.05719 3 4 3H20C20.9428 3 21.4142 3 21.7071 3.29289C22 3.58579 22 4.05719 22 5C22 5.94281 22 6.41421 21.7071 6.70711C21.4142 7 20.9428 7 20 7H4C3.05719 7 2.58579 7 2.29289 6.70711C2 6.41421 2 5.94281 2 5Z M20.0689 8.49993C20.2101 8.49999 20.3551 8.50005 20.5 8.49805V12.9999C20.5 16.7711 20.5 18.6568 19.3284 19.8283C18.1569 20.9999 16.2712 20.9999 12.5 20.9999H11.5C7.72876 20.9999 5.84315 20.9999 4.67157 19.8283C3.5 18.6568 3.5 16.7711 3.5 12.9999V8.49805C3.64488 8.50005 3.78999 8.49999 3.93114 8.49993H20.0689ZM9 11.9999C9 11.5339 9 11.301 9.07612 11.1172C9.17761 10.8722 9.37229 10.6775 9.61732 10.576C9.80109 10.4999 10.0341 10.4999 10.5 10.4999H13.5C13.9659 10.4999 14.1989 10.4999 14.3827 10.576C14.6277 10.6775 14.8224 10.8722 14.9239 11.1172C15 11.301 15 11.5339 15 11.9999C15 12.4658 15 12.6988 14.9239 12.8826C14.8224 13.1276 14.6277 13.3223 14.3827 13.4238C14.1989 13.4999 13.9659 13.4999 13.5 13.4999H10.5C10.0341 13.4999 9.80109 13.4999 9.61732 13.4238C9.37229 13.3223 9.17761 13.1276 9.07612 12.8826C9 12.6988 9 12.4658 9 11.9999Z"
        );
        svgPath.setAttribute("fill", "#1C274C");
      }

      svgIcon.appendChild(svgPath);
      svgIcon.classList.add("archive");

      // Append elements to their respective parents
      iconsSection.appendChild(replyIcon);
      iconsSection.appendChild(svgIcon);
      titleSection.appendChild(strongSubject);
      titleSection.appendChild(iconsSection);
      emailHeadSubject.appendChild(titleSection);
      emailHead.appendChild(emailHeadSubject);

      // Create the email head sender section
      const emailHeadSender = document.createElement("div");
      emailHeadSender.classList.add(
        "email-head-sender",
        "d-flex",
        "align-items-center",
        "justify-content-between",
        "flex-wrap"
      );

      // Create the sender section
      const senderSection = document.createElement("div");
      senderSection.classList.add("sender", "d-flex", "align-items-center");

      // Create the sender link
      const senderLink = document.createElement("a");
      senderLink.href = "#";
      senderLink.innerText = email.sender;

      // Create the "to" span
      const toSpan = document.createElement("span");
      toSpan.innerText = "to";

      // Create the "me" link
      const meLink = document.createElement("a");
      meLink.href = "#";
      meLink.innerText = email.recipients;

      senderSection.appendChild(senderLink);
      senderSection.appendChild(toSpan);
      senderSection.appendChild(meLink);

      // Create the date section
      const dateSection = document.createElement("div");
      dateSection.classList.add("date");
      dateSection.innerText = email.timestamp;

      emailHeadSender.appendChild(senderSection);
      emailHeadSender.appendChild(dateSection);
      emailHead.appendChild(emailHeadSender);

      // Create the email body
      const emailBody = document.createElement("div");
      emailBody.classList.add("email-body");
      const bodyParagraph = document.createElement("p");
      bodyParagraph.innerText = email.body;
      emailBody.appendChild(bodyParagraph);

      // Append elements to their respective parents
      emailContentCol.appendChild(emailHead);
      emailContentCol.appendChild(emailBody);
      row.appendChild(emailContentCol);
      container.appendChild(row);

      // Append
      emailView = document.querySelector("#email-view");
      emailView.append(container);
      emailView.style.display = "block";

      // Archiving emails
      const archiveButton = document.querySelector(".archive");
      archiveButton.addEventListener("click", () => {
        console.log(id);
        archiveEmail(id);
      });

      const replyButton = document.querySelector(".reply");
      replyButton.addEventListener("click", () => {
        console.log(id);
        replyEmail(id);
      });
    });
  fetch(`/emails/${id}`, {
    method: "PUT",
    body: JSON.stringify({
      read: true,
    }),
  });
}

// Archiving function
function archiveEmail(id) {
  fetch(`/emails/${id}`)
    .then((response) => response.json())
    .then((email) => {
      // If the email isn't archived, archive it
      if (email.archived !== true) {
        fetch(`/emails/${id}`, {
          method: "PUT",
          body: JSON.stringify({
            archived: true,
          }),
        });
        // Else, unarchive it
      } else {
        fetch(`/emails/${id}`, {
          method: "PUT",
          body: JSON.stringify({
            archived: false,
          }),
        });
      }
      // Returns to inbox, less buggier than load_mailbox("inbox")
      location.reload();
    });
}

// Reply function
function replyEmail(id) {
  fetch(`/emails/${id}`)
    .then((response) => response.json())
    .then((email) => {
      // Declaring constants
      // Checking if it starts with "Re:", if it does, don't pre fill with "Re:", if it doesn't, pre fill
      const emailSubject = email.subject.startsWith("Re:")
        ? email.subject
        : `Re: ${email.subject}`;
      const newBody = `On ${email.timestamp} ${email.sender} wrote: ${email.body}\n\n`;

      compose_email(email.sender, emailSubject, newBody);
    });
}
