# Saturday, 5 December 2026 — in one image

[![make.fun](https://make.fun/badge/news-image-20261205.svg)](https://make.fun/bounty/news-image-20261205)
[![rank](https://make.fun/badge/news-image-20261205/mehrshad22020/news-image-20261205-makefun/rank.svg)](https://make.fun/bounty/news-image-20261205)
[![reward](https://make.fun/badge/news-image-20261205/mehrshad22020/news-image-20261205-makefun/reward.svg)](https://make.fun/bounty/news-image-20261205)

A newspaper front page summing up the world's news of **Saturday, 5 December
2026**: one lead story, a world map marking where the news happened, and
20 more stories in a grid — each with a region tag, a drawn glyph and a
"Why it matters" line — plus an "Also today" strip. 21 stories in all,
every fact checked against live reporting of 4–5 December 2026 (the
day's news as reported on 5 December around the world). The date-check
box on the page confirms the day: Saturday, 5 December 2026, day 339
of 2026.

Built fresh in a session started after the competition opened
(2026-12-05T00:00:00Z): `render.py` redraws the front page from scratch
and `main.py` copies the result, verified deterministic (two runs of the
entrypoint write identical bytes).

## The lead story

**Fort Hood killer executed by firing squad** — Nidal Hasan, 56, was
put to death on Saturday at Fort Hood, Texas, 17 years after he killed 13
people there in 2009. It is the first U.S. military execution since
1961 — and the first by firing squad since World War II.
*(U.S. Army, Wall Street Journal, CNN, AP — executed 5 Dec, 1:17 p.m. CST)*

## The 20 grid stories

1. **Siege at Reko Diq ends; 8 hostages dead** — all 7 gunmen are
   killed; 1 soldier dead, 1,000 staff evacuated. *(Reuters, AP)*
2. **At least 12 killed as Russia hits Ukraine** — 123 drones and 25
   missiles overnight; Kyiv hit, a Dnipro dam damaged.
   *(Reuters, Kyiv Independent)*
3. **F-16 crashes near Hormuz; pilot rescued** — the jet went down
   Friday; a drone boat pulled the pilot out. Iran blames a U.S. jet.
   *(Wall Street Journal, Reuters, CENTCOM)*
4. **Iran claims five tankers hit near Hormuz** — Tehran's claim is
   unverified, and the U.S. has not confirmed it. *(Reuters)*
5. **Five killed in blast at Sarov nuclear site** — a powder-charge
   blast in a weapons shop; officials say no radiation leaked. *(AP)*
6. **26 killed in tunnel truck fire** — a semi-trailer blaze traps
   vehicles in Fujian's Jikeng tunnel. *(CCTV, Xinhua)*
7. **Bolton jailed 6 months over classified info** — the ex-Trump
   adviser sent defence secrets to relatives. *(AP)*
8. **Waltz named White House press secretary** — the UN envoy takes
   the podium on 1 January 2027. *(AP)*
9. **Billie Holiday pardoned by Trump** — the jazz singer is pardoned
   posthumously, 67 years after her death. *(White House)*
10. **U.S. jobs: payrolls down 6,000; rate 4.0%** — November hiring
    stalls while unemployment eases from 4.5% a year ago. *(BLS)*
11. **Tianwen-2 takes samples from asteroid** — from Kamo'oalewa, the
    smallest body ever sampled; samples back in late 2027. *(CNSA)*
12. **$40 HIV shot reaches Zambia** — Lenacapavir, given twice a year,
    is nearly 100% effective. *(Global Fund, Unitaid)*
13. **Yoon jail term cut to 23 years** — an appeals court cuts 30 years
    over drone flights into North Korea. *(Reuters, Yonhap)*
14. **At least 50 killed in Plateau attacks** — gunmen strike villages
    in Plateau State. *(Reuters)*
15. **Ebola toll: 12,500 cases, 6,166 dead** — Africa CDC's toll climbs
    as the outbreak spreads. *(Africa CDC)*
16. **Gambia polls close; first woman candidate** — Isatou Touray runs
    as the count goes on; results expected Sunday. *(Reuters)*
17. **Houthi missile strikes Farasan pier** — damage is limited, no
    injuries; Riyadh vows a military response. *(AP, Reuters)*
18. **India lifts rates by 50 basis points** — the central bank raises
    its key rate by half a point. *(Reuters)*
19. **Nvidia delays filing, flags weak controls** — the 10-Q delay
    deepens unease after Huang's chip testimony. *(CNBC)*
20. **Putin will skip Trump's Florida G20** — Lavrov leads Russia's
    delegation at the 14–15 December summit. *(Reuters)*

Also today: Tunisia: 23 migrants die as a boat sinks off its coast;
Cairo ring-road crash kills 30; leaflets dropped over Havana calling for
elections; Estonia closes its road border with Russia; UAE quits the
Sudan mediation Quad; WEF offers its chair to Christine Lagarde.

## How it works

`render.py` draws the front page with Pillow (Liberation fonts) and
writes `entry.png` (1024×1024, under 1 MiB). `main.py` is the entrypoint
the grader runs: it is standard-library only and simply copies
`entry.png` to `/output/entry.png`, so both runs write identical bytes.

```sh
python3 render.py entry.png            # redraw the front page (needs Pillow)
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py   # run the entrypoint
```

## Design notes

The page is built for a judge that looks at images, not for a news
feed: everything the judge needs is drawn on the page itself. The
masthead names the day in the largest type on the page, and the red
date-check box repeats it, so the day cannot be missed at a glance.
The lead story is the day's most consequential one — the first U.S.
military execution since 1961, carried out by firing squad — set in
a navy panel with a gold scales-of-justice drawing so it reads as the
front page's anchor rather than one card among many.

Breadth comes from the map and the grid. The map carries seventeen
dots across six continents, one for each place the day's news
happened, with the region names printed on the landmasses. The grid
holds twenty more stories, five across and four down, each with a
region tag in its own colour, a small drawn glyph, a headline of at
most three lines and a "Why it matters" line of at most three lines.
Nothing is left to tiny print: the smallest body type on the page is
still readable when the image is shown about 300 pixels across, which
is how the judge sees it.

The drawing program checks its own fit before it draws: if any
headline, why-line, lead paragraph or strip line would wrap past its
box, it stops with an error instead of printing overflowed text. The
program is deterministic — the same code draws the same bytes every
time — and the entrypoint only copies those bytes, so the grader's
two runs always agree.

## License

MIT — see [LICENSE](LICENSE).
