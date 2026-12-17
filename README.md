# orbitall
Simple free aggregator of public space launch data.

## How the page stays up to date
- `scripts/build.py` fetches upcoming launches from [The Space Devs Launch Library 2](https://thespacedevs.com/llapi)
  and writes them straight into `index.html` (between the `BUILD:` comments), plus `launches.json` and `sitemap.xml`.
- `.github/workflows/update-launches.yml` runs it every 3 hours and commits the result.
  To update right away: **Actions → Update launches → Run workflow**.
- Because the launches are in the HTML itself, search engines can read them, and visitors never hit the API's rate limit.

Edit the page design in `index.html` as usual, but leave the `<!-- BUILD:... -->` comments in place.
Test locally with `python scripts/build.py` (no packages needed).
