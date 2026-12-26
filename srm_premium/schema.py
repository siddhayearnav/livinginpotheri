"""The one place that says what each CSV must contain.

Every later stage imports these definitions, so a column or an allowed value
only ever needs changing here.
"""

from dataclasses import dataclass

LOCALITY_ZONES = {
    "Potheri": "near",
    "Kattankulathur": "near",
    "Guduvanchery": "comparison",
    "Urapakkam": "comparison",
    "Maraimalai Nagar": "comparison",
}
LOCALITIES = tuple(LOCALITY_ZONES)

MIN_GROUP_SIZE = 5  # groups smaller than this are hidden
MIN_ZONE_SIZE = 30  # each zone needs this many listings before any regression

BHK = ("1RK", "1", "2", "2.5", "2.75", "3", "4+")
# Complexes where every flat has one layout, whatever an advert calls it (project owner).
SOCIETY_BHK = {"Abode Valley": "2.75"}
FURNISHING = ("unfurnished", "semi-furnished", "furnished")
YES_NO = ("yes", "no")


@dataclass(frozen=True)
class Column:
    name: str
    kind: str = "text"  # text, number, integer or date
    required: bool = True
    allowed: tuple[str, ...] = ()
    low: float | None = None
    high: float | None = None


LISTINGS = (
    Column("listing_id"),
    Column("date_logged", "date"),
    Column("source"),
    Column("listing_ref", required=False),
    Column("locality", allowed=LOCALITIES),
    Column("society", required=False),
    Column("bhk", allowed=BHK),
    Column("area_sqft", "number", required=False, low=80, high=10000),
    Column(
        "area_type",
        allowed=("carpet", "built-up", "super built-up", "not stated"),
    ),
    Column("furnishing", allowed=FURNISHING + ("not stated",)),
    Column("tenants_allowed", allowed=("any", "family only", "bachelors", "company only", "not stated")),
    Column("rent_monthly_inr", "number", low=500, high=500000),
    Column("maintenance_included", allowed=YES_NO + ("not stated",)),
    Column("maintenance_monthly_inr", "number", required=False, low=0, high=50000),
    Column("deposit_inr", "number", required=False, low=0, high=5000000),
    Column("dist_station_km", "number", required=False, low=0, high=15),
    Column("dist_campus_km", "number", required=False, low=0, high=25),
    Column("location_precision", allowed=("pin", "society", "street", "locality")),
    Column("available_from", required=False),
    Column("data_label", allowed=("REAL", "SYNTHETIC")),
    Column("notes", required=False),
)

# Rent for one place in a shared flat. Kept apart from LISTINGS, because a
# per-person price can't be compared with the rent of a whole flat.
VACANCIES = (
    Column("vacancy_id"),
    Column("date_logged", "date"),
    Column("source"),
    Column("locality", allowed=LOCALITIES),
    Column("society", required=False),
    Column("open_to", allowed=("boys", "girls", "any", "not stated")),
    Column("rent_per_person_inr", "number", low=500, high=100000),
    Column("deposit_per_person_inr", "number", required=False, low=0, high=1000000),
    Column("available_from", required=False),
    Column("data_label", allowed=("REAL", "SYNTHETIC")),
    Column("notes", required=False),
)

# The cheapest and dearest electricity bill that one flat has had.
ELECTRICITY_BILLS = (
    Column("date_logged", "date"),
    Column("source"),
    Column("society"),
    Column("lowest_bill_inr", "number", low=0, high=200000),
    Column("highest_bill_inr", "number", low=0, high=200000),
    Column("months_per_bill", "integer", low=1, high=12),
    Column("people", "integer", low=1, high=15),
    Column("data_label", allowed=("REAL", "SYNTHETIC")),
    Column("notes", required=False),
)

# Rents that flats really pay, told to us directly instead of through the form.
KNOWN_FLATS = (
    Column("flat_id"),
    Column("date_logged", "date"),
    Column("source"),
    Column("locality", allowed=LOCALITIES),
    Column("society", required=False),
    Column("bhk", allowed=BHK),
    Column("furnishing", allowed=FURNISHING + ("not stated",)),
    Column("people", "integer", low=1, high=15),
    Column("rent_monthly_inr", "number", low=500, high=500000),
    Column("maintenance_monthly_inr", "number", required=False, low=0, high=50000),
    Column("deposit_inr", "number", required=False, low=0, high=5000000),
    Column("rent_months", "integer", required=False, low=1, high=12),
    Column("data_label", allowed=("REAL", "SYNTHETIC")),
    Column("notes", required=False),
)

