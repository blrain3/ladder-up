![拾阶 · ladder-up](assets/ladder-up-poster-banner.png)

# ladder-up

Team operations platform for a university algorithm competition training team.
It replaces the scattered spreadsheets and chat messages used to manage
members, training, contests, and team selection with one system.

## Features

- Members and association management, including yearly handover and archiving
- Problem bank and training records with check-ins
- Training camps, contest registration, and station assignment
- Team formation with a shared selection basis: ability assessment, team
  ranking, eligibility, then station allocation

## Stack

Python, FastAPI, SQLAlchemy, SQLite (WAL), Jinja2, Bootstrap. Server-side
session authentication; scheduled jobs run as one-shot CLI commands.

## Quick start

```bash
make install     # install dependencies
make migrate     # create the database and run migrations
make seed        # seed departments, roles, admin, sample members
make run         # http://localhost:8000
make test        # run the test suite
```

Docker Compose deployment (proxy + app) is defined in `docker-compose.yml`.

Design documents (requirements, database, API, ADRs) live in `docs/`;
UML diagrams with PlantUML sources live in `diagrams/`.

## License

[MIT](LICENSE). Example data in the documentation is fictional.
