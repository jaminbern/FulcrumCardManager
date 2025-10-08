# Fulcrum Card Manager Reference Implementation

This repository provides a reference implementation of a client and product
management database for the Fulcrum Card platform. It focuses on capturing
product baselines, client-specific overrides, support agreements, integrations
and reporting schedules.

## Features

- **Relational schema** covering clients, products, support agreements,
  baseline configurations, client overrides, integrations and reporting runs.
- **Seed data pipeline** driven by structured YAML to bootstrap environments.
- **Configuration resolver** that merges product baselines with client-specific
  overrides to produce an effective configuration.
- **Reporting scheduler** utilities that compute upcoming report delivery
  dates based on cadence and delivery requirements.
- **Typer CLI** for initializing the database, seeding data, inspecting
  configurations and refreshing report schedules.

## Getting Started

1. Create a Python virtual environment and install dependencies:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Initialize the database and seed the sample data:

   ```bash
   python manage.py init-db
   python manage.py seed data/seed.yaml
   ```

3. Inspect a client/product configuration:

   ```bash
   python manage.py config ACME CARD_FULCRUM
   ```

4. Refresh and display report schedules:

   ```bash
   python manage.py schedule
   ```

## Project Structure

- `app/models.py` – SQLAlchemy ORM models defining the relational schema.
- `app/services/` – domain services for configuration resolution, reporting
  scheduling and data loading.
- `data/seed.yaml` – sample baseline/product/client data to bootstrap an
  environment.
- `manage.py` – Typer-based CLI for administrative workflows.
- `tests/` – automated tests covering configuration merging and reporting logic.

## Testing

After installing dependencies, run:

```bash
pytest
```

This will execute the unit tests defined under the `tests/` directory.

## Working in Visual Studio

The project can be managed entirely inside the full Visual Studio IDE when the
**Python development** workload is installed:

1. Launch Visual Studio and choose **Open a local folder**. Select the root of
   this repository.
2. When prompted, allow Visual Studio to create a virtual environment based on
   `requirements.txt`, or configure one manually via **Python Environments →
   Add Environment**.
3. Set `manage.py` as the startup file if you want to run CLI commands from the
   IDE. You can add multiple run configurations (e.g., `init-db`, `seed`,
   `schedule`) by creating custom **Debug → Add Configuration** entries that
   pass the appropriate arguments.
4. Use the integrated **Test Explorer** to discover and run the `pytest` suite.
   Visual Studio will detect tests after the Python workload and environment are
   configured.
5. Database files created via `manage.py init-db` will appear inside the
   workspace. You can add them to the **Solution Explorer** if you want quick
   access from the IDE.

These steps mirror the command-line workflows described above while taking
advantage of Visual Studio's debugging and test tooling.

## Extending the System

The schema and service layer are intended to be a foundation for deeper
integrations. Common extensions include:

- Tracking SLAs at the product level and reconciling them with support
  interactions.
- Implementing background workers that leverage `integration_endpoints` and
  `reporting_profiles` to deliver files or API calls.
- Exposing REST or GraphQL APIs on top of the ORM models to integrate with
  upstream systems such as CRMs or ticketing platforms.

