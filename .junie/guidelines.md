# Samba-Web Development Guidelines

This document provides guidelines and instructions for developing and testing the Samba-Web project.

## Build/Configuration Instructions

### Prerequisites

- Python 3.13 or higher
- Django 5.2.1 or higher
- Node.js and Yarn (for frontend development)
- Vagrant (for Samba development environment)
- VirtualBox or VMware (for VM provisioning)

### Setting Up the Development Environment

#### Backend Setup

1. **Install uv**:
   If you don't have uv installed, you can install it using:
   ```bash
   # Using pip
   pip install uv

   # Using curl (Unix/macOS)
   curl -LsSf https://astral.sh/uv/install.sh | sh

   # Using PowerShell (Windows)
   irm https://astral.sh/uv/install.ps1 | iex
   ```

2. **Install Python Dependencies**:
   ```bash
   # Navigate to the backend directory
   cd backend

   # Using uv (recommended)
   uv sync
   ```

3. **Run Django Development Server**:
   ```bash
   cd backend
   python manage.py runserver
   ```
   
### Python code style
Use % syntax for logging. Example: logger.debug("Value: %s", val)
Run `uv lock` command after adding new dependency, and `uv sync` after that.
User double quotes for strings

#### Frontend Setup

1. **Install Node.js Dependencies**:
   ```bash
   # Navigate to the frontend directory
   cd frontend

   # Install dependencies using Yarn
   yarn install
   ```

2. **Run Nuxt Development Server**:
   ```bash
   cd frontend
   yarn dev
   ```

#### Samba Development Environment

1. **Setting Up the Samba Environment**:
   ```bash
   cd infra/samba

   # For VirtualBox
   vagrant up

   # For VMware
   vagrant up --provider=vmware_desktop
   ```

   This will provision an Ubuntu 24.04 VM with Samba installed and configured.

2. **Samba Configuration**:
   - The Samba configuration is stored in `infra/samba/config/smb.conf`
   - The VM exposes a public share at `/srv/samba/public`
   - The VM is accessible at IP `192.168.56.101` (or higher if multiple VMs are provisioned)

3. **Multiple VM Setup**:
   You can provision multiple Samba VMs by setting the `N` environment variable:
   ```bash
   N=3 vagrant up
   ```
   This will create 3 VMs with IPs 192.168.56.101, 192.168.56.102, and 192.168.56.103.

### Dependency Management

#### Backend Dependencies (uv)

This project uses uv for Python dependency management. Here are some common commands:

```bash
# Navigate to the backend directory
cd backend

# Add a new dependency
uv add package_name

# Add a development dependency
uv add --dev package_name

# Update dependencies
uv sync

# Generate requirements.txt (if needed)
uv pip freeze > requirements.txt
```

The project's dependencies are defined in `backend/pyproject.toml` and locked in `backend/uv.lock`.
Always commit the `uv.lock` file to version control to ensure consistent environments.

#### Frontend Dependencies (Yarn)

This project uses Yarn for frontend dependency management. Here are some common commands:

```bash
# Navigate to the frontend directory
cd frontend

# Add a new dependency
yarn add package_name

# Add a development dependency
yarn add --dev package_name

# Update dependencies
yarn upgrade

# Run scripts defined in package.json
yarn build
yarn dev
```

## Testing Information

### Backend Testing

The project will use Django's testing framework for backend tests. To run tests:

```bash
cd backend
python manage.py test
```

To create a new test:

1. Create a new file in the appropriate app's `tests` directory with the naming convention `test_*.py`
2. Import Django's TestCase class and write your tests

Example:

```python
from django.test import TestCase
from your_app.models import YourModel

class YourModelTests(TestCase):
    def setUp(self):
        # Setup code
        YourModel.objects.create(name="test")

    def test_your_model_method(self):
        # Test code
        model = YourModel.objects.get(name="test")
        self.assertEqual(model.some_method(), expected_value)
```

### Frontend Testing

Frontend testing will be implemented using Vue Test Utils and Jest. More details will be added as the frontend testing infrastructure is set up.

## Additional Development Information

### Project Structure

- `backend/`: Contains the Django backend code
  - `main/`: Main Django project settings
  - `manage.py`: Django management script
  - `pyproject.toml`: Backend dependencies configuration
  - `uv.lock`: Lock file for backend dependencies

- `frontend/`: Contains the Nuxt.js frontend code
  - `app.vue`: Main Vue application file
  - `nuxt.config.ts`: Nuxt configuration
  - `package.json`: Frontend dependencies configuration
  - `public/`: Static files
  - `server/`: Server-side code

- `infra/`: Infrastructure configuration
  - `samba/`: Contains Vagrant configuration for the Samba development environment

### Django Integration

The project uses Django 5.2.1 or higher for the backend. The Django project has been set up with:

- Main project settings in `backend/main/settings.py`
- URL configuration in `backend/main/urls.py`

To create new Django apps:

```bash
cd backend
python manage.py startapp app_name
```

### Frontend Integration

The project uses Nuxt 3 for the frontend. The Nuxt project has been set up with:

- Main application in `frontend/app.vue`
- Nuxt configuration in `frontend/nuxt.config.ts`

To build the frontend for production:

```bash
cd frontend
yarn build
```

### Code Style

#### Backend (Python)

Follow PEP 8 guidelines for Python code style. Consider using tools like:
- Black for code formatting
- Flake8 for linting
- isort for import sorting

#### Frontend (JavaScript/TypeScript)

Follow the Vue.js style guide for frontend code. Consider using tools like:
- ESLint for linting
- Prettier for code formatting

### Future Development

As the project evolves, consider:
- Adding Django REST framework for API development
- Implementing Vuetify 3 for the frontend UI components
- Setting up CI/CD pipelines for automated testing and deployment
- Implementing authentication and authorization