# Analysis modes

Use the relevant row and the evidence rules in SKILL.md. The CLI records the mode in the batch JSON. The host Agent performs the following analysis.

| Mode | Flag | Deliverable |
|---|---|---|
| Quick Summary | quick | One-sentence finding, up to five key points with times, intended audience, value of watching and best intervals. Explain the recommendation. |
| Deep Analysis | deep | Chapter map. Trace each central claim through premises, reasoning, supporting examples, counterexamples, unresolved questions and conclusion. Tie visual evidence to the speaker's claims. |
| Academic Analysis | academic | Research question, theory, hypotheses, sample, identification strategy, methods, results, uncertainty, limitations and replication ideas. Distinguish demonstrated results from proposed work. Record only identifiable citations and flag missing details. |
| Critical Analysis | critical | Steelman the claim. Tabulate premises, hidden assumptions, confounders, logical gaps, evidence strength and falsifiers. For verifiable public claims prefer dated primary sources. Classify as supported, disputed, insufficient or unchecked. |
| Financial Analysis | financial | Map assumptions to economic transmission channels. Preserve date, units, currency, nominal/real basis, horizon and source. Separate realized data from forecasts. Recalculate where possible, give downside and upside scenarios with invalidation conditions. Verify material facts externally when allowed. Never turn a forecast into a personal trading instruction. |
| Language Learning | language | Produce aligned timecode, original utterance and natural translation for each segment. Default foreign speech to Chinese and Chinese speech to English. Include glossary, collocations, pronunciation traps and short exercises. Preserve uncertainty and label editorial corrections. For long inputs save the complete bilingual file in chunks, then check coverage against the original. |
| Multi-video Synthesis | synthesis | Inventory evidence and missing items. Align definitions, time periods and populations. Compare the same question across sources with per-cell timestamps, genuine contradictions, independent corroboration, shared origins and outstanding checks. With fewer than two available items label any comparison incomplete. |
| Full Transcript | transcript | Supply complete original-language timecoded text and SRT. Preserve uncertainties, channel hints and gaps, explain omissions and provide file links. If only excerpts were accessible, label the exact coverage. |

For combined requests reuse the same evidence. Attribute claims to speakers when supported. If a mode presupposes data that is absent, identify the missing evidence directly.
