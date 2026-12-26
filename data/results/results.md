# Results

Written by `python -m srm_premium.analyse`. `docs/method.md` explains every formula.
Rents are asking rents from listings, unless a line says otherwise.

## The premium near campus

Being near campus is associated with a **33% higher rent** for flats alike in size, bedrooms and furnishing. The 95% range is 6% to 66% (n = 50 near, 62 further away).

For a 2 BHK, semi-furnished flat of 1,123 sq ft, that is about **₹5,046 a month**, with a 95% range of ₹814 to ₹9,278, on top of about ₹15,523 further away.

This doesn't show that the campus causes the gap. Nearby offices, newer towers and shared facilities may also raise rents.

### Does it hold if one choice changes?

| Version | Near | Further away | Premium | 95% range |
|---|---|---|---|---|
| Main result | 50 | 62 | 33% | 6% to 66% |
| With station distance | 21 | 5 | not run | needs 30 usable listings in each zone |
| Leaving size out, so flats of unknown size count too | 63 | 62 | 41% | 10% to 81% |
| Rent plus maintenance | 49 | 61 | 33% | 7% to 66% |
| Without unusual rents | 49 | 60 | 25% | 1% to 54% |
| Only flats open to students | 35 | 33 | 32% | 1% to 71% |
| Leaving size and April to August move-ins out | 58 | 62 | 39% | 8% to 79% |
| Only named complexes | 28 | 28 | not run | needs 30 usable listings in each zone |
| Only 2 BHK | 20 | 34 | not run | needs 30 usable listings in each zone |
| Only 3 BHK | 16 | 25 | not run | needs 30 usable listings in each zone |

## Medians and ranges

| Group | Listings | Median | Range |
|---|---|---|---|
| Further away | 62 | ₹17,000 | ₹4,000 to ₹50,000 |
| Near campus | 65 | ₹30,000 | ₹5,000 to ₹75,000 |
| Guduvanchery | 38 | ₹18,500 | ₹9,000 to ₹50,000 |
| Kattankulathur | 12 | ₹13,500 | ₹5,000 to ₹40,000 |
| Potheri | 53 | ₹30,000 | ₹5,000 to ₹75,000 |
| Urapakkam | 24 | ₹15,500 | ₹4,000 to ₹36,000 |
| Further away, 1 BHK | 1 | hidden | fewer than 5 |
| Further away, 1RK | 2 | hidden | fewer than 5 |
| Further away, 2 BHK | 34 | ₹15,000 | ₹6,000 to ₹28,000 |
| Further away, 3 BHK | 25 | ₹25,000 | ₹10,000 to ₹50,000 |
| Near campus, 1 BHK | 8 | ₹10,500 | ₹6,500 to ₹40,000 |
| Near campus, 1RK | 3 | hidden | fewer than 5 |
| Near campus, 2 BHK | 21 | ₹22,000 | ₹12,000 to ₹35,000 |
| Near campus, 2.75 BHK | 11 | ₹50,000 | ₹30,000 to ₹70,000 |
| Near campus, 3 BHK | 22 | ₹37,500 | ₹13,000 to ₹75,000 |

**Actual rents:** 1 so far. A group needs 5 to be shown.

## Rent and distance from campus

No line was fitted: it needs 30 usable listings in each zone. Listings with a distance, size and furnishing: 21 near and 5 further away, at 6 distances.

| Complex | To campus | Group | Listings | Median | Range |
|---|---|---|---|---|---|
| Abode Valley | 0.8 km | 2.75 BHK | 11 | ₹50,000 | ₹30,000 to ₹70,000 |
| Estancia | 1.1 km | 3 BHK | 6 | ₹67,500 | ₹55,000 to ₹75,000 |
| Travancore Residency | 1.6 km | 3 BHK | 7 | ₹25,000 | ₹13,000 to ₹30,000 |
| DCC Aishwarya | 1.7 km | 2 BHK | 6 | ₹31,000 | ₹20,000 to ₹35,000 |

## Rent per sq ft and the guideline value

