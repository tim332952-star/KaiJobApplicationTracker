from kai_application_tracker.db import get_connection, qualified, quote_identifier


def ensure_database(settings):
    database_name = settings["database"]
    database_identifier = quote_identifier(database_name)

    with get_connection(settings, database_override="master") as conn:
        cursor = conn.cursor()
        cursor.execute(
            f"""
            IF DB_ID(?) IS NULL
            BEGIN
                CREATE DATABASE {database_identifier};
            END
            """,
            database_name,
        )


def ensure_schema(settings):
    schema_name = settings.get("schema", "dbo")
    schema_identifier = quote_identifier(schema_name)

    with get_connection(settings) as conn:
        cursor = conn.cursor()
        cursor.execute(
            f"""
            IF SCHEMA_ID(?) IS NULL
            BEGIN
                EXEC('CREATE SCHEMA {schema_identifier}');
            END
            """,
            schema_name,
        )


def ensure_tables(settings):
    application_table = qualified(settings, "JobApplicationTracker")
    activity_table = qualified(settings, "JobApplicationActivity")

    with get_connection(settings) as conn:
        cursor = conn.cursor()
        cursor.execute(
            f"""
            IF OBJECT_ID(N'{application_table}', N'U') IS NULL
            BEGIN
                CREATE TABLE {application_table}
                (
                    ApplicationID INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
                    JobID VARCHAR(100) NULL,
                    TrackingType NVARCHAR(30) NOT NULL DEFAULT 'Application',
                    Title NVARCHAR(500) NOT NULL,
                    Company NVARCHAR(250) NULL,
                    Source NVARCHAR(100) NULL,
                    JobUrl NVARCHAR(1200) NULL,
                    Status NVARCHAR(50) NOT NULL DEFAULT 'Saved',
                    Priority NVARCHAR(20) NOT NULL DEFAULT 'Medium',
                    AppliedDate DATE NULL,
                    FollowUpDate DATE NULL,
                    BidAmount DECIMAL(18,2) NULL,
                    BidCurrency NVARCHAR(10) NULL,
                    ProposedRate DECIMAL(18,2) NULL,
                    EstimatedHours DECIMAL(18,2) NULL,
                    ContactName NVARCHAR(250) NULL,
                    ContactEmail NVARCHAR(320) NULL,
                    NextAction NVARCHAR(500) NULL,
                    Notes NVARCHAR(MAX) NULL,
                    CreatedAt DATETIME2(0) NOT NULL DEFAULT SYSUTCDATETIME(),
                    UpdatedAt DATETIME2(0) NOT NULL DEFAULT SYSUTCDATETIME()
                );

                CREATE INDEX IX_JobApplicationTracker_Status
                    ON {application_table}(Status, FollowUpDate, Priority);

                CREATE INDEX IX_JobApplicationTracker_JobID
                    ON {application_table}(JobID)
                    WHERE JobID IS NOT NULL;
            END
            """
        )

        cursor.execute(
            f"""
            IF OBJECT_ID(N'{activity_table}', N'U') IS NULL
            BEGIN
                CREATE TABLE {activity_table}
                (
                    ActivityID INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
                    ApplicationID INT NOT NULL,
                    ActivityDate DATETIME2(0) NOT NULL DEFAULT SYSUTCDATETIME(),
                    ActivityType NVARCHAR(50) NOT NULL,
                    Summary NVARCHAR(1000) NOT NULL,
                    CreatedAt DATETIME2(0) NOT NULL DEFAULT SYSUTCDATETIME(),
                    CONSTRAINT FK_JobApplicationActivity_Application
                        FOREIGN KEY (ApplicationID)
                        REFERENCES {application_table}(ApplicationID)
                        ON DELETE CASCADE
                );

                CREATE INDEX IX_JobApplicationActivity_ApplicationDate
                    ON {activity_table}(ApplicationID, ActivityDate DESC);
            END
            """
        )


def initialize_database(settings):
    ensure_database(settings)
    ensure_schema(settings)
    ensure_tables(settings)
