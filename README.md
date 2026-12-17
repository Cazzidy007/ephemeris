# Ephemeris

A morning email about what today means: in the sky, in four faiths, in living cultures, among the old gods, and in history back to Egypt and Babylon.

![The email for 16 December 2026](docs/preview.png)

*Ephemeris* is Greek for "of the day". Astronomers use it for a table of the sky. Alexander's court used it for the daily journal of the king.

## What is in it

| Section | What it covers | Where the date comes from |
|---|---|---|
| Header | Tonight's Moon at its true phase, and the strongest event of the day | Drawn by code from the computed phase |
| Nine calendars | Jewish, Alavi Bohra, Old Calendar, Coptic, Chinese, Persian, Roman, Athenian, Babylonian | Computed |
| Sky | Phases, eclipses, solstices, meteor showers, conjunctions, planets in view | Astronomy Engine |
| Faith | Jewish, Catholic (US), Orthodox (new and old calendar), Alavi Bohra | Computed calendars and the feast tables in `ephemeris/data` |
| Living traditions | Chinese, Japanese, Korean, Vietnamese, Persian, Greek, Buddhist | Computed and fixed dates |
| Ancient gods | Rome, Athens, Egypt, Babylon and Sumer | Roman feasts by the Julian calendar. The others are reconstructions |
| On this day | Up to six events, ancient ones first | A hand-written ancient table, plus Wikipedia |

## How accuracy is handled

The history file holds 14,292 events that passed the two-article check.

No AI writes the daily email. Every line is computed or comes from a table in this repo that you can read and correct.

- **Checked against outsiders.** `tests/` compares 12 years of Jewish dates with Hebcal and 12 years of Catholic dates with Romcal. The Alavi Bohra calendar is checked against 16 dated events on alavibohra.org.
- **Two articles must agree.** A Wikipedia event is kept only if the day page lists it and a linked article states the same full date.
- **Doubt is shown.** Disputed dates say "traditional date". Events with no known day say so, for example "in the autumn of 218 BC". Athens and Babylon carry an asterisk, since their months began when someone saw the crescent.

Known limits: Roman feasts are placed by the Julian calendar, so Saturnalia (17 December) falls on 30 December of ours. Historical events keep the date historians quote. Egyptian feasts are placed by the later, fixed Alexandrian year. Orthodox entries follow Greek use and local calendars differ. Hindu festivals are not included apart from two harvest feasts.

## Set it up (about five minutes)

1. Turn on 2-Step Verification for the Gmail account that will send, then create an app password at <https://myaccount.google.com/apppasswords>.
2. In this repo open **Settings > Secrets and variables > Actions** and add:
   - `EMAIL_USER`: the Gmail address
   - `EMAIL_APP_PASSWORD`: the 16-letter app password
   - `EMAIL_TO`: who receives it, separated by commas. Leave it out to send to yourself
3. Open **Actions > Daily email > Run workflow** to send today's edition now.

It then goes out once every morning. GitHub's own timer can run hours late on a new repo, so for a fixed time start the **Daily email** workflow from an outside clock. `last-sent.txt` makes sure that only one email goes out a day. Change the city in `config.toml` and the hour in `.github/workflows/daily.yml`.

## Run it on your machine (PowerShell)

```powershell
python -m pip install -r requirements.txt
python -m ephemeris preview
python -m ephemeris preview 2027-03-15
python -m pytest
```

## Add or fix an entry

The files in `ephemeris/data` are plain text, one entry a line, with the columns named at the top. To refresh the Wikipedia data, run the **Rebuild history data** action (about 25 minutes). It also rewrites `tools/ancient_audit.txt`, which compares every date in the ancient table with Wikipedia.

## Credits

Event text under "On this day" is adapted from Wikipedia, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Built with Astronomy Engine, pyluach and lunar-python.
