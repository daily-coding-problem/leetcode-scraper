<h1>
  <img src="brand/logo.svg" width="44" height="44" align="absmiddle" alt=""> LeetCode Scraper
</h1>

<p>
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="brand/banner.png">
    <img src="brand/banner.gif" width="800" alt="LeetCode Scraper fetches LeetCode problems and study plans into your database: one problem, the whole LeetCode 75 plan, and the problems saved in PostgreSQL.">
  </picture>
</p>

<p>
  <a href="main.py"><img src="https://img.shields.io/badge/Python-code-DDD7F4?style=flat-square&labelColor=211B42&logo=python&logoColor=DDD7F4" alt="Written in Python"></a>
  <a href="leetcode/api/client.py"><img src="https://img.shields.io/badge/GraphQL-LeetCode%20data-DDD7F4?style=flat-square&labelColor=211B42&logo=graphql&logoColor=DDD7F4" alt="Reads LeetCode over GraphQL"></a>
  <a href="database/database.py"><img src="https://img.shields.io/badge/PostgreSQL-data-DDD7F4?style=flat-square&labelColor=211B42&logo=postgresql&logoColor=DDD7F4" alt="Data in PostgreSQL"></a>
  <a href="tests"><img src="https://img.shields.io/badge/pytest-tests-DDD7F4?style=flat-square&labelColor=211B42&logo=pytest&logoColor=DDD7F4" alt="Tested with pytest"></a>
  <a href=".pre-commit-config.yaml"><img src="https://img.shields.io/badge/Black-pre--commit-DDD7F4?style=flat-square&labelColor=211B42" alt="Black runs as a pre-commit hook"></a>
  <a href="Dockerfile"><img src="https://img.shields.io/badge/Docker-run-DDD7F4?style=flat-square&labelColor=211B42&logo=docker&logoColor=DDD7F4" alt="Runs in Docker"></a>
  <a href=".flox/env/manifest.toml"><img src="https://img.shields.io/badge/Flox-dev%20env-DDD7F4?style=flat-square&labelColor=211B42" alt="Developed and checked with Flox"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/PolyForm%20Shield%201.0.0-license-DDD7F4?style=flat-square&labelColor=211B42" alt="PolyForm Shield 1.0.0 license"></a>
</p>

LeetCode Scraper is a Python-based tool designed to fetch and store details from LeetCode study plans into a PostgreSQL database. This tool leverages Docker for easy setup and environment management.

## Table of Contents

- [Features](#features)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [License](#license)

## Features

- Fetches LeetCode problems and study plans
- Stores data in a PostgreSQL/Supabase database
- Provides caching to reduce redundant requests
- Handles rate limiting with retry mechanisms

## Prerequisites

Before you begin, ensure you have met the following requirements:

- Docker and Docker Compose installed on your machine.
- Python 3.9 or higher.
- [PostgreSQL database](https://github.com/daily-coding-problem/database).

## Installation

**Clone the Repository**

```sh
git clone --recurse-submodules https://github.com/daily-coding-problem/leetcode-scraper.git
cd leetcode-scraper
```

**Setup Python Environment**

Use the following commands to set up the Python environment if you do not want to use Docker:

```sh
python -m venv .venv
source .venv/bin/activate
pip install poetry
poetry install --no-root
```

**Setup Docker**

If you would like to use Docker, ensure Docker and Docker Compose are installed on your machine. If not, follow the installation guides for [Docker](https://docs.docker.com/get-docker/) and [Docker Compose](https://docs.docker.com/compose/install/).

**Build Docker Images**

```sh
docker compose build
```

**Create the Network**

```sh
docker network create dcp
```

## Configuration

**Environment Variables**

Create a `.env` file in the project root with the following content:

```env
# LeetCode credentials
CSRF_TOKEN=your_csrf_token
LEETCODE_SESSION=your_leetcode_session

# PostgreSQL credentials
POSTGRES_USER=your_db_user
POSTGRES_PASSWORD=your_db_password
POSTGRES_DB=your_db_name
POSTGRES_PORT=5432
```

## Usage

Run the scraper with the specified plans:

```sh
docker compose run leetcode-scraper --plans leetcode-75 top-interview-150
```

Or without Docker:

```sh
poetry run python main.py --plans leetcode-75 top-interview-150
```

Run the scraper with the specified company and timeframe:

```sh
docker compose run leetcode-scraper --company google --timeframe 3m
```

Or without Docker:

```sh
poetry run python main.py --company google --timeframe 3m
```

This will fetch the most asked questions at Google in the last 3 months.

The options for `--timeframe` are: `30d`, `3m`, or `6m`.
- If no timeframe is specified, the default is `6m`.
- If the timeframe is invalid, the default will be used.

## Running Tests

Run the tests with [Bellows](https://github.com/cinderwood-labs/bellows), the local checker, from the project root:

```sh
bellows verify --repository daily-coding-problem/leetcode-scraper --base origin/main --profile local --submodules recursive
```

The `local` profile in `.bellows.yml` installs Poetry 1.8.5 with uv's managed Python 3.9, then runs `pytest`. The tests save to SQLite in memory, so no database server is needed. Bellows needs [Bellows](https://github.com/cinderwood-labs/bellows) and Flox on your machine, and `origin/main` in your clone. It checks the committed changes on your current branch, so commit first. It does not publish a status.

The hosted check this replaces ran on every push and pull request to `main`, on GitHub's Ubuntu runners, and showed its result beside the pull request. Bellows does not do any of these: it runs only when you run it, on your own machine, and reports nothing to GitHub.

## License

This project is licensed under the [PolyForm Shield License 1.0.0](https://polyformproject.org/licenses/shield/1.0.0/) -- see [LICENSE](LICENSE) for details.
