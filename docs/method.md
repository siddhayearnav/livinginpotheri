# Method and limitations

`python -m flatorhostel.analyse` works out everything here and writes it to `data/results/`.

## Rules that never change

- Advertised rents and rents people really pay are never mixed.
- A group with too few rents is hidden, never guessed.
- If either zone has too few rents, only middle rents and ranges are shown.
- Results say "associated with". This data can't show what causes a rent.

**Near campus** means Potheri and Kattankulathur. **Further away** means Guduvanchery
and Urapakkam.

## The premium near campus

Near-campus flats in the data are bigger and more often furnished, so comparing plain medians would
overstate the gap. A regression compares flats that are alike in the other details:

> log(rent) = starting level + near campus + bedrooms + furnishing + log(size)

- **Why log?** It makes each effect a percentage. Being near campus then adds the same percent
  to a cheap flat and a dear one, which suits rents better than a fixed amount.
- **Premium in percent** = (e to the power of the "near campus" number, minus 1) x 100.
- **Premium in rupees** = predicted rent near campus minus predicted rent further away, for one
  typical flat. That flat has the further-away zone's median size and bedrooms and its most
  common furnishing.
- **95% range:** the values that fit this data reasonably well. If we could collect many samples
  this way, about 95% of ranges built like this would contain the true figure. A wide range
  means the data can't pin the number down.
- **Flats in one complex:** they tend to be priced alike, so ten flats in one tower tell us less
  than ten flats in ten places. The range is widened for this ("clustered by complex"). A
  flat with no complex named counts as its own place.

A 1RK counts as half a bedroom, and 4+ as four. Every Abode Valley flat counts as 2.75, the
layout they all have, even when an advert says 2.5 or 3.

**The checks** repeat the comparison with one choice changed: adding maintenance, dropping unusual
rents, keeping only flats open to students, and so on. Similar answers mean the result doesn't
hang on that choice. A check with too few flats isn't run.

**Station distance** belongs in the model, but too few further-away flats name their complex,
so their distance isn't known. The version with station distance runs by itself once each zone
has enough.

## Rent and distance from campus

This model swaps the two zones for the distance in km. It runs only once
enough different distances are known, because many flats in a few complexes can't show a trend.
Distances are straight lines, so real trips are longer.

## Rent per sq ft and the guideline value

> A year's rent as a percent of land value = 12 x median monthly rent per sq ft / median guideline value per sq ft x 100

The guideline value is the government's minimum land price for stamp duty. It prices land, while
rent pays for a building, so use this to compare areas with each other, not as a return on
investment. An area with too few rents or streets is left blank.

## One person's yearly cost in a flat

> Yearly cost = shared costs / people in the flat + your own costs

| Cost | How it is worked out | Split? |
|---|---|---|
| Rent | Median advertised rent x months of rent | Yes |
| Maintenance | Median extra charge x months of rent | Yes |
| Interest lost on the deposit | Median deposit x bank rate x months of rent / 12 | Yes |
| Maid, Wi-Fi, water and gas | Monthly amount x months at university | Yes |
| Electricity | Two-month bill / 2 x months at university | Yes |
| Cook and groceries | Monthly amount x months at university | No |
| Autos | Fare x 2 trips x campus days x months at university | No |
| Own vehicle, instead of autos | Weekly petrol x 52 / 12 x months at university | No |

- The low and high totals use the lowest and highest amounts given for each cost. Rent is the
  median in both.
- The deposit comes back, so only the interest it would have earned counts as a cost. A flat with
  no deposit stated is given 6 months of rent.
- Family-only and company-only flats are left out.
- **Hostel prices** are the full fee the university prints for the academic year, room and mess together. They
  are never split into months.
- **Two comparisons:** flats really pay 12 months of rent, so that is the main one. The second
  counts 10 months of rent, the same months as the hostel. Living costs cover 10 months in both,
  because students leave for the summer.
- Eating out, snacks and delivery are left out, unless you add your own pocket money. It isn't split.
  My place adds the same amount to every option, so it never decides which is cheaper.
- A cost nobody has given is named as missing, never counted as zero. The total is then a
  minimum: the real cost is higher.
- **"Rent quoted per place"** starts from rents quoted for one person's place in a shared flat. These are
  a check on dividing a whole flat's rent.

## Private hostels

> Year at a private hostel = bed price x months at university + electricity + interest lost on the deposit + travel

- The bed prices are Stanza Living's own starting prices, with tax. Meals, Wi-Fi, cleaning and
  laundry are included, according to Stanza, so none of those is added again.
- Stanza doesn't state its deposit or a typical electricity bill. Until you fill them in, they are named
  as missing and the total is a minimum.
- A total that is only a minimum can lose a comparison but never win one.
- Each price is listed on its own, with no average. These prices are never mixed with flat rents.

## Break-even number of flatmates

> People needed = shared costs / (hostel price - your own costs), rounded up

This is the smallest number of people for which the flat costs no more than the hostel and mess.
It counts everyone in the flat, including you. If your own costs already reach the hostel's
price, no number is enough. More than 2 people per bedroom is marked with a star.

- **Flat costs less:** even the flat's high total is below the hostel's price.
- **Flat costs more:** even its low total is above it.
- **Depends:** the hostel's price falls between the two, or a cost is missing.

## Limitations

1. **The sample is small and not random.** The rents are advertised prices collected by
   hand in December 2026, mostly from one property site and one student group. Results are approximate.
2. **Advertised rents aren't agreed rents.** Tenants may bargain. Too few students have said what they
   really pay to check this.
3. **The main result uses only flats whose size is known.** That leaves out some, all of them near campus. The check without size includes them.
4. **Other things differ between the zones.** The near-campus flats include large gated towers with
   lifts, pools and security. Offices nearby may also raise rents. The model can't separate
   these from the campus.
5. **"Near campus" isn't one market.** Rents in Potheri's towers and in Kattankulathur's houses
   are far apart, so one premium hides a wide spread.
6. **Station distance is missing** from the main result.
7. **Living costs come from one person,** and electricity from one flat in each society.
   DCC Aishwarya's is one approximate figure, about ₹4,000 for two months. Estancia's
   bills range widely. Abode Valley has a single bill, from a Reddit post whose date isn't
   known, so Abode's range is narrower than it should be. Bills come every two months and depend only on
   how much a flat uses, so every electricity figure is an example.
8. **Shared costs are held fixed as people change.** In practice, more people use more
   electricity, water and gas.
9. **Autos are priced for one person travelling alone,** 22 days a month. Sharing or walking costs
   less. Own vehicle leaves out buying, insuring and servicing it.
10. **The 10 months and 22 days are working values.** The hostel fee covers one
    academic year, and the university gives no closing date.
11. **Hostel prices exclude** optional laundry, and travel from the off-campus hostels. Not every
    student can book every room, because hostels differ by year and gender.
    The lists cover BTech, BArch, BDes and integrated MTech only.
12. **The two options aren't the same.** A flat can be used all year and may be bigger. A hostel
    includes meals and normal electricity.
