# FasalRakshak

A local, single-user agricultural decision-support application for a B.Tech minor project. Create a farm, compare crops, open a cycle, record field conditions, review rain alerts and estimate returns.

**On this PC** double-click start.bat, leave the console open and use the URL it prints. Check the database label in the sidebar. See [Supabase and offline mode](docs/SUPABASE.md). Stop with Ctrl+C. For a fresh installation read [Setup](docs/SETUP.md) first. Raw files, the private administrator key, learned model and local records stay outside Git.

- [Five and ten minute demonstrations](docs/DEMO.md)
- [Model evidence](docs/ML_MODELS.md) and [dataset audit](docs/DATASETS.md)
- [Requirements and verification](docs/REQUIREMENTS_TRACEABILITY.md)
- [Viva guide](docs/VIVA.md) and [current status](docs/STATUS.md)

Only crop ranking uses ML. The rice calendar is indicative. Weather flags use reference rules. Yield and price are scenario inputs. Local expert review is needed before agricultural use. Do not expose the server publicly.

See [the interface guide](docs/DESIGN_SYSTEM.md) for navigation, responsive layouts, charts and accessibility controls.
The Liquid Glass edition uses a locally bundled agricultural landscape. Refresh any previously open browser tab after rebuilding.

In **Farms**, choose **Use my location** at the farm or enter coordinates. Select **Automatically update weather and air quality** and **Save farm**. Monitor has **Refresh now** and **Enter manually**. See [Location, weather and optional station keys](docs/CONDITIONS.md).
