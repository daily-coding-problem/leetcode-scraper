from typing import List


class Problem:
    def __init__(
        self,
        id: int,
        title: str,
        slug: str,
        content: str,
        difficulty: str,
        topics: List[str],
        companies: List[str],
        hints: List[str],
        solution: str = None,
    ):
        self.id = id
        self.title = title
        # LeetCode's own slug. The title cannot give it: "Pow(x, n)" is powx-n.
        self.slug = slug
        self.link = f"https://leetcode.com/problems/{slug}/"
        self.content = content
        self.difficulty = difficulty
        self.topics = topics
        self.companies = companies
        self.hints = hints
        self.solution = solution

    def to_dict(self):
        return {
            "id": self.id,
            "slug": self.slug,
            "title": self.title,
            "content": self.content,
            "difficulty": self.difficulty,
            "topics": self.topics,
            "companies": self.companies,
            "hints": self.hints,
            "link": self.link,
        }

    def __repr__(self):
        return (
            f"Problem(id={self.id}, title={self.title}, difficulty={self.difficulty})"
        )
