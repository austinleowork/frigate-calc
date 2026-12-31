# austin and brandons frigate calc (calc is short for calculator)

A joke site for a few friends. The front page says whether the ARC Raiders Frigate is on in NA and EU. Behind the words are 24 hidden mini games, most sharing one fake-chip balance. No real money, ever.

Live: https://austinleowork.github.io/frigate-calc/

## Working with Austin

- Keep replies short, casual and in plain words. Say what changed for the player, not how the code works.
- Tell him before you start if a request is big or could break something. Otherwise build it.
- **Never limit bets by level.** He turned that down. Levels only add things.
- **Never touch anyone's balance or cars** unless he asks for a wipe.
- **Ask before changing the Firebase rules.** He publishes them himself in the Firebase console.
- Original characters, cars, names and art only. No real brands, songs or game characters.
- Stay inside this repo. It has nothing to do with his other work.

## How it is built

- Plain HTML, CSS and JavaScript. No framework, no build step, no packages. **Each page is one self-contained file, and the HTML files are the source: edit them directly.** Pictures are drawn in code (SVG or canvas) and sounds are made with WebAudio, off by default.
- `.github/workflows/update.yml` publishes on every push to `main` (about a minute) and refreshes `schedule.json` from MetaForge every 2 hours. That job commits to `main` too, so pull before you push. Only `*.html` and `schedule.json` get published.
- `index.html` is the front page. Every easter egg is a link on a word there. `garage.html` is the menu of all games plus the hourly claim, levels, looks and leaderboard. A new game needs a link in both. On every other page, the top left link goes to the garage and the Frigate status in the top right goes to the front page.
- In the garage, the leaderboard sits at the top (first four plus you, with a button for the rest), then levels, then the games, with jump links above it all. The backdrop, `#bg`, is dark brick with soft lamp light, kept quiet on purpose. Austin found a full night garage scene too busy but liked the design, so it is saved in `art/night-garage.svg` for later.
- `calc.html` is a real calculator, and 0 ÷ 0 opens the chicken game. `goose.html` (behind Canada) does not use chips.

## Shared code

Three blocks are copied word for word into the game pages. Change one copy, then run `python3 tools/sync_shared.py`.

| Block | Edit it in | Copied to |
|---|---|---|
| `const Sync` (one save on several devices) | `garage.html` | every page that uses chips |
| `const Bank` (balance, levels, looks, one-tab lock) | `garage.html` | every page that uses chips |
| `const Board` script (sends your score) | `blackjack.html` | the games, except poker, which has its own |

- `Bank.link(g, 'bal')` joins a game's state to the shared balance. It also takes over `g.best` and `g.refills`, so never use those two names for a game's own records.
- `Bank.solo(KEY)` allows one tab at a time. Any game that saves a bet in progress needs it, or the same bet can pay twice from two tabs. Blackjack, roulette, craps, mines, chicken, crash, race, Barn Find and Pit Stop use it.
- `Bank.win(profit)` is the Frigate multiplier: while the Frigate is up in NA or EU, profit pays 1.2x (`BOOST`). Every chip game calls it once, when the player sees the result, with what they won minus what they bet. It does nothing on a loss. Poker is left out on purpose, because friends could pass chips back and forth.

## What is saved in each browser

- `frigate-bank`: `{bal, best, refills, lvl}`. New players start with 5,000 and can refill when broke. `lvl` is the bought level, 0 to 12.
- `frigate-link` (the device code) and `frigate-before-link` (what a device had before it was linked, for Undo).
- `frigate-look` (felt and card back), `frigate-me` (leaderboard name and key), `frigate-poker` (poker buy-in receipt), `frigate-drag-keep` and `frigate-drag` (cars and drag races), and one `frigate-<game>` key per game.
- **Don't rename or reshape these.** Friends have billions and cars saved there, and nothing on a server can bring them back.

## Levels

Bought in the garage and kept for good, even when broke. The tables are in `Bank`: `NAMES`, `PRICE`, `GIFTS` (hourly claim), `TOPS` (top bet on the slots and Loot Drop), `BIG` (bigger chips), `FELTS` and `BACKS`. The rank badges are drawn in `garage.html`.

## Barn Find

`barn.html`. Bid against Gus and The Boss on a car under a tarp. The rules sit between `What can be under the tarp` and `end of rules`. After changing any of them, run `node tests/barn_odds.js`, which works out perfect play exactly. It should stay a little above zero (about 7% of the sale size now), and careless play should lose. Salty the peanut, in a propeller beanie, drives the Peanut Mobile there. Salty also shows up in the Highway traffic, the Derby infield and the pit crew just for looks. The Peanut Mobile is for sale at the Drag Strip for 2.5 billion, with the same speed as the two 1 billion cars on purpose.

