# The philosophy behind the Intent module

This document is the conceptual grounding for `backend/agent/prompts.py`'s two-node pipeline (Analyst → Architect). It exists so a reader who never saw the original discussion can understand *why* the system is shaped the way it is — and, just as importantly, why it deliberately does **not** do the more sophisticated thing that a first read of the philosophy might suggest.

Nothing here is implemented as code. This is a design rationale, not a spec — the one exception is the roadmap item at the end, which is explicitly future and explicitly not built.

## 1. A scholastic frame for "intention"

Aquinas (*Summa Theologiae*, Prima Secundae, qq. 1–21, the treatise on the *actus humanus*) distinguishes three things ordinary usage collapses into one word, "intention":

- **Obiectum actus** — what the act *is*, under a formal description, as apprehended by practical reason. The object specifies the species of the act (q. 18, a. 2: *actus habet speciem ab obiecto*). The same physical movement can be a different kind of act depending on the object under which it's chosen — handing over money is almsgiving or bribery depending on that description.
- **Intentio** (technical sense) — not the bare willing of an end (*voluntas*), nor the choice of means (*electio*), but *motus voluntatis in finem prout ordinatur ad id quod est ad finem* (q. 12, a. 1): tending toward an end precisely as reachable through means. Intention is already relational between end and means, not the end stripped bare.
- **Finis operantis vs. finis operis** — the agent's reason for acting (why *this* person, here, now — variable, sometimes opaque even to the agent) versus what the act itself, by its species, naturally tends to produce (invariant, public).

The load-bearing move for this document: a single *obiectum actus* can serve radically different, non-transparent *fines operantis*. Getting the *electio* (the concrete means chosen) proportioned to the real *finis operantis* is where the whole thing can go wrong — captured in *bonum ex integra causa, malum ex quocumque defectu* (q. 18, a. 4, ad 3): an act is good only if every component is good; one defective component is enough to spoil it.

## 2. The translation to this system

| Scholastic term | In RAWI |
|---|---|
| *Obiectum actus* | The raw voice transcript — the literal, describable linguistic act. |
| *Intentio* (end-means relation) | The **Complexity Tier** the Analyst already classifies (`backend/agent/prompts.py`: 1-Direct / 2-Standard / 3-Complex) — today's real, if imperfect, attempt to capture how the stated request relates to what it's *for*. |
| *Finis operantis* | The user's actual underlying goal in asking — never observed directly, only inferred from the transcript and its tier. |

This reframes the bug fixed in the previous iteration (every request getting the same maximal CO-STAR treatment) in scholastic terms: the Architect was treating *finis operis* — what a "well-engineered prompt" produces by its own species — as if it were sufficient on its own, without regard for whether that species of output actually served the *finis operantis* of a one-sentence curiosity question. Sizing scaffolding to tier is, in this framing, the beginning of proportioning *electio* to *finis operantis* rather than to *finis operis* alone.

## 3. Two rival models of where "intention" lives

**(a) Correspondentist / realist.** The intention already exists, fully formed, before the formulation — the prompt is a vehicle that translates it more or less faithfully, the way a translation relates to an original. Under this model, prompt engineering is a technical-expressive problem: find the words that best capture a pre-existing content. This is roughly Davidson/Searle's picture: prior intentions have determinate satisfaction conditions before the act that fulfills them.

**(b) Anscombian / constitutive.** The agent does not have, prior to formulating, an already-determinate content that the formulation merely reports on — practical knowledge (*Intention*, §§32–48) is not observational of a pre-existing inner fact. On this view, the act of formulating the question is itself already deliberative and *constitutes*, rather than reports, the intention. There is, at best, a vague direction beforehand (a *pro tanto* desire, not yet all-things-considered) that only becomes a determinate intention in the process of trying to say it precisely.

**Evaluation:** (b) better describes what actually happens when someone "doesn't quite know what they're asking." The system already has a concrete instance of this: a one-sentence, casual request ("explícame qué significa la entidad para Aristóteles") that carries real unstated nuance the user never had to make explicit to *have* — the nuance wasn't hiding behind imprecise wording, it simply wasn't determinate yet. Model (a) would treat every such case as a translation failure to be fixed by better wording; model (b) treats it as the normal condition of a first attempt.

## 4. Why RAWI does not act on (b) with a clarification loop

The consequence usually drawn from (b) is dialectical: treat the first prompt not as a failed attempt to express something already known, but as the opening move of a Socratic *elenchos* — the system asks, the answer (even if imperfect) is material for the next formulation, deliberation converges the way Aristotle's *prohaíresis* is the *term* of deliberation, not its precondition (*EN* III 3, 1113a2–5: *bouleuton orekton*, "the deliberated-upon desired," not something given in advance of deliberating).

RAWI deliberately does not build this. The product's entire value proposition is a single, frictionless act: hold `fn`, speak once, release, the optimized prompt is already typed where the cursor was. A clarification loop — the system holding the result and asking a question back — breaks that promise structurally, not just in degree. The ambiguity model (b) correctly identifies is real, but the chosen mitigation is to **accept it as a cost**, not to resolve it with conversational friction. This is a considered tradeoff, not an oversight: the omnipresent, one-touch interaction is the product; a dialogue-based interaction would be a different product.

## 5. Future direction — not implemented

The one enrichment considered compatible with a single-touch interaction, deferred and not built: **bidirectional interpretive transparency**.

Concretely, if this is ever built: when the Architect detects real ambiguity (the transcript plausibly supports more than one distinct reading), the generated output could carry a brief, visible note of which interpretation it committed to — not a blocking question, not withheld output, just an honest trace of the *electio* actually made. A later utterance from the user (a new hotkey press, not a reply typed into a dialog) could then revise that assumption for a follow-up generation, informed by session context. The turn that produced the first output is never blocked waiting for confirmation — the transparency and the correction are both asynchronous to it.

This is a roadmap idea, not a commitment. It would touch `backend/agent/prompts.py` (Architect output format) and, for the session-context part, likely `backend/agent/graph.py`'s `AgentState`. See [docs/product-roadmap.md](./product-roadmap.md) for where this would sit relative to the already-planned Context Manager and persistent-memory phases.
