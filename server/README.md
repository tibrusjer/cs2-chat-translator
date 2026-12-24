# Receiving phrases from users automatically

Lets the app send unknown phrases by itself after each session, for users who switch that on. Without it, users can still send their list as a GitHub issue.

It runs at the address in `cs2trans/share_url.txt`. After changing `worker.js`, run `npx wrangler deploy` in this folder.

## Setting up your own

Needs a free Cloudflare account and Node.js. The address contains the account's `workers.dev` name, which is your own name unless you change it first. Run these in this folder:

1. `npx wrangler login --scopes account:read user:read workers:write workers_scripts:write d1:write`
2. `npx wrangler d1 create cs2-phrases`, then paste the `database_id` it prints into `wrangler.toml`
3. `npx wrangler d1 execute cs2-phrases --remote --file schema.sql`
4. `npx wrangler secret put ADMIN_TOKEN` and type a long random password of your own. Never put it in the app or in a file you share.
5. `npx wrangler deploy`
6. Put the address it prints (`https://….workers.dev`) in `cs2trans/share_url.txt`. The option now shows in the app.

## Chat for training

Users who switch on "Send chat and voice transcripts to train the model" send to `/samples`, which has a table of its own. If your server is older than that, run steps 3 and 5 again: the schema only adds what is missing.
`tools\phrases.py samples` fetches all of it into `trainer/data/samples.jsonl`. It is used for training a translation model and nothing else, as users were told. Never publish it.

## Adding what comes in

    .venv\Scripts\python tools\phrases.py get      makes phrases_review.csv, most seen first
    (fill in the column your_translation, in English; "-" means ignore)
    .venv\Scripts\python tools\phrases.py apply    adds them to the slang lists and runs the checks

Both ask for the admin password, or read it from the environment variable `CS2_ADMIN_TOKEN`. Anyone can send reports, so treat
them as suggestions and read every line before filling it in.
