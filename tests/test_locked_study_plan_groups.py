"""
Bug: a plan with premium-only groups never became complete for a signed-out user. Every
later run went through all its saved problems again, and no run said what was locked.

Bug: a plan that is premium-only as a whole was saved with a total of 0 and no problems.
Every later run then took it for complete and never asked LeetCode for it again.
"""

import pytest
import requests

import main
from leetcode.study_plan import StudyPlan
from tests.test_partial_study_plan import (
    LeetCodeStandIn,
    linked_problems,
    run_scraper,
)

LOCKED_GROUP = {
    "name": "With Dynamic Programming",
    "premiumOnly": True,
    "questionNum": 2,
    "questions": [],
}
# What leetcode.com/graphql returned to a signed-out caller, with two of the plan's 8
# groups, the fields the scraper reads, and long texts cut.
STUDY_PLAN = {
    "slug": "binary-search",
    "name": "Binary Search",
    "description": "8 common binary search patterns\r\n42 classic binary search problems",
    "planSubGroups": [
        {
            "name": "Math",
            "premiumOnly": False,
            "questionNum": 3,
            "questions": [
                {"titleSlug": "valid-perfect-square"},
                {"titleSlug": "sqrtx"},
                {"titleSlug": "arranging-coins"},
            ],
        },
        LOCKED_GROUP,
    ],
}
# What it returned to the same caller for a plan that is premium-only as a whole.
LOCKED_PLAN = {
    "slug": "premium-algo-100",
    "name": "Premium Algo 100",
    "description": "Curated premium problems",
    "premiumOnly": True,
    "planSubGroups": [],
}
QUESTIONS = {
    "valid-perfect-square": {
        "questionId": "367",
        "title": "Valid Perfect Square",
        "titleSlug": "valid-perfect-square",
        "content": "<p>Given a positive integer num, return <code>true</code></p>",
        "difficulty": "Easy",
        "topicTags": [{"name": "Math"}, {"name": "Binary Search"}],
        "companyTags": None,
        "hints": [],
        "solution": {"id": "792", "title": "Valid Perfect Square", "content": None},
    },
    "sqrtx": {
        "questionId": "69",
        "title": "Sqrt(x)",
        "titleSlug": "sqrtx",
        "content": "<p>Given a non-negative integer <code>x</code></p>",
        "difficulty": "Easy",
        "topicTags": [
            {"name": "Math"},
            {"name": "Binary Search"},
            {"name": "Newton's Method"},
        ],
        "companyTags": None,
        "hints": [
            "Try exploring all integers. (Credits: @annujoshi)",
            "Use the sorted property of integers to reduced the search space. (Credits: @annujoshi)",
        ],
        "solution": {"id": "757", "title": "Sqrt(x)", "content": None},
    },
    "arranging-coins": {
        "questionId": "441",
        "title": "Arranging Coins",
        "titleSlug": "arranging-coins",
        "content": "<p>You have <code>n</code> coins</p>",
        "difficulty": "Easy",
        "topicTags": [{"name": "Math"}, {"name": "Binary Search"}],
        "companyTags": None,
        "hints": [],
        "solution": {"id": "916", "title": "Arranging Coins", "content": None},
    },
    "super-egg-drop": {
        "questionId": "923",
        "title": "Super Egg Drop",
        "titleSlug": "super-egg-drop",
        "content": "<p>You are given <code>k</code> identical eggs</p>",
        "difficulty": "Hard",
        "topicTags": [
            {"name": "Math"},
            {"name": "Binary Search"},
            {"name": "Dynamic Programming"},
        ],
        "companyTags": None,
        "hints": [],
        "solution": {"id": "528", "title": "Super Egg Drop", "content": None},
    },
    "make-array-strictly-increasing": {
        "questionId": "1290",
        "title": "Make Array Strictly Increasing",
        "titleSlug": "make-array-strictly-increasing",
        "content": "<p>Given two integer arrays <code>arr1</code> and <code>arr2</code></p>",
        "difficulty": "Hard",
        "topicTags": [
            {"name": "Array"},
            {"name": "Binary Search"},
            {"name": "Dynamic Programming"},
            {"name": "Sorting"},
            {"name": "Longest Increasing Subsequence"},
        ],
        "companyTags": None,
        "hints": ["Use dynamic programming."],
        "solution": {
            "id": "1900",
            "title": "Make Array Strictly Increasing",
            "content": "[TOC]\n\n## Solution",
        },
    },
}


