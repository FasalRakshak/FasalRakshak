# Project requirements

Farmers often consult separate recommendations, weather reports and expense records. Preserve the selected crop, observed conditions and financial assumptions throughout one traceable crop cycle. Farmers own decisions. A local maintainer reviews sources, models and online weather access.

Report tables 4.1 and 4.2 define scope. Acceptance for each functional ID follows.

| ID | Expected behaviour and acceptance |
|---|---|
| FR-1 | Valid farms and selected crops persist across reload. Invalid ranges fail. |
| FR-2 | Missing soil or weather yields an actionable limitation. |
| FR-3 | Display candidates with model inputs and season context. State where season cannot be evaluated. |
| FR-4 | Show season and dated activities after selection. Explain calendar coverage. |
| FR-5 | Display the latest condition and observation history or absence. |
| FR-6 | Explain risk using a threshold, source and dated context. |
| FR-7 | Present optional responses and local review, with no automatic field action. |
| FR-8 | Show assumed yield, area, prices, costs and computed outcome. |
| FR-9 | Present inputs and limits alongside results. |
| FR-10 | Protect dataset record maintenance, manual review and configuration. |

Quality criteria are plain language, transparent assumptions, safe advisory references, separable functions, recorded data checks, repeatable splits and versioned maintenance. Test offline use, mobile layout and recovery. Evidence and open validation needs are in REQUIREMENTS_TRACEABILITY.md.

No equipment control, diagnosis, guaranteed returns, input purchase or insurance decisions.
