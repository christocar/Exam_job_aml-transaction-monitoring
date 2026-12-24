# AI usage log

How AI assistance was used in this degree project, what I did myself and how the results were checked. The project report contains a summary and a reflection.

**Tool:** Claude (Anthropic), in the claude.ai chat. No AI agent had direct access to my computer, my GCP project or the repository: every command was run by me, and every file change was applied by me, one file at a time.

**Note on this log:** the entries up to 17 December 2026 were reconstructed afterwards, on 17 December, from the git history, the pull requests and my chat history. From 18 December the log is kept per work session. The entries for 20–21 December were written down on 24 December.

## How I worked with AI

| Phase | Period | My focus | Role of AI | Pace in the repository |
|---|---|---|---|---|
| 1. Planning | Sep–Oct 2026 | Choosing the problem, the dataset and the scope; project plan and time plan | Sparring partner: compared datasets and explained concepts | No code |
| 2. Understanding and foundation | Nov 2026 | Understanding the data, the flow and how to model it; building the raw and staging layers step by step | Explained concepts and wrote code in small steps. I typed all of it in by hand myself, ran it and questioned it | About 1,270 lines in 3 days (about 120 lines of code a day) |
| 3. Building, testing and evaluating | 15–17 Dec 2026 | Iterating fast: detection rules, evaluation, dashboard, orchestration, infrastructure, CI/CD, API | Wrote the dashboard, its texts and the tests, and most of the dbt models and documentation. The CI and CD workflows, the Dagster definitions and the Kong configuration I typed in by hand myself, with Claude explaining and reviewing. I directed, ran, verified, questioned and decided throughout | About 7,770 lines in 3 days (about 1,750 lines of code a day) |
| 4. Report | 20–24 Dec 2026 | Writing the report, checking its claims and managing the references | Provided material: text proposals, structure following the school's template, figures and explanations. I assembled, rewrote and adjusted the final report myself | – |

**Why the pace changed:**

- **The main reason for the late start:** I waited for my LIA placement's wishes on the tech stack before I started, so that the project could match the tools I will use there. When they came in November (Git flow, CI/CD with GitHub Actions, GCP and an API gateway), they were built into the project.
- **Before December:** in addition, the LIA application process, ongoing courses and gaps in my prior knowledge strongly limited my time for the project and my ability to get started in a satisfactory and controlled way. The time I had went into understanding the code, the data, the flow and how the modelling should be done, which is why the pace was lower.
- **In December:** I had to raise the pace with AI to have time to iterate, test and evaluate before the 95 % report on 26 December.
- **14–17 December:** I had flu symptoms. That added to the need for a high pace, so that I could deliver a result I am satisfied with by 26 December without working on 23–25 December, when Christmas and family birthdays are celebrated.
- **Why it worked:** in November I typed in all the code AI delivered by hand instead of pasting it, to understand and get insight into the code. The understanding I built that way is what made it possible to review, question and steer the faster work in phase 3.

## How the AI's output was checked

- AI delivered the code divided into small parts. I applied each part myself, tested its output against the real data and only then moved on to the next.
- The parts that control how the platform is built, checked and exposed (CI, CD, Dagster and Kong) I typed in by hand, so that I understand every line. The dashboard, its texts and the test files were written by AI and checked by running them.
- dbt data tests (199), pytest unit tests (46) and CI on every pull request.
- Results were checked against independent queries, for example the hub account against the raw source file, and the salt against the stored references.
- All changes went through pull requests to `main`, which I reviewed and merged myself.
- For the report, I checked the material against the repository and my own knowledge of the work, and removed or rewrote what was wrong or did not describe how I worked.
- Wrong or risky suggestions were stopped before they were applied (examples below).

## Log

### Phase 1: planning

| Date | Task | AI contribution | My contribution and decisions |
|---|---|---|---|
| Sep–Oct 2026 | Topic, project plan, time plan | Compared PaySim, IBM AML and IEEE-CIS; drafted plan texts | Chose money laundering and the IBM AML HI-Small dataset; set scope, goals and limitations; owned the plan |
| Nov 2026 | Matching the tech stack to my LIA placement's wishes (Git flow, GitHub Actions, GCP, API gateway) | Explained CI/CD concepts and how they fit the project | Waited for the LIA placement's wishes before starting; decided to build CI/CD, Terraform and an API gateway into the project; decided to stay in the free BigQuery sandbox and skip Cloud Run |

### Phase 2: understanding and foundation

| Date | Task | AI contribution | My contribution and decisions | Verification |
|---|---|---|---|---|
| 17 Nov | Repository, raw load, decisions 001–008 | Explained the sandbox limits; wrote the load script and decision texts | Created the repository and GCP project; typed in all delivered code by hand to understand it; decided to drop dlt when the sandbox blocked DML; chose dbt Core 1.12 | Row counts against the source files |
| 18 Nov | `stg_transactions`, duplicates (009) | Wrote the staging model and tests | Typed in the code by hand; decided to flag duplicates instead of removing them | dbt tests |
| 21 Nov | `stg_accounts`, `stg_patterns`, bank IDs (010), first dimensions | Wrote models and tests; the bank ID mismatch was found while joining the files in staging | Typed in the code by hand; approved the composite account key; adjusted the star schema for the report | Join coverage 0 vs 5,078,345 transactions; relationship tests |

