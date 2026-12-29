# flatorhostel

Live at https://flatorhostel.streamlit.app

Which place near SRM Kattankulathur is cheapest for a student, how far is it from campus, and
what does living there cost? It also works out how much extra rent being near campus adds.

The site compares three shared-flat complexes with the campus hostels for every year, boys
and girls, and Stanza Living. It
is a comparison only and has no flats to rent out. Its pages are Compare, My place, Calculator,
Areas and Method.

![The Compare page: buildings as tall as each option's yearly cost](docs/screenshots/compare-laptop.png)

## What it found

One person's cost for a year, going to campus by auto alone:

| Place | Sharing | From the gate | A year | Rents used |
|---|---|---|---|---|
| Abode Valley | 5 | 0.8 km | ₹2,20,300 | 10 |
| DCC Aishwarya | 4 | 1.7 km | ₹2,32,750 | 5 |
| Estancia | 6 | 1.1 km | ₹2,72,875 | 6 |
| Non-AC hostel room with mess | 4 or 5 | On campus | ₹1,18,000 | |
| AC hostel room with mess, 1st or 2nd year boys | 4 | On campus | ₹2,23,000 | |

- With your own vehicle, DCC Aishwarya becomes the cheapest of the three flats.
- Flats near campus ask about **33% more** than flats further away with the same size, bedrooms
  and furnishing. The 95% range is 6% to 66%, from 50 flats near campus and 62 further away.
- For a semi-furnished 2 BHK of 1,123 sq ft, that is about **₹5,046 a month**. The range is
  ₹814 to ₹9,278.

The site leaves out sample sizes, so they are here and in `data/results/`. A group with fewer
than 5 rents is hidden, and the near-campus comparison needs 30 flats in each zone.

Being near campus is associated with higher rent. This doesn't show that the campus causes it:
nearby offices and newer towers may also raise rents. These are asking rents from December
2026, not agreed ones, and living costs come from one person. `docs/method.md` lists every
limitation. `reports/one_page_summary.pdf` puts the results on one page.

## Set up

You need Python 3.11 or newer. In a terminal, from this folder:

Windows (PowerShell):

```
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

Mac or Linux:

```
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Then open the app. The results are already here, so you don't need to run anything else first.

```
.venv\Scripts\python -m streamlit run app/app.py
```

It opens in your browser at `http://localhost:8501`. Press Ctrl+C in the terminal to stop
it. On Mac or Linux, use `.venv/bin/python` instead, here and below.

## Listings stay out of this repository

Single listings and form answers can point to a real home or person, so `.gitignore` keeps
them off GitHub. The repository has only the grouped results. To run
`check_data`, `clean` and `analyse` yourself, copy the blank files you need from
`data/templates/` to `data/raw/` and fill them in. `docs/data_guide.md` explains every column.
Running `analyse` replaces the results in `data/results/`.

## Check your data

Run this whenever you add rows. It lists each problem by row and changes nothing.

```
.venv\Scripts\python -m srm_premium.check_data
```

## Clean your data

This reads `data/raw/`, writes `data/processed/` and prints a report. It stops if a listing
has a mistake.

```
.venv\Scripts\python -m srm_premium.clean
```

To download gates, stations, bus stops and shops from OpenStreetMap first:

```
.venv\Scripts\python -m srm_premium.fetch_osm
```

## Run the analysis

Run this after cleaning. It writes the results to `data/results/`; start with `results.md`.

```
.venv\Scripts\python -m srm_premium.analyse
```

## Run the tests

```
.venv\Scripts\python -m pytest
```

## Folders

| Path | What it holds |
|---|---|
| `data/templates/` | Blank CSVs. Keep these unchanged. |
| `data/raw/` | The CSVs you fill in. |
| `data/processed/` | Cleaned data, written by `clean.py`. Don't edit it. |
| `data/results/` | Results, written by `analyse.py`. Don't edit them. |
| `form/` | The student form: its questions, and a script that builds it. |
| `docs/data_guide.md` | How to fill in every column. |
| `docs/method.md` | Every formula in plain English, and the limitations. |
| `docs/official_sources.md` | Links to the hostel fee PDFs, and the steps for guideline values. |
| `srm_premium/` | The Python code. `schema.py` defines every column, `check_data.py` checks, `clean.py` cleans, `premium.py` compares rents, `costs.py` compares flats with hostels, `analyse.py` runs both and `fetch_osm.py` downloads map points. |
| `tests/` | Automated tests. |
| `app/` | The Streamlit app. `app.py` starts it, `style.css` holds the look, `shared.py` what every page uses, `options.py` each option's cost, `visitors.py` and `feedback.py` what visitors send, and `views/` the pages. |
| `reports/` | The one-page summary, as a PDF and the HTML it is made from. Update its numbers by hand if the results change. |

## The online copy

The site is called flatorhostel. The name is set once, as `NAME` in `app/shared.py`. The site's
text says "the campus" and leaves out the university's name. It runs free on Streamlit
Community Cloud, from this repository (`livinginpotheri`), with `app/app.py` as the main file.
It updates each time you push to the `main` branch. After 12 hours without visitors it goes to
sleep, and the next visitor taps a button to wake it.

## Turn on visitor feedback

The "Give feedback" button stays hidden until the live app can store what people send. Each message
becomes an issue in a second, private repository, because this one is public. It takes three steps:

1. Create a **private** repository named `flatorhostel-feedback`.
2. Make a [fine-grained token](https://github.com/settings/personal-access-tokens/new?name=flatorhostel+feedback&issues=write&expires_in=none).
   Choose **Only select repositories**, pick `flatorhostel-feedback`, and allow **Issues: Read and write**, nothing else.
3. In Streamlit, open the app's **Settings**, then **Secrets**, and add this line with your token:
   `feedback_token = "github_pat_..."`

To try it on your own computer, copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and put the token there. That file never goes to GitHub. The app won't send anything if the feedback repository is public.

## Prices that update on their own

On **My place**, students enter their own rent and bills. The same key as above stores each entry, numbers
only, as an issue whose title starts with "Costs". `app/visitors.py` holds the rules:

- A rent outside 0.55 to 1.8 times the usual one is questioned on the page and never counted. Bills may be a third to three times the usual.
- A figure changes only once 5 students have given it. It's the middle value, with our own figure counted in.
- Visitors can move a rent by a quarter of our own figure at most, and a bill by half.
- Entries count for a year. To drop one, close its issue. To see the original figures again, close them all.

Campus hostel fees and the Areas page don't change. If GitHub can't be reached, the site uses the last figures it read.

## Credits

Station and gate positions are from OpenStreetMap contributors. Hostel fees are from SRMIST's
2026-27 circulars. The lettering is Anek Tamil, under the licence in `app/static/`. This is an
independent student project, not run by SRMIST.
