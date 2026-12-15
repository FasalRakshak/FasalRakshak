# FasalRakshak dataset credits and reuse

These notices cover four data files and the rainfall summary. Each CSV in [data/raw](data/raw) is unchanged from the cited Kaggle version. We compared the SHA-256 digests of the downloaded CSVs, local files and [inventory](reports/inventory.json) on 16 December 2026. A checksum verifies the file version. It cannot establish rights to its underlying sources.

## Crop recommendation

- [Crop_recommendation.csv](data/raw/Crop_recommendation.csv) · Atharva Ingle (2020), [Crop Recommendation Dataset](https://www.kaggle.com/datasets/atharvaingle/crop-recommendation-dataset/versions/1), Kaggle, version 1, 19 December 2020.
- Distributed under the [Apache License 2.0](licenses/Apache-2.0.txt) listed by the publisher. Retain the license and applicable notices, and identify any modifications. The original archive contained only the CSV.
- The author describes augmentation of Indian rainfall, climate and fertilizer datasets without identifying individual releases. We rely on the publisher's license for this file. We could not independently trace the underlying inputs. This is the training and evaluation input for the crop ranking model.

## Historical crop yield and weather

- [Custom_Crops_yield_Historical_Dataset.csv](data/raw/Custom_Crops_yield_Historical_Dataset.csv) · Developer (zoya77, 2025), [Indian Historical Crop Yield and Weather Data](https://www.kaggle.com/datasets/zoya77/indian-historical-crop-yield-and-weather-data/versions/1), Kaggle, version 1, 17 May 2025.
- The uploader lists [CC0 1.0](licenses/CC0-1.0.txt) for their contribution. This dedication can cover only rights the uploader holds. The data card credits ICRISAT for crop statistics and the India Meteorological Department for weather data from the [Open Government Data Platform India](https://www.data.gov.in/). It does not identify specific source releases or the individual weather resource URLs.
- Crop data credit © 2024 International Crops Research Institute for the Semi-Arid Tropics (ICRISAT). See [ICRISAT copyright statement](https://www.icrisat.org/public/privacy-policy) and the [district database project with Tata-Cornell Institute](https://tci.cornell.edu/data/). This educational project follows ICRISAT's general terms for its materials. Preserve attribution and the same non-commercial educational, research or personal-use conditions on further distribution and adaptations. Obtain authorization from ICRISAT's Legal-IP office for commercial or other out-of-scope uses. Third-party rights remain with their holders.
- For applicable open government weather data, credit India Meteorological Department, Government of India, via the Open Government Data Platform India under the [Government Open Data License – India](https://smartcities.data.gov.in/government-open-data-license-india). The exact IMD input and DLD release cannot be independently confirmed. Treat this combined file as non-commercial educational material. Assess calculates historical district medians from this file. See [coverage and limitations](docs/DATASETS.md).

## Rainfall and district lookup

Rajanand Ilangovan (2017), [Rainfall in India](https://www.kaggle.com/datasets/rajanand/rainfall-in-india/versions/2), Kaggle, version 2, 5 August 2017. Both CSVs are distributed under [Creative Commons Attribution-ShareAlike 4.0 International](licenses/CC-BY-SA-4.0.txt). Credit the creator and upstream source, retain the license, identify changes and distribute adaptations under the same license. The dates below describe data coverage. The release date above is the Kaggle edition.

- [district wise rainfall normal.csv](data/raw/district%20wise%20rainfall%20normal.csv) · India Meteorological Department, Government of India. *District Rainfall Normal (in mm) Monthly, Seasonal and Annual, 1951–2000*. [Open Government Data Platform India, rainfall collection](https://data.gov.in/dataset-group-name/rainfall). Published under the [Government Open Data License – India](https://smartcities.data.gov.in/government-open-data-license-india).
- [rainfall in india 1901-2015.csv](data/raw/rainfall%20in%20india%201901-2015.csv) · India Meteorological Department, Government of India. *Rainfall in India, 36 meteorological subdivisions, 1901–2015*. [Open Government Data Platform India, Rainfall in India](https://data.gov.in/catalog/rainfall-india). Published under the [Government Open Data License – India](https://smartcities.data.gov.in/government-open-data-license-india).
- FasalRakshak's [annual summary](deploy/rainfall.json) selects subdivision, year and annual rainfall, groups and sorts observations, and retains missing annual values as null. We distribute this adaptation under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) with the same credits.

The location helper uses [GeoNames](https://www.geonames.org/) via [reverse-geocode](https://pypi.org/project/reverse-geocode/) under the [GeoNames data terms](https://www.geonames.org/export/). It suggests names using nearby populated places and the historic IMD list. District boundaries may have changed.

No provider endorses this project. Data are supplied without warranty. These notices do not license user farm records, accounts or application code.
