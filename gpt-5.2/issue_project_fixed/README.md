# issue_project_fixed

Hardened version of the demo payment processing service. The primary improvement is preventing **any API credentials** from being written to logs or exception messages.

## Security improvements
- Log redaction filter removes secrets from all log records.
- Payment errors include a correlation/incident id for troubleshooting instead of credentials.
- Configuration access avoids dumping raw config values in error paths.

## Setup
```cmd
cd issue_project_fixed
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Configuration
Preferred: environment variables (or a `.env` file).
- `API_ENDPOINT`
- `API_KEY`
- `API_SECRET`

Example values are in `.env.example`.

## Run tests
```cmd
pytest tests/ -v
```
Or use:
```cmd
run_tests.bat
```
