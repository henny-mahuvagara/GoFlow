
# GoFlow — Real-Time Mobility & Delivery Platform

GoFlow is a full-stack urban mobility platform designed to simplify ride booking, journey management, and user account management through a modern, responsive web interface.

The project combines frontend web technologies, Django backend development, REST APIs, relational databases, and cloud-based deployment into an integrated application.

## Live Demonstration

- **Live Website:** https://goflow-6fu3.onrender.com/
- **GitHub Repository:** https://github.com/henny-mahuvagara/GoFlow

> The application is hosted on Render's free tier. The initial request may take 50 seconds or more after a period of inactivity.

---

## 1. Project Overview

GoFlow is designed around the concept of connected urban mobility, providing users with a centralized platform for booking rides, managing journeys, and maintaining personalized accounts.

The project demonstrates the practical implementation of full-stack web development, database management, authentication, CRUD operations, REST APIs, media handling, version control, and cloud deployment.

### Project Objectives

- Develop a responsive and user-friendly mobility platform.
- Implement secure user authentication and authorization.
- Perform database-driven CRUD operations.
- Integrate Django with frontend technologies.
- Implement REST API functionality.
- Provide persistent cloud-based profile image storage.
- Deploy a functional full-stack application to the cloud.

---

## 2. Key Features

### User Authentication

- User registration and account creation.
- Secure login and logout.
- Password validation.
- Session-based authentication.
- User-specific access to ride bookings.
- Django administration panel.

### Ride Booking and Management

- Create new ride bookings.
- Select pickup and destination locations.
- Select available ride types.
- View personal ride bookings.
- Edit existing ride bookings.
- Cancel ride bookings.
- View ride status and tracking interface.
- Access ride receipts.

### User Profile Management

- View and update profile information.
- Upload profile pictures.
- Replace existing profile pictures.
- Remove profile pictures.
- Image validation.
- Default avatar fallback.
- Persistent cloud-based image storage using Cloudinary.

### Additional Interfaces

- Wallet interface.
- Safety interface.
- Captain interface.
- Responsive navigation.
- Interactive frontend components.

### Backend and Database

- Django ORM.
- Django REST Framework.
- Relational database management.
- CRUD operations.
- User-specific data filtering.
- Database migrations.
- Administrative data management.

### Cloud Deployment

- Render web service hosting.
- PostgreSQL production database.
- Cloudinary media storage.
- Gunicorn WSGI server.
- WhiteNoise static file management.
- Environment-based configuration.
- Automatic deployment through GitHub integration.

---

## 3. Technology Stack

| Layer | Technology |
|---|---|
| Frontend | HTML5, CSS3, JavaScript |
| UI Framework | Bootstrap 5.3.3 |
| Icons | Bootstrap Icons |
| Typography | Plus Jakarta Sans |
| Backend | Python, Django |
| API Framework | Django REST Framework |
| Local Database | SQLite |
| Production Database | PostgreSQL |
| Database Driver | Psycopg |
| Media Storage | Cloudinary |
| Image Processing | Pillow |
| Application Server | Gunicorn |
| Static File Management | WhiteNoise |
| Environment Management | python-dotenv |
| Database Configuration | dj-database-url |
| Cloud Hosting | Render |
| Version Control | Git and GitHub |
| Development Environment | Visual Studio Code |

---

## 4. System Architecture

```mermaid
flowchart TD
    A[User / Web Browser] --> B[Render Web Service]
    B --> C[Gunicorn WSGI Server]
    C --> D[Django Application]

    D --> E[Django REST Framework]
    D --> F[Django ORM]
    D --> G[WhiteNoise]
    D --> H[Cloudinary Storage]

    F --> I[(PostgreSQL Database)]
    G --> J[CSS, JavaScript and Static Assets]
    H --> K[Uploaded Profile Images]

    L[GitHub Repository] -->|Auto-Deploy| B
```

### Architecture Overview

