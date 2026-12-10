# Research methodology

The unit of analysis is a comment, not a person. A thread links top-level comments to replies. A collection is a time-bound accessible sample, not a census of viewers or workers. Duplicated IDs are removed, but repeated text and accounts are not treated as independent people.

## Coding

The baseline searches configured English phrases with word boundaries and identifies candidate first-person narratives. Optional AI coding uses the same topic codebook and requires exact textual evidence. Both methods can misclassify irony, negation, hearsay, quotations and multilingual text. Evidence validation is lexical, not semantic. The method is recorded per comment, including model failures and fallback.

## Ranking

Research Significance Index (0–100): firsthand 25%, explicit specificity 25%, number of relevant topics 20%, inverse topic prevalence 15%, comment length 10%, log-scaled likes 5%. These are initial unvalidated operational proxies, not truth or credibility measures. Scores are dataset-dependent. Review both high- and low-ranked comments, and compare with engagement ranking.

## Validation plan

Create a stratified random human annotation sample; double-code it using a written codebook; measure per-topic precision, recall and F1, inter-rater agreement and ranking precision@k. Assess error by language, length, reply status and likes. Publish aggregate evaluation and model/prompt versions. No inferential population claims without an appropriate sampling design.

## Provenance

The manifest records source timestamp, scope, request count, limitations and input SHA-256. Reports record the codebook, model and method. Recollection can produce different data because comments and likes change. Store evidence locally subject to retention and deletion obligations.
