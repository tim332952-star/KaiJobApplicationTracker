# Kai Job Application Tracker

Desktop tracker for job applications and project bids. It shares SQL Server data with KaiJobFinder by reading from `dbo.FreelanceJobs` and writing tracker records to the same `KaiDataAnalytics` database.

Default connection:

- Server: `HPLapTop,1433`
- Database: `KaiDataAnalytics`
- Schema: `dbo`
- Authentication: trusted Windows connection

Run:

```powershell
python Main.py
```

On first launch the app creates:

- `dbo.JobApplicationTracker`
- `dbo.JobApplicationActivity`

Settings are stored in `settings.json` after first launch.
"# KaiRecruitmentScreener" 
