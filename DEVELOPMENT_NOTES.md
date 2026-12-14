# Development Notes

A short log of what I tried, what broke, and what I changed.

## 1. First ESPN attempt failed
My first version asked ESPN for the whole season in one request using a date range. ESPN rejected it with HTTP 400 every time, and my code retried three times for nothing. I fixed it by asking for one week at a time and by not retrying 4xx errors, because retrying a bad request can't fix it. The failing version was never committed, so the fixed version is in the Stage 1 commit.

## 2. ESPN has no betting lines
The ESPN data has scores but no spreads, so I added the nflverse games.csv file as a second source and merged the two.

## 3. Team abbreviations
The two sources do not always spell team abbreviations the same way, so I added a small mapping. After that, all 272 games matched in the merge.

## 4. A tie made "top team" unclear
Four teams finished 12-5 against the spread, so the order of the top three was arbitrary. I added a tie-break on average points versus the spread and wrote a test for it. I also checked my results against published 2025 records from BetMGM. Seattle and the Rams matched. New England was off by one game, which I think comes from different sportsbooks using slightly different closing lines.

## 5. The app file was missing
When I first tried to run Streamlit it said the file did not exist, because I had not created it yet. I created it and committed it.