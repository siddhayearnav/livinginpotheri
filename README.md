# flatorhostel

Should you live in a flat or the hostel? This site compares what a year costs one student near the
campus in Kattankulathur, with rent, food, bills and travel counted.

**Try it: https://flatorhostel.streamlit.app**

![The Compare page: buildings as tall as each option's yearly cost](docs/screenshots/compare-laptop.png)

## What's on it

- **Compare:** three flat complexes, the campus hostels and Stanza Living, side by side.
- **My place:** put in your own rent and bills, then compare with one flat, one hostel room, Stanza Living, or all of them.
- **Calculator:** change any number and see what happens.
- **Areas:** how much more rent is near the campus than further away.
- **Method:** how it was worked out, and what it can't tell you.

## What it found

One student's cost for a year, going to campus by auto alone:

| Place | Sharing | A year |
|---|---|---|
| Non-AC hostel room, with mess | 4 or 5 | ₹1,18,000 |
| Abode Valley | 5 | ₹2,21,700 |
| AC hostel room, with mess | 4 | ₹2,23,000 |
| DCC Aishwarya | 4 | ₹2,34,500 |
| Estancia | 6 | ₹2,74,042 |

The hostel prices are for 1st year boys. Flats near the campus ask about 33% more than similar flats
further away. The true gap could be anywhere from 6% to 66%.

These are advertised rents from December 2026 and living costs mostly from one student, so treat them as a
guide. Electricity depends on how much you use. [The method](docs/method.md) lists every limit, the
[results](data/results/results.md) show how many rents are behind each number, and there's a
[one-page summary](reports/one_page_summary.pdf).

## Run it yourself

You need Python 3.11 or newer.

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app/app.py
```

On Mac or Linux, the second line is `source .venv/bin/activate`. To run the tests, use `python -m pytest`.

## Use your own data

Single listings and form answers aren't in this repository, because they can point to a real home or
person. To use your own, copy the blank files from `data/templates/` to `data/raw/`, fill them in with help
from [the data guide](docs/data_guide.md), then run:

```
python -m srm_premium.check_data
python -m srm_premium.clean
python -m srm_premium.analyse
```

## Feedback and student prices

Feedback, and the numbers students enter on My place, are saved as issues in a separate private repository.
Once 5 students have given a figure, the site's price starts to move with them. Numbers that look wrong are
left out. To remove an entry, close its issue.

To set this up on your own copy:

1. Make a **private** repository and put its name in `app/feedback.py`.
2. Make a [GitHub token](https://github.com/settings/personal-access-tokens/new) for that repository only, with **Issues: Read and write**.
3. Add `feedback_token = "your token"` to the app's secrets in Streamlit. On your own computer, copy
   `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and put it there.

## Folders

| Folder | What's in it |
|---|---|
| `app/` | The site |
| `srm_premium/` | Checks and cleans the data, and does the maths |
| `data/` | Prices, blank templates and results |
| `docs/` | The method, the data guide and the sources |
| `form/` | The student survey |
| `reports/` | The one-page summary |
| `tests/` | The tests |

## Credits

Station and gate positions are from OpenStreetMap contributors. Hostel fees are from the university's
2026-27 lists. The font is Anek Tamil, under the licence in `app/static/`. This is an independent student
project, not run by the university.
