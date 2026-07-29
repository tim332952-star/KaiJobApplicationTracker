from kai_application_tracker.db import get_connection, qualified


APPLICATION_FIELDS = [
    "JobID",
    "TrackingType",
    "Title",
    "Company",
    "Source",
    "JobUrl",
    "Status",
    "Priority",
    "AppliedDate",
    "FollowUpDate",
    "BidAmount",
    "BidCurrency",
    "ProposedRate",
    "EstimatedHours",
    "ContactName",
    "ContactEmail",
    "NextAction",
    "Notes",
]


def rows_to_dicts(cursor):
    columns = [column[0] for column in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def fetch_tracker_rows(settings, status_filter="All", search_text=""):
    table = qualified(settings, "JobApplicationTracker")
    where = []
    params = []

    if status_filter and status_filter != "All":
        where.append("Status = ?")
        params.append(status_filter)

    if search_text:
        where.append(
            "(Title LIKE ? OR Company LIKE ? OR Source LIKE ? OR JobID LIKE ?)"
        )
        value = f"%{search_text}%"
        params.extend([value, value, value, value])

    where_sql = "WHERE " + " AND ".join(where) if where else ""

    with get_connection(settings) as conn:
        cursor = conn.cursor()
        cursor.execute(
            f"""
            SELECT
                ApplicationID,
                JobID,
                TrackingType,
                Title,
                Company,
                Source,
                Status,
                Priority,
                AppliedDate,
                FollowUpDate,
                BidAmount,
                ProposedRate,
                NextAction,
                UpdatedAt
            FROM {table}
            {where_sql}
            ORDER BY
                CASE Priority
                    WHEN 'High' THEN 1
                    WHEN 'Medium' THEN 2
                    ELSE 3
                END,
                ISNULL(FollowUpDate, '9999-12-31'),
                UpdatedAt DESC
            """,
            params,
        )
        return rows_to_dicts(cursor)


def fetch_application(settings, application_id):
    table = qualified(settings, "JobApplicationTracker")
    with get_connection(settings) as conn:
        cursor = conn.cursor()
        cursor.execute(
            f"""
            SELECT *
            FROM {table}
            WHERE ApplicationID = ?
            """,
            application_id,
        )
        rows = rows_to_dicts(cursor)
        return rows[0] if rows else None


def save_application(settings, values, application_id=None):
    table = qualified(settings, "JobApplicationTracker")
    payload = {field: values.get(field) or None for field in APPLICATION_FIELDS}

    with get_connection(settings) as conn:
        cursor = conn.cursor()
        if application_id:
            assignments = ", ".join(f"{field} = ?" for field in APPLICATION_FIELDS)
            cursor.execute(
                f"""
                UPDATE {table}
                SET {assignments},
                    UpdatedAt = SYSUTCDATETIME()
                WHERE ApplicationID = ?
                """,
                [payload[field] for field in APPLICATION_FIELDS] + [application_id],
            )
            saved_id = application_id
            log_activity(settings, saved_id, "Updated", f"Tracker updated: {payload['Status']}")
        else:
            fields_sql = ", ".join(APPLICATION_FIELDS)
            placeholders = ", ".join("?" for _ in APPLICATION_FIELDS)
            cursor.execute(
                f"""
                INSERT INTO {table}
                ({fields_sql})
                OUTPUT INSERTED.ApplicationID
                VALUES ({placeholders})
                """,
                [payload[field] for field in APPLICATION_FIELDS],
            )
            saved_id = cursor.fetchone()[0]
            log_activity(settings, saved_id, "Created", f"Tracker created: {payload['Status']}")

    sync_finder_status(settings, payload.get("JobID"), payload.get("Status"))
    return saved_id


def delete_application(settings, application_id):
    table = qualified(settings, "JobApplicationTracker")
    with get_connection(settings) as conn:
        cursor = conn.cursor()
        cursor.execute(
            f"DELETE FROM {table} WHERE ApplicationID = ?",
            application_id,
        )


def fetch_candidate_jobs(settings, search_text="", limit=200):
    value = f"%{search_text}%" if search_text else "%"
    with get_connection(settings) as conn:
        cursor = conn.cursor()
        cursor.execute(
            f"""
            SELECT TOP ({int(limit)})
                JobID,
                Title,
                Company,
                Source,
                JobUrl,
                BudgetAmount,
                Status,
                DateImported
            FROM {qualified(settings, 'FreelanceJobs')}
            WHERE
                ISNULL(Hidden, 0) = 0
                AND (
                    Title LIKE ?
                    OR ISNULL(Company, '') LIKE ?
                    OR ISNULL(Source, '') LIKE ?
                    OR JobID LIKE ?
                )
            ORDER BY DateImported DESC
            """,
            value,
            value,
            value,
            value,
        )
        return rows_to_dicts(cursor)


def fetch_activity(settings, application_id):
    table = qualified(settings, "JobApplicationActivity")
    with get_connection(settings) as conn:
        cursor = conn.cursor()
        cursor.execute(
            f"""
            SELECT ActivityDate, ActivityType, Summary
            FROM {table}
            WHERE ApplicationID = ?
            ORDER BY ActivityDate DESC, ActivityID DESC
            """,
            application_id,
        )
        return rows_to_dicts(cursor)


def log_activity(settings, application_id, activity_type, summary):
    table = qualified(settings, "JobApplicationActivity")
    with get_connection(settings) as conn:
        cursor = conn.cursor()
        cursor.execute(
            f"""
            INSERT INTO {table}
            (ApplicationID, ActivityType, Summary)
            VALUES (?, ?, ?)
            """,
            application_id,
            activity_type,
            summary,
        )


def sync_finder_status(settings, job_id, status):
    if not job_id or not status:
        return

    try:
        with get_connection(settings) as conn:
            cursor = conn.cursor()
            cursor.execute(
                f"""
                IF OBJECT_ID(N'{qualified(settings, 'FreelanceJobs')}', N'U') IS NOT NULL
                BEGIN
                    UPDATE {qualified(settings, 'FreelanceJobs')}
                    SET Status = ?
                    WHERE JobID = ?
                END
                """,
                status,
                job_id,
            )
    except Exception:
        # The tracker record is the source of truth if the KaiJobFinder table is unavailable.
        return