1. Users interact with GoFlow through a web browser.
2. Render hosts the Django application.
3. Gunicorn processes incoming requests through Django's WSGI interface.
4. Django handles application logic, authentication, templates, and API requests.
5. Django ORM communicates with the configured relational database.
6. WhiteNoise serves static assets such as CSS and JavaScript.
7. Cloudinary stores uploaded profile images independently of Render's temporary filesystem.
8. GitHub integration automatically deploys new commits to the main branch.

---

## 5. Project Structure

The following is a simplified representation of the project structure.

```text
GoFlow/
│
├── frontend/
│   ├── index.html
│   ├── css/
│   │   ├── style.css
│   │   ├── auth.css
│   │   ├── booking.css
│   │   └── profile.css
│   │
│   └── js/
│       ├── script.js
│       ├── auth.js
│       ├── booking.js
│       └── profile.js
│
├── backend/
│   ├── goflow/
│   │   ├── __init__.py
│   │   ├── apps.py
│   │   ├── settings.py
│   │   ├── urls.py
│   │   ├── asgi.py
│   │   └── wsgi.py
│   │
│   ├── core/
│   │   ├── migrations/
│   │   ├── templates/
│   │   │   └── core/
│   │   │       ├── base.html
│   │   │       ├── index.html
│   │   │       ├── login.html
│   │   │       ├── signup.html
│   │   │       ├── ride-booking.html
│   │   │       ├── rides.html
│   │   │       ├── edit_ride.html
│   │   │       ├── track_ride.html
│   │   │       ├── ride_receipt.html
│   │   │       ├── profile.html
│   │   │       ├── wallet.html
│   │   │       ├── captain.html
│   │   │       └── safety.html
│   │   │
│   │   ├── admin.py
│   │   ├── apps.py
│   │   ├── models.py
│   │   ├── services.py
│   │   ├── views.py
│   │   ├── urls.py
│   │   └── tests.py
│   │
│   ├── manage.py
│   └── requirements.txt
│
├── .gitignore
└── README.md
```

Local environment files, virtual environments, databases, generated static files, and uploaded media are excluded from version control.

---

## 6. Visual Design System

GoFlow follows the **Urban Flow Light** design theme, combining clean white backgrounds, modern typography, mobility-inspired graphics, and responsive layouts.

| Design Element | Value |
|---|---|
| Theme | Urban Flow Light |
| Primary White | `#FFFFFF` |
| Background | `#F8FAFC` |
| Navy | `#0F172A` |
| Orange | `#FF6B2C` |
| Cyan | `#18BFEF` |
| Green | `#22C55E` |
| Font Family | Plus Jakarta Sans |

The interface uses semantic HTML, Bootstrap components, custom CSS, responsive navigation, and JavaScript-based interactions.

---

## 7. Local Installation and Setup

### Prerequisites

- Python 3.12
- Git
- pip
- Visual Studio Code or another code editor
- A modern web browser

### Step 1: Clone the Repository

```bash
git clone https://github.com/henny-mahuvagara/GoFlow.git
cd GoFlow
```

### Step 2: Navigate to the Backend

```bash
cd backend
```

### Step 3: Create a Virtual Environment

```bash
python -m venv venv
```

Activate the virtual environment on Windows:

```cmd
venv\Scripts\activate
```

For macOS or Linux:

```bash
source venv/bin/activate
```

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 5: Generate a Django Secret Key

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Create a `.env` file inside the `backend` directory.

Add the generated secret key and local development configuration:

```dotenv
DJANGO_SECRET_KEY=your_generated_secret_key
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
```

Replace the placeholder with the generated secret key.

SQLite is used automatically when `DATABASE_URL` is not configured.

### Step 6: Apply Database Migrations

```bash
python manage.py migrate
```

### Step 7: Create an Administrator Account

```bash
python manage.py createsuperuser
```

Follow the prompts to create the administrator username, email, and password.

### Step 8: Verify the Configuration

```bash
python manage.py check
```

### Step 9: Start the Development Server

```bash
python manage.py runserver
```

Access the application at:

- Homepage: http://127.0.0.1:8000/
- Administration: http://127.0.0.1:8000/admin/

