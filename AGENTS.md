# Agent notes

Run the tests with the local Bellows check, from the project root, on committed changes:

```sh
bellows verify --repository daily-coding-problem/leetcode-scraper --base origin/main --profile local --submodules recursive
```

- This command is the merge check. There are no hosted workflows.
- Do not pass `--report`; it publishes a status.
- The check needs no database.