### Phase 3: building, testing and evaluating

| Date | Task | AI contribution | My contribution and decisions | Verification |
|---|---|---|---|---|
| 15 Dec | Dimensions and fact table (011) | Wrote models and the row count reconciliation test | Reviewed the star schema | dbt build and tests |
| 16 Dec | Ground truth, CI, detection rules, evaluation (012) | Wrote the rules, the evaluation and the decision text; explained and reviewed the CI workflow | Typed in the first CI workflow by hand; required thresholds from normal behaviour, not from the labels | Precision, recall and lift per rule; CI green |
| 16 Dec | Risk view, dashboard, risk levels (013), sensitivity analysis (014), unit tests | Wrote the mart, the dashboard, the analysis and tests | Set requirements for the dashboard (UX, Swedish/English, colours); chose to keep the threshold slider and remove a duplicated view; asked for an analysis of the 7-day cycle window and decided to keep it | dbt tests; pytest in CI; manual dashboard tests |
| 17 Dec | Dashboard improvements (network picture, median amount) | Wrote the code | Questioned an account with USD 52.8 billion in transactions, which led to the hub analysis | Checked against the raw source file |
| 17 Dec | Hub accounts (015) | Analysed the account distribution and wrote the segmentation | Approved the limit and how hubs are shown | dbt build 39/39; dashboard tested |
| 17 Dec | Dagster (017) and secret salt (016) | Explained Dagster and reviewed the definitions; discovered that all builds used the public default salt | Typed in the Dagster definitions by hand; chose to introduce a secret salt now rather than later | Salt check: 13,412 of 13,412 references before, 0 after; dbt stops without the salt |
| 17 Dec | Terraform (018) | Wrote the Terraform code; stopped the apply when a 32-bit Terraform build wrapped the 60-day expiry to about 10 days | Required the same stability as an earlier project; replaced Terraform with the 64-bit build; backed up the state | Saved plans, "0 to destroy", "No changes" after apply |
| 17 Dec | CD with Workload Identity Federation (019) | Explained Workload Identity Federation, reviewed the workflow and wrote the documentation | Typed in the CD workflow by hand; set the GitHub variables and the secret; ran the first build | First run green; references match the local salt |
| 17 Dec | Raw load in Dagster (020) | Explained how raw assets fit the Dagster graph and reviewed the code | Typed in the raw assets and the full rebuild job by hand; ran the full rebuild | 26 assets, 196 checks, 5,078,345 rows |
| 17 Dec | Data profiling as dbt analyses | Wrote seven analyses and the profiling document | Asked how and when the data had been explored, which showed that the exploration was not reproducible | All seven run in BigQuery; results compared with the decisions |
| 17 Dec | API and Kong gateway (021) | Wrote the API, its tests and the Docker setup; explained and reviewed the Kong configuration | Typed in the Kong configuration by hand; chose to build the API and gateway instead of dropping them | 45 tests; 401 without key, 200 with key, API unreachable past Kong |
| 17 Dec | README and architecture | Wrote both documents | Reviewed them and checked the diagrams on GitHub | Rendered on GitHub |

## Examples of AI suggestions that were stopped or corrected

- **32-bit Terraform:** the first plan showed impossible numbers. The apply was stopped and Terraform replaced before anything changed in GCP.
- **dbt and `.env`:** AI first stated that dbt does not read `.env`. A test showed that it does, and the explanation and setup were corrected.
- **Claims in the report material:** AI wrote that a Kanban board had been used and that the plan was reviewed at supervision meetings. Neither was true. I found both while reviewing the material, and they were removed.
- **Access dates:** AI put the same made-up access date on every web source in the reference list. It was removed, and the dates now come from my Zotero library.
- **Date of the requirements specification:** AI dated the specification to October. It was written in November, and this was corrected.

## Continuous log (from 18 December 2026)

| Date | Task | AI contribution | My contribution and decisions | Verification |
|---|---|---|---|---|
| 20 Dec | Material for the 95 % report | Provided text proposals and a structure based on the repository, the decision log and the school's report template | Decided what to highlight (how the rules are built); assembled, rewrote and adjusted the report myself | Figures checked against the repository and BigQuery |
| 20 Dec | Dashboard UX: collapsible sections, view intros and ordered network picture (PR #18) | Wrote the code and a new unit test for the network order | Found the UX problems while using the dashboard; set the requirements; applied and tested one file at a time | ruff; 46 tests; manual test in both languages |
| 21 Dec | Report material: requirements table, shorter text, figures, API call through Kong | Proposed the requirements table from my requirements specification, shorter wording and figures; explained the evaluation measures | Decided the length and what goes into appendices; removed incorrect statements; ran the API call through Kong; built the final text myself | Requirement status checked against the repository; the call returned 200 OK |
| 24 Dec | Reference management in Zotero | Gave step-by-step instructions for entering the sources and inserting citations | Entered all 20 sources in Zotero with access dates; inserted the citations and the reference list with Zotero | Reference list compared with the sources in Zotero |