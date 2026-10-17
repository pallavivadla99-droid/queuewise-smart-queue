# QueueWise Nellore — Updated Build

## Run on Windows
1. Extract this ZIP into a new folder.
2. Double-click `run_windows.bat`.
3. Wait until Flask says it is running.
4. Open **http://127.0.0.1:5001** in your browser.
5. Keep the black Command Prompt window open.

This updated build uses port **5001** so it does not accidentally show an older QueueWise app still running on port 5000.

## Directory
The app seeds its local SQLite `locations` table with the included directory records at startup. Major hospital entries include Apollo Specialty Hospitals, Narayana Medical College & Hospital, KIMS Hospitals, Medicover Hospitals, Enel Hospitals, and ACSR Government General Hospital.

## Database note
This ZIP contains a new starter `queuewise.db`. If you do not need old tokens, use it as provided. Do not replace it with an older database unless you specifically want to keep old token records. The directory seed records are stored in `app.py` and are inserted if their slugs are missing from the database.

Addresses and service details should be checked with the institution before visiting. The app is a local demo; it does not connect to hospitals' live queue systems.
