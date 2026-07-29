from pathlib import Path

APP_NAME = "Kai Job Application Tracker"
BASE_DIR = Path(__file__).resolve().parent.parent
SETTINGS_FILE = BASE_DIR / "settings.json"

DEFAULT_SETTINGS = {
    "sql_server": "HPLapTop,1433",
    "database": "KaiDataAnalytics",
    "schema": "dbo",
    "trusted_connection": True,
    "username": "",
    "password": "",
    "kai_job_finder_path": r"C:\PyApps\KaiJobFinder",
}

APPLICATION_STATUSES = [
    "Saved",
    "Applied",
    "Bid Submitted",
    "Follow Up",
    "Interview",
    "Offer",
    "Rejected",
    "Won",
    "Lost",
    "Withdrawn",
]

PRIORITIES = [
    "High",
    "Medium",
    "Low",
]

TRACKING_TYPES = [
    "Application",
    "Bid",
]
