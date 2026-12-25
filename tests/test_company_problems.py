"""Bug: `--company` stopped before it had stored and printed the whole company list."""

import re
from argparse import Namespace
from unittest.mock import MagicMock

import psycopg2
import requests

import main
from database.database import Database
from tests.test_company_timeframe import SIGNED_OUT_USER

# The schema in https://github.com/daily-coding-problem/database has only these.
PUBLISHED_TABLES = {"problems", "study_plans", "study_plan_problems"}

# leetcode.com/graphql's replies for the first two questions of a public list,
# with long texts cut. Company lists come back empty without a Premium account.
QUESTIONS = {
    "two-sum": {
        "questionId": "1",
        "title": "Two Sum",
        "titleSlug": "two-sum",
        "content": "<p>You are given an array of integers <code>nums</code></p>",
        "difficulty": "Easy",
        "topicTags": [{"name": "Array"}, {"name": "Hash Table"}],
        "companyTags": None,
        "hints": ["A really brute force way would be to search for all pairs"],
        "solution": {"id": "7", "title": "Two Sum", "content": "## Video Solution"},
    },
    "add-two-numbers": {
        "questionId": "2",
        "title": "Add Two Numbers",
        "titleSlug": "add-two-numbers",
        "content": "<p>You are given two <strong>non-empty</strong> linked lists</p>",
        "difficulty": "Medium",
        "topicTags": [{"name": "Linked List"}, {"name": "Math"}],
        "companyTags": None,
        "hints": [],
        "solution": {
            "id": "30",
            "title": "Add Two Numbers",
            "content": "## Video Solution",
        },
    },
}


def answer_as_leetcode(url, json, headers):
    variables = json.get("variables", {})
    if "favoriteSlug" in variables:
        questions = [{"titleSlug": slug} for slug in QUESTIONS]
        data = {"favoriteQuestionList": {"questions": questions}}
    elif "titleSlug" in variables:
        data = {"question": dict(QUESTIONS[variables["titleSlug"]])}
    else:
        data = SIGNED_OUT_USER["data"]
    reply = MagicMock()
    reply.json.return_value = {"data": data}
    return reply


class EmptyDatabaseCursor:
    """Answer as an empty PostgreSQL with the published schema, and keep inserts."""

    def __init__(self):
        self.inserted = []
        self.row = None

    def execute(self, sql, params):
        for table in re.findall(r"leetcode\.(\w+)", sql):
            if table not in PUBLISHED_TABLES:
                raise psycopg2.errors.UndefinedTable(
                    f'relation "leetcode.{table}" does not exist'
                )
        if "INSERT INTO leetcode.problems" in sql:
            self.inserted.append(params["slug"])
            self.row = (len(self.inserted),)
        else:
            self.row = (False,)

    def fetchone(self):
        return self.row


def test_company_option_stores_and_prints_the_whole_list(monkeypatch, capsys):
    cursor = EmptyDatabaseCursor()
    database = Database(connection=MagicMock(), cursor=cursor)
    monkeypatch.setattr(requests, "post", answer_as_leetcode)
    monkeypatch.setattr(main, "Database", lambda: database)

    main.main(
        Namespace(
            csrf_token="",
            leetcode_session="",
            problems=None,
            plans=None,
            company="google",
            timeframe="3m",
        )
    )

    assert cursor.inserted == ["two-sum", "add-two-numbers"]
    assert capsys.readouterr().out.splitlines()[-1] == (
        "[Problem(id=1, title=Two Sum, difficulty=Easy), "
        "Problem(id=2, title=Add Two Numbers, difficulty=Medium)]"
    )
