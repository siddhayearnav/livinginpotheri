"""My place: what a student pays where they live now, beside every other option."""

import streamlit as st

import feedback
import options
import share
import visitors
from options import money
from places import ABOUT, HOMES, HOSTEL, OTHER, SHORT
from shared import hostel_group, price_note, rupees
from svg import as_picture, panes
from flatorhostel.costs import which_is_cheaper

SIZES = {"Estancia": {"2": 2, "3": 3}, "DCC Aishwarya": {"2": 2, "3": 3}}  # an Abode flat is always 2.75
FURNISHED = {"Just an AC": "semi", "AC, fridge and beds": "partially", "Everything": "fully"}  # the levels, said plainly
NAMES = {
    "deposit_flat": "deposit", "electricity": "electricity", "maid": "maid", "wifi": "Wi-Fi", "water and gas": "water and gas",
    "groceries": "groceries", "cook": "cook", "fare": "auto fare", "petrol": "petrol",
}

BASES = {"mine": "Just my share", "flat": "The whole flat's"}
AGAINST = {"all": "All", "flat": "A flat", "room": "A hostel room", "stanza": "Stanza"}
LINK_NUMBERS = {  # what a shared link calls each number, and the most it can be
    "groceries": ("groceries", 100_000), "cook": ("cook", 100_000), "fare": ("fare", 10_000), "two_month_bill": ("bill", 500_000), "maid": ("maid", 100_000),
    "wifi": ("wifi", 100_000), "water and gas": ("water", 100_000), "deposit_flat": ("deposit", 10_000_000), "brokerage": ("brokerage", 1_000_000),
}

# The street to pick from: each building's height in pixels, its kind, its rows and columns of windows, and the line under its name.
STREET = {
    "Abode Valley": (152, "flat", 7, 4, "0.8 km away"), "Estancia": (196, "flat", 9, 4, "1.1 km away"), "DCC Aishwarya": (168, "flat", 8, 4, "1.7 km away"),
    OTHER: (124, "stanza", 5, 4, "anywhere else"), HOSTEL: (104, "hostel", 4, 5, "on campus"),
}

usual = {s["society"]: s for s in visitors.current_starts()}
kept = st.session_state.setdefault("my_place", {})  # what they typed for each home, kept while they look at other pages


def open_link() -> None:
    """Show a comparison that someone sent. Its numbers are only compared, never saved to the site's prices."""
    home = share.choice("home", {share.slug(h): h for h in HOMES})
    if not home:
        return
    share.open_shared("mine")
    st.session_state["mine_home"] = home
    st.session_state["mine-against"] = share.choice("with", AGAINST) or "All"
    st.session_state["link_picks"] = {name: st.query_params.get(name) for name in ("room", "pick")}
    if home == HOSTEL:
        kept[home] = {"sent": True, "notes": [("info", "Someone sent you this comparison. To see your own, pick where you live above.")]}
        return
    rent, people = share.number("rent", 1_000_000), share.number("people", 15)
    if not (rent and people):
        return
    kept[home] = {
        "rent": rent, "people": people, "basis": share.choice("for", BASES) or "Just my share", "share": False, "stage": "done", "sent": True,
        "furnishing": share.choice("came", {level: said for said, level in FURNISHED.items()}),
        **{name: share.number(word, most) for name, (word, most) in LINK_NUMBERS.items()},
        "notes": [("info", "Someone sent you this comparison. To use your own numbers, press \"Change my numbers\".")],
    }
    if sizes := SIZES.get(home):
        kept[home]["size"] = share.choice("bhk", {size: size for size in sizes}) or f"{usual[home]['bhk']:.0f}"


def link_choices(way: str) -> dict:
    """Everything a link needs to show this same comparison."""
    choices = {"home": share.slug(home), **share.common(way), "with": share.short(AGAINST, against), **picked}
    if in_hostel:
        return choices
    return {
        **choices, "rent": given["rent"], "for": share.short(BASES, given["basis"]), "people": given["people"], "bhk": given.get("size"),
        "came": FURNISHED.get(given.get("furnishing")), **{word: given.get(name) for name, (word, _) in LINK_NUMBERS.items()},
    }


def own_room() -> None:
    """They picked a home or a room themselves, so the hostel room is no longer the one that someone sent."""
    if kept.get(HOSTEL, {}).get("sent"):
        del kept[HOSTEL]


