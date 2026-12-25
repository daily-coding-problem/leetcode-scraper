"""
Bug: a study plan saved with a problem missing never became complete. Every later run
fetched that problem again and saved no link from it to the plan.
"""

from argparse import Namespace
from unittest.mock import MagicMock

import pytest
import requests

import main
from tests.test_company_timeframe import SIGNED_OUT_USER
from tests.test_problem_slug import QUESTION as IMPLEMENT_TRIE

# What leetcode.com/graphql returned to a signed-out caller, with two of the plan's 22
# groups, the fields the scraper reads, and long texts cut.
STUDY_PLAN = {
    "slug": "leetcode-75",
    "name": "LeetCode 75",
    "description": "75 Essential & Trending Problems",
    "planSubGroups": [
        {
            "name": "Queue",
            "premiumOnly": False,
            "questionNum": 2,
            "questions": [
                {"titleSlug": "number-of-recent-calls"},
                {"titleSlug": "dota2-senate"},
            ],
        },
        {
            "name": "Trie",
            "premiumOnly": False,
            "questionNum": 2,
            "questions": [
                {"titleSlug": "implement-trie-prefix-tree"},
                {"titleSlug": "search-suggestions-system"},
            ],
        },
    ],
}
QUESTIONS = {
    "number-of-recent-calls": {
        "questionId": "969",
        "title": "Number of Recent Calls",
        "titleSlug": "number-of-recent-calls",
        "content": "<p>You have a <code>RecentCounter</code> class</p>",
        "difficulty": "Easy",
        "topicTags": [{"name": "Design"}, {"name": "Queue"}, {"name": "Data Stream"}],
        "companyTags": None,
        "hints": [],
        "solution": {"id": "1014", "title": "Number of Recent Calls", "content": None},
    },
    "dota2-senate": {
        "questionId": "649",
        "title": "Dota2 Senate",
        "titleSlug": "dota2-senate",
        "content": "<p>In the world of Dota2, there are two parties</p>",
        "difficulty": "Medium",
        "topicTags": [{"name": "String"}, {"name": "Greedy"}, {"name": "Queue"}],
        "companyTags": None,
        "hints": [],
        "solution": {"id": "1826", "title": "Dota2 Senate", "content": None},
    },
    "implement-trie-prefix-tree": {
        **IMPLEMENT_TRIE,
        "solution": {
            "id": "40",
            "title": "Implement Trie (Prefix Tree)",
            "content": None,
        },
    },
    "search-suggestions-system": {
        "questionId": "1397",
        "title": "Search Suggestions System",
        "titleSlug": "search-suggestions-system",
        "content": "<p>You are given an array of strings <code>products</code></p>",
        "difficulty": "Medium",
        "topicTags": [
            {"name": "Array"},
            {"name": "String"},
            {"name": "Binary Search"},
            {"name": "Trie"},
            {"name": "Sorting"},
            {"name": "Heap (Priority Queue)"},
        ],
        "companyTags": None,
        "hints": [
            "Brute force is a good choice because length of the string is ≤ 1000.",
            "Binary search the answer.",
            "Use Trie data structure to store the best three matching. Traverse the Trie.",
        ],
        "solution": {
            "id": "1067",
            "title": "Search Suggestions System",
            "content": "## Solution",
        },
    },
}


class LeetCodeStandIn:
    """Answer as leetcode.com/graphql, and drop the connection for one problem."""

    def __init__(self, study_plan, questions):
        self.study_plan = study_plan
        self.questions = questions
        self.user = SIGNED_OUT_USER["data"]["userStatus"]
        self.unreachable = None
        self.requested = []

    def post(self, url, json, headers):
        variables = json.get("variables", {})
        if "slug" in variables:
            self.requested.append(variables["slug"])
            data = {"studyPlanV2Detail": dict(self.study_plan)}
        elif "titleSlug" in variables:
            slug = variables["titleSlug"]
            if slug == self.unreachable:
                raise requests.ConnectionError("Connection aborted.")
            self.requested.append(slug)
            data = {"question": dict(self.questions[slug])}
        else:
            data = {"userStatus": self.user}
        reply = MagicMock()
        reply.json.return_value = {"data": data}
        return reply


@pytest.fixture
def leetcode(monkeypatch, database):
    """Stand in for LeetCode, after a run that lost the connection for one problem."""
    stand_in = LeetCodeStandIn(STUDY_PLAN, QUESTIONS)
    monkeypatch.setattr(requests, "post", stand_in.post)
    monkeypatch.setattr(main, "Database", lambda: database)

    stand_in.unreachable = "search-suggestions-system"
    run_scraper()
    stand_in.unreachable = None
    assert len(linked_problems(database)) == 3
    return stand_in


def run_scraper(plan="leetcode-75", problems=None):
    main.main(
        Namespace(
            csrf_token="",
            leetcode_session="",
            problems=problems,
            plans=[plan] if plan else None,
            company=None,
            timeframe="6m",
        )
    )


def linked_problems(database):
    return database.connection.execute(
        "SELECT p.slug, spp.category_name FROM leetcode.study_plan_problems spp"
        " JOIN leetcode.problems p ON p.id = spp.problem_id ORDER BY p.slug"
    ).fetchall()


def test_the_next_run_links_the_missing_problem_under_its_category(leetcode, database):
    run_scraper()

    assert linked_problems(database) == [
        ("dota2-senate", "Queue"),
        ("implement-trie-prefix-tree", "Trie"),
        ("number-of-recent-calls", "Queue"),
        ("search-suggestions-system", "Trie"),
    ]


def test_a_plan_completed_by_a_later_run_is_not_fetched_again(leetcode, capsys):
    run_scraper()
    leetcode.requested.clear()
    capsys.readouterr()

    run_scraper()

    assert leetcode.requested == []
    assert "Study plan LeetCode 75 already fetched" in capsys.readouterr().out
