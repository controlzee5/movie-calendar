# Movie Calendar (free GitHub version)
Static page on GitHub Pages + a daily GitHub Action (scripts/update.py -> cal.py, addfilm.py) that adds Letterboxd diary watches.
Data: months/YYYY-MM.json (layout), films.json, posters/, cal/ (blankcalendarpages vertical1 backgrounds), requests.json.
The page saves edits by committing through the GitHub API with a fine-grained token (Contents read/write on this repo) kept in the phone's localStorage.
Mechanical rules only (no new-release detection, grouping, or prep placement): mark planned posters in the page.
