# How to fill in each file

Fill in the copies in `data/raw/`. The blank originals are in `data/templates/`.
Write amounts as plain digits (`15000`, not `Rs 15,000`) and dates as `2026-01-31`.
If something isn't stated, leave it blank or choose `not stated`. Never guess.

## listings.csv: asking rents, logged by hand

One row is one whole flat or house. Leave out PGs, single beds and single rooms,
because their price is per person.

**To keep the sample fair:** pick a source and a locality, then log every listing on
the page in order. If you pick only the interesting ones, the result will be biased.
Aim for at least 40 per zone, so that 30 or more are left after duplicates are removed.

| Column | What to enter |
|---|---|
| listing_id | Your own number: L001, L002 and so on. |
| date_logged | The day you saw it. |
| source | The site or group, such as NoBroker. Spell it the same way each time. |
| listing_ref | The link. Rows read from one search page share its link, so a shared link alone doesn't mean a duplicate. |
| locality | Potheri, Kattankulathur, Guduvanchery or Urapakkam. |
| society | The apartment complex, such as Abode Valley. Never a flat or block number. |
| bhk | 1RK, 1, 2, 2.5, 2.75, 3 or 4+. |
| area_sqft | Size in square feet. |
| area_type | carpet, built-up, super built-up or not stated. Super built-up includes shared space, so it makes rent per sq ft look lower. |
| furnishing | unfurnished, semi-furnished, furnished or not stated. |
| tenants_allowed | any, family only, bachelors, company only or not stated. Students can't rent a family-only or company-only flat. |
| rent_monthly_inr | The asking rent for the whole flat. |
| maintenance_included | yes, no or not stated. |
| maintenance_monthly_inr | The amount if it is charged separately. |
| deposit_inr | The full deposit in rupees, not in months of rent. |
| dist_station_km | Straight-line distance to the nearest railway station, to 0.1 km. |
| dist_campus_km | Straight-line distance to the nearest SRM campus gate, to 0.1 km. |
| location_precision | How exact the listing's location was: pin, society, street or locality. |
| available_from | The move-in month, such as 2027-06. Rents for June and for January can differ. |
| data_label | REAL. |
| notes | Anything unusual. No names, phone numbers or addresses. |

**Measuring distance:** in Google Maps, right-click the listing's location, choose
"Measure distance" and click the station or gate. Write down only the distance, never
the address or coordinates. If the listing gives only the locality, leave both distances
blank and set `location_precision` to `locality`.

**Where the main societies are:** log Abode Valley, Estancia and DCC Aishwarya as Potheri,
which puts all three in the near-campus zone. OpenStreetMap lists Estancia under Potheri,
although some property sites say Guduvanchery. It lists Abode Valley under Kattankulathur,
which is also in the near-campus zone. DCC Aishwarya isn't on OpenStreetMap, so its
locality comes from property sites.

**The rows already there:** W rows come from a student WhatsApp group. O rows are flats the project
owner heard about from a broker. N rows come from the
first screen of seven NoBroker searches, read on 26 December 2026. Leases with no monthly rent
and places outside the four areas were left out.

## vacancies.csv: rent for one place in a shared flat

Use this when a post gives a price per person. These rows never enter the rent model,
because a per-person price can't be compared with a whole flat's rent. They are a check on
the cost per person in the hostel comparison.

## known_flats.csv: actual rents you know directly

One row per flat, for a rent that a flat really pays. The cleaner adds these to the form's
actual rents and never to the listings. Don't add a flat here if someone in it has filled in
the form, or it will count twice.

## travel_fares.csv: autos between a society and campus

One row per society. `trip` says whether the fare is one way or a round trip, and
`fare_covers` says whether it is for the whole auto or one person. These fares are
the main travel cost: fare x 2 trips x `campus_days_per_month`. The survey's travel answers
are a check on it.

## living_costs.csv: cook, groceries, maid, Wi-Fi, water and gas

One row per society and item, for one month. `cost_covers` says whether the amount is for
the whole flat or one person. While it says `not stated`, the row can't be used in the cost
per person. Leave a society out if nobody has told you its costs, and
write `all societies` for a cost that is about the same everywhere. Count essential costs only: no
eating out, snacks or delivery. `petrol` is for people who use their own vehicle, so never add
it to auto fares.

## electricity_bills.csv: real bills from flats you know

One row per flat, with the whole flat's cheapest and dearest bill. Homes in Tamil Nadu are
billed every two months, so `months_per_bill` is usually 2.

Share per person per month = bill / months per bill / people in the flat.

One flat can't stand for a whole society, so these rows only suggest a starting value in
the calculator.

## listings_to_confirm.csv: rows that need a check

These rows are missing a detail, or were read from a property site by an automated reader
and need checking by eye. The checker and the analysis ignore this file. Once a row is
complete and checked, move it to `listings.csv`.

## survey_export.csv: actual rents, from the form

