/* Route and roadmap for the Programs page, Dec 2026 to Aug 2027.
   Dates here follow data.js. Anything "expected" there is expected here too: confirm on the official page.
   steps: { id, t } ids are stored in localStorage, so never rename an id once shipped. */

export const ROUTE = [
  { n: 'LFX Mentorship', when: 'Spring window, expected 8 Jan to 7 Feb 2027', why: 'The first window of the year, and short. Projects are posted before it opens, so you can prepare in December.', ids: ['lfx'] },
  { n: 'Google Summer of Code', when: 'Expected 16 to 31 Mar 2027', why: 'Needs real contributions before you write the proposal. Everything you do for LFX counts here too.', ids: ['gsoc'] },
  { n: 'Smart India Hackathon', when: 'Expected from 20 Aug 2027, college round first', why: 'A team contest. Start the team in June so you have a prototype by August.', ids: ['sih'] },
];

export const SIDE = [
  { n: 'Outreachy', t: 'Worth trying in the Feb to Apr window, but read the eligibility rules first. You cannot take both Outreachy and GSoC, and past GSoC contributors are not eligible for Outreachy.', ids: ['outreachy'] },
  { n: 'Flipkart GRiD and Amazon ML Summer School', t: 'Both expected May to July 2027. They need steady practice (DSA, SQL, ML basics), so keep a small weekly slot from April.', ids: ['grid', 'mlss'] },
  { n: 'Imagine Cup', t: 'Needs a registered startup founded on or after 2 Nov 2024. If you do not have one by 28 Feb 2027, skip this round on purpose and use the time to build an idea and a prototype.', ids: ['imagine'] },
  { n: 'MLH Fellowship', t: 'Spring closes 4 Jan 2027, and one guide says it is not open for India and APAC. Read the FAQ in December. Apply only if you are eligible.', ids: ['mlh'] },
];

