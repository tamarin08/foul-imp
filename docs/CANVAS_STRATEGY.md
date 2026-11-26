# Canvas integration strategy

The owner reports FIU disables third-party extensions. The implementation does not require an extension or change that restriction. The school URL is a blank setting by default, so the owner can enter their own Canvas base URL later. No request was made to their private Canvas account.

## Available now

1. If the institution exposes Canvas's built-in **Calendar → Calendar Feed**, enter that private HTTPS iCal feed in Foul Imp locally. An ordinary read-only request fetches calendar entries; optional automatic refresh runs every 15 minutes only while Foul Imp is open. A school URL alone is not a credential and cannot scan private assignments.
2. If the school allows downloading a calendar file instead, use **Import local .ics**. This is a manual refresh route and does not require API access or extensions.
3. Review discovered items in the inbox and explicitly adopt the relevant ones as local tasks. Existing completions, rewards, scheduled obligations and titles are never changed by a scan. Stable UIDs prevent duplicates. For now, edit an adopted task manually if a source due date changes.

The private feed is a credential. The app encrypts it using Windows current-user DPAPI, never stores it in the exported JSON profile, masks input, sends no analytics, logs no private URL, and refuses cross-origin redirects. Disconnect invalidates in-flight scan results. No browser cookies or passwords are extracted.

The [official Canvas guide](https://community.instructure.com/en/instructure/kb/articles/662804-how-do-i-view-the-calendar-ical-feed-to-import-and-subscribe-to-an-external-calendar) says a calendar feed contains events and assignments. It is not a full task database: [personal To Do items are excluded](https://community.instructure.com/en/kb/articles/662791-how-do-i-add-a-to-do-item-in-the-calendar); undated items are outside this dated-event importer; submission/completion state is not verified. The importer deliberately does not call an item completed just because it disappears from a feed. Read course pages as the authority for work not represented in the feed.

## Richer future route, only if school-permitted

Canvas's [assignment API](https://developerdocs.instructure.com/services/canvas/resources/assignments) can provide richer assignment information. Its [OAuth documentation](https://developerdocs.instructure.com/services/canvas/oauth2/file.oauth) describes personal-token and approved developer-key access. Verify what FIU permits before implementing a live connection: disabling browser extensions does not itself establish whether API tokens, calendar feeds or exports are allowed.

A future adapter would have a configurable HTTPS base URL, least-privilege/read-only requests, per-school capability detection, scoped course selection, same-origin pagination, bounded retries and rate limits, local credential protection, stable course/assignment IDs, and visible changes requiring review. Submission status and local task completion would remain distinct. No API client or OAuth login is claimed complete in this prototype.

If permitted feeds, exports and APIs are all unavailable, use manual or file-based task entry. Browser scraping, cookie extraction, unapproved extensions and login automation are not part of this strategy.
