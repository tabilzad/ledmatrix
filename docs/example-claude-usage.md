# Example data page: Claude plan usage

The `claude` mode is an example of what else the display can show: a page fed by a web API. It
shows the 5-hour session and weekly usage limits of a Claude subscription as big percentages, bars
and reset countdowns, green / amber / red.

![usage page](images/claude.png)

It's optional: nothing else depends on it, and until it's set up `ledmatrix claude` just says
**login needed**. It only works with **credentials you provide**: this project doesn't include
any.

## What it needs

- A Claude account on a plan with usage limits.
- An OAuth client ID that can sign in to that account with the read-only `user:profile` scope.
  You supply it at login; it's saved with the token on the Pi and never in the repo.

## Log in

On the Pi, once:

```bash
ssh ledmatrix "~/ledmatrix/scripts/claude-login.sh begin --client-id 'YOUR_CLIENT_ID'"   # prints a URL: open it, log in, copy the code
ssh ledmatrix "~/ledmatrix/scripts/claude-login.sh finish 'CODE'"                       # saves the token, prints your usage
ssh ledmatrix '~/ledmatrix/scripts/claude-login.sh status'                              # check later
ssh ledmatrix ledmatrix claude                                                          # show the page
```

The access token, refresh token and client ID are stored in
`/var/lib/ledmatrix/claude_token.json` (mode 600, owned by the service's user). The token refreshes
itself; log in again if the page goes back to **login needed**.

## Safeguards

- **Read only.** The login refuses a token granted any scope beyond `user:profile`. Before saving
  it, it also checks that the token can't run models: a one-token request has to be refused.
- **Gentle polling.** Usage is fetched at most every 5 minutes: bursts against this endpoint have
  reportedly caused ~24 h rate limits. An error from the API waits a full interval; connection
  errors, which never reach it, retry sooner. Nothing is fetched until a login is saved, only once
  the Pi is online and its clock is set, and after a refused login not again until you log in.

## Caveats

This is **unofficial** and not affiliated with or endorsed by Anthropic. It reads an undocumented
endpoint (`GET https://api.anthropic.com/api/oauth/usage`) that may change or stop working at any
time. Make sure your use complies with the terms of your account.

## Settings

In `config/dashboard.yaml`:

| Key | Default | |
|---|---|---|
| `claude.poll_seconds` | 300 | Fetch interval. Values under 300 are raised to 300 |
| `claude.stale_after_seconds` | 900 | Dim the numbers when the last good fetch is older |
| `claude.thresholds.warn` / `critical` | 50 / 80 | Percent where green turns amber, and amber red |

## Troubleshooting

| Page shows | Check |
|---|---|
| **login needed** | Log in as above. After a successful login it switches within a minute |
| an error and **retrying...** | Usually the network: the page needs Wi-Fi, internet and a set clock. `claude-login.sh status` shows the API's answer |
| **rate limited** | Wait: it retries on its own, after the time the API asks for (at least 5 minutes) |

## Making your own data page

The example shows the pattern for any other source (weather, a build status, a home sensor):

- **Fetch** (`dashboard/claude_usage.py`): standard library only, with a timeout and clear
  exception types for "log in again", "rate limited" and "network".
- **Schedule** (`Poller` in `dashboard/__main__.py`): runs in the main loop at a safe interval,
  backs off on errors, and keeps the last good data.
- **Draw** (`dashboard/claude_page.py`): renders a PIL image from that state. The main loop only
  pushes a frame when it changes, so a static page costs almost nothing.

Then add the mode to `MODES` in `dashboard/control.py` and to `scripts/ledmatrix`, and pick its
frame in the main loop in `dashboard/__main__.py`. See
[development](development.md) for the emulator and tests.
