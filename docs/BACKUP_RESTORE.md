# Backup and Restore Procedures

## What Must Be Backed Up
1. `data/docueval.db` (SQLite metadata, datasets, evaluation runs, chat history)
2. `data/chroma_db/` (ChromaDB vector collections)
3. `data/uploads/` (Original uploaded PDF/DOCX/TXT files)
4. `.env` (Environment configuration)

## Backup (Windows)
Stop DocuEval (`scripts\stop.bat`) or ensure no active ingestion is running, then copy `data\`:
```bat
scripts\stop.bat
xcopy data backups\data_%DATE:~-4%%DATE:~4,2%%DATE:~7,2% /E /I /H
```

## Restore (Windows)
```bat
scripts\stop.bat
xcopy backups\data_YYYYMMDD data /E /I /H /Y
scripts\start.bat
```
## Automated Production Backup (Linux / Docker Volume)
Use `scripts/backup-prod.sh` to archive `docueval_docueval_data` and retain the last 7 snapshots:
```bash
chmod +x scripts/backup-prod.sh
./scripts/backup-prod.sh /var/backups/docueval
```
Schedule daily at 02:00 UTC via `crontab -e`:
```cron
0 2 * * * /opt/docueval/scripts/backup-prod.sh /var/backups/docueval >> /var/log/docueval-backup.log 2>&1
```

After restoring, open **System Monitor** or call `GET /api/v1/monitor/integrity` to verify SQLite, ChromaDB, and uploaded files are consistent.
