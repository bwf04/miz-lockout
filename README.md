# neckbot

A Reddit bot that follows u/heanbangerfacerip2's daily drawings of Jacob Misiorowski
(whose neck gets longer every day). When a new drawing goes up, the bot builds a GIF of
**every drawing so far, Day 1 through today**, and posts it as a comment on that day's post.

## How it works

1. Reads the user's post history from Reddit, oldest first, keeps only the posts in
   **r/baseball**, and takes the image from each one (direct image links, galleries (first image) and Reddit previews of other links).
2. For each post from the last 36 hours that the bot hasn't already commented on, it builds
   a GIF from that drawing and all earlier ones. All frames share one canvas and one scale,
   and each drawing sits on the bottom edge, so the neck grows upward. Each frame is
   labelled "Day N" and the GIF lingers on today's drawing. Frames shrink if the GIF would
   exceed ~19 MB.
3. Uploads the GIF to Imgur (Reddit's API can't attach media to comments) and replies with
   a link.

The bot keeps no state of its own: it learns which posts it has already handled from its
own comment history, so it is safe to run on a schedule.

## Setup

1. **Bot account.** Create a Reddit account for the bot, then at
   <https://www.reddit.com/prefs/apps> create an app of type **script**. Note the client id
   (under the app name) and secret.
2. **Imgur.** Register an app at <https://api.imgur.com/oauth2/addclient> ("anonymous
   usage without user authorization") and note the client id.
3. **Configure** these environment variables (or, for GitHub Actions, repository secrets):

   | Variable | Required | Meaning |
   |---|---|---|
   | `REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET` | yes | the script app |
   | `REDDIT_USERNAME`, `REDDIT_PASSWORD` | yes | the bot account |
   | `IMGUR_CLIENT_ID` | yes (not for `--dry-run`) | GIF hosting |
   | `NECKBOT_TARGET_USER` | no | defaults to `heanbangerfacerip2` |
   | `NECKBOT_SUBREDDIT` | no | only count posts in this subreddit; defaults to `baseball` |
   | `NECKBOT_TITLE_REGEX` | no | only count posts whose title matches, e.g. `neck|misiorowski` |
   | `NECKBOT_MAX_POST_AGE_HOURS` | no | default 36 |
   | `NECKBOT_MAX_SIDE` | no | longest GIF side in px, default 720 |

   Only posts in r/baseball count. If the user also posts other images there, set
   `NECKBOT_TITLE_REGEX` so stray posts don't become frames (and so Day numbers are right).

## Running

```sh
pip install -r requirements.txt
python -m neckbot --dry-run     # writes GIFs to ./out, posts nothing
python -m neckbot               # one pass (for cron)
python -m neckbot --loop 30     # keep running, checking every 30 minutes
```

**GitHub Actions:** `.github/workflows/neckbot.yml` runs the bot hourly. Add the secrets
above under *Settings → Secrets and variables → Actions* (and `NECKBOT_TITLE_REGEX` as a
*variable* if needed). Use *Run workflow* with "dry run" ticked
to preview the GIF as a downloadable artifact first.

## Etiquette

Check the subreddit's rules on bots before turning it on, and consider asking
u/heanbangerfacerip2 and the moderators first. Many subreddits remove bot comments or ban
bots that weren't approved.

## Tests

```sh
pip install pytest && python -m pytest
```
