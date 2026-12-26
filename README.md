# livinginpotheri (The SRM Premium)

How much extra does it cost to rent near SRM Kattankulathur, and when is a shared flat
cheaper than the hostel?

The app shows the premium, a map, a hostel-or-flat calculator and the method.

![The premium page: buildings as tall as the middle rent in each area](docs/screenshots/premium-laptop.png)

## What it found

- Flats near campus ask about **33% more** than flats further away with the same size,
  bedrooms and furnishing. The 95% range is 6% to 66%, from 50 flats near campus and 62
  further away.
- For a semi-furnished 2 BHK of 1,123 sq ft, that is about **₹5,046 a month**. The range is
  ₹814 to ₹9,278.
- With the usual number of flatmates, a place in **Abode Valley** (5 sharing, 10 rents) costs about
  the same as an AC hostel room with mess at ₹2,23,000. **DCC Aishwarya** (4 sharing, 5 rents) is
  cheaper only with your own vehicle, and **Estancia** (6 sharing, 6 rents) costs more.
- None of those three beats a non-AC hostel room priced under ₹1,70,000.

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
them on the project owner's computer. The repository has only the grouped results. To run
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
| `data/synthetic/` | Test data only, never used for results. |
| `data/sources/` | The hostel fee PDFs you download. |
| `form/` | The student form: its questions, and a script that builds it. |
| `docs/data_guide.md` | How to fill in every column. |
| `docs/method.md` | Every formula in plain English, and the limitations. |
| `docs/official_sources.md` | Links to the hostel fee PDFs, and the steps for guideline values. |
| `srm_premium/` | The Python code. `schema.py` defines every column, `check_data.py` checks, `clean.py` cleans, `premium.py` compares rents, `costs.py` compares flats with hostels, `analyse.py` runs both and `fetch_osm.py` downloads map points. |
| `tests/` | Automated tests. |
| `app/` | The Streamlit app. `app.py` starts it, `shared.py` holds the look and `views/` holds the four pages. |
| `reports/` | The one-page summary, as a PDF and the HTML it is made from. Update its numbers by hand if the results change. |

## The online copy

The site is called livinginpotheri. Its text says "the campus" and leaves out the university's
name. It runs free on Streamlit Community Cloud, from this repository, with `app/app.py` as the
main file. It updates each time you push to the `main` branch. After 12 hours without visitors
it goes to sleep, and the next visitor taps a button to wake it.

## Credits

Station and gate positions are from OpenStreetMap contributors. Hostel fees are from SRMIST's
2026-27 circulars. The lettering is Anek Tamil, under the licence in `app/static/`. This is an
independent student project, not run by SRMIST.
