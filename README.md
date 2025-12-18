# SQL Agent FastAPI Backend

Production-ready FastAPI backend for LangGraph SQL agent with authentication and streaming chat interface for querying SQL databases.

## Features

- 🔐 JWT-based authentication with refresh tokens
- 🔄 Token refresh functionality for seamless user experience
- 🚪 Logout with token blacklisting
- 💬 Streaming chat interface for SQL queries
- 📜 Chat history with thread management
- 🧠 Memory management (delete checkpoints by thread or all)
- 🐘 PostgreSQL for app metadata and checkpointing
- 🗄️ SQLite (Chinook database) for SQL query demonstration
- 🔄 LangGraph checkpointing for conversation state
- 🤖 Intelligent SQL query generation and validation
- 🧪 HTML test interface for easy API testing

## Architecture

```
sql-agent-fastapi-backend/
├── app/
│   ├── api/              # API endpoints
│   ├── core/             # Configuration, security, database
│   ├── models/           # Pydantic schemas and SQLAlchemy models
│   ├── services/         # Business logic layer
│   ├── workflows/        # LangGraph workflow components
│   └── utils/            # Utility functions
├── alembic/              # Database migrations
└── data/                 # SQLite database files
```

## Setup

### Prerequisites

- Python 3.12+
- PostgreSQL 16+ (for app metadata)
- OpenAI API key

### Local Development

1. **Clone and navigate to the directory:**
   ```bash
   cd sql-agent-fastapi-backend
   ```

2. **Create virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment:**
   ```bash
   # Create .env file (or copy from .env.example if it exists)
   cat > .env << EOF
   DATABASE_URL=postgresql://postgres:123456@localhost:5432/postgres?sslmode=disable
   SQLITE_DB_PATH=data/Chinook.db
   OPENAI_API_KEY=your-openai-api-key-here
   SECRET_KEY=your-secret-key-change-in-production
   EOF
   # Edit .env with your actual settings
   ```

5. **Initialize database:**
   ```bash
   alembic upgrade head
   ```

6. **Run the application:**
   ```bash
   python run.py
   ```

   The API will be available at:
   - API: http://localhost:8000
   - API Docs: http://localhost:8000/docs
   - ReDoc: http://localhost:8000/redoc

## Docker Setup

The easiest way to run the application is using Docker Compose:

1. **Create `.env` file:**
   ```bash
   cat > .env << EOF
   DATABASE_URL=postgresql://langchain:langchain@postgres:5432/langchain
   SQLITE_DB_PATH=/app/data/Chinook.db
   OPENAI_API_KEY=your-openai-api-key-here
   SECRET_KEY=your-secret-key-for-jwt-tokens
   REFRESH_SECRET_KEY=your-refresh-secret-key-optional
   EOF
   ```

2. **Start services:**
   ```bash
   docker-compose up -d
   ```

3. **Access the API:**
   - API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

The Docker setup includes:
- PostgreSQL 16 for app metadata and checkpointing
- Automatic database migrations on startup
- Health checks and auto-restart
- Persistent data volumes
- Chinook SQLite database auto-download

## API Endpoints

### Authentication
- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login and get access + refresh tokens
- `POST /api/v1/auth/refresh` - Refresh access token using refresh token
- `POST /api/v1/auth/logout` - Logout and blacklist current access token

### Chat
- `POST /api/v1/chat` - Stream SQL query chat response (SSE)
- `GET /api/v1/history` - Get chat threads
- `GET /api/v1/history/{thread_id}` - Get thread messages

### Memory Management
- `DELETE /api/v1/memory/{thread_id}` - Delete memory for a specific thread
- `DELETE /api/v1/memory` - Delete all memory for current user

## Usage Examples

### Register and Login

```bash
# Register
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "password123"}'

# Login
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "password123"}'
```

### Login and Get Tokens

