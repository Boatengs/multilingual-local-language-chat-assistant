# End to end, Claude translated Twi, Ewe and Hausa questions

Questions: data/qa/questions_revised.csv, from a translation file Sam uploaded on 23 November 2026 (raw file: data/qa/raw/revised_2026-11-23.txt). The translations were made by Claude, not by a native speaker; the file and rows are labelled "revised" for historical reasons. On 30 November 2026 Sam Boateng, who speaks Twi, Ga and Ewe, checked the Twi, Ga and Ewe questions in this file and confirmed them correct. Hausa is unchecked. The Ga questions in this file are identical to the ChatGPT set, so the Ga results in results/e2e_gpt_inputs_kb are on checked questions. Against the ChatGPT version, 14 Twi, 20 Ewe and 10 Hausa questions differ. The Ga column was identical to ChatGPT's, so Ga was not rerun.

Correct / incorrect / not attempted, out of 20.

| Sources | Twi | Ewe | Hausa |
|---|---|---|---|
| Wikipedia only | 7 / 3 / 10 | 8 / 4 / 8 | 9 / 2 / 9 |
| Plus official pages | 10 / 3 / 7 | 8 / 3 / 9 | 10 / 2 / 8 |
| Plus the pages the answers came from (leak) | 11 / 3 / 6 | 8 / 3 / 9 | 15 / 1 / 4 |

Same runs on the ChatGPT version, for comparison: Twi 11 / 12 / 16, Ewe 6 / 6 / 8, Hausa 7 / 9 / 14 correct.

Notes from comparing the two runs question by question (Wikipedia only):
- Twi wording with everyday local words is read worse by the Twi to English model: "Mantam ahe" became "How many provinces", "Ghana sidi baako" became "one Ghanaian coin".
- Ewe improved where the new wording fixed a mistranslation: government_2 now reads "How old does one have to be to vote in Ghana?" instead of a question about a child's allowance.
- Festival names are still misread in Ewe and Hausa (Homowo as "Gay Day" and "Homosexuality", Hogbetsotso as "Hogwarts"). Glossary protection on the input side is not built yet.
- Some grades changed even where the English reading was almost the same (Twi health_2, money_5). With 20 questions, a difference of two or three answers between runs is within this noise.

## What the check tells us

Ga questions are confirmed correct Ga, yet 0 of 20 are answered in every source setting, and the Ga to English model (OPUS MT gaa-en) turns them into unrelated English ("How many regions does Ghana have?" became "WHAT do we look like?"). The Ga failure is the translation model, not the questions.

Twi questions confirmed correct are misread by the Twi to English model (NLLB 1.3B) where they use everyday words such as "Mantam" (region) and "sidi" (cedi).