In Google Forms, open Responses and choose "Download responses (.csv)". Unzip it if
needed, rename it `survey_export.csv` and replace the file in `data/raw/`. Don't edit the
headers. These are rents students really pay, so they are never mixed with listings.

## hostel_fees.csv: official fees

This has 67 rows from SRMIST's circulars for 2026-27: boys and girls in the 1st, 2nd, 3rd, and
4th and 5th year of BTech, BArch, BDes and integrated MTech. First-year BArch and BDes have their
own circulars, with the same hostels and fees as BTech, so they share its rows. Claude compared
every row with the PDFs on screen on 26 December 2026, and all 67 matched. If you add a row, set `checked_against_pdf` to `no`
until someone has compared it with its PDF. Unchecked rows stay out of the results.

Postgraduates, PhD scholars, and science, law and management students aren't covered. The site
shows one list for each year and gender, so a new group also needs a choice in `hostel_group`
in `app/shared.py`. `docs/official_sources.md` links all 12 circulars.
`sharing_min` and `sharing_max` differ only where a circular says something like
"4 and 5 sharing".

## private_hostels.csv: hostels that charge per bed

One row for each room type at a private hostel such as Stanza Living. Prices are per bed per
month. Leave `deposit_inr` blank if the page doesn't give it. These rows only appear in the
calculator. They never enter the rent premium, because the price includes services that a
flat's rent doesn't.

## guideline_values.csv: government land values

Follow the steps in `docs/official_sources.md` to list the streets in each locality. Enter the value per square foot. If the site also shows
square metres, enter that too, and the checker will confirm the two agree (1 sq m is
10.764 sq ft). Record several residential streets per locality, not only the main road.
`street_or_area` is a public street name from the site, never the street of a listing.

## osm_points.csv: OpenStreetMap places

`python -m srm_premium.fetch_osm` fills this with campus gates, stations, bus stops and
shops. The nine stations already there were looked up one by one. The SRM main gate
comes from the project owner's map screenshot, with coordinates from OpenStreetMap.
To add a point yourself, set `osm_type`
to `manual`, leave `osm_id` blank and copy the coordinates from a map. A new download keeps
your manual rows.

## society_points.csv: where each complex is

One public map point per complex, so the cleaner can work out distances. In Google Maps,
right-click the complex's main entrance and click the two numbers to copy them. The first is
`lat`, the second is `lon`. Spell the society exactly as in `listings.csv`. Never add a
private house here, because its point is an exact address.

## assumptions.csv: numbers to choose

- `months_compared`: the SRMIST circulars don't say how many months the fee covers, and
  the 2025 hostel rules say students must leave for the summer vacation. It is set to 10,
  an estimate from the 2026-27 engineering calendar.
- `deposit_interest_rate`: a bank's current fixed deposit rate, in percent. Put the bank
  and date in `source`.
- `campus_days_per_month`: how many days a month a student goes to campus and back. It is
  set to 22, a working value that nobody has confirmed.
- `people_estancia` and `people_abode_valley`: how many people usually share a flat there.
- `rent_months_per_year`: 12, because the project owner says flats pay all year.
- `deposit_months_of_rent`: 6 for the whole flat, from the project owner. It is used only
  where a listing or student doesn't give the real deposit.

# What the cleaner writes

`python -m srm_premium.clean` writes these to `data/processed/`. Never edit them, because
the next run replaces them. Fix `data/raw/` and run it again.

| File | One row is |
|---|---|
| asking_rents.csv | A listing, with its zone, rent per sq ft, distances and flags. |
| removed_duplicates.csv | A listing that was dropped, and the one it repeats. |
| actual_rents.csv | A flat from the student form or known_flats.csv. Never mixed with listings. |
| student_costs.csv | A student's food and travel. Every flatmate counts here. |
| forms_set_aside.csv | A form that couldn't be used. Only its row number and the reason. |
| cleaning_report.md | Counts of everything above, and the rows to check by eye. |

**How it decides**
- **Duplicate:** same area, society, BHK, rent, size, furnishing, deposit, maintenance and
  move-in month. The earliest is kept. If a detail or the society's name is missing, both
  rows stay and `possible_duplicate_of` names the other one.
- **BHK in Abode Valley:** always 2.75, because the project owner says every flat there has that
  layout. The advert's own number stays in `bhk_advertised`.
- **Unusual rent:** sort the rents in a group and look at the middle half. A rent is flagged
  if it is further from that middle half than 1.5 times its width, measured on a scale where
  double and half count as equally far. Groups are one zone and BHK, with at least 5 rows.
  Rent per sq ft is checked the same way within each zone. Flagged rows are kept.
- **Rent plus maintenance:** blank when maintenance isn't stated, never counted as zero.
- **Distance:** a straight line, so the real walk is longer. It is blank unless you measured
  it, or the society is in `society_points.csv`.
