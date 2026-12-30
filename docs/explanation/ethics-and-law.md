# Ethics and law

What to consider before and during an open source investigation with AKITA. This page is guidance, not legal advice; the law that applies depends on who you are, where you are and what you investigate.

## Summary

- "Publicly available" does not mean "free to collect for any purpose". Personal data in public sources is still personal data.
- Decide and write down the purpose, scope and limits before collecting ([Plan](../process/plan.md)).
- Collect only what the purpose needs, and justify each collection ([Triage](../process/triage.md)).
- Do no harm: to the people in the material, to bystanders, to sources and to yourself.

## Discussion

### Principles of the Berkeley Protocol

The Protocol groups its principles into professional (accountability, competence, objectivity), methodological (accuracy, data minimisation, preservation, security awareness) and ethical ones (dignity, humility, inclusivity, independence, transparency) ([Berkeley Protocol, ch. II, from p. 9](https://www.ohchr.org/sites/default/files/2024-01/OHCHR_BerkeleyProtocol.pdf)). Its legal chapter covers jurisdiction, investigative powers, rules of evidence and the right to privacy and data protection (ch. III, from p. 17).

### Data protection (GDPR)

If you are in the EU or investigate people in the EU, the GDPR usually applies to the personal data you collect ([Regulation (EU) 2016/679](https://eur-lex.europa.eu/eli/reg/2016/679/oj)). The provisions most relevant to OSINT work:

| provision | meaning for an investigation | where AKITA helps |
|---|---|---|
| art. 5(1)(b) purpose limitation | collect for a specified purpose | research questions and scope in the plan |
| art. 5(1)(c) data minimisation | adequate, relevant, limited to what is necessary | triage with a required reason |
| art. 5(1)(e) storage limitation | do not keep data longer than needed | case data in one folder that you can delete |
| art. 5(2) accountability | be able to show compliance | LogVault, plan history, triage reasons |
| art. 6 lawful basis | for example legitimate interests (art. 6(1)(f)) | record your basis in the plan limits |
| art. 9 special categories | health, politics, religion, sexuality, biometrics: stricter rules | flag them in triage and notes |
| art. 14 information to data subjects | duty to inform, with exceptions | decide and record how it applies |
| art. 85 freedom of expression | national exemptions for journalism | depends on national law |
| art. 89 research | safeguards and derogations for scientific research | use pseudonymisation in shared outputs |

Research institutions and newsrooms usually have a data protection officer and an ethics committee. Ask them before profiling private persons.

### Terms of service and access

- Respect the terms of the services you query, and their rate limits. Some tools (e-mail and username checks) work by probing login or reset forms; consider whether that is acceptable for your case.
- Do not bypass access controls: no logging in with other people's credentials, no use of leaked passwords or tokens, no exploiting vulnerabilities. Unauthorised access to systems is a criminal offence in most jurisdictions.
- Do not create fake identities to join closed groups without a documented decision of your organisation; it raises legal, ethical and safety issues.
- AKITA's literature tools use legal Open Access sources only; the shadow-library script of the source repository is deliberately not registered.

### People in the material

- Bystanders and victims appear in photos and videos. Blur or omit them in outputs where they are not needed.
- Minors need extra care: avoid collecting their data unless the plan requires it.
- Namesakes: a wrong identification can harm an innocent person. Never publish an identification based on a username match alone.
- Sanctions and crime allegations about named persons can be defamatory if wrong. State certainty precisely.

### Your own safety

Distressing material (violence, abuse) affects investigators. The Protocol treats resilience and self-care as part of preparation (ch. V, section D). Limit exposure: thumbnails and muted video by default, breaks, and a person to talk to.

Exposure to the target: visiting their pages, following tracking links or checking their login forms can tell them they are being investigated. Choose the route ([Use Tor or a proxy](../how-to/use-tor-or-proxy.md)).

### Checklist before you start

1. Purpose and research questions written in the plan.
2. Lawful basis and limits written in the plan.
3. Special categories, minors and bystanders considered.
4. Routes and accounts chosen; no credentials of others.
5. Retention: when will the case data be deleted?
6. Who reviews the outputs before publication?

## Primary sources

- Berkeley Protocol on Digital Open Source Investigations, ch. II "Principles", ch. III "Legal framework", ch. V "Preparation": <https://www.ohchr.org/sites/default/files/2024-01/OHCHR_BerkeleyProtocol.pdf>
- Regulation (EU) 2016/679 (GDPR): <https://eur-lex.europa.eu/eli/reg/2016/679/oj>
