#!/usr/bin/env bash
# Runs the scraper against the database named by the PG* variables, without signing
# in to LeetCode, and saves what it and psql print.
# usage: capture.sh <out dir>
set -euo pipefail

root="$(cd "$(dirname "$0")/../.." && pwd)"
out="$1"
cd "$root"

# Set, even when empty, so that neither the caller's environment nor a .env file
# can sign the run in: python-dotenv leaves variables that already exist alone.
export CSRF_TOKEN= LEETCODE_SESSION=
export POSTGRES_HOST="$PGHOST" POSTGRES_PORT="$PGPORT" POSTGRES_USER="$PGUSER" \
  POSTGRES_PASSWORD=unused POSTGRES_DB="$PGDATABASE" PYTHONUNBUFFERED=1

.venv/bin/python main.py --problems two-sum >"$out/problem.txt"
.venv/bin/python main.py --plans leetcode-75 >"$out/plan.txt"

cat >"$out/saved.sql" <<'SQL'
select question_id, title, difficulty from leetcode.problems order by question_id limit 6;
select count(*) as saved_problems from leetcode.problems;
SQL
psql --no-psqlrc --set ON_ERROR_STOP=1 --echo-queries --file "$out/saved.sql" >"$out/saved.txt"
psql --no-psqlrc --set ON_ERROR_STOP=1 --tuples-only --no-align \
  --command "select expected_number_of_problems from leetcode.study_plans where slug = 'leetcode-75'" >"$out/expected.txt"