# What a flat pays each month besides rent and electricity, as told by someone who pays it.
LIVING_COSTS = (
    Column("date_logged", "date"),
    Column("source"),
    Column("society"),
    Column("item", allowed=("cook", "groceries", "maid", "wifi", "water and gas", "petrol")),
    Column("cost_low_inr", "number", low=0, high=100000),
    Column("cost_high_inr", "number", low=0, high=100000),
    Column("cost_covers", allowed=("whole flat", "one person", "not stated")),
    Column("data_label", allowed=("REAL", "SYNTHETIC")),
    Column("notes", required=False),
)

# Auto fares between a society and campus, as told by someone who uses them.
TRAVEL_FARES = (
    Column("date_logged", "date"),
    Column("source"),
    Column("society"),
    Column("mode"),
    Column("fare_low_inr", "number", low=0, high=5000),
    Column("fare_high_inr", "number", low=0, high=5000),
    Column("trip", allowed=("one way", "round trip")),
    Column("fare_covers", allowed=("whole vehicle", "one person", "not stated")),
    Column("data_label", allowed=("REAL", "SYNTHETIC")),
    Column("notes", required=False),
)

HOSTEL_FEES = (
    Column("academic_year"),
    Column("student_group"),
    Column("hostel"),
    Column("on_campus", allowed=YES_NO),
    Column("ac", allowed=YES_NO),
    Column("washroom", allowed=("attached", "common")),
    Column("sharing_min", "integer", low=1, high=12),
    Column("sharing_max", "integer", low=1, high=12),
    Column("hostel_fee_inr", "number", low=0, high=1000000),
    Column("mess_fee_inr", "number", low=0, high=1000000),
    Column("total_inr", "number", low=0, high=2000000),
    Column("laundry_optional_inr", "number", required=False, low=0, high=100000),
    Column("source_url"),
    Column("checked_against_pdf", allowed=YES_NO),
)

PRIVATE_HOSTELS = (
    Column("date_seen", "date"),
    Column("operator"),
    Column("residence"),
    Column("society", required=False),
    Column("locality", allowed=LOCALITIES),
    Column("open_to"),
    Column("beds_per_room", "integer", low=1, high=12),
    Column("price_per_bed_month_inr", "number", low=500, high=100000),
    Column("struck_price_inr", "number", required=False, low=500, high=100000),
    Column("meals_included", allowed=YES_NO + ("not stated",)),
    Column("wifi_included", allowed=YES_NO + ("not stated",)),
    Column("housekeeping_included", allowed=YES_NO + ("not stated",)),
    Column("laundry_included", allowed=YES_NO + ("not stated",)),
    Column("electricity_included", allowed=YES_NO + ("not stated",)),
    Column("deposit_inr", "number", required=False, low=0, high=500000),
    Column("min_stay_months", "integer", required=False, low=1, high=12),
    Column("source_url"),
    Column("notes", required=False),
)

GUIDELINE_VALUES = (
    Column("date_looked_up", "date"),
    Column("locality", allowed=LOCALITIES),
    Column("sub_registrar_office"),
    Column("registration_village"),
    Column("street_or_area"),
    Column("land_class"),
    Column("value_per_sqft_inr", "number", low=1, high=100000),
    Column("value_per_sqm_inr", "number", required=False, low=1, high=1100000),
    Column("effective_date", "date", required=False),
    Column("notes", required=False),
)

OSM_POINTS = (
    Column("osm_type", allowed=("node", "way", "relation", "manual")),
    Column("osm_id", "integer", required=False, low=1),
    Column("category", allowed=("campus_gate", "railway_station", "bus_stop", "shop")),
    Column("name", required=False),
    # The box covers the five localities, so swapped lat/lon values are caught.
    Column("lat", "number", low=12.7, high=12.95),
    Column("lon", "number", low=79.9, high=80.2),
    Column("date_fetched", "date"),
)

# One public map point per apartment complex, used to work out distances.
SOCIETY_POINTS = (
    Column("society"),
    Column("lat", "number", low=12.7, high=12.95),
    Column("lon", "number", low=79.9, high=80.2),
    Column("source"),
    Column("date_looked_up", "date"),
)

ASSUMPTIONS = (
    Column("name"),
    Column("value", "number", required=False),
    Column("unit"),
    Column("source", required=False),
    Column("meaning"),
)