def choose(place, label: str, labels: list[str], key: str, name: str, first: int = 0, changed=None) -> int:
    """A list to pick from. It opens on what the link asked for, if that's on the list.

    The choice is kept by its name, not its place in the list, so it stays put when prices or the list change.
    """
    if key not in st.session_state:
        wanted = st.session_state.get("link_picks", {}).pop(name, None)
        st.session_state[key] = next((said for said in labels if share.slug(said) == wanted), chosen.get(key))
    if st.session_state[key] not in labels:
        st.session_state[key] = labels[first]
    if place == "buttons":
        said = st.segmented_control(label, labels, required=True, key=key)
    else:
        said = place.selectbox(label, labels, key=key, on_change=changed)
    chosen[key] = said
    picked[name] = share.slug(said)
    return labels.index(said)


def remembered(name: str, value):
    """A control's key. Streamlit forgets a control when its page closes, so its value is put back first."""
    key = f"mine-{home}-{name}"
    if key not in st.session_state:
        st.session_state[key] = kept.get(home, {}).get(name, value)
    return key


def box(place, label: str, name: str, step: int = 100, help: str | None = None):
    hint = usual[home][name] if home in usual else None
    return place.number_input(
        label, min_value=0, step=step, key=remembered(name, None), help=help, placeholder=f"usually {rupees(hint)}" if hint else "optional",
    )


def live_in(place: str) -> None:
    own_room()
    st.session_state.update(home=place, mine_home=place)


def building(place: str) -> str:
    """The style that draws one building over its button. More lights are on in the one they live in."""
    height, kind, rows, columns, _ = STREET[place]
    lights = 4 if place == home else 1
    wide, tall = columns * 26 + 6, rows * 20 + 8
    spots = {True: [], False: []}
    for j in range(rows):
        for i in range(columns):
            spots[((j * columns + i) * 7 + 3) % 11 < lights].append((8 + 26 * i, 8 + 20 * j))
    drawn = as_picture(panes(spots[True], 16, 12, "#ffe7a0") + panes(spots[False], 16, 12, "#ffffff24"), f"0 0 {wide} {tall}", " preserveAspectRatio='none'")
    return (
        f".st-key-live-{share.slug(place)}{{--tall:{height}px;--paint:var(--{kind});--panes:url(\"{drawn}\")"
        + (";--on:1;--name:#ffe7a0;--edge:5px;--tag:'You live here';--short:'Home'" if place == home else "") + "}"
    )


def pick_home() -> None:
    """The street of homes. Tapping a building picks it."""
    st.html(f"<style>{''.join(building(place) for place in HOMES)}</style>")
    with st.container(key="live"):
        for place in HOMES:
            st.button(f"**{SHORT.get(place, place)}** {STREET[place][4]}", key=f"live-{share.slug(place)}", on_click=live_in, args=(place,))


