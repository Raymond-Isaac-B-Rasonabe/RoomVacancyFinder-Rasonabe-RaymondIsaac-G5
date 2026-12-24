# Classroom Vacancy Finder

A Django web application that helps students and staff find currently vacant rooms on campus through user-submitted reports. It is built for the CSIT327 Information Management 2 project.

Finding a free room gets harder as enrollment grows, especially during brownouts when air-conditioned rooms become limited. Users report whether a room is vacant and what type it is (air-conditioned or open-windowed), and everyone else can search those reports by building, floor, room type, date and time.

## Deployment

**Live site:** https://roomvacancyfinder-rasonabe-raymondisaac.onrender.com

The site runs on Render's free tier, so it sleeps when idle. The first load after a pause can take a minute.

**Sample data:** buildings, rooms and vacancy reports are loaded in Supabase. Choose a date with reports in the search form (or submit a new report) to see results.

### Test accounts

These are test accounts for grading only. The passwords are not used anywhere else.

| Role | Username | Password |
|---|---|---|
| Admin | `superadmin` | `1@Rsuccondeez@1` |
| Student | `hello` | `1@Rsuccondeez@1` |

## Core feature: Vacancy Reporting and Search

| Role | What they can do |
|---|---|
| Student / Staff | Create vacancy reports, search for vacant rooms, view their own reports, edit or delete their own reports |
| Admin | Search for vacant rooms, view all reports on the admin dashboard, delete any report, manage buildings and rooms in the Django admin |

How it works:

1. A student or staff member opens **Report a room**, picks a building, floor and room, the room type, whether it is vacant, the date (today automatically, or a chosen date) and a time slot between 8:00 AM and 7:00 PM.
2. The report is saved to PostgreSQL (Supabase) and linked to the user who created it.
3. Any logged-in user opens **Find rooms** and filters by building, floor, room type, date and time. Results list building, floor, room, room type, vacant time and reporter.
4. Reporters manage their reports from their dashboard. Admins see all reports on the admin dashboard.

Rooms in inactive buildings (for example laboratory-only buildings or buildings under renovation) and inaccessible rooms can't be reported or searched.

## Standard features

- Account registration with validation and hashed passwords
- Login and logout with error and success messages
- Role-based dashboards (student/staff and admin)
- User profile (view and edit your own details, and change password for all roles)

## Hardening

- Server-side validation and business rules on every core feature form
- Login and role checks in the views, and ownership checks on every record
- CSRF protection on every POST form, with delete and logout using POST only
- Custom 404 and 500 pages
- Database constraints, protected deletes, and transactions for saves
- Automated tests for the core feature

## Tech stack

- Python and Django (templates for the frontend)
- PostgreSQL hosted on Supabase (SQLite is not used)
- gunicorn and WhiteNoise for production
- `psycopg2-binary`, `dj-database-url`, `python-dotenv`

## Run it locally

You need Python 3, Git, and a Supabase project.

1. **Clone the repository**

   ```bash
   git clone https://github.com/Raymond-Isaac-B-Rasonabe/RoomVacancyFinder-Rasonabe-RaymondIsaac-G5.git
   cd RoomVacancyFinder-Rasonabe-RaymondIsaac-G5
   ```

2. **Create and activate a virtual environment**

   ```bash
   python -m venv venv
   venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
   ```

3. **Install the dependencies**

   ```bash
   pip install -r requirements.txt
   ```

4. **Create a `.env` file** in the same folder as `manage.py` (see the table below). Use the **Session pooler** connection string from Supabase (the **Connect** button in your project). `.env` is listed in `.gitignore` and must never be committed.

5. **Apply the migrations**

   ```bash
   python manage.py migrate
   ```

6. **Create an admin account**

   ```bash
   python manage.py createsuperuser
   ```

   Superusers automatically get the admin role.

7. **Run the server**

   ```bash
   python manage.py runserver
   ```

   Open http://127.0.0.1:8000/.

8. **Add buildings and rooms.** Log in as the admin, open http://127.0.0.1:8000/admin/, and add buildings and rooms under **Vacancies**. Students can then report them.

### Environment variables

| Variable | Description |
|---|---|
| `SECRET_KEY` | Django secret key. Use a long random string |
| `DEBUG` | `True` for development, `False` in production |
| `DATABASE_URL` | Supabase Session pooler connection string, in the form `postgresql://postgres.<project-ref>:<password>@<host>:5432/postgres`. URL-encode special characters in the password |
| `ALLOWED_HOSTS` | Optional locally. Comma-separated hosts, e.g. `localhost,127.0.0.1` |
| `PYTHON_VERSION` | Set on Render only. A Python version that Render supports |

## Running the tests

```bash
python manage.py test
```

The tests use the database settings in `.env`. Django creates a temporary test database on the same server and removes it when the run finishes, so your real data is not touched.

## Deployment steps

These are the steps used to deploy the project.

1. **Prepare the database.** Create a Supabase project, copy the **Session pooler** connection string (it works over IPv4), and apply the migrations with `python manage.py migrate`.
2. **Production settings.** `SECRET_KEY`, `DEBUG` and `DATABASE_URL` are read from environment variables. The allowed hosts and trusted CSRF origins include the Render domain. WhiteNoise serves static files, and on Render the site redirects HTTP to HTTPS and marks cookies secure.
3. **Build script.** `build.sh` installs the requirements, runs `collectstatic` and applies the migrations.
4. **Create the Render web service.** Connect the GitHub repository and use these settings:
   - Branch: `main`
   - Build command: `bash build.sh`
   - Start command: `gunicorn ClassroomVacancyFinder.wsgi:application`
   - Instance type: Free
5. **Set the environment variables** in Render: `SECRET_KEY`, `DEBUG=False`, `DATABASE_URL` and `PYTHON_VERSION`.
6. **Create the accounts.** The admin account is created with `createsuperuser` against the same database, and the student account is registered through the live site.
7. **Verify the live site** in a private window: HTTPS works, login works, the core feature works, and an invalid URL shows the custom 404 page.

## Branching strategy

- `main`: stable code only, changed only through pull requests from `develop`
- `develop`: integration branch
- `feature/<name>`, `fix/<issue>`, `hardening/<area>`, `test/<area>`, `deploy/<task>`: work branches created from `develop`

Work branches are merged into `develop` by pull request, and `develop` is merged into `main` when an increment is complete. Merged branches are not deleted.

## Project structure

```
accounts/                  custom user model, roles, registration, login, dashboards, profile
vacancies/                 buildings, rooms, vacancy reports, search, tests
templates/                 Django templates
ClassroomVacancyFinder/    project settings and URL configuration
docs/                      project reports (PDF) and the Final SRS (DOCX)
build.sh                   Render build script
```

## Known limitations and future work

- Reports are not yet confirmed or disputed by other users
- Emails are not verified at registration
- No analytics dashboard or official room schedules yet
- Free hosting sleeps when idle, and the free database pauses after a period of inactivity

## Author

Raymond Isaac Rasonabe, CSIT327 G5
