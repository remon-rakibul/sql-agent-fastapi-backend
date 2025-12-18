#!/usr/bin/env python3
"""Comprehensive MSSQL connection diagnostic script."""
import sys
import os
import socket
import time
from urllib.parse import urlparse, parse_qs

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import pyodbc
    PYODBC_AVAILABLE = True
except ImportError:
    PYODBC_AVAILABLE = False
    print("❌ pyodbc not installed. Install with: pip install pyodbc")

try:
    from app.core.config import settings
    CONFIG_AVAILABLE = True
except Exception as e:
    CONFIG_AVAILABLE = False
    print(f"❌ Could not load config: {e}")

def test_network_connectivity(host: str, port: int, timeout: int = 5):
    """Test if we can reach the host and port."""
    print(f"\n{'='*70}")
    print("1. NETWORK CONNECTIVITY TEST")
    print(f"{'='*70}")
    print(f"Testing connection to {host}:{port}...")
    
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((host, port))
        sock.close()
        
        if result == 0:
            print(f"✅ SUCCESS: Port {port} is reachable on {host}")
            return True
        else:
            print(f"❌ FAILED: Cannot connect to {host}:{port} (error code: {result})")
            print(f"   This means either:")
            print(f"   - Firewall is blocking the connection")
            print(f"   - SQL Server is not listening on this IP/port")
            print(f"   - Network routing issue")
            return False
    except socket.gaierror as e:
        print(f"❌ FAILED: Hostname resolution error: {e}")
        print(f"   The hostname '{host}' cannot be resolved to an IP address")
        return False
    except Exception as e:
        print(f"❌ FAILED: {type(e).__name__}: {e}")
        return False

