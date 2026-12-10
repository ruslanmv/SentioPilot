# Research workbench

1. Collect accessible top-level comments and replies for one video using the official API, or import a permitted JSONL dataset.
2. Run the baseline codebook and research significance index for all unique comment IDs.
3. Vectorize comment text using TF-IDF, a multilingual sentence transformer or OllaBridge embeddings.
4. Normalize vectors and select K-means cluster count using cosine silhouette over candidates 2–10. If separation is nonpositive, keep one cluster. A fixed cluster count can be specified. Silhouette estimates use at most 2,000 records.
5. Extract descriptive terms, topic counts and a 2D truncated-SVD projection. Clusters are algorithmic groupings, not verified social categories.
6. Select a centroid-nearest comment, high-scoring comments, a low-engagement firsthand candidate, a peripheral perspective and additional representatives. Deduplicate selected identical text. Compute three nearest within-cluster neighbors per selected item using cosine similarity.
7. With explicit model processing permission, request one OllaBridge insight per cluster: title, direction, finding, action, caveat and selected evidence IDs.
8. Render the overview, similarity map, evidence and report. Review competing explanations and manually verify evidence.

Cluster share uses nonempty unique comment records as the denominator, not unique commenters. Cluster labels are exploratory. Candidate firsthand flags are heuristic. No causal inference or extrapolation to all viewers is supported.

For reproducibility, record source hash, backend, model, cluster count, codebook and collection time. Pin the model revision and perform sensitivity analysis for publication-grade studies. The workbench is not an inferential statistical instrument.

Keep the local research.json, source data and report private; redact evidence IDs, excerpts and any identifying model output before sharing. API-derived data must be handled under the applicable approvals and retention requirements.

The executive synthesis balances one representative comment from each cluster, and references original local evidence IDs. It is an additional exploratory model call when AI is enabled. Neighbor excerpts are available directly in the private dashboard, without a separate source lookup.