---

## 8. Environment Variables

GoFlow uses environment variables to separate sensitive credentials from the application source code.

| Variable | Purpose |
|---|---|
| `DJANGO_SECRET_KEY` | Django cryptographic secret key |
| `DJANGO_DEBUG` | Enables or disables debug mode |
| `DJANGO_ALLOWED_HOSTS` | Allowed application hostnames |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Trusted origins for CSRF protection |
| `DATABASE_URL` | PostgreSQL connection URL |
| `CLOUDINARY_CLOUD_NAME` | Cloudinary cloud name |
| `CLOUDINARY_API_KEY` | Cloudinary API key |
| `CLOUDINARY_API_SECRET` | Cloudinary API secret |
| `RENDER_EXTERNAL_HOSTNAME` | Render-provided application hostname |
| `PYTHON_VERSION` | Python runtime version on Render |

### Security Practices

- Sensitive credentials are stored in environment variables.
- The `.env` file is excluded from Git version control.
- Debug mode is disabled in production.
- Secure session and CSRF cookies are enabled in production.
- Production hostnames are configured through environment variables.
- User authentication is managed through Django's authentication system.

Never commit actual secret keys, database credentials, or Cloudinary API secrets to GitHub.

---

## 9. Database Configuration

GoFlow supports different database configurations for development and production.

### Local Development

SQLite is used for local development because it provides a lightweight database without requiring a separate database server.

### Production Environment

PostgreSQL is used in production to store relational application data, including:

- User accounts.
- Ride bookings.
- Ride information and statuses.
- User profile information.
- Profile image references.

The production database connection is configured through the `DATABASE_URL` environment variable.

Django ORM and database migrations provide a consistent database management approach across both environments.

---

## 10. Cloudinary Media Storage

GoFlow integrates Cloudinary for persistent profile image storage.

Render's temporary filesystem is not suitable for retaining uploaded media across deployments. Cloudinary addresses this limitation by storing uploaded images externally.

### Supported Media Operations

- Profile image upload.
- Profile image replacement.
- Profile image removal.
- Image validation.
- Default avatar fallback.
- Image retention across application redeployments.

### Configuration

To enable Cloudinary locally, add the following variables to `backend/.env`:

```dotenv
CLOUDINARY_CLOUD_NAME=your_cloud_name
CLOUDINARY_API_KEY=your_api_key
CLOUDINARY_API_SECRET=your_api_secret
```

When all three credentials are configured, Django uses Cloudinary for media storage.

Without Cloudinary credentials, Django uses local filesystem storage.

Static files continue to be served through WhiteNoise in production.

---

## 11. Production Deployment on Render

GoFlow is deployed using a Render Python web service connected to the GitHub repository.

### Deployment Configuration

| Setting | Value |
|---|---|
| Hosting Platform | Render |
| Runtime | Python 3 |
| Python Version | 3.12.2 |
| Branch | main |
| Root Directory | Repository root |
| Production Database | PostgreSQL |
| Application Server | Gunicorn |
| Media Storage | Cloudinary |
| Static Files | WhiteNoise |
| Auto-Deploy | Enabled |

### Build Command

```bash
cd backend && pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate
```

### Start Command

```bash
cd backend && gunicorn goflow.wsgi:application --bind 0.0.0.0:$PORT --workers 1 --timeout 60
```

### Production Environment Variables

Configure the following variables in the Render dashboard:

```dotenv
DJANGO_SECRET_KEY=your_production_secret_key
DJANGO_DEBUG=False
DATABASE_URL=your_postgresql_connection_url
PYTHON_VERSION=3.12.2
CLOUDINARY_CLOUD_NAME=your_cloud_name
CLOUDINARY_API_KEY=your_api_key
CLOUDINARY_API_SECRET=your_api_secret
```

Render automatically provides its external hostname environment variable.

### Continuous Deployment

The Render web service is connected to the GitHub repository.

Whenever changes are pushed to the main branch, Render automatically starts a new deployment.

---