def flat_form() -> None:
    """Ask for the rent and bills. The button moves on to the comparison, or to a question about a rent that looks wrong."""
    sizes, furnished = SIZES.get(home), home in FURNISHED_HOMES
    with st.form(f"form-{home}", border=False):
        columns = st.columns([1.15, 0.95, 1.1] if sizes or furnished else [1.15, 0.95], gap="large")
        with columns[0].container(key="sharing"):
            start = int(usual[home]["people"]) if home in usual else None
            most = max(12, kept.get(home, {}).get("people") or 0)  # a shared link can say more than the usual twelve
            given = {"people": st.segmented_control("How many of you share it?", range(1, most + 1), required=start is not None, key=remembered("people", start))}
            st.html("<p>One lit window for each person, counting you.</p>")
        with columns[1].container(key="rent"):
            given["rent"] = st.number_input("What's the rent a month?", min_value=0, step=500, key=remembered("rent", None), placeholder="type it here")
            given["basis"] = st.segmented_control(
                "That's for", list(BASES.values()), required=True, key=remembered("basis", BASES["mine"]), label_visibility="collapsed",
                format_func=lambda basis: basis.removesuffix("'s"),
            )
        if furnished:
            with columns[2].container(key="came"):
                given["furnishing"] = st.segmented_control("What came with it?", list(FURNISHED), key=remembered("furnishing", None))
        if sizes:
            with columns[2].container(key="size"):
                given["size"] = st.segmented_control(
                    "Bedrooms", list(sizes), required=True, key=remembered("size", f"{usual[home]['bhk']:.0f}"), format_func=lambda size: f"{size} bedrooms",
                    label_visibility="collapsed" if furnished else "visible",
                )
        with st.expander("Add food, bills, travel and brokerage"):
            st.html("<p>These are for one month, except electricity, which is billed every two months. Skip any you don't know" + (", and we'll use what students there usually pay" if home in usual else "") + ".</p>")
            a, b, c = st.columns(3)
            given["groceries"] = box(a, "Groceries, my share", "groceries")
            given["cook"] = box(b, "Cook, my share", "cook")
            given["fare"] = box(c, "Auto to campus, one trip", "fare", 10)
            given["two_month_bill"] = a.number_input(
                "Electricity bill for 2 months, whole flat", min_value=0, step=500, key=remembered("two_month_bill", None), placeholder="your last bill",
                help="The bill comes every two months and depends on how much you use. Put in the full amount.",
            )
            given["maid"] = box(b, "Maid, whole flat", "maid")
            given["wifi"] = box(c, "Wi-Fi, whole flat", "wifi")
            given["water and gas"] = box(a, "Water and gas, whole flat", "water and gas", 50)
            given["deposit_flat"] = box(b, "Deposit, whole flat, paid once", "deposit_flat", 5000, "You get it back, so only the bank interest it would have earned is counted.")
            given["brokerage"] = c.number_input(
                "Brokerage, whole flat, paid once", min_value=0, step=500, key=remembered("brokerage", None), placeholder="optional",
                help="Leave it empty if you didn't pay any. It's only used in your own comparison.",
            )
        agreed = False
        if home in usual and feedback.token():
            agreed = st.checkbox("Share my numbers to help keep this site's prices right. Only the numbers are saved, never who you are.", key=remembered("share", True))
        if st.form_submit_button("Compare my place", type="primary"):
            kept[home] = {**given, "share": agreed, "stage": "form", "notes": []}
            if given["rent"] and given["people"]:
                kept[home]["stage"] = "ask" if doubt(kept[home]) else "done"
                if kept[home]["stage"] == "done":
                    kept[home]["notes"] = add_to_site(kept[home])
                st.session_state["to_top"] = True
                st.rerun()
            st.error("Fill in how many of you share it and the rent, then press the button again.")


def whole_flat(given: dict) -> dict:
    """What they typed as one flat's figures, without the boxes they left empty."""
    entry = {name: given[name] for name in NAMES if given.get(name)}
    if given.get("two_month_bill"):
        entry["electricity"] = given["two_month_bill"] / 2
    entry["rent_flat"] = given["rent"] * (given["people"] if given["basis"] == "Just my share" else 1)
    return entry


def flat_size(given: dict) -> float:
    return SIZES.get(home, {}).get(given.get("size"), usual[home]["bhk"])


def doubt(given: dict) -> bool:
    """Whether the rent is too far from the usual one to believe without asking."""
    return home in usual and flat_size(given) == usual[home]["bhk"] and not visitors.believable("rent_flat", whole_flat(given)["rent_flat"], home)


def likely(given: dict) -> list[tuple[str, dict]]:
    """What they may have meant: a missing or extra zero, or the other kind of rent."""
    other = "The whole flat's" if given["basis"] == "Just my share" else "Just my share"
    tries = [
        (f"I meant {rupees(given['rent'] * 10)}", {"rent": given["rent"] * 10}), (f"I meant {rupees(given['rent'] / 10)}", {"rent": round(given["rent"] / 10)}),
        ("That's the whole flat's rent" if other != "Just my share" else "That's only my share", {"basis": other}),
    ]
    return [(label, change) for label, change in tries if not doubt({**given, **change})]


def settle(change: dict | None) -> None:
    """Take their answer: a corrected number is saved like any other, an unlikely one is only compared."""
    given = kept[home]
    given.update(change or {}, stage="done")
    given["notes"] = add_to_site(given) if change else [("warning", "We've compared your rent below, but it's too far from the usual one to change this site's prices.")]


def edit() -> None:
    kept[home]["stage"] = "form"


def ask(given: dict) -> None:
    """Check a rent that looks wrong before using it."""
    whole, shared = whole_flat(given)["rent_flat"], given["basis"] == "Just my share"
    low = whole < usual[home]["rent_flat"]
    fixes = likely(given)
    question = f"Did you mean {rupees(fixes[0][1]['rent'])}?" if fixes and "rent" in fixes[0][1] else f"Is {rupees(given['rent'])} right?"
    st.html(
        f"<h3>{question}</h3><p>You put {rupees(given['rent'])}"
        + (f" as your share, which makes {rupees(whole)} for the whole flat" if shared else " for the whole flat")
        + f". That's far {'below' if low else 'above'} the usual {SHORT[home]} rent, about {rupees(usual[home]['rent_flat'])} for the whole flat.</p>"
    )
    with st.container(key="answers", horizontal=True):
        for label, change in fixes:
            st.button(label, on_click=settle, args=(change,), type="primary")
        st.button("Let me fix it", on_click=edit, type="secondary" if fixes else "primary")
        st.button(f"No, {rupees(given['rent'])} is right" if fixes else "It's right", on_click=settle, args=(None,))