def test_pyodbc_direct(connection_string: str):
    """Test direct pyodbc connection."""
    if not PYODBC_AVAILABLE:
        print("\n⏭️  Skipping pyodbc test (not installed)")
        return False
    
    print(f"\n{'='*70}")
    print("2. DIRECT PYODBC CONNECTION TEST")
    print(f"{'='*70}")
    
    # Parse the connection string to extract components
    parsed = urlparse(connection_string)
    
    # Extract components
    # urlparse automatically URL-decodes the password
    from urllib.parse import unquote
    username = parsed.username
    password = parsed.password  # Already URL-decoded by urlparse
    # But let's also try unquoting manually in case there's an issue
    if password:
        password = unquote(password)
    server = parsed.hostname
    port = parsed.port or 1433
    database = parsed.path.lstrip('/')
    
    # Parse query parameters
    query_params = parse_qs(parsed.query)
    
    # Build ODBC connection string
    driver = query_params.get('driver', ['ODBC Driver 18 for SQL Server'])[0]
    driver = driver.replace('+', ' ')  # ODBC driver names use spaces, not +
    
    trust_cert = query_params.get('TrustServerCertificate', ['yes'])[0]
    encrypt = query_params.get('Encrypt', ['yes'])[0]
    connection_timeout = query_params.get('Connection+Timeout', ['15'])[0]
    login_timeout = query_params.get('LoginTimeout', ['15'])[0]
    
    # Build ODBC connection string
    odbc_conn_str = (
        f"DRIVER={{{driver}}};"
        f"SERVER={server},{port};"
        f"DATABASE={database};"
        f"UID={username};"
        f"PWD={password};"
        f"TrustServerCertificate={trust_cert};"
        f"Encrypt={encrypt};"
        f"Connection Timeout={connection_timeout};"
        f"Login Timeout={login_timeout};"
    )
    
    print(f"Connection details:")
    print(f"  Server: {server}:{port}")
    print(f"  Database: {database}")
    print(f"  Username: {username}")
    print(f"  Password: {'*' * len(password) if password else 'NOT SET'}")
    print(f"  Driver: {driver}")
    print(f"  TrustServerCertificate: {trust_cert}")
    print(f"  Encrypt: {encrypt}")
    print(f"  Timeouts: Connection={connection_timeout}s, Login={login_timeout}s")
    print(f"\nAttempting connection...")
    
    try:
        start_time = time.time()
        conn = pyodbc.connect(odbc_conn_str, timeout=int(login_timeout))
        elapsed = time.time() - start_time
        
        print(f"✅ SUCCESS: Connected in {elapsed:.2f} seconds!")
        
        # Test a simple query
        cursor = conn.cursor()
        cursor.execute("SELECT @@VERSION")
        version = cursor.fetchone()[0]
        print(f"✅ Query test successful!")
        print(f"   SQL Server version: {version[:80]}...")
        
        cursor.close()
        conn.close()
        return True
        
    except pyodbc.Error as e:
        error_code = e.args[0] if e.args else "Unknown"
        error_msg = str(e)
        elapsed = time.time() - start_time
        
        print(f"❌ FAILED after {elapsed:.2f} seconds")
        print(f"   Error code: {error_code}")
        print(f"   Error message: {error_msg}")
        
        # Provide specific guidance based on error
        if 'HYT00' in str(error_code) or 'timeout' in error_msg.lower():
            print(f"\n   🔍 Timeout Error Analysis:")
            print(f"   - This usually means SQL Server is not accepting connections")
            print(f"   - Check if SQL Server is listening on {server}:{port}")
            print(f"   - Verify TCP/IP is enabled in SQL Server Configuration Manager")
            print(f"   - Ensure SQL Server service has been restarted after enabling TCP/IP")
            print(f"   - Check Windows Firewall allows port {port}")
        
        if '08001' in str(error_code) or 'network' in error_msg.lower():
            print(f"\n   🔍 Network Error Analysis:")
            print(f"   - Cannot reach SQL Server at {server}:{port}")
            print(f"   - Verify network connectivity (see test 1 above)")
            print(f"   - Check if SQL Server is listening on the correct network interface")
        
        if '28000' in str(error_code) or 'login' in error_msg.lower() or '18456' in error_msg:
            print(f"\n   🔍 Authentication Error Analysis:")
            print(f"   - Username or password might be incorrect")
            print(f"   - SQL Server Authentication might not be enabled")
            print(f"   - Account might be locked or disabled")
            print(f"\n   💡 Troubleshooting Steps:")
            print(f"   1. Verify password is correct (check for special characters)")
            print(f"   2. On SQL Server, run: ALTER LOGIN sa ENABLE;")
            print(f"   3. Check if SQL Server Authentication is enabled:")
            print(f"      SSMS → Server Properties → Security → 'SQL Server and Windows Authentication mode'")
            print(f"   4. Reset sa password if needed:")
            print(f"      ALTER LOGIN sa WITH PASSWORD = 'YourPassword';")
            print(f"   5. Check SQL Server error log for detailed login failure reason")
        
        return False
    except Exception as e:
        print(f"❌ FAILED: {type(e).__name__}: {e}")
        return False

def test_sqlalchemy_connection(connection_string: str):
    """Test SQLAlchemy connection (what the app uses)."""
    print(f"\n{'='*70}")
    print("3. SQLALCHEMY CONNECTION TEST (App Method)")
    print(f"{'='*70}")
    
    try:
        from sqlalchemy import create_engine, text
        
        print(f"Creating SQLAlchemy engine...")
        engine = create_engine(connection_string, echo=False)
        
        print(f"Attempting connection...")
        start_time = time.time()
        
        with engine.connect() as conn:
            elapsed = time.time() - start_time
            print(f"✅ SUCCESS: Connected in {elapsed:.2f} seconds!")
            
            # Test a simple query
            result = conn.execute(text("SELECT @@VERSION"))
            version = result.fetchone()[0]
            print(f"✅ Query test successful!")
            print(f"   SQL Server version: {version[:80]}...")
            
            return True
            
    except Exception as e:
        elapsed = time.time() - start_time if 'start_time' in locals() else 0
        print(f"❌ FAILED after {elapsed:.2f} seconds")
        print(f"   Error: {type(e).__name__}: {e}")
        
        # Check if it's a timeout
        if 'timeout' in str(e).lower() or 'HYT00' in str(e):
            print(f"\n   🔍 This is the same error you're seeing in the app!")
            print(f"   The issue is at the connection level, not in the application code.")
        
        return False