## 12. Git Version Control Workflow

GoFlow uses Git and GitHub for source code management and feature development.

### Branch Structure

| Branch | Purpose |
|---|---|
| `main` | Stable application and production deployment |
| `feature-crud` | CRUD feature development |

### Development Workflow

Create a new feature branch:

```bash
git switch -c feature-name
```

Check modified files:

```bash
git status
```

Stage the intended changes:

```bash
git add path/to/modified-file
```

Review staged changes:

```bash
git diff --cached
```

Commit changes:

```bash
git commit -m "Describe the implemented feature"
```

Push the feature branch:

```bash
git push -u origin feature-name
```

Merge completed changes into the main branch:

```bash
git switch main
git pull origin main
git merge feature-name
git push origin main
```

Pushing changes to the main branch triggers automatic deployment on Render.

---

## 13. Testing and Validation

GoFlow has undergone manual functional testing in both local and production environments.

| Test Case | Result |
|---|---|
| Homepage loading | Passed |
| Responsive frontend assets | Passed |
| User registration | Passed |
| User login and logout | Passed |
| Ride booking creation | Passed |
| Ride booking display | Passed |
| Ride booking modification | Passed |
| Ride cancellation | Passed |
| Ride tracking interface | Passed |
| Ride receipt display | Passed |
| User profile functionality | Passed |
| Profile image upload | Passed |
| Profile image replacement | Passed |
| Profile image removal | Passed |
| Cloudinary media storage | Passed |
| Production admin access | Passed |
| Render automatic deployment | Passed |
| Image persistence after redeployment | Passed |
| Database record persistence after redeployment | Passed |

### Django System Check

```bash
python manage.py check
```

### Dependency Verification

```bash
pip check
```

Both checks completed successfully during development.

---

## 14. Project Development Progression

GoFlow was developed incrementally as part of a Full-Stack Web Development academic project.

| Stage | Implementation |
|---|---|
| 1 | Responsive homepage using HTML, CSS, and Bootstrap |
| 2 | JavaScript interactivity and ride booking interface |
| 3 | Django backend and REST Framework integration |
| 4 | Dynamic Django templates |
| 5 | Database-driven CRUD operations |
| 6 | User authentication and session management |
| 7 | User profiles and media handling |
| 8 | User-specific data filtering and ride management |
| 9 | GitHub integration and cloud deployment |
| 10 | PostgreSQL and persistent Cloudinary media integration |

The application progressed from a static frontend prototype to a deployed full-stack web application.

---

## 15. Future Enhancements

Potential improvements include:

- Live GPS tracking and map integration.
- Real-time driver location updates.
- Automated driver and passenger matching.
- Package delivery booking and management.
- Online payment gateway integration.
- Real-time notifications.
- WebSocket-based ride status updates.
- AI-powered ride demand forecasting.
- Intelligent route optimization.
- Estimated arrival time prediction.
- Dynamic fare estimation.
- Mobility analytics dashboards.
- Expanded automated testing.
- Long-term production database hosting.

---

## 16. Current Limitations

- The application is hosted on Render's free tier, which may introduce cold-start delays.
- Free PostgreSQL hosting is subject to provider retention and expiration policies.
- Cloudinary storage is subject to account usage limits.
- Live GPS tracking, automated driver matching, and payment processing are future enhancements.
- The current application is an academic and portfolio-oriented implementation rather than a commercial mobility service.

---

## 17. Developer

**Mahuvagara Henny Dharmeshkumar**

M.Sc. Data Science  
CHRIST (Deemed to be University), Bengaluru

- GitHub: https://github.com/henny-mahuvagara
- Project Repository: https://github.com/henny-mahuvagara/GoFlow
- Live Application: https://goflow-6fu3.onrender.com/

---

## 18. Acknowledgements

This project was developed as part of the Full-Stack Web Development academic curriculum to demonstrate practical knowledge of frontend development, backend programming, database management, REST APIs, version control, and cloud deployment.

---

**GoFlow — Connecting Journeys, Simplifying Mobility.**
