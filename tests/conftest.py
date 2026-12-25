import json
import re
import sqlite3

import pytest

from database.database import Database

# The columns the scraper uses, from init.sql in the database repository.
TABLES = """
CREATE TABLE leetcode.problems (
    id INTEGER PRIMARY KEY, question_id INTEGER UNIQUE, title TEXT, slug TEXT, content TEXT,
    solution TEXT, difficulty TEXT, topics TEXT, companies TEXT, hints TEXT, link TEXT
);
CREATE TABLE leetcode.study_plans (
    id INTEGER PRIMARY KEY, slug TEXT UNIQUE, name TEXT, expected_number_of_problems INTEGER,
    description TEXT
);
CREATE TABLE leetcode.study_plan_problems (
    study_plan_id INTEGER, problem_id INTEGER, category_name TEXT,
    PRIMARY KEY (study_plan_id, problem_id)
);
"""


class PostgresCursor(sqlite3.Cursor):
    """
    Runs the scraper's own SQL on SQLite, so a test sees the rows it leaves.
    SQLite spells %(name)s as :name and has no arrays, which are kept as JSON.
    """

    def execute(self, sql, params):
        return super().execute(
            re.sub(r"%\((\w+)\)s", r":\1", sql),
            {
                name: json.dumps(value) if isinstance(value, list) else value
                for name, value in params.items()
            },
        )


@pytest.fixture
def database():
    # A study plan's problems are saved from worker threads, one at a time under the
    # scraper's own lock. SQLite otherwise refuses any thread but the one that connected.
    connection = sqlite3.connect(":memory:", check_same_thread=False)
    connection.execute("ATTACH ':memory:' AS leetcode")
    connection.executescript(TABLES)
    yield Database(connection=connection, cursor=connection.cursor(PostgresCursor))
    connection.close()
