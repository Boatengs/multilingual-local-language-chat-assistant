# End to end on the checked questions, with name protection

Questions: data/qa/questions_checked.csv. Twi and Ewe are Claude's translations, Ga is ChatGPT's; Sam checked all three on 30 November 2026. Hausa is Claude's and unchecked. Protected glossary names go through translation as placeholders (kasa.protect, results/protect). Ga to English uses the fine-tuned OPUS model from results/ga.

Correct / incorrect / not attempted, out of 20.

| Sources | Twi | Ewe | Ga | Hausa (unchecked) |
|---|---|---|---|---|
| Wikipedia only | 9 / 2 / 9 | 7 / 2 / 11 | 0 / 0 / 20 | 11 / 3 / 6 |
| Plus official pages | 10 / 1 / 9 | 9 / 3 / 8 | 0 / 0 / 20 | 13 / 2 / 5 |
| Plus the pages the answers came from (leak) | 13 / 2 / 5 | 12 / 1 / 7 | 0 / 0 / 20 | 16 / 1 / 3 |

Same Twi, Ewe and Hausa questions before name protection (results/e2e_revised_inputs_kb), correct: Wikipedia only 7 / 8 / 9, official pages 10 / 8 / 10.

Festival questions (culture_1 to culture_4), correct, Wikipedia only: Twi 3 before and 3 after, Ewe 0 and 3, Hausa 2 and 4. The other changes between the two runs are on questions whose English reading did not change, which is run to run variation in retrieval and generation.
