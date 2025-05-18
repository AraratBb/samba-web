# Samba-Web

A web application for managing Samba servers. This project provides a comprehensive web interface for creating and managing Samba shares, users, and permissions across multiple servers.

## Project Structure

- `backend/` - Django backend application with REST API
- `frontend/` - Nuxt.js frontend application
- `infra/` - Infrastructure configuration files for development and deployment

## Development

### Prerequisites

- Python 3.13 or higher
- [uv](https://github.com/astral-sh/uv) for Python dependency management
- Node.js 18+ and Yarn 1.22+ for frontend development
- Vagrant and VirtualBox/VMware for Samba development environment

### Backend Development

The backend is built with Django 5.2.1+ and provides a REST API for the frontend. See the [backend README](backend/README.md) for detailed instructions on setup, configuration, and development.

Key dependencies:
- Django 5.2.1+
- Django REST Framework 3.14.0+
- Paramiko 3.5.1+ (for SSH connections to Samba servers)

### Frontend Development

The frontend is built with Nuxt.js 3.17+ and Vue 3.5+. See the [frontend README](frontend/README.md) for detailed instructions on setup, configuration, and development.

Key dependencies:
- Nuxt.js 3.17+
- Vue 3.5+
- Vuetify 3.5+
- ESLint 9.26+
- Prettier 3.5+

### Samba Development Environment

The project includes a Vagrant configuration for setting up a Samba development environment. This allows you to test the application against real Samba servers without needing to configure them manually.

- Uses Ubuntu 24.04 as the base OS
- Configurable for multiple VMs with different IPs
- Exposes a public share at `/srv/samba/public`

See the [Samba environment README](infra/samba/README.md) for detailed instructions on setup and usage.

## Build/Configuration Instructions

### Setting Up the Development Environment

1. **Clone the repository**:
   ```bash
   git clone https://github.com/yourusername/samba-web.git
   cd samba-web
   ```

2. **Set up the backend**:
   ```bash
   cd backend
   uv sync
   python manage.py migrate
   python manage.py runserver
   ```

3. **Set up the frontend**:
   ```bash
   cd frontend
   yarn install
   yarn dev
   ```

4. **Set up the Samba environment** (optional):
   ```bash
   cd infra/samba
   vagrant up
   ```

   For multiple VMs:
   ```bash
   N=3 vagrant up
   ```
   This will create 3 VMs with IPs 192.168.56.101, 192.168.56.102, and 192.168.56.103.

## Testing Information

### Backend Testing

Run the Django tests:
```bash
cd backend
python manage.py test
```

The project uses pytest for more advanced testing features:
```bash
cd backend
uvx pytest
```

### Frontend Testing

Run the frontend linting and formatting:
```bash
cd frontend
yarn lint
yarn format
```

## Code Quality Tools

This project uses the following tools to maintain code quality:

### Black

[Black](https://black.readthedocs.io/) is used for Python code formatting with a line length of 120 characters.

```bash
cd backend
uvx black .
```

### Ruff

[Ruff](https://docs.astral.sh/ruff/) is a fast Python linter that checks for errors, style issues, and other problems.

```bash
cd backend
uvx ruff check --fix .
```

### ESLint and Prettier

The frontend uses ESLint and Prettier for code quality:

```bash
cd frontend
yarn lint
yarn format
```

## Makefile Commands

A Makefile is provided in the backend directory to simplify common development tasks:

```bash
# Show available commands
make help

# Run ruff to check and fix code
make ruff

# Run black to format code
make black
```

## Contributing

When contributing to this project, please follow these guidelines:

1. Use the code quality tools to maintain consistent code style:
   ```bash
   cd backend
   make ruff
   make black

   cd frontend
   yarn lint
   yarn format
   ```

2. Write tests for new features and ensure all tests pass before submitting changes.

3. Follow the existing code structure and naming conventions.

4. Document your code with docstrings and update the README files as needed.

5. Create meaningful commit messages that describe the changes you've made.

6. Submit pull requests against the main branch for review.

7. Use % syntax for logging in Python code. Example: `logger.debug("Value: %s", val)`

8. Run `uv lock` command after adding new dependency, and `uv sync` after that.

9. Use double quotes for strings in Python code.