def add_to_site(given: dict) -> list[tuple[str, str]]:
    """Save the believable numbers and say what happened."""
    if home not in usual or not given["share"]:
        return []
    entry, size = whole_flat(given), flat_size(given)
    same_size = size == usual[home]["bhk"]
    odd = [n for n in NAMES if n in entry and (same_size or n in visitors.EACH) and not visitors.believable(n, entry[n], home)]
    good = {n: v for n, v in entry.items() if n not in odd}
    saved = visitors.save({"society": home, "bhk": size, "people": given["people"], "furnishing": FURNISHED.get(given.get("furnishing")), **good})
    notes = [("success", "Thanks, your numbers are saved. They help keep the prices here up to date.") if saved
             else ("warning", "We couldn't save your numbers just now. Your comparison still works.")]
    if odd:
        notes.append(("warning", f"Please check these, as they're far from what others pay: {', '.join(NAMES[n] for n in odd)}. We left them out of the site's prices."))
    return notes


def my_flat(given: dict, travel: str) -> tuple[dict, list[str]]:
    """Their flat as an option, and the names of the figures we filled in for them."""
    typed = whole_flat(given)
    start = usual.get(home) or {
        "society": home, **dict.fromkeys(NAMES), **{n: usual["Estancia"][n] for n in ("groceries", "wifi", "water and gas", "petrol")},
    }
    used = {**start, **typed, "people": given["people"], "brokerage": given.get("brokerage")}
    counted = [n for n in NAMES if n not in ("fare", "petrol") or n == {"auto": "fare", "petrol": "petrol"}.get(travel)]
    filled = [NAMES[n] for n in counted if n not in typed and start.get(n)]
    place = options.flat_option(used, travel, f"{my} flat", "mine")
    return {**place, "detail": f"{SHORT.get(home, 'Flat')}, {given['people']} sharing"}, filled


def beside(mine: dict, others: list[dict]) -> str:
    """How the place they live in ranks, in one sentence."""
    cheaper = [o for o in others if which_is_cheaper(mine["total"], mine["missing"], o["total"], o["missing"]) == "other"]
    if not cheaper:
        return "Nothing else here is clearly cheaper." if not mine["missing"] else "With what we know so far, nothing else here is clearly cheaper."
    best = min(cheaper, key=lambda o: o["total"])
    return f"The cheapest other choice is {best['said']}, which would cost {rupees(mine['total'] - best['total'])} less for the year."


def versus(mine: dict, other: dict) -> str:
    """How the place they live in compares with the one they picked, in one sentence."""
    gap, name = rupees(abs(mine["total"] - other["total"])), other["said"][0].upper() + other["said"][1:]
    least = "at least " if mine["missing"] or other["missing"] else ""
    return {
        "same": f"{name} costs about the same, at {money(other)}.",
        "flat": f"{name} would cost {least}{gap} more, at {money(other)}.",
        "other": f"{name} would cost {least}{gap} less, at {money(other)}.",
        "unclear": f"{name} comes to {money(other)}, but some costs aren't known yet, so it's too early to say which is cheaper.",
    }[which_is_cheaper(mine["total"], mine["missing"], other["total"], other["missing"])]


def pick_one(flats: list[dict], rooms: list[dict], stanza: list[dict]) -> dict:
    """Ask which flat, hostel room or Stanza room to compare with."""
    if against == "A flat":
        one = flats[choose("buttons", "Which flat?", [f["name"] for f in flats], f"mine-flat-{home}", "pick")]
        return {**one, "said": f"the usual flat in {SHORT[one['society']]}"}
    if against == "A hostel room":
        one = rooms[choose(st, "Which room?", [f"{r['name']}, {r['detail']}" for r in rooms], f"mine-other-room-{group}", "pick")]
        return {**one, "said": f"{one['name'].split(',')[0]}, {'AC' if one['ac'] else 'non-AC'} with {one['beds']} sharing,"}
    names = [f"{s['name'].removeprefix('Stanza ').capitalize()} room, {s['detail']}" for s in stanza]
    one = stanza[choose(st, "Which Stanza Living room?", names, "mine-stanza", "pick", next(i for i, s in enumerate(stanza) if s["near"]))]
    return {**one, "said": f"a {one['name'].removeprefix('Stanza ')} room at Stanza Living"}


