"""How rent differs near campus. Everything here takes cleaned tables and returns tables.

Two rules apply throughout: a group under MIN_GROUP_SIZE is hidden, and no regression runs
unless each zone has at least MIN_ZONE_SIZE usable listings.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd
import statsmodels.api as sm

from .schema import FURNISHING, MIN_GROUP_SIZE, MIN_ZONE_SIZE

# A distance line needs places at many distances, not many flats at a few of them.
MIN_PLACES = 10


def rent_groups(table: pd.DataFrame, by: list[str], value: str = "rent_monthly_inr") -> pd.DataFrame:
    """Median, range and sample size for each group. Small groups keep only their size."""
    table = table[table[by].notna().all(axis=1)]
    groups = table.groupby(by)[value]
    result = groups.agg(n="count", median="median", lowest="min", highest="max").reset_index()
    result = result[result["n"] > 0]
    small = result["n"] < MIN_GROUP_SIZE
    result[["median", "lowest", "highest"]] = result[["median", "lowest", "highest"]].mask(small)
    result["hidden"] = np.where(small, f"fewer than {MIN_GROUP_SIZE}", "")
    return result.reset_index(drop=True)


@dataclass
class Premium:
    """One fitted comparison of the two zones, or the reason there isn't one."""

    name: str
    n_near: int
    n_comparison: int
    reason_not_run: str = ""
    percent: float = np.nan
    percent_low: float = np.nan
    percent_high: float = np.nan
    rupees: float = np.nan
    rupees_low: float = np.nan
    rupees_high: float = np.nan
    comparison_rent: float = np.nan
    r_squared: float = np.nan
    places: int = 0
    coefficients: pd.DataFrame | None = None

    def row(self) -> dict:
        return {k: v for k, v in vars(self).items() if k != "coefficients"}


def typical_flat(table: pd.DataFrame) -> dict:
    """The flat used for the rupee figure: the comparison zone's usual size, BHK and furnishing."""
    zone = table[(table["zone"] == "comparison") & table["furnishing"].isin(FURNISHING)]
    return {
        "area_sqft": float(zone["area_sqft"].median()),
        "bhk_rooms": float(zone["bhk_rooms"].median()),
        "furnishing": zone["furnishing"].mode()[0] if len(zone) else "not stated",
        "dist_station_km": float(zone["dist_station_km"].median()),
    }


def model_columns(table: pd.DataFrame, extra: list[str]) -> pd.DataFrame:
    """The numbers the regression sees for each flat. Unfurnished is the starting point."""
    columns = pd.DataFrame({"starting level": 1.0}, index=table.index)
    if "near" in extra:
        columns["near campus"] = (table["zone"] == "near").astype(float)
    columns["bedrooms"] = table["bhk_rooms"].astype(float)
    columns["semi-furnished"] = (table["furnishing"] == "semi-furnished").astype(float)
    columns["furnished"] = (table["furnishing"] == "furnished").astype(float)
    if "size" in extra:
        columns["log of size"] = np.log(table["area_sqft"].astype(float))
    for name in ("dist_station_km", "dist_campus_km"):
        if name in extra:
            columns[name] = table[name].astype(float)
    return columns


def fit_log_rent(table: pd.DataFrame, extra: list[str], rent: str, place: pd.Series):
    """Least squares on log(rent), treating flats in one place as related."""
    columns = model_columns(table, extra)
    # In a check on 2 BHK flats only, bedrooms never changes, so it can't be estimated.
    fixed = [c for c in columns if c != "starting level" and columns[c].nunique() == 1]
    return sm.OLS(np.log(table[rent]), columns.drop(columns=fixed)).fit(
        cov_type="cluster", cov_kwds={"groups": pd.factorize(place)[0]}, use_t=True
    )