WALK_TIMES = (
    "Under 10 minutes",
    "10 to 20 minutes",
    "21 to 30 minutes",
    "More than 30 minutes",
)

# (exact question title in the Google Form, column definition).
# Google puts the title at the top of each column in its CSV export, so the
# wording here, in form/create_form.gs and in form/student_form.md must match.
SURVEY_QUESTIONS = (
    (
        "Are you 18 or over, and happy to share these answers anonymously?",
        Column("consent", allowed=("Yes", "No")),
    ),
    (
        "Where do you live during the semester?",
        Column(
            "stay_type",
            required=False,
            allowed=(
                "A rented flat or house",
                "SRM hostel",
                "PG or private hostel",
                "At home with family",
            ),
        ),
    ),
    (
        "Which area is your flat in?",
        Column("locality", required=False, allowed=LOCALITIES + ("Somewhere else",)),
    ),
    (
        "Has a flatmate already filled in this form for the same flat?",
        Column("flatmate_answered", required=False, allowed=("Yes", "No", "Not sure")),
    ),
    (
        "What size is the flat?",
        Column(
            "bhk",
            required=False,
            allowed=("1 RK", "1 BHK", "2 BHK", "3 BHK", "4 BHK or more"),
        ),
    ),
    (
        "How is the flat furnished?",
        Column(
            "furnishing",
            required=False,
            allowed=("Unfurnished", "Semi-furnished", "Furnished"),
        ),
    ),
    (
        "How many people live in the flat, including you?",
        Column("people", "integer", required=False, low=1, high=15),
    ),
    (
        "What is the monthly rent for the whole flat, in rupees?",
        Column("rent_monthly_inr", "number", required=False, low=500, high=500000),
    ),
    (
        "How much maintenance does the whole flat pay each month on top of the rent, in rupees?",
        Column("maintenance_monthly_inr", "number", required=False, low=0, high=50000),
    ),
    (
        "What deposit did the whole flat pay, in rupees?",
        Column("deposit_inr", "number", required=False, low=0, high=5000000),
    ),
    (
        "What do electricity, water, gas and internet cost the whole flat in a normal month, in rupees?",
        Column("bills_monthly_inr", "number", required=False, low=0, high=100000),
    ),
    (
        "How many months of rent do you pay in a year?",
        Column("rent_months", "integer", required=False, low=1, high=12),
    ),
    (
        "When was your current rent agreed?",
        Column(
            "rent_agreed",
            required=False,
            allowed=(
                "In the last 6 months",
                "7 to 12 months ago",
                "More than a year ago",
                "Not sure",
            ),
        ),
    ),
    (
        "How much do you personally spend on essential meals each month, in rupees?",
        Column("food_monthly_inr", "number", required=False, low=0, high=50000),
    ),
    (
        "How much do you personally spend travelling to and from campus each month, in rupees?",
        Column("travel_monthly_inr", "number", required=False, low=0, high=50000),
    ),
    (
        "How long is the walk from your flat to the campus?",
        Column("walk_campus", required=False, allowed=WALK_TIMES),
    ),
    (
        "How long is the walk from your flat to the nearest railway station?",
        Column("walk_station", required=False, allowed=WALK_TIMES),
    ),
    (
        "If you know it, what is the size of the flat in square feet?",
        Column("area_sqft", "number", required=False, low=80, high=10000),
    ),
)

SURVEY_TIMESTAMP = "Timestamp"
SURVEY = (Column(SURVEY_TIMESTAMP),) + tuple(
    Column(title, c.kind, c.required, c.allowed, c.low, c.high)
    for title, c in SURVEY_QUESTIONS
)

FILES = {
    "listings.csv": LISTINGS,
    "vacancies.csv": VACANCIES,
    "known_flats.csv": KNOWN_FLATS,
    "travel_fares.csv": TRAVEL_FARES,
    "living_costs.csv": LIVING_COSTS,
    "electricity_bills.csv": ELECTRICITY_BILLS,
    "survey_export.csv": SURVEY,
    "hostel_fees.csv": HOSTEL_FEES,
    "private_hostels.csv": PRIVATE_HOSTELS,
    "guideline_values.csv": GUIDELINE_VALUES,
    "osm_points.csv": OSM_POINTS,
    "society_points.csv": SOCIETY_POINTS,
    "assumptions.csv": ASSUMPTIONS,
}
