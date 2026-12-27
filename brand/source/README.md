# Banner source

`brand/banner.png` and `brand/banner.gif` are drawn from what the scraper prints
while it fetches public problems, and from what `psql` then reads back. To rebuild
them, from the repository's root:

```bash
bash brand/source/build.sh
```

It needs [Flox](https://flox.dev), Git, Node.js 22.12.0 or newer, ffmpeg, PostgreSQL's `initdb`,
`pg_ctl`, `createdb` and `psql`, a network connection to LeetCode and GitHub, and a
headless Chrome. It finds the one `npx playwright install chromium-headless-shell`
installs; set `CHROME` to use another.

The run does not sign in to LeetCode. The PostgreSQL it starts is a throwaway that
listens on 127.0.0.1 only, with the tables from a pinned commit of the
[database repository](https://github.com/daily-coding-problem/database).

The windows leave out the lettering the scraper prints first, its author line, and
its lines about official solutions. The study plan window shows selected opening
lines, the last six whole lines about fetched or added problems, and the summary.

The Geist Mono and Libre Franklin fonts in `assets/` are under the SIL Open Font License, in
`assets/OFL.txt` and `assets/LibreFranklin-OFL.txt`.
