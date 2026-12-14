# Viva preparation

**Opening explanation.** Farmers often move between separate crop, weather and cost tools. FasalRakshak keeps these decisions together under a farm and a crop cycle. The farmer chooses the crop. A trained classifier ranks candidates, dated field checks explain limited risks, and a scenario calculator shows how yield and price affect returns. The engineering contribution is continuity and traceability across stages.

## Data and learning

1. **What is the prediction target?** One of 22 crop labels from seven numeric inputs.
2. **Why classification?** The crop label is categorical.
3. **How does regression differ?** It predicts quantities such as yield in kg/ha.
4. **What is a decision tree?** A sequence of learned threshold tests that partitions observations into leaves.
5. **How does a split help?** It reduces class impurity in child nodes. The fitted tree uses Gini impurity.
6. **What is Random Forest?** An ensemble trained on bootstrap samples with random feature subsets at splits.
7. **Why can a forest generalize better?** Averaging partly independent trees reduces variance.
8. **How many trees?** 200 with seed 42.
9. **How is a ranking obtained?** Sort averaged class probabilities and keep up to three positive entries.
10. **Why can two candidates appear?** All remaining classes can have zero support.
11. **What does 93.5% support mean?** The forest allocates that share of class support to rice for the example. It gives no real-world harvest guarantee.
12. **What is overfitting?** Learning training-specific patterns that fail on new examples.
13. **What is leakage?** Information unavailable at prediction time influences training or evaluation.
14. **Give a concrete leakage example.** Rice nitrogen requirement in the yield CSV equals yield multiplied by 0.025.
15. **What were the inputs?** N, P, K, temperature, relative humidity, soil pH and rainfall. The benchmark does not encode season.
16. **Why scale?** Comparable scales help regularized logistic regression. Trees mainly depend on feature order.
17. **How was preprocessing isolated?** Each validation pipeline learned scaling from its own training fold.
18. **What was the split?** 1,760 development rows and 440 test rows with class proportions preserved.
19. **What is five-fold validation?** Train on four folds and evaluate on the fifth, rotating the validation fold.
20. **Why macro F1?** It gives each crop equal weight by averaging class F1 scores.
21. **Define precision.** True positives divided by predicted positives.
22. **Define recall.** True positives divided by actual positives.
23. **Define F1.** The harmonic mean of precision and recall, with a zero convention for undefined cases.
24. **Define accuracy.** Correct classifications divided by all test cases. Here 438/440.
25. **Read the confusion matrix.** Rows are actual crops, columns predicted crops. Off-diagonal cells count errors.
26. **Which model won?** Random Forest with mean validation macro F1 about 0.99372. Boosting was close.
27. **How does boosting differ?** New trees sequentially correct the existing ensemble using loss gradients.
28. **What is logistic regression doing here?** It learns a linear multiclass decision surface as a comparison.
29. **Can importance explain a specific farm?** Impurity importance summarizes all trees globally. Class medians offer comparison only.
30. **Why avoid a yield model?** The source has constructed predictors, constant climate by crop and questionable extremes. Yield is an explicit assumption.
31. **What would MAE and RMSE measure?** Average absolute error and root mean squared error in yield units. RMSE penalizes larger misses more.
32. **What would R² measure?** Improvement in squared error over predicting the evaluation mean. It can be negative.
33. **How would you validate future yield models?** Verify units and prediction-time inputs, then hold out later seasons and unseen districts.

## System and field decisions

34. **Why React?** Reusable components render the selected farm, cycle and updated forms from state.
35. **Why TypeScript?** It checks component and field contracts before building. Some API payloads still use dynamic records.
36. **What is Vite?** The development server and production asset bundler.
37. **Why FastAPI?** Typed request handling and generated OpenAPI schemas simplify integration.
38. **What is a REST resource?** An addressable record or collection such as /api/farms. GET reads, POST creates and PUT updates.
39. **Where is validation enforced?** Browser controls guide entry. Pydantic and application checks enforce rules server-side.
40. **Why SQLite?** A single local file avoids a separate database service for demonstration.
41. **Describe a relationship.** A farm has many cycles. A cycle has many recorded activities and weather entries.
42. **Why SQLAlchemy?** It maps Python entities to relational tables and manages transactional sessions.
43. **What survives a restart?** Profiles, rankings, cycles, observations, tasks, weather, estimates and settings persist in SQLite.
44. **Why store the pipeline?** Serving uses the same fitted transformations without retraining.
45. **How is administration protected?** A private key is checked on admin requests. Farmers share one local workspace.
46. **What happens offline?** The UI and inference run locally. Manual readings replace live requests.
47. **Why separate historical rain?** Subdivision annual totals describe different places and periods from a farm’s daily weather.
48. **How is rainfall risk identified?** A daily total of at least 64.5 mm triggers the IMD-based screening rule. It does not predict damage.
49. **Why skip a weighted risk score?** There are no validated weights or outcome labels.
50. **How are stage dates computed?** The illustrative IR64 calendar adds 45, 80 and 110 days to sowing. Variety and local climate can shift them.
51. **Why skip growing degree days?** Reliable daily temperatures and local crop base thresholds are missing.
52. **How is net income estimated?** Convert yield and area to production, multiply by compatible price and subtract all entered costs.
53. **What if costs are zero?** ROI is undefined. Zero production similarly makes break-even price undefined.
54. **How is modularity applied?** Offline training, field rules, HTTP routes and presentation have distinct responsibilities.
55. **How did you test integration?** Playwright ran the production build against a temporary database and verified saved results and export.
56. **What are boundary tests?** Check values immediately around a rule, such as 64.4 and 64.5 mm.
57. **What is the biggest limitation?** Benchmark accuracy has no demonstrated local field validity.
58. **What should come next?** Obtain licensed, unit-verified field data and expert-reviewed regional calendars. Validate outputs with farmers before expanding languages or satellite support.