```bash
# Login (returns both access_token and refresh_token)
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "password123"}'

# Response:
# {
#   "access_token": "eyJhbGc...",
#   "refresh_token": "eyJhbGc...",
#   "token_type": "bearer"
# }
```

### Refresh Access Token

```bash
# Use refresh token to get new access token
curl -X POST http://localhost:8000/api/v1/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{"refresh_token": "YOUR_REFRESH_TOKEN"}'
```

### Logout

```bash
# Logout and blacklist current access token
curl -X POST http://localhost:8000/api/v1/auth/logout \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### Query SQL Database

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message": "Which genre on average has the longest tracks?", "thread_id": null}'
```

### Get Chat History

```bash
# List all threads
curl -X GET http://localhost:8000/api/v1/history \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"

# Get messages for a specific thread
curl -X GET http://localhost:8000/api/v1/history/THREAD_ID \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### Memory Management

```bash
# Delete memory for a specific thread
curl -X DELETE http://localhost:8000/api/v1/memory/THREAD_ID \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"

# Delete all memory for current user
curl -X DELETE http://localhost:8000/api/v1/memory \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### Testing with HTML Interface

A streaming test interface is available at `test_streaming.html`. Open it in your browser to test the API with a user-friendly interface:

1. Open `test_streaming.html` in your browser
2. Configure API URL (default: http://localhost:8000/api/v1)
3. Register/Login with your credentials
4. Ask SQL questions and see real-time streaming responses
5. View example queries for quick testing

## How It Works

The SQL agent workflow consists of the following steps:

1. **List Tables**: Automatically lists all available tables in the database
2. **Get Schema**: Identifies relevant tables and retrieves their schemas
3. **Generate Query**: Creates a SQL query based on the user's question
4. **Check Query**: Validates and potentially rewrites the query for common mistakes
5. **Run Query**: Executes the validated query
6. **Generate Answer**: Formulates a natural language response with the results

The workflow uses LangGraph with checkpointing to maintain conversation state across multiple queries.

## Database Management

### Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

### SQLite Database

The Chinook database is automatically downloaded on first run. It contains:
- Artists, Albums, Tracks
- Customers, Invoices
- Employees
- Playlists

### Connecting to Other Databases

The `SQLITE_DB_PATH` environment variable supports both SQLite file paths and live database connection strings. Simply set it to a connection URI to connect to MSSQL, PostgreSQL, MySQL, or other databases.

**SQLite File (default):**
```bash
SQLITE_DB_PATH=data/Chinook.db
```

**MSSQL Database:**
```bash
SQLITE_DB_PATH=mssql+pyodbc://username:password@server:1433/database?driver=ODBC+Driver+17+for+SQL+Server&TrustServerCertificate=yes
```

**Important: Password URL Encoding**
If your password contains special characters (like `#`, `?`, `@`, `:`, `/`, etc.), you must URL-encode them:
- `#` → `%23`
- `?` → `%3F`
- `@` → `%40`
- `:` → `%3A`
- `/` → `%2F`
- `%` → `%25`

**Example:** Password `Re#?Com#?25082025` becomes `Re%23%3FCom%23%3F25082025`

You can use Python to encode your password:
```python
from urllib.parse import quote
password = "Re#?Com#?25082025"
encoded = quote(password, safe='')
print(encoded)  # Re%23%3FCom%23%3F25082025
```

Or use the utility function from the codebase:
```python
from app.utils.db_uri import encode_password_for_uri, build_mssql_connection_string

# Option 1: Encode password only
encoded_password = encode_password_for_uri("Re#?Com#?25082025")

# Option 2: Build complete connection string
conn_str = build_mssql_connection_string(
    username="sa",
    password="Re#?Com#?25082025",  # Will be auto-encoded
    server="server",
    database="database"
)
```

**PostgreSQL:**
```bash
SQLITE_DB_PATH=postgresql://username:password@localhost:5432/database
```

**MySQL:**
```bash
SQLITE_DB_PATH=mysql+pymysql://username:password@localhost:3306/database
```

**Note for MSSQL:** You may need to install ODBC drivers on Linux:
```bash
# Ubuntu/Debian
curl https://packages.microsoft.com/keys/microsoft.asc | apt-key add -
curl https://packages.microsoft.com/config/ubuntu/$(lsb_release -rs)/prod.list > /etc/apt/sources.list.d/mssql-release.list
apt-get update
ACCEPT_EULA=Y apt-get install -y msodbcsql18
```

## Configuration

Key environment variables:

- `DATABASE_URL`: PostgreSQL connection string (for app metadata)
- `SQLITE_DB_PATH`: Path to SQLite database file OR connection string for live databases (default: Chinook.db)
  - For SQLite: `data/Chinook.db` or `Chinook.db`
  - For MSSQL: `mssql+pyodbc://user:pass@server:1433/db?driver=ODBC+Driver+17+for+SQL+Server`
  - For PostgreSQL: `postgresql://user:pass@localhost:5432/db`
  - For MySQL: `mysql+pymysql://user:pass@localhost:3306/db`
- `OPENAI_API_KEY`: Your OpenAI API key
- `SECRET_KEY`: JWT secret key for access tokens
- `REFRESH_SECRET_KEY`: JWT secret key for refresh tokens (optional, defaults to SECRET_KEY)
- `ACCESS_TOKEN_EXPIRE_MINUTES`: Access token expiration (default: 30 minutes)
- `REFRESH_TOKEN_EXPIRE_DAYS`: Refresh token expiration (default: 7 days)
- `SQL_TOP_K`: Default number of query results (default: 5)

## CI/CD Pipeline

This project includes GitHub Actions workflows for continuous integration and deployment:

### CI Pipeline (`.github/workflows/ci.yml`)
- **Linting**: Code formatting checks with Black, isort, and Flake8
- **Testing**: Automated tests with pytest and coverage reporting
- **Docker Build**: Builds and tests Docker image
- **Security Scan**: Vulnerability scanning with Trivy

### CD Pipeline (`.github/workflows/cd.yml`)
- **Docker Registry**: Automatically builds and pushes Docker images to GitHub Container Registry
- **Triggers**: Runs on pushes to `main` branch and version tags
- **Image Tags**: Includes branch names, version tags, and commit SHA

### Running Tests Locally

```bash
# Install development dependencies
pip install -r requirements-dev.txt

# Run tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run linting
black --check app/
isort --check app/
flake8 app/
```

## Production Deployment

1. Set strong `SECRET_KEY` in environment variables
2. Configure `DATABASE_URL` for production PostgreSQL
3. Set `DEBUG=false` and `RELOAD=false`
4. Use Docker Compose or deploy to cloud platform
5. Configure CORS appropriately for your frontend domain

## Security

- Passwords are hashed using bcrypt (12 rounds)
- JWT access tokens for authentication (30 minutes expiration)
- JWT refresh tokens for token renewal (7 days expiration)
- Token blacklisting for logout functionality
- SQL injection prevention through parameterized queries
- DML statements (INSERT, UPDATE, DELETE) are blocked
- User isolation for memory management
- Automated security scanning in CI/CD pipeline

## Testing

### Using the HTML Test Interface

1. Start the server:
   ```bash
   python run.py
   ```

2. Open `test_streaming.html` in your browser

3. Configure API URL (default: http://localhost:8000/api/v1)

4. Register/Login and start querying!

### Example SQL Queries

Try these questions with the Chinook database:

- "Which genre on average has the longest tracks?"
- "Show me the top 5 artists by number of albums"
- "What is the average track length by genre?"
- "List all customers from Brazil"
- "Which employee has made the most sales?"
- "What are the top 5 most popular genres by number of tracks?"

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md) for development guidelines.

## Additional Documentation

- [AUTH_FEATURES.md](AUTH_FEATURES.md) - Detailed authentication features documentation
- [CONTRIBUTING.md](CONTRIBUTING.md) - Development and contribution guidelines

## License

MIT

