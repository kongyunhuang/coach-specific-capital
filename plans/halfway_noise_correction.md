# Analysis plan, the share of the way corrected for the noise of the signatures

Written 2026-11-18 13:35, before the computation (as stated in the plan).
File last modified 2026-11-18 13:37:33. The plan and its script were written together and the plan was saved at 13:35:29, 26 seconds before the result (13:35:55), and at 13:37:33 only the header time was corrected, from 13:40 to 13:35.

**Why.** In the pooled share of the way λ = Σ(y − p)(a − p) ÷ Σ(a − p)², the sampling noise of the predecessor's signature p enters both the numerator and the denominator, and the noise of the signature a of the coach's previous team enters the denominator. If the two noises are similar, noise alone pulls λ toward 0.5, so "about half" may partly be produced by measurement. The first-match shift already has a ceiling computed from the noise of the signatures, and λ does not.

**What was already known.** λ = 0.47 (bootstrap 95 percent interval 0.36 to 0.55), and with other coaches' records the 1,854 reassignments have a mean of 0.29 and a maximum of 0.43. No noise-corrected λ had been computed.

**Estimate, fixed in advance.**

1. The sampling variance of each measure in each spell is the variance of its match values within the spell divided by the number of matches (as for E_b and E_t in the ceiling of the first-match shift).
2. For each appointment, V_p and V_a are the sums over the 33 measures of the sampling variances of the predecessor's signature and of the signature of the coach's previous team. The noise of the first ten matches y is independent of p and a and is not corrected.
3. The corrected share is λ_c = (Σ(y − p)(a − p) − ΣV_p) ÷ (Σ(a − p)² − ΣV_p − ΣV_a), pooled over the seven appointments, with a 95 percent interval from 10,000 bootstrap resamples of the appointments (seed 20261118).
4. The 1,854 reassignments are corrected in the same way (each reassigned a carries its own V_a), reporting the mean, the maximum and the share at or above the real value.

**Reading, written in advance.**

- If the interval of λ_c includes 0.5, the paper writes "still about half after removing the noise of the signatures" and reports λ_c with its interval.
- If the interval excludes 0.5, the paper rewrites its statements of "about half" and the share in the first rule accordingly, while the card's equal weights stay (they were fixed in advance, and the comparisons of error stand).
- The corrected mean and maximum of the reassignments are reported as they are, together with whether the gap between the real value and the reassignments remains.

**Reporting.** Where the plan proves impossible to carry out as written, the most conservative literal reading is followed, and every departure is listed in the result file.