FURNISHED_HOMES = {society for society, _ in visitors.current_furnishing()}
picked = {}  # which room or flat is chosen, for a link
chosen = st.session_state.setdefault("chosen", {})  # the last pick from each list, kept while its page is closed
if share.arrived():
    open_link()
st.session_state.setdefault("mine-against", "All")
st.session_state.setdefault("mine-way", "Auto, alone")
with st.container(key="sky"):
    headline = st.container()
    st.session_state.setdefault("mine_home", st.session_state.get("home"))
    home = st.session_state["mine_home"]
    given = kept.get(home, {})
    stage = "done" if home == HOSTEL else given.get("stage", "form")
    in_hostel, ready = home == HOSTEL, stage == "done"
    sent = bool(given.get("sent"))  # someone else's place, opened from a link
    my, whose_place = ("This", "This place") if sent else ("Your", "Where you live")
    if not ready:
        where = f" in {SHORT[home]}" if home in SHORT else ""
        headline.html(f"<h1>{f'What do you pay{where}?' if home else 'Where do you live?'}</h1><p class=lead>{ABOUT[home] if home else 'Tap your building.'}</p>")
        pick_home()
    else:
        panel = st.container(key="mineform")
        with panel:
            st.html(f"<h3>{whose_place}</h3>")
            home = st.segmented_control("I live in", HOMES, required=True, key="mine_home", format_func=lambda h: SHORT.get(h, h), label_visibility="collapsed", on_change=own_room)
            st.session_state["home"] = home
            st.html(f"<p>{ABOUT[home]}</p>")
            if in_hostel:
                year_box, who_box = st.columns([1, 1.4])
            else:
                whose = "the whole flat" if given["basis"] != "Just my share" else "one person" if sent else "my share"
                with st.container(key="summary", horizontal=True, vertical_alignment="center"):
                    st.html(f"<p><b>{rupees(given['rent'])} a month</b> for {whose}, {given['people']} sharing</p>")
                    st.button("Change my numbers", on_click=edit)
    if st.session_state.pop("to_top", False):  # the form was longer than the answer, so a phone would be left halfway down the page
        st.html("<script>document.querySelector('[data-testid=stMain]').scrollTo(0, 0)</script>", unsafe_allow_javascript=True)
    if ready and given.get("notes"):
        with st.container(key="minenotes"):
            for kind, text in given["notes"]:
                getattr(st, kind)(text)

    if ready:
        st.html("<h3 class=against>Compare it with</h3>")
        against = st.segmented_control("Compare it with", list(AGAINST.values()), required=True, key="mine-against", label_visibility="collapsed")
        everything = against == "All"
        with_rooms, travels = everything or against == "A hostel room", not in_hostel or against != "A hostel room"
        which = st.container()
        if in_hostel:
            right = st.container()
        elif with_rooms:
            year_box, who_box, right = st.columns([1, 0.8, 1.6], vertical_alignment="bottom")
        else:
            right = st.container()
        if against == "A hostel room":
            which = st.container()  # the rooms on offer depend on the year, so ask for that first
        groups = options.fees["student_group"].unique()
        group = hostel_group("mine", year_box, who_box, groups) if in_hostel or with_rooms else groups[0]
        way = right.segmented_control("Getting to campus from outside", list(options.WAYS), required=True, key="mine-way") if travels else "Auto, alone"
        travel = options.WAYS[way]
        rooms, flats, stanza = options.hostel_options(group), options.flat_options(travel), options.stanza_options(travel)
        basic, ac, bed = options.usual_picks(rooms, stanza)
        filled = []
        if in_hostel:
            room = rooms[choose(panel, "Room" if sent else "My room", [f"{r['name']}, {r['detail']}" for r in rooms], f"mine-room-{group}", "room", changed=own_room)]
            mine = {**room, "name": f"{my} room", "detail": f"{room['name']}, {room['beds']} sharing", "kind": "mine", "fee": True}
            rooms = [r for r in rooms if r is not room]
        else:
            mine, filled = my_flat(given, travel)
        usual_flat = next((f for f in flats if f["society"] == home), None)
        rest = [f for f in flats if f is not usual_flat]
        shown = options.places(rest, bed, basic, ac)
        choices = [
            *({**f, "said": f"a flat in {f['name']}"} for f in rest),
            {**bed, "said": "Stanza Living"},
            {**basic, "said": f"a non-AC room in {basic['name'].split(',')[0]}"}, {**ac, "said": f"an AC room in {ac['name'].split(',')[0]}"},
        ]
        listed = rest + ([{**usual_flat, "name": f"Usual {usual_flat['name']} flat"}] if usual_flat else [])
        if not everything:
            with which:
                one = pick_one(listed, rooms, stanza)
            shown = [(one, one["name"], one["detail"])]
        if in_hostel:
            shown = shown if not everything else [s for s in shown if s[0]["total"] != room["total"] or s[0]["kind"] != "hostel"]
            choices = [o for o in choices if o["kind"] != "hostel" or o["total"] != room["total"]]
            compared = beside(mine, choices) if everything else versus(mine, one)
            headline.html(f"<h1>{my} room costs {rupees(mine['total'])} a year</h1><p class=lead>That's the full fee, with the mess. {compared}</p>")
            message = f"{'This' if sent else 'My'} hostel room costs {rupees(mine['total'])} a year, with the mess. {compared}"
        else:
            plus = " or more" if mine["missing"] else ""
            compared = beside(mine, choices) if everything else versus(mine, one)
            included = options.more_than_rent(mine["cost"])
            text = f"{included} The year comes to {money(mine)}{', with brokerage' if mine['once'] else ''}. {compared}"
            if usual_flat and everything:
                gap = mine["total"] - usual_flat["total"]
                same = which_is_cheaper(mine["total"], [], usual_flat["total"], []) == "same"
                text += f" The usual {usual_flat['name']} flat comes to {rupees(usual_flat['total'])}, " + ("about the same." if same else f"so {'this one costs' if sent else 'you pay'} {rupees(abs(gap))} {'more' if gap > 0 else 'less'}.")
            monthly = f"{rupees(sum(mine['month'].values()))}{plus}"
            headline.html(f"<h1>{'This place costs' if sent else 'You pay'} about {monthly} a month{' each' if sent else ''}</h1><p class=lead>{text}</p>")
            message = f"{'This' if sent else 'My'} flat{' in ' + SHORT[home] if home in SHORT else ''} costs about {monthly} a month each. {included} The year comes to {money(mine)}{', with brokerage' if mine['once'] else ''}. {compared}"
        entry = (mine, mine["name"], mine["detail"])
        after = sum(o["kind"] != "hostel" for o, _, _ in shown) if in_hostel else 0
        shown.insert(after, entry)
        shown.sort(key=lambda s: s[0]["far"] == "On campus")  # everything outside the gate comes first
        options.skyline(shown)

