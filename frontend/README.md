# FinValue front end

React + TypeScript + Vite frontend for the FinValue share-exchange-ratio workflow.

## Supabase setup

The app uses Supabase Auth for password sign-in and keeps the user access/refresh tokens in browser storage. The publishable key is safe for browser use; never put a Supabase service-role or secret key in a Vite variable.

Create a local `.env` file from `.env.example`:

```sh
VITE_SUPABASE_URL=https://YOUR_PROJECT_REF.supabase.co
VITE_SUPABASE_PUBLISHABLE_KEY=YOUR_SUPABASE_PUBLISHABLE_KEY
```

Set the same two variables in the Vercel project's Environment Variables for Preview and Production, then redeploy. Supabase Auth must have Email provider enabled and the deployed site's URL added to the allowed redirect/site URL settings if email confirmation or recovery redirects are used.

The sign-in screen now authenticates against Supabase Auth. A valid Supabase Auth user must already exist; create/invite users using Supabase Authentication or add a sign-up flow before onboarding public users. KYC fields are still held in this browser prototype and are not submitted to a verified KYC provider.

## Valuation backend status

The Supabase Edge Function `swap-ratio-valuation` is deployed with JWT verification enabled. `src/services/supabase.ts` provides an authenticated POST helper for it. The current case workflow still starts the existing sample/local valuation: uploaded files are recorded by filename only and their contents are not parsed. The Edge Function expects detailed company financial inputs, peer multiples and method weights; the present frontend sample model only contains per-share method outputs, so it must not send guessed or fabricated inputs. Complete workbook/CSV parsing and mapping before switching the case workflow to the Edge Function.

## Run it

```sh
npm install
npm run dev
npm test
npm run build
```

## Existing workflow

1. Sign in and KYC
2. Find or create a case
3. Attach company workbooks, share-price CSVs and peer multiples
4. Review checks and values
5. Approve weights
6. Review exchange ratio and fairness checks
7. Complete report details and sign off
8. Review / print the report

The frontend uses hash routing for static hosting. The valuation workflow currently uses sample data and local browser storage until uploaded financial files are parsed and sent to the backend.