| Area | Listings | Median rent per sq ft | Streets | Median guideline value | A year's rent as % of it |
|---|---|---|---|---|---|
| Guduvanchery | 38 | ₹16.7 | 0 | not entered yet |  |
| Kattankulathur | 12 | ₹18.2 | 0 | not entered yet |  |
| Potheri | 38 | ₹24.0 | 0 | not entered yet |  |
| Urapakkam | 24 | ₹16.6 | 0 | not entered yet |  |

## Flat or hostel

Hostel prices are SRM's full fee for the academic year, room and mess together. Flats pay 12 months of rent, so that is the main comparison. A second one counts only the 10 months of the academic year. Living costs always cover 10 months. Travel by auto counts 22 days a month, there and back.

| Flat | Rent paid for | Travel | Rents | People | Cost per person | Not included yet |
|---|---|---|---|---|---|---|
| Estancia, 3 BHK | 12 months | autos alone | 6 | 6 | ₹2,53,392 to ₹2,92,358 | nothing |
| Estancia, 3 BHK | 12 months | own vehicle | 6 | 6 | ₹2,24,562 to ₹2,56,888 | nothing |
| Abode Valley, 2.75 BHK | 12 months | autos alone | 10 | 5 | ₹2,17,500 to ₹2,23,100 | nothing |
| Abode Valley, rent quoted per place | 12 months | autos alone | 8 | 5 | ₹2,00,675 to ₹2,06,275 | nothing |
| Abode Valley, 2.75 BHK | 12 months | own vehicle | 10 | 5 | ₹2,01,870 to ₹2,05,230 | nothing |
| Abode Valley, rent quoted per place | 12 months | own vehicle | 8 | 5 | ₹1,85,045 to ₹1,88,405 | nothing |
| DCC Aishwarya, 2 BHK | 12 months | autos alone | 5 | 4 | ₹2,21,625 to ₹2,43,875 | nothing |
| DCC Aishwarya, 2 BHK | 12 months | own vehicle | 5 | 4 | ₹1,70,795 to ₹1,73,205 | nothing |
| Estancia, 3 BHK | 10 months | autos alone | 6 | 6 | ₹2,30,188 to ₹2,69,154 | nothing |
| Estancia, 3 BHK | 10 months | own vehicle | 6 | 6 | ₹2,01,358 to ₹2,33,684 | nothing |
| Abode Valley, 2.75 BHK | 10 months | autos alone | 10 | 5 | ₹1,97,067 to ₹2,02,667 | nothing |
| Abode Valley, rent quoted per place | 10 months | autos alone | 8 | 5 | ₹1,83,046 to ₹1,88,646 | nothing |
| Abode Valley, 2.75 BHK | 10 months | own vehicle | 10 | 5 | ₹1,81,437 to ₹1,84,797 | nothing |
| Abode Valley, rent quoted per place | 10 months | own vehicle | 8 | 5 | ₹1,67,416 to ₹1,70,776 | nothing |
| DCC Aishwarya, 2 BHK | 10 months | autos alone | 5 | 4 | ₹2,06,354 to ₹2,28,604 | nothing |
| DCC Aishwarya, 2 BHK | 10 months | own vehicle | 5 | 4 | ₹1,55,524 to ₹1,57,934 | nothing |

Electricity comes from one flat's bills in each society, and DCC Aishwarya's is approximate, so treat it as an example. Real bills vary a lot with AC use.

### People needed for the flat to cost no more than the hostel

The first number uses the low costs and the second the high ones. "At least" means some costs are missing. A star means over 2 people per bedroom.

**With 12 months of rent**

