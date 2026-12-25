"""
Bug: a problem's slug was built from its title, so "Implement Trie (Prefix Tree)" was
saved with a slug and a link LeetCode does not know, and was fetched again on every run.
"""

from unittest.mock import MagicMock

import pytest
import requests

from leetcode.api.client import Client
from leetcode.api.configuration import Configuration
from leetcode.leetcode import LeetCode
from tests.test_company_timeframe import SIGNED_OUT_USER

SLUG = "implement-trie-prefix-tree"
# Both replies are what leetcode.com/graphql returned to a signed-out caller, with the
# problem's statement cut to its first words.
QUESTION = {
    "questionId": "208",
    "title": "Implement Trie (Prefix Tree)",
    "titleSlug": "implement-trie-prefix-tree",
    "content": "<p>A <strong>trie</strong> or <strong>prefix tree</strong></p>",
    "difficulty": "Medium",
    "topicTags": [
        {"name": "Hash Table"},
        {"name": "String"},
        {"name": "Design"},
        {"name": "Trie"},
    ],
    "companyTags": None,
    "hints": [],
}
NO_SOLUTION = {"data": {"question": {"solution": None}}}


@pytest.fixture
def fetched(monkeypatch):
    """Stand in for LeetCode and collect the slug of each problem it is asked for."""
    slugs = []

    def post(url, json, headers):
        reply = MagicMock()
        if "getQuestionDetail" in json["query"]:
            slugs.append(json["variables"]["titleSlug"])
            # Like LeetCode, answer only the fields the query names.
            asked = json["query"].split()
            reply.json.return_value = {
                "data": {"question": {k: v for k, v in QUESTION.items() if k in asked}}
            }
        elif "officialSolution" in json["query"]:
            reply.json.return_value = NO_SOLUTION
        else:
            reply.json.return_value = SIGNED_OUT_USER
        return reply

    monkeypatch.setattr(requests, "post", post)
    return slugs


def run_scraper(database):
    """Fetch the problem as a new run does, with nothing remembered but the database."""
    return LeetCode(Client(Configuration()), database).fetch_and_store_problem(SLUG)


def test_a_problem_is_saved_with_leetcodes_slug_and_link(database, fetched):
    run_scraper(database)

    saved = database.connection.execute("SELECT slug, link FROM leetcode.problems")
    assert saved.fetchall() == [
        (SLUG, "https://leetcode.com/problems/implement-trie-prefix-tree/")
    ]


def test_a_saved_problem_is_not_fetched_by_the_next_run(database, fetched):
    run_scraper(database)
    run_scraper(database)

    assert fetched == [SLUG]


def test_a_study_plans_saved_problem_keeps_leetcodes_slug(database, fetched):
    """A plan's problems are fetched again when their slug is not one the plan lists."""
    problem = run_scraper(database)
    database.connection.execute(
        "INSERT INTO leetcode.study_plans (id, slug) VALUES (1, 'leetcode-75')"
    )
    database.insert_study_plan_problem(1, problem.id, "Trie")

    saved = database.get_problems_by_study_plan_slug("leetcode-75")

    assert [problem.slug for problem in saved] == [SLUG]
