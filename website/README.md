# FinValue website

Live site: https://devp8-commits.github.io/GROUP-ISP-18-19-/

This is a single-page website for FinValue, an AI co-pilot that helps Registered Valuers work out share exchange ratios for Indian mergers. It is a student prototype and is not financial advice.

## The process (9 steps)

1. **Sign in.** Work email and password (Supabase Auth), with a forgot-password link.
2. **KYC.** PAN, IBBI registration number and mobile OTP. Nothing else opens until KYC is verified. The PAN is stored only masked and hashed.
3. **Find the case.** Search by case, account or registration number.
4. **Case file.** Every required document must be attached, or the run stays locked.
5. **Checks and values.** Six consistency checks and value per share by five methods (MP, CCM, DCF, ECV, NAV).
6. **Approve weights (Gate 1).** Weights are suggested from the 20 most similar real merger valuations, with reasons. The valuer approves.
7. **Ratio and fairness.** The ratio is stated as 1000 : N, with a sensitivity range and an AI fairness review.
8. **Details and sign-off (Gate 2).** The valuer signs and the run locks.
9. **Report.** A registered-valuer-format PDF with full workings and annexures.

The Overview, How it works, Trust and Team pages are public.

## Files

- `index.html`: the whole site (three.js, supabase-js, jsPDF and qrcodejs are loaded from CDNs).
- `cases/`: 20 real published Indian merger valuations, one CSV each.
- `finvalue_template.csv`: the template for uploading a new case.

## Deploying

The live site is served by GitHub Pages from the `gh-pages` branch. To publish changes, copy these files to the root of `gh-pages` and push.

The Supabase anon key in `CONFIG` is public by design. Never put the `service_role` key in this file.