@pytest.fixture
def leetcode(monkeypatch, database):
    stand_in = LeetCodeStandIn(STUDY_PLAN, QUESTIONS)
    monkeypatch.setattr(requests, "post", stand_in.post)
    monkeypatch.setattr(main, "Database", lambda: database)
    return stand_in


def test_a_run_saves_the_listed_problems_and_says_what_is_locked(
    leetcode, database, capsys
):
    run_scraper("binary-search")

    assert linked_problems(database) == [
        ("arranging-coins", "Math"),
        ("sqrtx", "Math"),
        ("valid-perfect-square", "Math"),
    ]
    output = capsys.readouterr().out
    assert "2 of the 5 problems in study plan Binary Search are locked" in output
    assert "- With Dynamic Programming (2)" in output


def test_a_later_run_asks_for_no_saved_problem(leetcode, capsys):
    run_scraper("binary-search")
    leetcode.requested.clear()
    capsys.readouterr()

    run_scraper("binary-search")

    assert leetcode.requested == ["binary-search"]
    assert "- With Dynamic Programming (2)" in capsys.readouterr().out


def test_a_later_run_adds_a_group_leetcode_has_started_to_list(leetcode, database):
    """
    The reply that lists the group is made up: no reply to a Premium account was at hand,
    and the group's two problems are real ones chosen for their topics.
    """
    run_scraper("binary-search")
    opened_group = {
        **LOCKED_GROUP,
        "questions": [
            {"titleSlug": "super-egg-drop"},
            {"titleSlug": "make-array-strictly-increasing"},
        ],
    }
    leetcode.study_plan = {
        **STUDY_PLAN,
        "planSubGroups": [STUDY_PLAN["planSubGroups"][0], opened_group],
    }

    run_scraper("binary-search")

    assert linked_problems(database) == [
        ("arranging-coins", "Math"),
        ("make-array-strictly-increasing", "With Dynamic Programming"),
        ("sqrtx", "Math"),
        ("super-egg-drop", "With Dynamic Programming"),
        ("valid-perfect-square", "Math"),
    ]


def test_a_plan_that_opens_with_a_locked_group_is_saved(leetcode, database, capsys):
    """
    A locked group came last in every plan seen, so this order is made up. The first
    group's size sets the number of threads, and a pool of no threads is refused.
    """
    leetcode.study_plan = {
        **STUDY_PLAN,
        "planSubGroups": STUDY_PLAN["planSubGroups"][::-1],
    }

    run_scraper("binary-search")

    assert len(linked_problems(database)) == 3
    assert "- With Dynamic Programming (2)" in capsys.readouterr().out


def test_a_locked_plan_is_named_and_not_saved(leetcode, database, capsys):
    leetcode.study_plan = LOCKED_PLAN

    run_scraper("premium-algo-100")

    assert "Study plan Premium Algo 100 is locked" in capsys.readouterr().out
    assert not database.does_study_plan_exist("premium-algo-100")


def test_a_later_run_asks_for_a_locked_plan_again(leetcode, capsys):
    leetcode.study_plan = LOCKED_PLAN
    run_scraper("premium-algo-100")
    leetcode.requested.clear()
    capsys.readouterr()

    run_scraper("premium-algo-100")

    assert leetcode.requested == ["premium-algo-100"]
    assert "Study plan Premium Algo 100 is locked" in capsys.readouterr().out


def test_a_plan_saved_empty_is_filled_once_leetcode_lists_it(leetcode, database):
    """
    The row is what earlier versions left for a locked plan. The reply that lists the plan
    is made up: no reply to a Premium account was at hand, and its group is a real one
    from another plan.
    """
    database.insert_study_plan(
        StudyPlan(
            name=LOCKED_PLAN["name"],
            slug=LOCKED_PLAN["slug"],
            description=LOCKED_PLAN["description"],
            expected_number_of_problems=0,
        )
    )
    leetcode.study_plan = {
        **LOCKED_PLAN,
        "planSubGroups": [STUDY_PLAN["planSubGroups"][0]],
    }

    run_scraper("premium-algo-100")

    assert linked_problems(database) == [
        ("arranging-coins", "Math"),
        ("sqrtx", "Math"),
        ("valid-perfect-square", "Math"),
    ]
