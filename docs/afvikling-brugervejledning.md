# User Guide: Tournament-Day Page

The tournament-day page is the main workspace during the event itself. It gives you a complete overview of all matches, active matches, and the next matches that should be started.

---

## Page Layout

The page is divided into two columns:

- **Left column** — all divisions and their matches
- **Right column (sidebar)** — matches currently in progress, the next matches to start, and shortcuts

At the top, court indicators show occupied courts and a **progress bar** shows
completed matches. Multi-day tournaments also have day navigation links.

---

## Progress Bar

```
24 / 60 matches completed
████████░░░░░░░░░░░░░░░
```

- The **green area** grows as matches are completed
- When all matches are done, the page shows: **✓ All matches completed**

---

## Search

At the top of the left column there is a search field. You can search by:

- **Match number** — for example `#42`
- **Player name or team name** — for example `Hansen`

Matching matches are highlighted with a yellow background across all divisions.

---

## Divisions (left column)

Each division can be expanded or collapsed by clicking its header. The header shows:

| Element | Meaning |
|---|---|
| Division name | Name of the event, for example "Mixed Double A" |
| Discipline | Singles, doubles, and so on |
| 🔵 **X in progress** | Number of matches that have started but are not yet finished |
| 🟡 **X waiting** | Number of matches that still need to be started |
| 🟢 **X finished** | Number of completed matches |
| ✓ **Finished** | All matches in the division have been completed |

### Tabs inside a division

When a division is expanded, the available tabs depend on its format:

#### Matches
Shows all waiting and in-progress matches in the division.

For each match the page shows:
- **#number** and scheduled time
- **Players/teams** with optional seeding and status icons
- **Buttons** to start the match or record the result

Player dots indicate arrival and playing/resting status. If arrival registration
is enabled, click a player's name to mark arrival or undo it. A busy indicator or
rest timer appears when a player is playing or resting.

Completed matches are collapsed under **"Completed matches (X)"** and can be expanded when needed. Results can be corrected there.

#### Standings
Shows the current standings for group, playoff or placement divisions.

Columns include Played (P), Won (W), Lost (L) and Points (Pts). Set-based
scoring also shows Sets and Score; timed scoring shows draws, points won and
lost, and the difference.

A green arrow ↑ shows which teams advance to the playoff stage.

#### Bracket / Playoff
Shows the bracket view for divisions with elimination matches.

---

## Sidebar (right column)

### ⚡ Matches in Progress
Shown only when there are active matches. For each running match you can directly:
- Click **Result** to record the outcome
- Click **WO** to record a walkover
- Click **Postpone** to return the match to pending

### 🏸 Next Matches
Shows up to five pending matches with known participants, scheduled matches first
followed by ready bracket matches without a time. Matches involving players
currently playing are excluded, but a resting player may still appear. Click
**▶ Start** and choose a free court; the start checks must pass.

---

## Typical Workflow on Tournament Day

1. **Open the tournament-day page** and keep it open in the browser all day
2. **Check sidebar → Next matches** to see who should go on court
3. Click **▶ Start** for the relevant match
4. When the match ends, go to **⚡ In progress** and click **Result**
5. Record the result. If enabled for the tournament, players can instead scan the QR code on the score sheet and submit it; only the organiser can correct a submitted result.

---

## Big Screen

Open **Big screen** for a hall display of upcoming matches, matches in progress
and recent results. The big-screen view refreshes automatically.

---

## Tips

- Reload the tournament-day page to pick up changes made elsewhere (F5 / Cmd+R).
- Use the **search field** to quickly find a specific match number or player name when someone asks when they are playing.
- The page does not remember which divisions were expanded after a reload, so expand the active divisions again at the start of the day.
