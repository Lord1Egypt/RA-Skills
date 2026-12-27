# Per-Topic-Type Specialist Question Bank (load before bank generation)

| Topic type | High-risk specialist questions (unanswered = certain follow-up) | Drill focus |
|----------|--------------------------------|----------|
| Classic control / environment sensing | "How is this different from a retail product?" "Why is the accuracy this number?" | Increment line + data chain |
| Robot car | "How is this different from the kit?" "How were PID gains tuned?" | Increment line + tuning record (a tuning log is ammunition) |
| Wireless networking | "How do you handle packet loss / disconnection?" "Why this protocol over that one?" | Comms mechanism + protocol comparison |
| AI voice | "Why offline recognition vs an online LLM?" "What's the recognition rate, and where does it fail?" | Trade-off + rate data + failure cases |
| Machine vision | "Where did training data come from?" "What's the misclassification rate and how was it reduced?" | Dataset provenance + quantified metrics |
| Host-PC + MCU pair | "How was the protocol designed?" "How do you handle message boundaries and lost packets?" | Frame format + fault tolerance |
| Motion control | "How were parameters determined?" "What about oscillation?" | Before/after tuning curves |
| Signal processing / biomedical | "Why this sampling rate?" "What are the error sources?" | Sampling theorem + error chain |

**Bank generation rule**: classify the user's topic first (or its multi-type combination); specialist questions get ×2 weight.

**Bank generation rule**: classify the user's topic first (or multi-type combination); specialist questions from the matching row get **×2 weight** in the 22–30 question bank.