| Hostel price | Room | Hostels | Estancia, autos alone | Estancia, own vehicle | Abode Valley, autos alone | Abode Valley, own vehicle | DCC Aishwarya, autos alone | DCC Aishwarya, own vehicle |
|---|---|---|---|---|---|---|---|---|
| ₹1,10,000 | Non-AC, attached washroom | JA Block 2 | 47 to 96* | 20 to 25* | 21 to 24* | 15* | never | 10* |
| ₹1,18,000 | Non-AC, common washroom | Kaari, Paari, Senbagam | 35 to 58* | 18 to 21* | 17 to 19* | 13* | 212 or more* | 8 to 9* |
| ₹1,23,000 | Non-AC, common washroom | Manoranjitham, Mullai, Senbagam | 30 to 47* | 16 to 20* | 16 to 17* | 12* | 61 or more* | 8* |
| ₹1,33,000 | Non-AC, common washroom | Malligai, Thamarai | 23 to 34* | 14 to 17* | 13 to 14* | 10 to 11* | 25 or more* | 7* |
| ₹1,43,000 | Non-AC, attached washroom | ESQ A | 19 to 26* | 12 to 15* | 11 to 12* | 9* | 16 to 85* | 6* |
| ₹1,48,000 | Non-AC, attached washroom | ESQ A, ESQ B | 17 to 24* | 12 to 14* | 10 to 11* | 9* | 14 to 43* | 6* |
| ₹1,53,000 | Non-AC, attached washroom | Adhiyaman, Meenakshi, Sannasi A, Sannasi C | 16 to 22* | 11 to 13* | 10* | 8* | 12 to 29* | 5* |
| ₹1,58,000 | Non-AC, attached washroom | ESQ A, ESQ B | 15 to 20* | 11 to 13* | 9 to 10* | 8* | 11 to 22* | 5* |
| ₹1,63,000 | Non-AC, attached washroom | N Block | 14 to 18* | 10 to 12* | 9* | 7 to 8* | 9 to 17* | 5* |
| ₹1,65,000 | Non-AC, attached washroom | Kopperundevi | 13 to 18* | 10 to 12* | 8 to 9* | 7* | 9 to 16* | 5* |
| ₹1,73,000 | Non-AC, attached washroom | N Block | 12 to 16* | 9 to 11* | 8* | 7* | 8 to 13* | 4 to 5 |
| ₹1,88,000 | AC, common washroom | Oori | 10 to 13* | 8 to 10* | 7* | 6 | 6 to 9* | 4 |
| ₹1,90,000 | Non-AC, attached washroom | Green Pearl | 10 to 13* | 8 to 10* | 7* | 6 | 6 to 9* | 4 |
| ₹1,93,000 | AC, common washroom | Began | 10 to 13* | 8 to 9* | 7* | 6 | 6 to 8* | 4 |
| ₹2,13,000 | AC, attached washroom | Meenakshi | 8 to 11* | 7 to 8* | 6 | 5 | 5 to 6* | 3 |
| ₹2,23,000 | AC, attached washroom | Adhiyaman, Agasthiyar, Kalpana Chawla | 8 to 10* | 7 to 8* | 5 to 6 | 5 | 4 to 5 | 3 |
| ₹2,33,000 | AC, attached washroom | Adhiyaman, Nelson Mandela, Sannasi A, Sannasi C | 7 to 9* | 6 to 7 | 5 | 5 | 4 to 5 | 3 |
| ₹2,43,000 | AC, attached washroom | Adhiyaman | 7 to 9* | 6 to 7 | 5 | 4 | 4 to 5 | 3 |
| ₹2,53,000 | AC, attached washroom | N Block | 7 to 8* | 6 to 7 | 4 to 5 | 4 | 4 | 3 |
| ₹2,70,000 | AC, attached washroom | Green Pearl, Kalpana Chawla, Kopperundevi | 6 to 7 | 5 to 6 | 4 | 4 | 3 to 4 | 3 |
| ₹2,73,000 | AC, attached washroom | N Block | 6 to 7 | 5 to 6 | 4 | 4 | 3 to 4 | 3 |
| ₹3,15,000 | AC, attached washroom | Premium | 5 to 6 | 4 to 5 | 3 to 4 | 3 | 3 | 2 |

**With 10 months of rent**

