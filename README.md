# Module 14 – Authenticated Calculation BREAD Application

## Overview

This project extends Module 13 by implementing authenticated
BREAD (Browse, Read, Edit, Add, Delete) functionality for
calculations using FastAPI, PostgreSQL, SQLAlchemy,
and JWT authentication.

## Features

- User registration and login with JWT authentication
- Secure password hashing using Argon2
- User-specific calculation history
- Complete BREAD functionality
- Interactive calculation dashboard
- Client-side and server-side validation
- Unit, integration, and Playwright E2E testing
- Automated CI/CD with GitHub Actions
- Trivy vulnerability scanning
- Automated Docker Hub deployment

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | /register | Register a user |
| POST | /login | Authenticate and receive JWT |
| GET | /me | Retrieve authenticated user |
| GET | /calculations | Browse calculations |
| GET | /calculations/{id} | Read a calculation |
| POST | /calculations | Add a calculation |
| PUT | /calculations/{id} | Edit a calculation |
| DELETE | /calculations/{id} | Delete a calculation |

All calculation BREAD endpoints require JWT
authentication and enforce user ownership.

## Run Locally

git clone https://github.com/fzheng04/assignment14.git
cd assignment14

python3 -c "import secrets; print('JWT_SECRET_KEY=' + secrets.token_hex(32))" > .env

docker compose up -d --build

## Application URLs

- Homepage: http://localhost:8000
- Registration: http://localhost:8000/register
- Login: http://localhost:8000/login
- Dashboard: http://localhost:8000/dashboard
- Swagger API Documentation: http://localhost:8000/docs
- pgAdmin: http://localhost:5050

## Testing

### Unit Tests

docker compose run --rm web python -m pytest tests/unit/ -v -o addopts=""

### Integration Tests

docker compose run --rm web python -m pytest tests/integration/ -v -o addopts=""

### Playwright E2E Tests

docker compose run --rm --build --user root web sh -c "python -m playwright install --with-deps chromium && python -m app.init_db && python -m pytest tests/e2e/ -v -o addopts='' -p no:cacheprovider"

## CI/CD Pipeline

GitHub Actions automatically performs:

1. Unit testing
2. Integration testing
3. Playwright E2E testing
4. Docker image vulnerability scanning with Trivy
5. Docker Hub deployment after successful checks

## Docker Hub

https://hub.docker.com/r/fzheng04/601_module14

docker pull fzheng04/601_module14:latest

## Security

- Argon2 password hashing
- JWT authentication and expiration
- User-specific database access
- Input validation
- Automated vulnerability scanning
- Environment-based secret management

## Author

Feiyang Zheng
NJIT IS601 – Module 14