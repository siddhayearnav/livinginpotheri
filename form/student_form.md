# Student form

**Title:** What do students really pay to rent near SRM KTR?

The easiest way to build this form is to run `create_form.gs`. If you build it by hand instead, copy each question exactly, because the wording becomes the column header in the CSV.

**Settings:** do not collect email addresses, do not limit people to one response (that forces a sign-in), and hide the results summary.

**Introduction**

> This student project compares the cost of renting near SRM Kattankulathur with living in the hostel. It takes about 3 minutes.
>
> It is anonymous. It does not ask for your name, phone number, email or address. Results are shown only for groups of 5 or more people.

## Page 1: Consent

**1. Are you 18 or over, and happy to share these answers anonymously?** (required)

- Yes
- No (ends the form)

## Page 2: Where you live

**2. Where do you live during the semester?** (required)

- A rented flat or house
- SRM hostel (ends the form)
- PG or private hostel (ends the form)
- At home with family (ends the form)

## Page 3: Your area

**3. Which area is your flat in?** (required)

Hint: Choose Maraimalai Nagar only if your flat is outside Potheri and Kattankulathur.

- Potheri
- Kattankulathur
- Guduvanchery
- Urapakkam
- Maraimalai Nagar
- Somewhere else (ends the form)

## Page 4: Your flat

Give amounts for the whole flat, not your share.

**4. Has a flatmate already filled in this form for the same flat?** (required)

- Yes
- No
- Not sure

**5. What size is the flat?** (required)

- 1 RK
- 1 BHK
- 2 BHK
- 3 BHK
- 4 BHK or more

**6. How is the flat furnished?** (required)

- Unfurnished
- Semi-furnished
- Furnished

**7. How many people live in the flat, including you?** (required)

Number from 1 to 15.

**8. What is the monthly rent for the whole flat, in rupees?** (required)

Hint: Add up what every flatmate pays.

Number from 500 to 500000.

**9. How much maintenance does the whole flat pay each month on top of the rent, in rupees?** (optional)

Hint: Enter 0 if it is included in the rent. Leave blank if you are not sure.

Number from 0 to 50000.

**10. What deposit did the whole flat pay, in rupees?** (optional)

Hint: Leave blank if you are not sure.

Number from 0 to 5000000.

**11. What do electricity, water, gas and internet cost the whole flat in a normal month, in rupees?** (optional)

Hint: A rough average is fine. Leave blank if you are not sure.

Number from 0 to 100000.

**12. How many months of rent do you pay in a year?** (required)

Hint: Count the holidays if you still pay rent then.

Number from 1 to 12.

**13. When was your current rent agreed?** (required)

- In the last 6 months
- 7 to 12 months ago
- More than a year ago
- Not sure

## Page 5: Your own spending

Give amounts for yourself only, not the whole flat.

**14. How much do you personally spend on essential meals each month, in rupees?** (optional)

Hint: Count your share of groceries and a cook, or your mess or tiffin plan. Leave out eating out, snacks and delivery.

Number from 0 to 50000.

**15. How much do you personally spend travelling to and from campus each month, in rupees?** (optional)

Hint: Enter 0 if you walk or cycle. Leave out trips home.

Number from 0 to 50000.

**16. How long is the walk from your flat to the campus?** (optional)

- Under 10 minutes
- 10 to 20 minutes
- 21 to 30 minutes
- More than 30 minutes

**17. How long is the walk from your flat to the nearest railway station?** (optional)

- Under 10 minutes
- 10 to 20 minutes
- 21 to 30 minutes
- More than 30 minutes

**18. If you know it, what is the size of the flat in square feet?** (optional)

Number from 80 to 10000.

## Why it is built this way

- It asks for the whole flat's rent and the number of people. If it asked for "your rent", some people would give their share and others the total.
- The flatmate question stops one flat being counted two or three times. A second flatmate's food and travel answers can still be used.
- Walking times come in bands, so no answer can pinpoint a home.
- There are no open text boxes, so nobody can type a name or address by accident.
- People who live in a hostel, PG or at home leave early, because the project compares flats with the hostel.
