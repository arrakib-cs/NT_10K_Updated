# Language beyond the disclosure score

These comparisons use 3,861 training rows and 406 2020–24 evaluation rows. All text processing is local. The reference includes past history, observed structured cues, T and M1. The vocabulary, inverse-document frequencies, singular vectors and topic basis are training fits. The unigram and bigram representation uses sublinear TF. The character representation uses within-word three- and four-character sequences. SVD is latent semantic analysis. Nonnegative matrix factorization uses ten topics.

|Representation|AUC|Paired change from M1 with T, pointwise 95% interval|
|---|---:|---:|
|Reference|0.5932|Reference|
|Word TF-IDF|0.6054|+0.01227 [-0.00146, +0.02675]|
|Character TF-IDF|0.6077|+0.01454 [+0.00038, +0.03014]|
|SVD|0.5921|-0.00112 [-0.03555, +0.03483]|
|Nonnegative topics|0.5930|-0.00020 [-0.00246, +0.00188]|
|Equal probability blend|0.6029|+0.00968 [-0.00459, +0.02557]|

The pointwise character interval is favorable. Its centered bootstrap two-sided p-value is about 0.058 and the adjusted value is 1. The percentile and centered tests need not invert one another. There is no multiplicity-resistant result. The word-only fit obtained 0.5881. The five-way blend averages the reference and four additions before seeing outcomes. The current LM dictionary provides retrospective construct checks only. Its vintage prevents historical use.

**Selection test.** The previous character model scores 0.6426 on 502 cases, 0.6631 on the 406 with all components and 0.5527 on the other 96. On those same 406 records it exceeds the new character model. Their training populations, information sets and tuning differ. A change cannot be attributed solely to M1. See [common rows](../output/final/exhibits/common_cohort.csv) and [paired contrasts](../output/final/exhibits/common_changes.csv).

A template is unfamiliar when maximum earlier word-trigram Jaccard similarity is below 0.8 and the text is usable. 265 cases qualify. This screen does not resolve issuer dependence. Sentence encoders, financial transformers, fine-tuning and adapter training were withheld because no local model with documented eligible pretraining cutoff and within-fold provenance was supplied. No narrative was sent to an external model.

[Tables and figures](../output/final/exhibits/index.html) · [Audit](FINAL_RESEARCH_AUDIT.md)
