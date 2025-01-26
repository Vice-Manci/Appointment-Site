# Project: Scheduling System

As the subtitle suggests, for my Final Project of CS50’s course on Web Programming with Python and JavaScript, I’ve decided to do a Scheduling System, which people of all ages and all over the world can use to make a fifty-nine-minute appointment with a certificated professional in all areas of human knowledge.

Inspiring myself on sites like Fiverr, where the site is an intermediary which manages the professional’s schedule, gives the user an interface that’s easy to use for finding all professionals of that area of expertise, scheduling and reserving an appointment with that professional, and finally, giving the ease of use to the client for paying.

This web application can also be used, and it’s the main inspiration for the creation of it, for public healthcare systems, or hospitals, to use. Because, in the country I come from, Chile, getting a doctor appointment at a public hospital requires you to go to a crowded hospital, wait for at least two hours until it's your turn, a reality that can be changed with something so simple like a webapp like mine.

## Technical Specifications

The web application consists on the back-end, written using Django, SQLite for the database, Django’s models for all the webapp’s models, custom backends for the authentication of two user classes, “Client” and “Professional”, pytz and ZoneInfo for timezone support, custom middleware for storing the user’s timezone, an API using Django’s ORM for all things relating appointments and the schedules of the professionals, and Stripe for payment processing.

The front-end consists on Django HTML Templates for the overall structure of the front-end, Bootstrap for rapid mobile-responsive UI development, and Vanilla JavaScript for the client-side logic, such as:

- Hiding and showing elements on certain occasions like on the register form and the client page for showing all appointments,
- handling form logic and API calls on certain scenarios like the system that displays all available appointments and the form that lets you appoint that appointment,
- getting the user’s timezone and storing it on a cookie,
- and the explosion effect on the index page.

More detail is given in the “Files Created” section below.

## Distinctiveness and Complexity

My web application stands out by its complexity on its inside, but an ease of use on the outside. This can be seen on the models of the app, where only the clean method for the Appointment class has 62 lines of code, validating and ensuring the correct functionality and timezone compatibility of the webapp, and following the semantics of the models, the webapp has 5 models, which two of them regulate the working days, the other the professions available for the professionals to choose, this last model was created with scalability in mind, because, for testing purposes there were only 5 professions, to make things simple, but later on to add more. The other models that were not mentioned are “Client” and “Professional”, in the next paragraph I’ll talk more about this design choice.

The webapp has custom backends for the authentication of the two “AbstractUser” classes, “Client” and “Professional”, this dual design was made and designed on the early stages of development, in order to make easier development later having the choice to add unique fields from each other, but still following the DRY principle, as it can be seen on the “Professional” class, with fields such as `timezone` and `working_days`.

As for timezone integration, the webapp has a custom middleware designed for the activation of it on the current thread. What it does is that on “layout.html”, there’s a script called `getUserTimezone` which uses the “ECMAScript Internationalization API” to get the user’s timezone and stores it as a string on a cookie called `django_timezone`, this is for the views to get it on a function called `get_timezone` that then is used in almost all sites of the app.

Also, the complexity of the webapp can be seen on the tests of the app, it has 425 lines of code, which only tries to validate the correct functionality of the back-end and also, the most complex piece of the code, the Appointment and Schedule API.

### Appointment and Schedule API

This piece of code resides on the utils file of the app, it consists of 7 functions and 377 well optimized lines of code, although all the functions on that file are well documented inside of it, I’ll explain what they do and why they add so much complexity into the project.

The first method, called `get_day_timestamps` does what its name suggests, it queries the Django ORM using as parameters the “Professional ID”, the day in question, the requesting user timezone and an optional argument used to add special items in the case that the function is used for the appointment scheduling system. This function returns a JSON-serializable dictionary for the other functions to use. This is the main function of the API and every other function, except two specific helper functions, are a wrapper of it in some way or another.

Then, there’s a helper method called `get_week`; what it does is that it takes as an optional argument any day and returns in a list the week of the given day.

After that, there comes the function `get_week_timestamps`, calling the `get_week` and `get_day_timestamps` and returns a dictionary with all the timestamps of any given professional for the week of the day given on the parameters.

The fourth function, `get_appointment_details`, queries the Django ORM, and returns a dictionary listing all the details of the appointment; this function doesn’t rely on the first mentioned method of the API.

Now, here comes the other helper function: `merge_timestamps`. This function does what its name suggests, it filters timestamps by their start time and if they’re an empty timestamp, the “professionals” field will merge, leaving one timestamp instead of two or more. This method is used in the next function: `get_available_timestamps`. Is used to get all the available timestamps of a certain profession on a certain day, and then all lists are passed sequentially to `merge_timestamps` in order to return a tidy and organized dictionary.

