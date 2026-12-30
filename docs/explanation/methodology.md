# Methodology

Why AKITA is organised as eight stages, and where each stage comes from.

## Summary

AKITA combines two frameworks:

- the **Berkeley Protocol on Digital Open Source Investigations** (OHCHR and the Human Rights Center, UC Berkeley School of Law, 2022) for the investigation phases and their documentation;
- the **intelligence cycle** for a planning stage at the start and a dissemination (report) stage at the end.

Source and information reliability is graded with the **Admiralty scale** (NATO system), A–F and 1–6.

The tool does not apply a method by itself. It makes the method visible: each stage has a place in the interface, each action is recorded with its stage, and the report shows the course of the investigation.

## Discussion

### Berkeley Protocol

The Protocol sets out professional, methodological and ethical principles, a legal framework, security, preparation, an investigation process and reporting ([Berkeley Protocol, contents](https://www.ohchr.org/sites/default/files/2024-01/OHCHR_BerkeleyProtocol.pdf)). Its chapter VI describes six phases of the investigation process (pp. 53–65):

| Protocol, ch. VI | AKITA stage |
|---|---|
| A. Online inquiries | 1 [Reconnaissance](../process/recon.md) |
| B. Preliminary assessment | 2 [Triage](../process/triage.md) |
| C. Collection | 3 [Collection](../process/collection.md) |
| D. Preservation | 4 [Preservation](../process/preservation.md) |
| E. Verification | 5 [Verification](../process/verification.md) |
| F. Investigative analysis | 6 [Analysis](../process/analysis.md) |

Preparation (ch. V, including the online investigation plan in section C and annex I) becomes stage 0 [Plan](../process/plan.md); reporting on findings (ch. VII) becomes stage 7 [Report](../process/report.md).

The Protocol was written for investigations of violations of international criminal, human rights and humanitarian law. Its documentation requirements are stricter than many research or journalistic projects need. AKITA follows them anyway, because a record that is good enough for a court is good enough for peer review, and the cost is borne by the software.

### The process is a cycle

The phases are not a one-way pipeline. Analysis opens new questions, which send the investigator back to reconnaissance. AKITA reflects this:

- the current stage of a case is computed, not set: it is the first stage with outstanding work (no research questions, findings waiting for triage, running tools, unverified evidence, open hypotheses);
- tasks can be created for any stage at any time;
- the plan can change, and LogVault keeps every version.

### Intelligence cycle

The intelligence cycle describes planning and direction, collection, processing, analysis and dissemination ([ODNI, How the IC works](https://www.intelligence.gov/how-the-ic-works)). From it AKITA takes the idea that collection follows explicit questions, and that the cycle ends with a product for a reader.

### Admiralty scale

Each item gets two independent grades: the reliability of the source (A completely reliable, B usually reliable, C fairly reliable, D not usually reliable, E unreliable, F reliability cannot be judged) and the credibility of the information (1 confirmed by other sources, 2 probably true, 3 possibly true, 4 doubtful, 5 improbable, 6 truth cannot be judged). The definitions in AKITA follow the source and information reliability matrix in appendix B of [US Army FM 2-22.3](https://www.marines.mil/Portals/1/Publications/FM%202-22.3%20%20Human%20Intelligence%20Collector%20Operations_1.pdf), which is the same scheme as NATO STANAG 2022 / AJP-2.1 ([Information evaluation, DTIC ADA428653](https://apps.dtic.mil/sti/pdfs/ADA428653.pdf)).

Notes on use:

- **F is not E.** F means there is no basis for judging the source, for example a new account. It is not a negative grade.
- **1 needs independence.** Information confirmed only by sources that copy each other is not confirmed.
- **The grades are separate.** A reliable source can report doubtful information (B4); an unknown source can publish information that independent sources confirm (F1).
- Newer editions of AJP-2.1 relabel grade 1 as "completely credible". AKITA keeps the older wording "confirmed by other sources", because it states the condition the grade requires.

### Data minimisation

Triage before collection follows the Protocol and the GDPR principle that personal data must be "adequate, relevant and limited to what is necessary" ([GDPR, art. 5(1)(c)](https://eur-lex.europa.eu/eli/reg/2016/679/oj)). See [Ethics and law](ethics-and-law.md).

### What AKITA does not do

- It does not decide relevance, proportionality or truth. Every triage decision, grade and verdict is made and justified by a person.
- It does not make an open source investigation lawful. The plan records limits; respecting them is the investigator's duty.
- It does not replace peer review. It makes review possible, by keeping the full record.

## Primary sources

- Berkeley Protocol on Digital Open Source Investigations, OHCHR and Human Rights Center UC Berkeley, 2022: <https://www.ohchr.org/sites/default/files/2024-01/OHCHR_BerkeleyProtocol.pdf>
- Office of the Director of National Intelligence, How the IC works: <https://www.intelligence.gov/how-the-ic-works>
- US Army FM 2-22.3, Human Intelligence Collector Operations, appendix B: <https://www.marines.mil/Portals/1/Publications/FM%202-22.3%20%20Human%20Intelligence%20Collector%20Operations_1.pdf>
- Information evaluation: discussion about STANAG 2022 recommendations (DTIC ADA428653): <https://apps.dtic.mil/sti/pdfs/ADA428653.pdf>
- Regulation (EU) 2016/679 (GDPR): <https://eur-lex.europa.eu/eli/reg/2016/679/oj>