export const PHASES = [
  {
    id: 'dec', s: '2026-12-01', e: '2026-12-31', name: 'December 2026', title: 'Foundation',
    goal: 'Get a GitHub profile, one language and Git workflow, and a list of projects to contribute to.',
    ids: ['mlh', 'lfx'],
    steps: [
      { id: 'dec-1', t: 'Set up your GitHub profile: photo, short bio, pinned repositories and a profile README with your LinkedIn link.' },
      { id: 'dec-2', t: 'Pick one language and go deep. Python with Git and Linux is the easiest start. Use JavaScript for web, Python for AI.' },
      { id: 'dec-3', t: 'Practise the full Git flow on your own repo: fork, clone, branch, commit, pull request, rebase and fixing a merge conflict.' },
      { id: 'dec-4', t: 'Finish 2 small projects, such as a command-line tool and a simple web app or ML model. Give each a README, screenshots and setup steps.' },
      { id: 'dec-5', t: 'Update LinkedIn with a plain headline, for example "Student developer | Python | Open source".' },
      { id: 'dec-6', t: 'Read the MLH Fellowship FAQ for India. It closes 4 Jan 2027, so decide this month.' },
      { id: 'dec-7', t: 'Write a list of 10 open-source organisations that use your language. Note their contributing guides.' },
    ],
    daily: 'Each day: 2 hours coding, 30 minutes reading open-source code, 30 minutes of DSA.',
    done: '2 projects on GitHub, 5 or more commits, comfortable with Git, and a list of 10 organisations.',
  },
  {
    id: 'jan', s: '2027-01-01', e: '2027-01-31', name: 'January 2027', title: 'LFX first attempt',
    goal: 'Apply to LFX Spring with real contributions behind your application.',
    ids: ['lfx'],
    steps: [
      { id: 'jan-1', t: 'Week 1: open the LFX Mentorship site and filter the Spring 2027 projects. Try Linux, Kubernetes, CNCF, RISC-V, Rust, Go, Python and documentation.' },
      { id: 'jan-2', t: 'For each interesting project, note the repo, mentor, required skills, expected work, issue tracker and chat channel.' },
      { id: 'jan-3', t: 'Shortlist 3 projects: one easier, one core technical, one documentation or testing.' },
      { id: 'jan-4', t: 'Week 2: read the README, CONTRIBUTING file and good-first-issue labels of each. Join their chat or mailing list and introduce yourself.' },
      { id: 'jan-5', t: 'Send one small pull request, such as a documentation fix or a small bug, to at least two of them. Say what you changed in a short, polite message.' },
      { id: 'jan-6', t: 'Weeks 3 and 4: write a one-page resume with projects, GitHub link, skills and contributions.' },
      { id: 'jan-7', t: 'Write a proposal for each project: the problem, your solution, a week-by-week plan, deliverables, risks and your earlier contributions.' },
      { id: 'jan-8', t: 'Apply as soon as the window opens (expected 8 Jan to 7 Feb). Do not wait for the last day.' },
    ],
    daily: 'Windows are only about two weeks in some terms, so the research must be done before they open.',
    done: '3 LFX applications sent and 3 to 5 pull requests opened or merged.',
  },
  {
    id: 'feb', s: '2027-02-01', e: '2027-02-28', name: 'February 2027', title: 'Outreachy and the Imagine Cup decision',
    goal: 'Check Outreachy eligibility, start contributing, and settle the Imagine Cup question.',
    ids: ['outreachy', 'imagine', 'gsoc'],
    steps: [
      { id: 'feb-1', t: 'Early Feb: read the Outreachy eligibility rules on outreachy.org. If you are eligible, submit the initial application when it opens (expected from about 5 Feb).' },
      { id: 'feb-2', t: 'Choose 2 or 3 Outreachy projects and talk to the mentors. Ask "can you check my approach?" rather than "please select me".' },
      { id: 'feb-3', t: 'Around 19 Feb: Google announced accepted GSoC organisations on this date in 2026. Watch for the 2027 list and shortlist 5 to 8.' },
      { id: 'feb-4', t: 'Imagine Cup: if you have no registered startup by 28 Feb, skip this round. Spend the time on an idea, pitch deck and prototype for next year.' },
      { id: 'feb-5', t: 'Keep your LFX work going. Reply to mentor comments the same day.' },
    ],
    daily: 'Keep the daily habit from December. By now it should feel normal.',
    done: 'Outreachy application sent (or consciously skipped), 2 contributions started, and Imagine Cup decided.',
  },
  {
    id: 'mar', s: '2027-03-01', e: '2027-03-31', name: 'March 2027', title: 'GSoC proposal',
    goal: 'Send one strong GSoC proposal with contributions in your chosen organisation.',
    ids: ['gsoc', 'outreachy'],
    steps: [
      { id: 'mar-1', t: 'Days 1 to 10: for each shortlisted organisation, read their GSoC ideas from the last 2 years, active maintainers and recent issues.' },
      { id: 'mar-2', t: 'Days 11 to 15: choose one main organisation and complete 2 or 3 meaningful pull requests there.' },
      { id: 'mar-3', t: 'Outreachy contribution period (expected mid-March to mid-April): make small contributions such as docs, tests and bug fixes, and update your mentor often.' },
      { id: 'mar-4', t: 'Days 16 to 25: write the GSoC proposal. Title, summary, motivation, problem, plan, weekly milestones, testing, buffer time, links to your pull requests.' },
      { id: 'mar-5', t: 'Ask a mentor to read your draft before you submit.' },
      { id: 'mar-6', t: 'Submit by 26 to 28 Mar. Do not wait for the last day (expected window 16 to 31 Mar).' },
    ],
    daily: 'GSoC dates are expected from 2026. Confirm on summerofcode.withgoogle.com.',
    done: 'GSoC proposal submitted plus 3 to 5 quality pull requests in your target organisation.',
  },
  {
    id: 'aprmay', s: '2027-04-01', e: '2027-05-31', name: 'April and May 2027', title: 'Results and next skills',
    goal: 'Finish what you started, then prepare for the contests.',
    ids: ['lfx', 'mlss', 'grid'],
    steps: [
      { id: 'am-1', t: 'Finish your Outreachy contributions (expected to end 15 Apr) and keep helping your GSoC organisation while you wait.' },
      { id: 'am-2', t: 'If you were selected for LFX Spring, deliver weekly updates to your mentor (term runs 1 Mar to 31 May).' },
      { id: 'am-3', t: 'Update your resume with proof: "5 or more pull requests to X, Y and Z". Update your GitHub README with projects and contributions.' },
      { id: 'am-4', t: 'Start Python, pandas, NumPy and basic statistics for Amazon ML Summer School (registration expected from 20 May).' },
      { id: 'am-5', t: 'Start 2 DSA problems a day for GRiD (expected 15 Jun).' },
      { id: 'am-6', t: 'Watch the LFX Summer window (expected 13 to 27 May) and apply again if you were not selected.' },
    ],
    daily: 'A rejection is normal. The same organisation will take you more seriously next time if you keep contributing.',
    done: 'Resume and GitHub updated, ML and DSA routines running.',
  },
  {
    id: 'summer', s: '2027-06-01', e: '2027-08-31', name: 'June to August 2027', title: 'Contest season',
    goal: 'Register for GRiD and Amazon ML, form a SIH team, and have a prototype by August.',
    ids: ['grid', 'mlss', 'sih'],
    steps: [
      { id: 'su-1', t: 'Register for Amazon ML Summer School when it opens (expected 20 May to 20 Jun). Revise probability, linear algebra and ML basics for the test.' },
      { id: 'su-2', t: 'Register for GRiD (expected 15 Jun to 7 Jul). Weekly: 1 SQL set and 1 case study. Topics: arrays, strings, hashing, binary search, graphs, DP basics, DBMS, OS and OOP.' },
      { id: 'su-3', t: 'June: form a SIH team of 6 and split roles: frontend, backend, AI or ML, hardware or IoT, pitch and design. Ask your college contact when the internal round is.' },
      { id: 'su-4', t: 'July: read last year\u2019s problem statements, pick 2, and sketch the architecture, screens and data you need.' },
      { id: 'su-5', t: 'August: build a working prototype, an 8 to 10 slide deck and a short demo video before the idea round opens (expected 20 Aug).' },
      { id: 'su-6', t: 'Attend the Amazon ML course weekends (expected 4 to 26 Jul) and publish one small ML project.' },
    ],
    daily: 'Check the official page for every date. Everything marked Expected can move.',
    done: 'Registered for GRiD and Amazon ML, SIH team and prototype ready, internal round entry sent.',
  },
];

export const WEEK = [
  ['Mon to Fri', 'Coding and open-source work', '2 to 3 hours'],
  ['Saturday', 'Project building or contest practice', '4 to 5 hours'],
  ['Sunday', 'Revision, applications, GitHub and LinkedIn polish', '3 hours'],
];

export const RULES = [
  'Merged, useful pull requests matter more than a green contribution graph.',
  'Write each application from scratch. Copy-pasted proposals get ignored.',
  'Talk to mentors early and ask for feedback on your approach.',
  'Trust official pages for final dates. Expected dates are for planning only.',
  'If you are rejected, keep contributing to the same organisation and try the next term.',
];
