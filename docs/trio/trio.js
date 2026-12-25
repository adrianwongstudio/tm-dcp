/* The Trio dashboard: five sections drawn from District 21's API files. */

const API = '../api/v1/districts/21/';
const GOALS = {
  paid_clubs: 'Paid clubs',
  membership_payments: 'Membership payments',
  distinguished_clubs: 'Distinguished clubs',
};

const $ = id => document.getElementById(id);
const num = n => Math.round(n).toLocaleString('en');
const percent = p => p < .005 ? '<1%' : p >= .995 ? '>99%' : `${Math.round(p * 100)}%`;
const day = iso => new Date(`${iso}T00:00:00`).toLocaleDateString('en', { month: 'long', day: 'numeric' }).replace(' ', '\u00a0');
const plural = (n, one, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;
const byDivision = (a, b) => a.division.localeCompare(b.division) || a.name.localeCompare(b.name);
const load = name => fetch(`${API}${name}.json`).then(response => response.json());

/** An element with a class and children. Text is never read as HTML. */
function el(tag, className, ...children) {
  const node = document.createElement(tag);
  node.className = className;
  node.append(...children);
  return node;
}

function bar(share) {
  const fill = el('i', '');
  fill.style.width = `${Math.min(share, 1) * 100}%`;
  return el('div', 'bar', fill);
}

function drawForecast({ goals }, forecast) {
  const ready = forecast.status === 'ok';
  $('chance').textContent = ready ? percent(forecast.chances.distinguished) : 'Too early to say';
  $('chance').classList.toggle('words', !ready);
  $('chanceNote').textContent = ready
    ? `chance of finishing Distinguished or better, estimated from the ${day(forecast.as_of)} figures`
    : 'The forecast starts a few months into the year.';
  $('goals').replaceChildren(...Object.entries(GOALS).map(([key, label]) => {
    const { current, needed } = goals[key];
    const expected = ready ? `${num(forecast.goals[key].projected)} expected by June 30` : '';
    return el('div', 'goal',
      el('div', 'goalhead', el('b', '', label), el('span', '', `${num(current)} of ${num(needed.distinguished)}`)),
      bar(current / needed.distinguished),
      el('small', '', expected));
  }));
  $('forecast').hidden = false;
}

/** Clubs that lost good standing: Toastmasters lists them as Low or Ineligible. */
function drawRenewals({ goals }, clubs) {
  const lost = clubs.filter(club => ['Low', 'Ineligible'].includes(club.status)).sort(byDivision);
  const suspended = clubs.filter(club => club.status === 'Suspended').length;
  const short = goals.paid_clubs.needed.distinguished - goals.paid_clubs.current;
  $('renewNote').textContent = short > 0
    ? `The district is ${plural(short, 'paid club')} short. These ${lost.length} are Low or Ineligible, and each one that renews counts again.`
    : `The district has enough paid clubs. These ${lost.length} are Low or Ineligible and could still renew.`;
  $('renewRows').replaceChildren(...lost.map(club => el('tr', '',
    el('td', '', club.division),
    el('td', '', club.name),
    el('td', '', el('span', club.status === 'Low' ? 'tag' : 'tag bad', club.status)),
    el('td', 'n', String(club.members)),
    el('td', 'n july', String(club.member_base)))));
  $('suspendedNote').textContent = `Good standing takes dues for eight members, three of them renewing. Not listed: ${plural(suspended, 'suspended club')}.`;
  $('renewals').hidden = false;
}

function drawDivisions({ divisions }) {
  const gap = ({ paid_clubs: paid }) => paid.needed.distinguished - paid.current;
  const there = divisions.filter(division => gap(division) <= 0).length;
  $('divisionNote').textContent = `${there} of ${divisions.length} divisions have the paid clubs they need to be Distinguished.`;
  $('divisionRows').replaceChildren(...divisions.map(division => {
    const { current, needed } = division.paid_clubs;
    const short = gap(division);
    return el('div', 'division',
      el('b', '', `Division ${division.division}`),
      bar(current / needed.distinguished),
      el('span', '', `${current} of ${needed.distinguished}`),
      el('span', short > 0 ? 'short' : 'met', short > 0 ? `${short} short` : 'Met'));
  }));
  $('divisions').hidden = false;
}

/** Members a club must add for either rule: 20 members, or net growth of 5. */
const toAdd = club => Math.min(20 - club.members, 5 - club.net_growth);

const clubItem = (club, detail) => el('li', '', el('span', '', club.name), el('small', '', detail));

function drawClosest({ goals }, clubs) {
  const five = clubs.filter(club => club.goals_met >= 5 && club.success_plan_submitted);
  const ready = five.filter(club => club.membership_requirement_met)
    .sort((a, b) => b.goals_met - a.goals_met || byDivision(a, b));
  const need = five.filter(club => !club.membership_requirement_met)
    .sort((a, b) => toAdd(a) - toAdd(b) || byDivision(a, b));
  $('closestNote').textContent = `The district needs ${goals.distinguished_clubs.needed.distinguished} Distinguished clubs on June 30.`;
  $('needHead').textContent = `${plural(need.length, 'club')} only ${need.length === 1 ? 'needs' : 'need'} members`;
  $('needRows').replaceChildren(...need.map(club =>
    clubItem(club, `Division ${club.division}, add ${toAdd(club)}`)));
  $('readyHead').textContent = `${plural(ready.length, 'club')} would qualify today`;
  $('readyRows').replaceChildren(...ready.map(club =>
    clubItem(club, `Division ${club.division}, ${club.goals_met} goals`)));
  $('closest').hidden = false;
}

function drawActions(followUp, clubs) {
  const plans = followUp.success_plans.sort(byDivision);
  const lists = followUp.officer_lists.sort(byDivision);
  const month = period => new Date(`${period}-01T00:00:00`).toLocaleDateString('en', { month: 'long' });
  $('planHead').textContent = `${plural(plans.length, 'club')} with no Club Success Plan`;
  $('planRows').replaceChildren(...plans.map(club => clubItem(club, `Division ${club.division}`)));
  $('listHead').textContent = `${plural(lists.length, 'club')} missing an officer list`;
  $('listRows').replaceChildren(...lists.map(club =>
    clubItem(club, `Division ${club.division}, ${month(club.period)}`)));

  const training = clubs.filter(club => club.goals.officers_trained === 'open'
    && club.next_deadline.item === 'officers_trained_nov_feb');
  $('training').hidden = !training.length;
  if (training.length) {
    $('trainHead').textContent = `${plural(training.length, 'club')} can still earn the training goal`;
    $('trainNote').textContent = `Each needs four officers trained by ${day(training[0].next_deadline.date)}.`;
  }
  $('actions').hidden = false;
}

async function main() {
  const [goals, forecast, { clubs }, followUp] =
    await Promise.all(['goals', 'forecast', 'clubs', 'follow-up'].map(load));
  $('lede').textContent = `It needs all three goals by June 30. Figures as of ${day(goals.as_of)}, updated every Sunday.`;
  drawForecast(goals, forecast);
  drawRenewals(goals, clubs);
  drawDivisions(goals);
  drawClosest(goals, clubs);
  drawActions(followUp, clubs);
}

main().catch(error => {
  $('lede').textContent = 'The figures could not be loaded. Please try again in a few minutes.';
  throw error;
});
