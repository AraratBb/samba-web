# Samba-Web Frontend

This is the frontend component of the Samba-Web application, built with Nuxt.js 3. It provides a user-friendly interface for managing Samba servers, users, groups, and shares.

## Features

- Dashboard with server status overview
- Server connection management
- Samba user and group management
- Directory/share creation and configuration
- Permission management
- Responsive design for desktop and mobile

## Development Setup

### Prerequisites

- Node.js 18 or higher
- Yarn package manager
- Backend API running (see [backend README](../backend/README.md))

### Installation

1. Install dependencies:

```bash
# Using yarn (recommended)
yarn install
```

2. Configure environment variables:

Create a `.env` file in the frontend directory with the following variables:

```
NUXT_PUBLIC_API_BASE=http://localhost:8000/api
```

3. Start the development server:

```bash
yarn dev
```

The application will be available at `http://localhost:3000`.

## Project Structure

- `app.vue` - Main application entry point
- `layouts/` - Page layouts
- `pages/` - Application pages
- `components/` - Reusable Vue components
- `services/` - API service modules
- `plugins/` - Nuxt plugins
- `public/` - Static assets

## Key Components

- **Authentication** - Handles user login, registration, and session management
- **ServerManager** - Manages Samba server connections
- **UserManager** - Manages Samba users and groups
- **ShareManager** - Manages Samba directories and shares

## API Integration

The frontend communicates with the backend API using the services in the `services/` directory. The main API endpoints are:

- `/api/auth/` - Authentication endpoints
- `/api/samba/connections/` - Server connection management
- `/api/samba/users/` - Samba user management
- `/api/samba/groups/` - Samba group management
- `/api/samba/directories/` - Samba directory/share management

## Testing

Run the tests:

```bash
yarn test
```

## Building for Production

Build the application for production:

```bash
yarn build
```

Preview the production build locally:

```bash
yarn preview
```

## Deployment

For production deployment:

1. Build the application:
   ```bash
   yarn build
   ```

2. Deploy the generated `.output` directory to your web server or hosting service.

3. Configure your web server to serve the static files and handle client-side routing.

For more information, see the [Nuxt.js deployment documentation](https://nuxt.com/docs/getting-started/deployment).
