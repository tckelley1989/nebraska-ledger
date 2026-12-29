# School spending over time, in each district's situation: methods

Written December 29, 2026, before any result of this analysis was computed. Every choice below is fixed. A
change after results are seen goes in the change log at the end, with its date and reason, and the original
choice is still reported as a sensitivity check. The site's Methods page carries this note with release one.

Public data only. Nothing here comes from the author's work at the Nebraska Department of Education.

## Question

How did each Nebraska school system's operating spending change from 2014-15 to 2024-25, and why, judged
against systems in the same situation? Release two then asks whether money a system did not choose, federal
pandemic relief (ESSER), showed up in graduation and ACT results. Release one reports no results measures.

## Systems

- **Unit.** The school system as it reports its Annual Financial Report (AFR), followed by today's NDE
  county-district code.
- **Reorganizations.** Districts that dissolved or merged are joined to the system that received them, using
  NDE's Cumulative Listing of District Dissolutions and its District Unification List. Before the change, the
  predecessors' spending and students are summed, so each line covers the same territory in every year. Where
  a unified system later split (South Central Nebraska Unified 5 into Sandy Creek and Lawrence-Nelson in
  2024-25), the parts are combined for every year and shown as one line.
- **Left out.** State-operated schools, ESUs and other non-system agencies in the AFR files.

## Students

Fall membership, kindergarten to grade 12, from the Nebraska Education Profile. It is the divisor for every
per-student figure. Option students count where they attend.

## Spending

- **Operating spending.** General Fund expense lines that make up NDE's Total Adjusted Current Expense as NDE
  defines it for 2024-25 (`config/afr_spending.yaml`, `pipeline/afr_spending.py`), applied to every year.
  Capital outlay, debt, tuition paid to other districts and transportation bought from them are left out.
  Federal programs, including ESSER, sit outside it.
- **Years.** Line detail on the current account numbering starts in 2018-19, so categories, pay and staffing
  cover 2018-19 to 2024-25. For 2014-15 to 2017-18 only the total is shown, as NDE published it (account
  01-2-20200-000, NDE's definition in those years), drawn as a separate segment.
- **Categories.** As in `config/afr_spending.yaml`. Special education is matched first.
- **Need programs.** Special education, limited English proficiency (function 01150) and poverty programs
  (function 01160). Regular spending is operating spending less need programs.
- **Dollars.** 2024-25 dollars by the Midwest CPI-U averaged over the school fiscal year (September to
  August, as NDE's AFR uses), the site's existing deflator. Every chart also has the Employment Cost Index
  for total compensation of state and local government workers in elementary and secondary schools (BLS
  series CIU3016110000000I), averaged over the September, December, March and June quarters of the school
  year, as a second line.

## Why spending changed: the decompositions

1. **Enrollment.** The log change in spending per student equals the log change in total spending minus the
   log change in students. Each part's share of the log change apportions the dollar change. Both parts are
   reported for every system.
2. **Teachers.** Teacher salaries per student = average teacher salary x teachers per student, using
   instruction-function salary lines (objects 1x1) and teacher FTE from the Education Profile. Teacher
   benefits per student are reported beside it. The gap between the AFR teacher salary lines and salary x FTE
   is printed as a remainder, not hidden.
3. **Mix.** Each category's share of operating spending, and its dollars per student, by year.

Every part must add to its total within $1 per student, or the build fails.

## Peers

- **Rule.** Each system's 15 nearest systems by Euclidean distance on standardized values for fall 2019:
  log fall membership, log students per square mile of land (TIGER unified school district land area),
  Census SAIPE poverty rate for children 5 to 17, English learner share, and county type (metro 2, micro 1,
  rural 0) of the county holding most of the system's students. Equal weights.
- **Fixed.** Peers are set once on 2019 values and never use spending or results. A system that did not exist
  in 2019 uses its predecessors combined.
- **Shown.** Each system's peer list and how close each peer is. Omaha and Lincoln get their 15 nearest like
  every other system, with the distance shown.

## Release two, fixed now

- **Money.** ESSER I, II and III allocations to each system from NDE, per fall 2019 student. Allocations, not
  spending, because spending timing and use were the system's own choices.
- **Results.** Four-year graduation rate and average ACT composite (grade 11). Change = average of the
  classes or school years 2022-23 and 2023-24 minus the average of 2017-18 and 2018-19.
- **Comparison.** For each system, its change minus its peers' average change, set against its allocation
  minus its peers' average allocation. Least squares weighted by the pre-period graduates or ACT test takers.
  Standard errors by bootstrap over systems (2,000 draws).
- **Placebo.** The same model on the pre-period change (2014-15 and 2015-16 to 2017-18 and 2018-19), where the
  coefficient should be zero.
- **Go or no-go.** Release two runs only if both hold: (a) the standard deviation of allocation per student
  relative to peers is at least $500, and (b) the smallest detectable effect at 80% power and 5% two-sided,
  2.8 times the placebo's standard error, is at most 2 graduation points per $1,000 per student. If either
  fails, release two reports the check and stops.
- **Sensitivity checks.** Unweighted; without Omaha and Lincoln; 10 and 25 peers; systems over 100 students
  only; the school compensation deflator for the dollars.
- **Results measures shown per system.** Three-year averages with a 90% interval from the binomial (graduation)
  or the reported student count (ACT). No combined spending-and-results label, and no ranked list.

## Change log

- December 29, 2026, before any result: the school year for both deflators is September to August, matching
  NDE's school fiscal year and the site's existing deflator (the first draft said July to June).
- December 29, 2026, before any result: NDE withholds the English learner share for 171 of 245 systems in fall
  2019 because their counts are small. For peer matching a withheld share is read as 0. The count behind it is
  below NDE's reporting threshold, so the true share is small in every case.