## Pit Stop

`pit.html`. Hold and let go to tighten four wheels, fuel up, then leave on green. Rival stop times decide your place, and loose wheels or low fuel can end the race. The rules sit between `The rules of a pit stop` and `end of rules`. After changing any of them, run `node tests/pit_odds.js`, which plays it with made-up players from clumsy to very good. The clock starts with the player's first hold, not when they bet. Sunday Cup is meant to be friendly: a casual player loses only a little there and a good one comes out ahead. In the other two, a good player should about break even. Each race has a top bet because of that. It is the same for every level.

## Mall Stack

`tower.html`. Stop the sliding cubes on top of each other, and cash out whenever. After changing the widths, speeds or payouts, run `node tests/tower_odds.js`, which plays it with made-up humans from clumsy to very good. An average player should reach the top about 1 in 4 on Chill, 1 in 10 on Normal, 1 in 30 on Fast and 1 in 100 on Turbo. It pays players back more than they bet on purpose. The top bet on each speed keeps that small.

## Playing on more than one device

Made in the garage under "Play on another device". A random 12 letter code like `K7QM-4XWP-9RTD` (no password, on purpose) opens the same save anywhere. The save sits in Firebase under `saves/<code>`.

- Everything in storage that starts with `frigate-` is shared, except the keys in `HERE` (the link itself, poker chips on a table, and a few device settings). New games are covered without doing anything.
- One device plays at a time. Opening the site on one covers the other with "Play here instead".
- Each save has a number, and the database only takes the next number up, so an old copy can't replace a newer one.
- `Sync.join` puts two saves together: balances add up what each device won or lost, and cars, levels and best quarter miles are never lost. A new game that saves a bet in progress goes in its `SOLO` list, so one bet can't pay on two devices.
- `Sync` must stay above `Bank` in each page, because it has to see the storage before the game changes it.
- Nobody is linked until they make a code. Without one, nothing is sent.

## Firebase

- Realtime Database, free plan, no accounts. `players` is the leaderboard, `keys` stops people overwriting each other, `tables` is poker, `saves` is for playing on several devices. Scores are on the honor system. That is fine, it's friends.
- `firebase-rules.json` is a reference copy. The rules in the Firebase console are the real ones.
- The database address in the pages is meant to be public. Never commit a private key or a service account.
- Tests must not write to the real database. The ones here block it or use the fake one in `tests/fake_db.py`.

## Poker

The host's browser deals. Other players send moves through `tables`. Each player's cards are locked with that player's own key, so the database never shows them. If the host leaves, another player's browser takes over. Friends can pass each other chips this way, and Austin is fine with that.

## Testing

`pip install playwright && playwright install chromium`, then:

- `python3 tests/check.py`: every page on desktop and phone, rich and broke. Errors, sideways scrolling, links, and whether the shared code matches.
- `python3 tests/levels.py`: buying levels and what they unlock.
- `python3 tests/two_tabs.py`: the same bet can't pay twice.
- `python3 tests/boost.py`: the Frigate multiplier, and who sees the new player row.
- `python3 tests/barn.py`: Barn Find's money, refreshes and two tabs.
- `python3 tests/pit.py`: Pit Stop's money, played with a real mouse, plus refreshes and two tabs.
- `python3 tests/devices.py`: one save on two devices, using the fake database. Run it after touching `Sync` or `Bank`.
- `python3 tests/poker.py`: three players at one table, using the fake database.

Tests that check exact money use a made-up schedule or none, so the real Frigate can't change the result.

The tests save screenshots in a `frigate-shots` folder in the system's temp folder. Set `CHROME` to a browser's path to use that one instead of Playwright's.

Run `check.py` after every change, plus the one that covers what you touched. If you change a payout, simulate it and check the house edge. Then look at a screenshot on desktop (about 1200 px wide, which is Austin's window) and on a phone (390 px). The main button should be on screen without scrolling on desktop.

## Ideas on hold

- **Wipe**, only when Austin asks: everyone back to 5,000, drag strip cars stay, and ask whether levels stay. Clear `frigate-poker` too. It can't be undone, so save a copy of the leaderboard first.
- **Seasons**: a reset together every month or two, with a trophy for the winner.
- **Poker tournaments.**
- **Your garage page**: the cars someone owns from the Drag Strip, parked in front of the scene in `art/night-garage.svg`. Austin likes it, for later. The same scene could also be the Drag Strip's showroom.
