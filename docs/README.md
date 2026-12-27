# Badminton Tournament Planner

## Overview
The Badminton Tournament Planner is a Django-based web application designed to help users manage badminton tournaments. It includes features for managing players, teams, tournaments, and matches. The application is localized in Danish and English and provides an admin interface for advanced management tasks.

---

## Features
- **Player and Team Management**: Manage players, categories and pairs, including player import from Excel.
- **Tournament Setup**: Configure tournament days and divisions for singles, doubles, mixed or free doubles.
- **Match Scheduling**: Generate group, group-and-playoff, placement-group or single-elimination programmes; generate or manually edit a time schedule and lock it.
- **Tournament Day**: Track arrivals, start or postpone matches, record results and walkovers, and view standings, brackets and medals.
- **Public Views**: Spectators can view tournaments, schedules and live matches; optional score-sheet QR codes let players report results.
- **Printouts and Backups**: Print programmes, schedules, score sheets, wallcharts and court signs, and export or import tournament JSON backups.
- **Admin Interface**: A powerful admin panel for managing all aspects of the application.
- **Localization**: Support for Danish and English languages.
- **Responsive Design**: Works seamlessly on desktop and mobile devices.

---

## URL Structure
| URL | Description |
|-----|-------------|
| `/` | Public landing page for selecting a club and tournament |
| `/dashboard/` | Signed-in user's dashboard |
| `/public/tournament/<id>/` | Public tournament overview |
| `/public/tournament/<id>/spilleplan/` | Public time schedule |
| `/public/tournament/<id>/live/` | Public live display |
| `/r/<uuid>/` | Match self-report page when enabled |
| `/tournaments/` | Signed-in user's tournaments |
| `/tournaments/<id>/` | Tournament detail with divisions and match schedule |
| `/tournaments/division/<id>/generate/` | Generate match schedule for a division (POST) |
| `/tournaments/<id>/schedule/` | Time schedule and schedule controls |
| `/tournaments/<id>/run/` | Tournament-day workspace |
| `/tournaments/match/<id>/result/` | Record result for a match |
| `/players/` | Signed-in user's players |
| `/players/add/` | Add a new player |
| `/players/teams/` | List of all teams |
| `/admin/` | Django admin panel by default; configurable with `ADMIN_URL` |

---

## Project Structure
- `players/`: Models, views, forms, and templates for managing players and teams.
- `tournaments/`: Models, views, forms, templates, and scheduler for managing tournaments, divisions, and matches.
  - `scheduler.py`: Match programme generation and progression.
  - `schedule_planner.py`: Time and court scheduling.
  - `public_views.py`: Public tournament views and optional result reporting.
- `matches/`: A separate simple player-versus-player match model; tournament matches are managed in `tournaments/`.
- `tournament_planner/`: Main project folder with settings and URL configurations.
- `tournament_planner/templates/`: Project-level templates (homepage).
- `docs/`: Documentation files.

---

## How to Run the Application
See the `HOW_TO_RUN.md` file for detailed instructions on setting up and running the application.

## Additional Documentation
- `SYSTEM_PRESENTATION.md`: Planner-focused workflow guide.
- `afvikling-brugervejledning.md`: Tournament-day guide (English).
- `index.html`: GitHub Pages entry point with English/Danish language switch (`?lang=en` / `?lang=da`).
- `route_classification.md`: Reviewed classification of every route (admin-critical / public-read / static-media / heavy-compute), the required input before nginx traffic shaping.