def list_odbc_drivers():
    """List available ODBC drivers."""
    if not PYODBC_AVAILABLE:
        return
    
    print(f"\n{'='*70}")
    print("4. AVAILABLE ODBC DRIVERS")
    print(f"{'='*70}")
    
    try:
        drivers = pyodbc.drivers()
        if drivers:
            print("Available ODBC drivers:")
            for driver in drivers:
                marker = "✅" if "SQL Server" in driver else "  "
                print(f"  {marker} {driver}")
        else:
            print("❌ No ODBC drivers found!")
            print("   Install Microsoft ODBC Driver for SQL Server:")
            print("   Ubuntu/Debian: sudo apt-get install msodbcsql18")
    except Exception as e:
        print(f"❌ Error listing drivers: {e}")

def main():
    print("="*70)
    print("MSSQL CONNECTION DIAGNOSTIC TOOL")
    print("="*70)
    
    if not CONFIG_AVAILABLE:
        print("\n❌ Cannot proceed without config. Exiting.")
        return
    
    connection_string = settings.SQLITE_DB_URL
    print(f"\nConnection string from config:")
    print(f"  {connection_string[:80]}...")
    
    # Parse to get server info
    parsed = urlparse(connection_string)
    server = parsed.hostname
    port = parsed.port or 1433
    
    # Run tests
    network_ok = test_network_connectivity(server, port)
    list_odbc_drivers()
    
    # Initialize variables
    pyodbc_ok = False
    sqlalchemy_ok = False
    
    if network_ok:
        pyodbc_ok = test_pyodbc_direct(connection_string)
        if pyodbc_ok:
            sqlalchemy_ok = test_sqlalchemy_connection(connection_string)
        else:
            # Try SQLAlchemy anyway to see if it works differently
            sqlalchemy_ok = test_sqlalchemy_connection(connection_string)
    else:
        print("\n⏭️  Skipping database connection tests (network not reachable)")
    
    # Summary
    print(f"\n{'='*70}")
    print("SUMMARY")
    print(f"{'='*70}")
    print(f"Network connectivity: {'✅ PASS' if network_ok else '❌ FAIL'}")
    print(f"Direct pyodbc:        {'✅ PASS' if pyodbc_ok else '❌ FAIL'}")
    print(f"SQLAlchemy (app):     {'✅ PASS' if sqlalchemy_ok else '❌ FAIL'}")
    
    if not network_ok:
        print(f"\n🔧 ACTION REQUIRED:")
        print(f"   1. Verify SQL Server is running")
        print(f"   2. Check if SQL Server is listening on {server}:{port}")
        print(f"   3. Verify firewall rules allow port {port}")
        print(f"   4. Test from SQL Server machine: telnet {server} {port}")
    elif not pyodbc_ok:
        print(f"\n🔧 ACTION REQUIRED:")
        print(f"   1. Enable TCP/IP in SQL Server Configuration Manager")
        print(f"   2. Set TCP Port to {port} in IPAll section")
        print(f"   3. RESTART SQL Server service")
        print(f"   4. Enable SQL Server Authentication mode")
        print(f"   5. Verify credentials are correct")
    elif not sqlalchemy_ok:
        print(f"\n🔧 ACTION REQUIRED:")
        print(f"   SQLAlchemy connection failed even though pyodbc works.")
        print(f"   Check connection string format and parameters.")
    else:
        print(f"\n✅ All tests passed! Your connection should work in the app.")

if __name__ == "__main__":
    main()

