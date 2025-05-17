# Samba-Web Backend

This is the backend component of the Samba-Web application, built with Django and Django REST Framework. It provides a REST API for managing Samba servers, users, groups, and shares.

## Development Setup

### Prerequisites

- Python 3.13 or higher
- [uv](https://github.com/astral-sh/uv) for dependency management

### Installation

1. Install dependencies:
   ```bash
   uv sync
   ```

2. Install development dependencies:
   ```bash
   uv pip install -e ".[dev]"
   ```

   Or use the Makefile:
   ```bash
   make install-dev
   ```

3. Run migrations:
   ```bash
   python manage.py migrate
   ```

4. Create a superuser (optional):
   ```bash
   python manage.py createsuperuser
   ```

5. Start the development server:
   ```bash
   python manage.py runserver
   ```

## API Endpoints

The backend provides the following main API endpoints:

- `/api/auth/` - Authentication endpoints
- `/api/samba/connections/` - Server connection management
- `/api/samba/users/` - Samba user management
- `/api/samba/groups/` - Samba group management
- `/api/samba/directories/` - Samba directory/share management

For detailed API documentation, run the development server and visit `/api/docs/`.

## Testing

### Unit Tests

Run the Django tests:
```bash
python manage.py test
```

To run tests with coverage:
```bash
coverage run --source='.' manage.py test
coverage report
```

### Integration Tests

Note: The integration tests for the Samba service have been removed as part of code cleanup. The infrastructure for running integration tests with Vagrant is still available if you want to add new integration tests in the future.

If you add new integration tests, you can use the following markers:
- `@pytest.mark.integration` - To mark a test as an integration test
- `@pytest.mark.slow` - To mark a test as slow-running

```bash
# Run only integration tests
pytest -xvs -m integration

# Run all tests except slow ones
pytest -xvs -m "not slow"
```

## Code Quality Tools

This project uses the following tools to maintain code quality:

### Black

[Black](https://black.readthedocs.io/) is used for code formatting. It enforces a consistent style by reformatting your code.

To run Black:
```bash
# Using the Makefile
make black

# Or directly
uvx black .
```

### Ruff

[Ruff](https://docs.astral.sh/ruff/) is a fast Python linter that checks your code for errors, style issues, and other problems.

To run Ruff:
```bash
# Using the Makefile
make ruff

# To automatically fix issues
make ruff-fix

# Or directly
uvx ruff check .
uvx ruff check --fix .
```

## Configuration

The configuration for Black and Ruff is in the `pyproject.toml` file. The main settings are:

- Line length: 120 characters
- Python version: 3.13
- Enabled linting rules: E (pycodestyle), F (pyflakes), B (bugbear), I (isort)

## Project Structure

- `main/` - Django project settings
- `auth_app/` - Authentication and user management
- `samba_manager/` - Main application for Samba server management
  - `models.py` - Database models for server connections, users, groups, and directories
  - `services/` - Service classes for interacting with Samba servers
  - `views.py` - API views for the REST endpoints
  - `serializers.py` - Serializers for the API
  - `urls.py` - URL routing for the API

## Deployment

For production deployment:

1. Set appropriate environment variables:
   - `DJANGO_SECRET_KEY` - A secure secret key
   - `DJANGO_DEBUG` - Set to False
   - `ALLOWED_HOSTS` - Comma-separated list of allowed hosts

2. Configure a production-ready database (PostgreSQL recommended).

3. Use a WSGI server like Gunicorn:
   ```bash
   gunicorn main.wsgi:application
   ```

4. Set up a reverse proxy (Nginx or Apache) in front of the WSGI server.

5. Configure SSL/TLS for secure connections.

For detailed deployment instructions, refer to the [Django deployment documentation](https://docs.djangoproject.com/en/5.0/howto/deployment/).
