# Farm location, weather and air quality

## Set up once per farm

1. Open **Farms** or **Location & updates** in the Field conditions panel.
2. If you are at the farm, click **Use my location** and allow the browser prompt. This requests one position. Check the estimated accuracy and coordinates. When away from the field, use **Enter coordinates** instead. For a public classroom demo, the example Pune coordinates are 18.52, 73.86.
3. Confirm the state and district. The local [GeoNames](https://www.geonames.org/) lookup via [reverse-geocode](https://pypi.org/project/reverse-geocode/) can suggest an Indian town within 30 km. On Windows and Render, it checks the county and then the town against the IMD district list for that state. Only blank fields are filled. A division can contain several districts and cannot be used on its own. The historical list cannot verify current boundaries. If there is no match, enter the district manually. See [data credits](../DATASET_LICENSES.md). Edit any field before saving.
4. Select **Automatically update weather and air quality**, then **Save farm**. Existing farms default to off. The preference and coordinates are in the farm profile in the selected SQLite or Supabase workspace. Uncheck it and save to stop. Clearing both coordinates also requires switching updates off. Previously saved readings remain in the history.
5. Look in **Overview → Field conditions** or **Monitor**. The visible tab checks on opening the farm, about every 15 minutes and on reconnection. Switching to a hidden tab pauses scheduled checks. Returning to a visible tab catches up when due. Closing the app stops the timer. Only the newest selected cycle receives automatic weather records. Before the first cycle, the weather is a preview.

## Check or correct a reading

- **Refresh now** makes a one-time request with saved coordinates even if automatic updates are off. A successful weather refresh supersedes a manual reading. History is retained. If online access is disabled in Administration, requests are blocked for every farm.
- **Monitor → Enter manually** accepts temperature, relative humidity, rain over the past 24 hours and optional wind. Click **Save weather**. Automatic updates respect this reading for the rest of the IST calendar day. Air quality refreshes independently. If a request fails, check the saved timestamp and enter a correction if necessary.
- **Plan** can copy today’s temperature and humidity on request. Use these only if representative. Enter appropriate rainfall for the benchmark separately. The current interval rain and daily forecast totals measure different periods. Only daily totals or the manual 24-hour amount enter the existing heavy rain check. Air quality is informational. It does not modify rankings or alerts.
- Location permission works on the local app address or HTTPS in supported browsers. If the request fails, check site permissions and Windows Location Services or enter the coordinates. The app never follows the device as it moves.

## Providers and private keys

[Open-Meteo weather](https://open-meteo.com/en/docs) and [CAMS air estimates via Open-Meteo](https://open-meteo.com/en/docs/air-quality-api) use saved coordinates. The college demonstration uses their [non-commercial service](https://open-meteo.com/en/terms). The model supplies US AQI, PM2.5 and PM10. Nearby stations may differ in time or location. Each result shows its own timestamp in IST. Readings over three hours old are rejected at fetch.

The following station sources are optional. Either can be used independently.

- **OpenAQ** receives rounded coordinates for a 25 km station search. [Register](https://explore.openaq.org/register), verify your email, then open [Settings → API Key](https://explore.openaq.org/account). See the [key guide](https://docs.openaq.org/using-the-api/api-key). The app checks up to two nearby fixed stations and reports PM2.5 in µg/m³ with source details.
- **[CPCB via data.gov.in](https://data.gov.in/catalog/real-time-air-quality-index)** receives the farm state and pollutant filter. Distance is checked locally. The displayed figure is the provider’s reported PM2.5 average. The API returns no explicit unit for this average. Avoid direct comparisons with the modeled US AQI or the OpenAQ concentration. Sign in and open [Dashboard](https://www.data.gov.in/dashboard) → [My Account](https://www.data.gov.in/user/myaccount) → **API Key → Generate Key**. If the portal requests a primary email, use [JanParichay](https://janparichay.meripehchaan.gov.in/v1/pehchaan/editprofile.html) → **Verification Details → Primary Email Id**. Verify by email OTP, sign out of data.gov.in and sign in again. Keep the OTP private.

Run **CONNECT_STATIONS.bat** after installation. Paste one or both provider keys in the masked fields and choose **Verify and save**. Leave an existing key blank to keep it. Refresh in Monitor. To replace an exposed key, regenerate it at the provider, verify the replacement here and update any other clients using that key. Never paste keys into chat or commit them.

Windows protects the local key file, data/stations.bin, for the current user with DPAPI. Each installation needs its own credentials. The backend can also read OPENAQ_API_KEY and DATAGOVIN_API_KEY from its process environment, which take precedence. No keys are embedded in the web client, farm records or distribution archive. Keep HTTP debug logging off because the government API uses a key in the query. Farm names and farmer names are never sent to these providers.

## Hosted forecast recovery

If the server cannot fetch a forecast, the app can request the same Open-Meteo forecast directly in the browser. The provider sees the browser's network address and saved farm coordinates. No application credentials are sent. The backend checks the coordinates, date, timestamp and forecast values before display or storage. A preview displays temperature and humidity before a crop cycle starts. Manual readings still take priority for automatic updates.