| Hostel price | Room | Hostels | Estancia, autos alone | Estancia, own vehicle | Abode Valley, autos alone | Abode Valley, own vehicle | DCC Aishwarya, autos alone | DCC Aishwarya, own vehicle |
|---|---|---|---|---|---|---|---|---|
| ₹1,10,000 | Non-AC, attached washroom | JA Block 2 | 41 to 85* | 18 to 22* | 18 to 21* | 13* | never | 9* |
| ₹1,18,000 | Non-AC, common washroom | Kaari, Paari, Senbagam | 30 to 51* | 15 to 19* | 15 to 17* | 11* | 181 or more* | 7 to 8* |
| ₹1,23,000 | Non-AC, common washroom | Manoranjitham, Mullai, Senbagam | 25 to 41* | 14 to 17* | 13 to 15* | 10 to 11* | 52 or more* | 7* |
| ₹1,33,000 | Non-AC, common washroom | Malligai, Thamarai | 20 to 30* | 12 to 15* | 11 to 12* | 9* | 22 or more* | 6* |
| ₹1,43,000 | Non-AC, attached washroom | ESQ A | 16 to 23* | 11 to 13* | 10* | 8* | 14 to 73* | 5* |
| ₹1,48,000 | Non-AC, attached washroom | ESQ A, ESQ B | 15 to 21* | 10 to 13* | 9 to 10* | 7 to 8* | 12 to 37* | 5* |
| ₹1,53,000 | Non-AC, attached washroom | Adhiyaman, Meenakshi, Sannasi A, Sannasi C | 14 to 19* | 10 to 12* | 8 to 9* | 7* | 10 to 25* | 5* |
| ₹1,58,000 | Non-AC, attached washroom | ESQ A, ESQ B | 13 to 18* | 9 to 11* | 8* | 7* | 9 to 19* | 4 |
| ₹1,63,000 | Non-AC, attached washroom | N Block | 12 to 16* | 9 to 11* | 7 to 8* | 6 to 7 | 8 to 15* | 4 |
| ₹1,65,000 | Non-AC, attached washroom | Kopperundevi | 12 to 16* | 9 to 11* | 7 to 8* | 6 | 8 to 14* | 4 |
| ₹1,73,000 | Non-AC, attached washroom | N Block | 11 to 14* | 8 to 10* | 7* | 6 | 7 to 11* | 4 |
| ₹1,88,000 | AC, common washroom | Oori | 9 to 12* | 7 to 9* | 6 | 5 | 6 to 8* | 3 to 4 |
| ₹1,90,000 | Non-AC, attached washroom | Green Pearl | 9 to 12* | 7 to 9* | 6 | 5 | 5 to 7* | 3 |
| ₹1,93,000 | AC, common washroom | Began | 9 to 11* | 7 to 8* | 6 | 5 | 5 to 7* | 3 |
| ₹2,13,000 | AC, attached washroom | Meenakshi | 7 to 9* | 6 to 7 | 5 | 4 to 5 | 4 to 5 | 3 |
| ₹2,23,000 | AC, attached washroom | Adhiyaman, Agasthiyar, Kalpana Chawla | 7 to 9* | 6 to 7 | 5 | 4 | 4 to 5 | 3 |
| ₹2,33,000 | AC, attached washroom | Adhiyaman, Nelson Mandela, Sannasi A, Sannasi C | 6 to 8 | 5 to 7 | 4 to 5 | 4 | 4 | 3 |
| ₹2,43,000 | AC, attached washroom | Adhiyaman | 6 to 8 | 5 to 6 | 4 | 4 | 3 to 4 | 3 |
| ₹2,53,000 | AC, attached washroom | N Block | 6 to 7 | 5 to 6 | 4 | 4 | 3 to 4 | 2 |
| ₹2,70,000 | AC, attached washroom | Green Pearl, Kalpana Chawla, Kopperundevi | 5 to 6 | 5 | 4 | 3 | 3 | 2 |
| ₹2,73,000 | AC, attached washroom | N Block | 5 to 6 | 4 to 5 | 4 | 3 | 3 | 2 |
| ₹3,15,000 | AC, attached washroom | Premium | 4 to 5 | 4 to 5 | 3 | 3 | 2 to 3 | 2 |
