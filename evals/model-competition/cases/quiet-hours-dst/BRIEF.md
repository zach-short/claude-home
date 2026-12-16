Two support messages came in this week about the Quiet Hours schedule engine in
this repository. Both users are on the current release.

> From a user in New York: "Since the clocks went back on November 1 my
> 'Wind down' block (every day, 21:00 to 23:00) starts at 20:00 and ends at
> 22:00. Also, my Sunday-only 'Late night' block (22:00 to 02:00) stops at
> midnight instead of 02:00. I think the settings file loses Sunday, because the
> app shows Sunday as the last day of the week."

> From a user in Adelaide: "The morning block was wrong for a day in October."

Find the causes and fix them in the engine. Thousands of people in many time
zones use these rules, so the fix must be right for all of them, not only for
these two users. The behavior described in README.md is the specification. Keep
the public functions and the command line output the same.