def fit_premium(
    listings: pd.DataFrame,
    flat: dict,
    name: str = "Main result",
    rent: str = "rent_monthly_inr",
    size: bool = True,
    station: bool = False,
) -> Premium:
    """Compare log(rent) in the two zones for flats alike in BHK, furnishing and size."""
    needed = [rent] + ["area_sqft"] * size + ["dist_station_km"] * station
    table = listings[listings["furnishing"].isin(FURNISHING)].dropna(subset=needed).copy()
    near, far = (int((table["zone"] == zone).sum()) for zone in ("near", "comparison"))
    if min(near, far) < MIN_ZONE_SIZE:
        return Premium(name, near, far, f"needs {MIN_ZONE_SIZE} usable listings in each zone")

    # Flats in one complex tend to be priced alike, so they aren't separate evidence.
    # A listing with no society named counts as its own place.
    place = table["society"].replace("", np.nan).fillna(table["listing_id"]).str.casefold()
    fit = fit_log_rent(table, ["near"] + ["size"] * size + ["dist_station_km"] * station, rent, place)

    percent, low, high = 100 * np.expm1([fit.params["near campus"], *fit.conf_int().loc["near campus"]])
    # Predicted rent for one typical flat in each zone. The interval for the gap uses the
    # delta method: how far the gap moves if each estimate moves a little.
    row = model_columns(pd.DataFrame([flat | {"zone": "comparison"}]), ["near", "size", "dist_station_km"])
    design = row[fit.params.index].to_numpy()[0]
    far_rent = float(np.exp(design @ fit.params.to_numpy()))
    ratio = float(np.exp(fit.params["near campus"]))
    gap = far_rent * (ratio - 1)
    slope = gap * design
    slope[list(fit.params.index).index("near campus")] = far_rent * ratio
    error = float(np.sqrt(slope @ fit.cov_params().to_numpy() @ slope))
    critical = float((fit.conf_int().loc["near campus", 1] - fit.params["near campus"]) / fit.bse["near campus"])
    limits = fit.conf_int()
    coefficients = pd.DataFrame(
        {
            "term": fit.params.index,
            "estimate_log": fit.params.to_numpy(),
            "low_95": limits[0].to_numpy(),
            "high_95": limits[1].to_numpy(),
            "n": len(table),
        }
    )
    return Premium(
        name, near, far, "", percent, low, high, gap, gap - critical * error, gap + critical * error,
        far_rent, float(fit.rsquared), int(place.nunique()), coefficients,
    )


def premium_checks(listings: pd.DataFrame) -> list[Premium]:
    """The main result, then the same comparison with one choice changed each time."""
    flat = typical_flat(listings)
    winter = ~listings["available_from"].fillna("").str.contains(r"-0[4-8]$")
    return [
        fit_premium(listings, flat),
        fit_premium(listings, flat, "With station distance", station=True),
        fit_premium(listings, flat, "Leaving size out, so flats of unknown size count too", size=False),
        fit_premium(listings, flat, "Rent plus maintenance", rent="rent_plus_maintenance_inr"),
        fit_premium(listings[listings["outlier_reason"].fillna("") == ""], flat, "Without unusual rents"),
        fit_premium(listings[listings["students_can_rent"] == "yes"], flat, "Only flats open to students"),
        fit_premium(listings[winter], flat, "Leaving size and April to August move-ins out", size=False),
        fit_premium(listings[listings["society"].fillna("") != ""], flat, "Only named complexes"),
        fit_premium(listings[listings["bhk_rooms"] == 2], flat, "Only 2 BHK"),
        fit_premium(listings[listings["bhk_rooms"] == 3], flat, "Only 3 BHK"),
    ]


def distance_model(listings: pd.DataFrame) -> dict:
    """Rent against distance from campus, in place of the two zones."""
    needed = ["dist_campus_km", "area_sqft"]
    table = listings[listings["furnishing"].isin(FURNISHING)].dropna(subset=needed).copy()
    near, far = (int((table["zone"] == zone).sum()) for zone in ("near", "comparison"))
    places = int(table["dist_campus_km"].nunique())
    result = {"n_near": near, "n_comparison": far, "places": places, "reason_not_run": ""}
    if min(near, far) < MIN_ZONE_SIZE:
        return result | {"reason_not_run": f"needs {MIN_ZONE_SIZE} usable listings in each zone"}
    if places < MIN_PLACES:
        return result | {"reason_not_run": f"needs at least {MIN_PLACES} different distances"}
    fit = fit_log_rent(table, ["size", "dist_campus_km"], "rent_monthly_inr", table["dist_campus_km"])
    values = 100 * np.expm1([fit.params["dist_campus_km"], *fit.conf_int().loc["dist_campus_km"]])
    return result | dict(zip(("percent_per_km", "percent_low", "percent_high"), values))


def guideline_comparison(listings: pd.DataFrame, guideline: pd.DataFrame) -> pd.DataFrame:
    """A year's asking rent per sq ft beside the government's land value per sq ft."""
    rent = rent_groups(listings, ["locality"], "rent_per_sqft_inr")
    streets = guideline.assign(value=pd.to_numeric(guideline["value_per_sqft_inr"]))
    land = rent_groups(streets, ["locality"], "value")
    table = rent[["locality", "n", "median"]].merge(
        land[["locality", "n", "median"]], on="locality", how="left", suffixes=("_listings", "_streets")
    )
    table["n_streets"] = table["n_streets"].fillna(0).astype(int)
    table = table.rename(
        columns={"median_listings": "rent_per_sqft_inr", "median_streets": "guideline_per_sqft_inr"}
    )
    table["year_rent_percent_of_value"] = (
        1200 * table["rent_per_sqft_inr"] / table["guideline_per_sqft_inr"].astype(float)
    )
    return table
