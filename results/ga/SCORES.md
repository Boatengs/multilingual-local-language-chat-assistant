# Translation scores

chrF++ (0 to 100, higher is better) with 95% bootstrap intervals, and BLEU.

## ghananlp, Ga, en>gaa

| Model | Sentences | chrF++ | BLEU | Seconds per sentence |
|---|---|---|---|---|
| opus_mt | 500 | 53.3 (50.4 to 56.0) | 33.8 | 0.18 |
| opus_mt_ft_ghananlp | 500 | 48.7 (47.0 to 50.7) | 25.8 | 0.21 |

## ghananlp, Ga, gaa>en

| Model | Sentences | chrF++ | BLEU | Seconds per sentence |
|---|---|---|---|---|
| opus_mt_ft_ghananlp | 500 | 40.2 (38.8 to 41.6) | 18.8 | 0.21 |
| opus_mt | 500 | 33.7 (32.4 to 35.1) | 13.5 | 0.26 |
