import pyodbc


def get_best_sql_driver():
    drivers = pyodbc.drivers()
    for driver in (
        "ODBC Driver 18 for SQL Server",
        "ODBC Driver 17 for SQL Server",
        "SQL Server",
    ):
        if driver in drivers:
            return driver

    raise RuntimeError(
        "No SQL Server ODBC driver found. Install ODBC Driver 17 or 18 for SQL Server."
    )


def build_connection_string(settings, database_override=None):
    driver = get_best_sql_driver()
    database = database_override or settings["database"]
    parts = [
        f"DRIVER={{{driver}}}",
        f"SERVER={settings['sql_server']}",
        f"DATABASE={database}",
        "TrustServerCertificate=yes",
        "Connection Timeout=10",
    ]

    if driver == "ODBC Driver 18 for SQL Server":
        parts.append("Encrypt=no")

    if settings.get("trusted_connection", True):
        parts.append("Trusted_Connection=yes")
    else:
        parts.append(f"UID={settings.get('username', '')}")
        parts.append(f"PWD={settings.get('password', '')}")

    return ";".join(parts) + ";"


def get_connection(settings, database_override=None):
    return pyodbc.connect(
        build_connection_string(settings, database_override),
        autocommit=True,
    )


def quote_identifier(identifier):
    return "[" + str(identifier).replace("]", "]]") + "]"


def qualified(settings, table_name):
    return f"{quote_identifier(settings.get('schema', 'dbo'))}.{quote_identifier(table_name)}"
