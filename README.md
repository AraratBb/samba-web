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
- Node.js 18+ and Yarn for frontend development
- Vagrant and VirtualBox/VMware for Samba development environment

### Backend Development

The backend is built with Django and provides a REST API for the frontend. See the [backend README](backend/README.md) for detailed instructions on setup, configuration, and development.

### Frontend Development

The frontend is built with Nuxt.js 3. See the [frontend README](frontend/README.md) for detailed instructions on setup, configuration, and development.

### Samba Development Environment

The project includes a Vagrant configuration for setting up a Samba development environment. This allows you to test the application against real Samba servers without needing to configure them manually.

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

## Testing Information

### Backend Testing

Run the Django tests:
```bash
cd backend
python manage.py test
```

### Frontend Testing

Run the Nuxt.js tests:
```bash
cd frontend
yarn test
```

## Code Quality Tools

This project uses the following tools to maintain code quality:

### Black

[Black](https://black.readthedocs.io/) is used for Python code formatting with a line length of 120 characters.

### Ruff

[Ruff](https://docs.astral.sh/ruff/) is a fast Python linter that checks for errors, style issues, and other problems.

## Makefile Commands

A Makefile is provided in the backend directory to simplify common development tasks:

```bash
# Show available commands
make help

# Install development dependencies
make install-dev

# Run ruff to check code
make ruff

# Run ruff to fix issues automatically
make ruff-fix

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
   ```

2. Write tests for new features and ensure all tests pass before submitting changes.

3. Follow the existing code structure and naming conventions.

4. Document your code with docstrings and update the README files as needed.

5. Create meaningful commit messages that describe the changes you've made.

6. Submit pull requests against the main branch for review.
