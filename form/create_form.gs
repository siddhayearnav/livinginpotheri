/**
 * Builds the anonymous student rent form in your Google account.
 *
 * How to run: open script.google.com, start a new project, paste this file in,
 * press Run and allow access. The links appear in the execution log.
 * The form starts unpublished, so nobody can answer until you publish it.
 */
function createStudentRentForm() {
  const SUBMIT = FormApp.PageNavigationType.SUBMIT;
  const CONTINUE = FormApp.PageNavigationType.CONTINUE;

  const form = FormApp.create('What do students really pay to rent near SRM KTR?');
  form.setPublished(false);
  form.setCollectEmail(false);
  form.setLimitOneResponsePerUser(false); // a limit would force people to sign in
  form.setAllowResponseEdits(false);
  form.setPublishingSummary(false);
  form.setProgressBar(true);
  form.setDescription(
    'This student project compares the cost of renting near SRM Kattankulathur with living ' +
    'in the hostel. It takes about 3 minutes.\n\n' +
    'It is anonymous. It does not ask for your name, phone number, email or address. ' +
    'Results are shown only for groups of 5 or more people.'
  );
  form.setConfirmationMessage('Thank you. Please share the form with a friend who rents in another area.');

  // Google follows one jump per page, so each screening question has its own page.
  function screen(title, stay, leave, help) {
    const item = form.addMultipleChoiceItem().setTitle(title).setRequired(true);
    item.setChoices(
      stay.map(function (v) { return item.createChoice(v, CONTINUE); })
        .concat(leave.map(function (v) { return item.createChoice(v, SUBMIT); }))
    );
    if (help) item.setHelpText(help);
  }

  function choose(title, values, required) {
    form.addMultipleChoiceItem().setTitle(title).setChoiceValues(values).setRequired(required);
  }

  function number(title, low, high, required, help) {
    const rule = FormApp.createTextValidation()
      .setHelpText('Enter a number from ' + low + ' to ' + high + ', with no commas.')
      .requireNumberBetween(low, high)
      .build();
    const item = form.addTextItem().setTitle(title).setValidation(rule).setRequired(required);
    if (help) item.setHelpText(help);
  }

  screen('Are you 18 or over, and happy to share these answers anonymously?', ['Yes'], ['No']);

  form.addPageBreakItem().setTitle('Where you live');
  screen(
    'Where do you live during the semester?',
    ['A rented flat or house'],
    ['SRM hostel', 'PG or private hostel', 'At home with family']
  );

  form.addPageBreakItem().setTitle('Your area');
  screen(
    'Which area is your flat in?',
    ['Potheri', 'Kattankulathur', 'Guduvanchery', 'Urapakkam', 'Maraimalai Nagar'],
    ['Somewhere else'],
    'Choose Maraimalai Nagar only if your flat is outside Potheri and Kattankulathur.'
  );

  form.addPageBreakItem().setTitle('Your flat')
    .setHelpText('Give amounts for the whole flat, not your share.');
  choose('Has a flatmate already filled in this form for the same flat?', ['Yes', 'No', 'Not sure'], true);
  choose('What size is the flat?', ['1 RK', '1 BHK', '2 BHK', '3 BHK', '4 BHK or more'], true);
  choose('How is the flat furnished?', ['Unfurnished', 'Semi-furnished', 'Furnished'], true);
  number('How many people live in the flat, including you?', 1, 15, true);
  number('What is the monthly rent for the whole flat, in rupees?', 500, 500000, true,
    'Add up what every flatmate pays.');
  number('How much maintenance does the whole flat pay each month on top of the rent, in rupees?', 0, 50000, false,
    'Enter 0 if it is included in the rent. Leave blank if you are not sure.');
  number('What deposit did the whole flat pay, in rupees?', 0, 5000000, false,
    'Leave blank if you are not sure.');
  number('What do electricity, water, gas and internet cost the whole flat in a normal month, in rupees?', 0, 100000, false,
    'A rough average is fine. Leave blank if you are not sure.');
  number('How many months of rent do you pay in a year?', 1, 12, true,
    'Count the holidays if you still pay rent then.');
  choose('When was your current rent agreed?',
    ['In the last 6 months', '7 to 12 months ago', 'More than a year ago', 'Not sure'], true);

  form.addPageBreakItem().setTitle('Your own spending')
    .setHelpText('Give amounts for yourself only, not the whole flat.');
  number('How much do you personally spend on essential meals each month, in rupees?', 0, 50000, false,
    'Count your share of groceries and a cook, or your mess or tiffin plan. Leave out eating out, snacks and delivery.');
  number('How much do you personally spend travelling to and from campus each month, in rupees?', 0, 50000, false,
    'Enter 0 if you walk or cycle. Leave out trips home.');

  const walks = ['Under 10 minutes', '10 to 20 minutes', '21 to 30 minutes', 'More than 30 minutes'];
  choose('How long is the walk from your flat to the campus?', walks, false);
  choose('How long is the walk from your flat to the nearest railway station?', walks, false);
  number('If you know it, what is the size of the flat in square feet?', 80, 10000, false);

  Logger.log('Edit and publish the form here: ' + form.getEditUrl());
  Logger.log('Link to share after publishing: ' + form.getPublishedUrl());
}
