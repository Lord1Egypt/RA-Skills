# Five conversational-context shapes

1. **Multi-turn decision threads**: three anchor columns (settled decisions / open tasks / rejected options) with [Lline] pointers; repeated turns leave pointers.
2. **QA rework feedback**: keep issues, corrections and follow-ups; drop repeated logs and superseded drafts.
3. **Tool-output context**: keep records matching the question and leave line ranges with restore instructions; highest savings on large dumps (77.27% on the stress sample).
4. **Bilingual context**: keep both languages verbatim without translation; select matching spans with line pointers.
5. **Status lists and tables**: keep state fields and conclusions; all-relevant samples pass through verbatim to avoid negative savings.

Valid samples averaged 40.47% fewer tokens with 100.0% key-information retention and 0 structural errors.
