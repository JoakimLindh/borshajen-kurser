name: Hämta kurser

on:
  schedule:
    # Tider i UTC. Svensk vintertid = UTC+1, så 09:21 UTC = 10.21 svensk tid.
    # Två hämtningar före varje körning (10.43, 15.43, 20.43), måndag–fredag.
    # OBS: från 28 mars 2027 (sommartid) måste timmarna minskas med 1.
    - cron: "21,33 9,14,19 * * 1-5"
  workflow_dispatch: {}

permissions:
  contents: write

concurrency:
  group: kurser
  cancel-in-progress: false

jobs:
  hamta:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v4

      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Hämta kurser från Yahoo
        run: python hamta_kurser.py

      - name: Spara i repot
        run: |
          git config user.name "borshajen-bot"
          git config user.email "borshajen-bot@users.noreply.github.com"
          git add data/kurser.json
          git commit -m "Kurser $(date -u +%Y-%m-%dT%H:%MZ)" || echo "Inget nytt att spara"
          git pull --rebase
          git push