The last method is called `get_current_and_past_appointments` and it also doesn’t rely on the first function. It queries the ORM, filters the appointments by current and past, and gives the front-end a dictionary so it can dynamically render. It’s used when a client wants to see their appointments, because in the case of professionals, there’s `get_week_timestamps` which is more detailed.

### User Experience

All of this functions and the API itself could’ve been created more easily importing Python Libraries made for that specific purposes, but I decided that I would not use any other external libraries other than Stripe for the payments, because most of the project’s complexity relies on this file, an intermediate layer that its input is data that is completely confusing and downright obtuse for someone who’s not someone familiarized with programming, into something approachable for almost everyone who seen a phone or computer for at least once in their lifetime.

That’s why this webapp doesn’t rely for the user to input data that they may not understand, like timezones, and instead does it automatically, and makes the user expect that something like that has to be handled automatically. As I implicitly said in the third paragraph of this file, this project is made with User Experience as its number one priority. Proof of this is that the User Interface was made as the last component, having many iterations on it, asking my grandfathers to use it, and if it was easy and enjoyable enough for them enough to use.

The CSS is built with Bootstrap, which its paradigm is mobile first, paradigm that I followed to the letter, all of the webapp UIs were built using the “Mobile S” responsive setting of Edge Browser’s developer tools, and then accommodated to the default desktop view, in order to accommodate to the largest number of persons.

Also, Stripe’s implementation helped convert this platform, from one where you just can appoint an hour with a professional, into an all-in-one solution for both professionals and clients.

### Distinctiveness

As for the last two projects I’ve submitted, “Commerce” and “Network”, the main differences between those projects and this one, are:

1. Timezone awareness: this project from its beginning was made with timezone awareness in mind, and to make it work seamlessly no matter if you are in the United States, Uganda, China or any other country. The implementation was covered earlier in this text.
2. Usage of atomic transactions: atomic transactions are a concept of programming where all actions on that function are done, or none, so in case of an error, the changes made are rolled back and the database is in a stable state. This is implemented with the `@transaction.atomic` decorator on top of the function and then with the `transaction.atomic()` context manager. Atomic transactions are used on the payment system and the register page, both parts that require multiple changes to be done at once.
3. Use of custom backends and cookies: The usage of custom backends was made for the dual-model authentication system mentioned before. And custom cookies were used for storing the user’s timezone.

In conclusion, I can confidently say that my web application, “Scheduling System” is distinct and complex enough for submitting as my Final Project of CS50’s course on Web Programming due to the points detailed earlier.

## Files created

### Python files

- util.py: inside of it, there’s the Appointment and Schedule API which was discussed earlier,
- backends.py: contains the custom backends for Client and Professional authentication,
- timezones.py: has custom middleware for timezone integration,
- populate_professions and populate_working_days.py: because both professions and working days are models, in case of database flushing, both of these commands can populate the tables; it'll be used later while setting up the webapp.

### JavaScript files

- appointmentDetails.js: is used for fetching and displaying all details of a certain appointment and has the form logic for deletion of that appointment,
- appointmentScheduler.js: fetches all available appointments of all professionals on a certain day, renders the results and then handles the form that creates an appointment,
- appointmentTabManager.js: handles the tab that changes between current and past appointments on the Client’s “Your appointments” page,
- explosion.js: handles all the logic and calculations of the explosion effect that’s on the index page,
- getUserTimezone.js: gets the user’s timezone and stores it into a cookie,
- registerProfessionalManager.js: handles the showing of the additional fields when a professional is registering itself,
- scheduleRenderer.js: fetches and renders the professional weekly schedule.

### Images

- favicon.ico: schedule emoji for the favicon,
- user.png: image used on the navbar as an icon dropdown for the register, login, logout buttons.

### Miscellaneous

- explosion.css: styles the explosion effect on the index page,
- data1.json: a file that has the result of a call of `get_available_timestamps`,
- .env: has all of the environment variables of the project.

## How-To: Run the Web Application

1. Create a Stripe account and install Stripe’s CLI. [Install.](https://docs.stripe.com/stripe-cli#install)
2. Run `stripe login` and then `stripe listen --forward-to localhost:8000/webhooks/stripe`.
3. Copy both Stripe public and private keys and the Stripe webhook secret on their respective fields on the “.env” file.
4. Create a Python virtual environment using `python -m venv env`.
5. Move the “.env” file to the “env” directory.
6. Activate the virtual environment.
7. Run `pip install -r requirements.txt`.
8. Then, run `python manage.py populate_professions` and `python manage.py populate_working_days`.
9. Finally you can now run the test server and use the web application.
