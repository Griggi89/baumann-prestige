# Baumann Prestige || Market Watch

The Market Watch page shown at www.baumannproperty.com.au/prestige.

## How it fits together

- The Webflow page "Prestige" holds one line of code: a script tag for `https://griggi89.github.io/baumann-prestige/loader.js`.
- `docs/` is what that address serves (GitHub Pages). `loader.js` reads `build.json` and pulls in the matching `market-watch.js`, which draws the whole page and carries the day's figures. `docs/img/` holds the logo and the hero photos.
- `build/` turns the luxury monitor's listings into that script: `daily.py <listings feed>` runs every step and stops without publishing if the feed looks incomplete.
- `.github/workflows/daily.yml` runs the build each morning (7:17am, 9:17am and 1:17pm Sydney time in summer) from the sheet's published "Website feed" tab, whose address is kept as the repository secret `FEED_URL`. It saves new figures to this repository and publishes `docs/`. It also publishes straight away whenever a change to `docs/` is pushed.

## Changing the page

To change wording or layout, edit `build/build5.py` (the page) or `build/standalone.py` (the differences between the design draft and the live page), then either run the workflow by hand (Actions, "Market Watch daily build", "Run workflow") or run `python3 build/daily.py <feed>` and commit `docs/market-watch.js` with `docs/build.json`.

One market can be preset per address: add `?market=gold-coast`, `?market=byron-bay` or `?market=northern-rivers` to the page address, or put `data-market="gold-coast"` on the script tag.

## If the figures stop updating

Open the Actions tab. A failed run says why in the step "Build the page from the sheet feed", in a line starting `STOPPED:`. The page keeps showing the last good build until a run succeeds.

## Credits

Hero photos are Creative Commons licensed and credited on the page. Suburb boundaries: Administrative Boundaries (c) Geoscape Australia, CC BY 4.0. Byron Shire outline and coastline (c) OpenStreetMap contributors.
