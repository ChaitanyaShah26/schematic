# Notes for coding agents working on this repository

This file is for agents that **develop** schematic. Agents that **use** the skill read
`skills/schematic/SKILL.md` instead.

- Run `python3 -m unittest discover -s tests -v` and `python3 scripts/validate_skill.py` before you
  finish. Both must pass.
- After changing rendering, rebuild the gallery (command in CONTRIBUTING.md) and look at the PNGs.
- Keep the renderer dependency-free (standard library only). Keep files under 400 lines; split
  modules rather than growing them.
- Never add logo image files to the repository. Curate logos in `assets/logo-index.json` with
  `fetch_logos.py index-add`.
- Never weaken the lint to make an example pass; fix the layout or the example.
- Examples and docs describe fictional systems. Do not add real organisation names, hosts, secrets
  or personal data.
- Do not commit or push on the user's behalf unless asked.