with st.container(key="ground"):
    if not home:
        st.html("<p class=lead>Then we'll ask your rent, and put your place beside the other flats and the hostels.</p>")
    elif stage == "form":
        flat_form()
    elif stage == "ask":
        with st.container(key="mineform"):
            ask(given)
    else:
        share.buttons(message, "my-place", link_choices(way), "" if in_hostel else "The link holds the rent and bills shown here, so anyone who has it can see them.")
        st.html(
            f"<p class=small>The bright building is {'the place you were sent' if sent else 'where you live'}. Height is what one person pays for a year: rent, groceries, bills and travel. "
            "A dashed top and a plus sign mean some costs aren't known yet, so the real total is higher.</p>"
        )
        if "electricity" in filled:
            filled.remove("electricity")
            st.html(f"<p class=small style='margin-top:10px'><b>Electricity here is an example,</b> a bill of {rupees(usual[home]['electricity'] * 2)} for two months for the whole flat. Yours depends on how much you use, so add your last bill with \"Change my numbers\".</p>")
        if filled:
            st.html(f"<p class=small style='margin-top:10px'><b>We filled in the usual figure for:</b> {', '.join(filled)}. Add yours with \"Change my numbers\" for a closer answer.</p>")
        if not in_hostel and mine["once"]:
            st.html(f"<p class=small style='margin-top:10px'><b>{'This' if sent else 'Your'} total has {rupees(mine['once'])} of brokerage in it,</b> one person's share, paid once. The other flats have none added, because it varies.</p>")
        price_note()
        first_line = f"One student's share, with {'this' if sent else 'your'} place in the brighter box."
        if everything:
            options.details(shown, rooms, listed, stanza, basic, ac, group, way, first_line, mine, whose_place)
        else:
            options.place_costs(shown, first_line)
