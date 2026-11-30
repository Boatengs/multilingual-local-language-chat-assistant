# Ga experiments (30 November 2026)

No model on the Hugging Face Hub translates Ga into English apart from OPUS-MT and copies of it (probe/out/ga_models.json). The Aletheia AI Gemma 3 translators list Ga but translate from English only. WindyTranslate/translate-gaa-en is OPUS-MT with a LoRA whose largest weight change is 8.1e-05.

Two routes were tried against OPUS-MT on the 500 GhanaNLP Ga test pairs (chrF++, 95% bootstrap interval):

| Ga to English | chrF++ | BLEU |
|---|---|---|
| OPUS-MT fine-tuned on GhanaNLP Ga (this repo) | 40.2 (38.8 to 41.6) | 18.8 |
| OPUS-MT | 33.7 (32.4 to 35.1) | 13.5 |
| Qwen2.5 14B, 8 example pairs in the prompt | 20.8 (19.6 to 22.2) | 4.6 |

| English to Ga | chrF++ | BLEU |
|---|---|---|
| OPUS-MT | 53.3 (50.4 to 56.0) | 33.8 |
| OPUS-MT fine-tuned on GhanaNLP Ga (this repo) | 48.7 (47.0 to 50.7) | 25.8 |

Training data: GhanaNLP's Ga file has 8,136 rows. 503 rows that share their English or Ga side with a test pair were removed, leaving 7,327 training pairs and 300 dev pairs (prep_log.json). Four epochs, learning rate 5e-5, batch 16, best dev epoch kept (train_log_*.json). Ga to English dev chrF++ went from 33.5 to 39.7; English to Ga did not improve on dev (48.3 to 48.4) and is worse on test, so the reply direction keeps OPUS-MT.

On the 20 Ga questions Sam checked, neither OPUS model produces a usable English question (questions_opus_mt*.csv). Qwen2.5 14B produces fluent English, but mostly a different question from the one asked ("Are you going to the Homowo festival?" for "Which people celebrate the Homowo festival?"); 0 of the 20 checked Ga questions are answered end to end with the fine-tuned model (results/e2e_checked_protect_gaft).

The GhanaNLP sentences and the checked questions differ in form: the questions are short, use English loanwords, and question words that the training data rarely has. Ga to English stays the weakest part of the assistant.
