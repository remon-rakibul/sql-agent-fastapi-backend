"""Database URI normalization utilities."""
from urllib.parse import urlparse, urlunparse, parse_qs, urlencode, quote


def normalize_db_uri_for_asyncpg(db_uri: str) -> str:
    """Normalize database URI to postgresql+asyncpg:// format required by PGEngine.
    
    Handles conversion from postgresql:// or postgres:// to postgresql+asyncpg://
    and removes query parameters that asyncpg doesn't support (like sslmode).
    """
    # Parse the URI
    parsed = urlparse(db_uri)
    
    # Determine the scheme
    if parsed.scheme in ("postgresql+asyncpg", "postgresql+psycopg", "postgresql+psycopg2", "postgresql+psycopg3"):
        # Already has a driver specified, but might need to change to asyncpg
        if parsed.scheme != "postgresql+asyncpg":
            scheme = "postgresql+asyncpg"
        else:
            scheme = parsed.scheme
    elif parsed.scheme in ("postgresql", "postgres"):
        scheme = "postgresql+asyncpg"
    else:
        raise ValueError(
            f"Unsupported database URI scheme. Expected postgresql:// or postgres://, "
            f"got: {parsed.scheme}"
        )
    
    # Parse and filter query parameters
    # asyncpg doesn't support sslmode parameter - it handles SSL differently
    query_params = parse_qs(parsed.query)
    
    # Remove sslmode and other asyncpg-incompatible parameters
    filtered_params = {
        k: v for k, v in query_params.items() 
        if k not in ("sslmode",)  # Add other incompatible params here if needed
    }
    
    # Reconstruct the URI
    new_query = urlencode(filtered_params, doseq=True) if filtered_params else ""
    
    normalized = urlunparse((
        scheme,
        parsed.netloc,
        parsed.path,
        parsed.params,
        new_query,
        parsed.fragment
    ))
    
    return normalized


def encode_password_for_uri(password: str) -> str:
    """URL-encode a password for use in database connection strings.
    
    Special characters in passwords (like #, ?, @, :, /, etc.) must be
    percent-encoded when used in connection URIs.
    
    Args:
        password: The plain password string
        
    Returns:
        URL-encoded password safe for use in connection strings
        
    Example:
        >>> encode_password_for_uri("Re#?Com#?25082025")
        'Re%23%3FCom%23%3F25082025'
    """
    return quote(password, safe='')


def build_mssql_connection_string(
    username: str,
    password: str,
    server: str,
    database: str,
    port: int = 1433,
    driver: str = "ODBC Driver 18 for SQL Server",
    trust_server_certificate: bool = True,
    connection_timeout: int = 10,
    login_timeout: int = 10,
    query_timeout: int = 30
) -> str:
    """Build a properly encoded MSSQL connection string.
    
    Args:
        username: Database username
        password: Database password (will be URL-encoded automatically)
        server: Server hostname or IP address
        database: Database name
        port: Server port (default: 1433)
        driver: ODBC driver name (default: ODBC Driver 18 for SQL Server)
        trust_server_certificate: Whether to trust server certificate (default: True)
        connection_timeout: Connection timeout in seconds (default: 10)
        login_timeout: Login timeout in seconds (default: 10)
        query_timeout: Query timeout in seconds (default: 30)
        
    Returns:
        Properly formatted MSSQL connection string
        
    Example:
        >>> build_mssql_connection_string(
        ...     "sa", "Re#?Com#?25082025", "server", "database"
        ... )
        'mssql+pyodbc://sa:Re%23%3FCom%23%3F25082025@server:1433/database?driver=ODBC+Driver+18+for+SQL+Server&TrustServerCertificate=yes&Connection+Timeout=10&LoginTimeout=10&QueryTimeout=30'
    """
    encoded_password = encode_password_for_uri(password)
    encoded_driver = quote(driver, safe='+')
    
    trust_cert = "yes" if trust_server_certificate else "no"
    
    # Driver 18 requires Encrypt parameter (defaults to yes)
    # For older servers or if encryption causes issues, set Encrypt=no
    encrypt_param = "Encrypt=yes"
    
    return (
        f"mssql+pyodbc://{username}:{encoded_password}@"
        f"{server}:{port}/{database}?"
        f"driver={encoded_driver}&"
        f"TrustServerCertificate={trust_cert}&"
        f"{encrypt_param}&"
        f"Connection+Timeout={connection_timeout}&"
        f"LoginTimeout={login_timeout}&"
        f"QueryTimeout={query_timeout}"
    )

