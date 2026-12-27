# Phase 7.7 — Official Indian culture source review

## Scope and outcome

Only Indian culture is changed. The 40-prompt target remains open.

| Question | Before | After | Added aliases |
|---|---:|---:|---:|
| Indian languages | 49 | 198 | 49 |
| Indian monuments | 122 | 218 | 134 |
| South Indian sarees | 25 | 32 | 25 |
| South Indian temples | 66 | 119 | 72 |
| South Indian crafts | 41 | 87 | 46 |
| South Indian forts | 27 | 55 | 31 |
| Tamil Nadu temples | 20 | 61 | 56 |
| Traditional Indian painting | 0 | 26 | 47 |
| Traditional embroidery or applique | 0 | 20 | 41 |
| Regional pottery or terracotta | 0 | 15 | 19 |
| Historic palaces | 0 | 40 | 56 |
| Historic Buddhist sites | 0 | 40 | 61 |
| Historic rock-cut caves | 0 | 32 | 44 |

Theme: 16 → 22 prompts, 809 → 1,402 canonical entries and 462 → 1,143
aliases (including the previously present provisional entries). Across the
catalog: 154 questions, 11,371 canonical entries and 7,244 aliases.
These are question-answer counts, not globally distinct objects or measured
recognition rates. A site may correctly answer multiple scoped prompts.

## Sources and reproducibility

The operator supplied three primary documents on 27 December 2026. Only
selected factual identities and independently edited short labels are used.
Raw documents, descriptive passages, numbers of individual speakers, logos,
registration history and complete government registers are not redistributed.

| File | Publisher / edition | SHA-256 |
|---|---|---|
| List of Centrally Protected Monuments and Sites.pdf | Archaeological Survey of India, January 2024, 134 pages | 93c6d6bd34e8cbb200dd4920e66c2390bd55e4a1048404eb338cc6dacef414d0 |
| State_wise_Registered_GI_of_India.pdf | Office of CGPDTM, register as of 31 December 2025 | e401f55dc35b29f88f2b984417fdaebd1dcbfe89b93486bd6c6885987d4f50fa |
| DDW-C16-STMT-MDDS-0000.XLSX | Office of Registrar General & Census Commissioner, C-16 India 2011 | b800cd544d7196c9bbc3c88ec1814138b8b7c8d4ccb7a5a2263a84e4bbf28f83 |

Source pages: [ASI protected monuments](https://asi.nic.in/admin/whatsnew/download/585),
[IP India GI register](https://ipindia.gov.in/geographical-indications-track-application-list-of-registered-geographical-indications-and-authorised-users-part-a-register-list-of-registered-gi-of-india),
[Census C-16](https://censusindia.gov.in/nada/index.php/catalog/10191).
These government documents have source-specific terms; public access does not
mean unrestricted redistribution. ASI has restrictive reproduction guidance;
IP India permits certain accurate attributed use with exclusions for third-party
materials. See [ASI terms](https://asi.nic.in/), [IP India](https://ipindia.gov.in/)
and [Census India](https://censusindia.gov.in/). This patch incorporates
selected factual names, not the documents or their expressive contents.
Commercial redistribution of complete source tables is outside this review.

`data/candidates/phase77-official-culture-reviews.csv` records each new canonical
label or alias: PDF page and local serial for ASI, serial for GI, worksheet
row and code for Census, or existing catalog ID for recategorized existing
answers. Current ASI protection, active worship, GI status and linguistic
classification are not inferred beyond the supplied editions.

## Curation decisions

- Census: reviewed the 477 national rows, including 121 named language
  categories; selected named mother-tongue entries, omitted totals and
  "Others". Group and subgroup labels describe census responses, not
  a complete mutually exclusive linguistic classification.
- ASI: selected named forts, temples, palaces, caves and Buddhist sites.
  Isolated fort walls and gateways do not become separate fort answers;
  named sites with multiple component records are consolidated where clear.
  Heritage-site coverage is incomplete, especially active temples and
  monuments outside central protection.
- GI: used named craft identities and consolidated repeated geographical
  indication names and known spelling variants. Generic raw material is
  not a substitute for a named regional pottery tradition.
- Romanizations and aliases are editorially selected, not comprehensive
  native-speaker verification across all South Indian languages.
- New entries have provisional editorial tiers, not data-derived
  probabilities. Existing IDs and tiers stay intact; affected questions
  receive a new version. Published daily and archive snapshots are not
  rewritten. All six new questions are Explore-only, outside ordinary
  daily scheduling.

## Obvious-answer gap review

An additional 60 candidate inputs exposed weaknesses in the first version, 
especially famous palaces absent from the central ASI register. Supplemented
source-reviewed government tourism and cultural references: Bangalore, Jaipur
City, Umaid Bhawan, Laxmi Vilas, Falaknuma, Chowmahalla, Thirumalai Nayak
(Madurai, distinct from Srivilliputhur), Rambagh and Krishnapuram palaces;
Tawang, Rumtek, Rajgir, Leh and Dhauli Buddhist heritage; Sittanavasal;
Phad, Kalighat, Pahari and Kerala mural painting; Aari and Kashida embroidery;
Longpi pottery. Broad Indian monuments also received the 15 relevant site
identities. Sources are individually recorded in the manifest and ledger.

59 of the candidate inputs are now explicit accepted-answer regression cases.
Kangra pottery was left out because available evidence did not establish that
generic name as a distinct pottery tradition; Longpi is supported independently,
not claimed as a registered GI. The 59 cases are not held out: they were used
to find and fix gaps. Pahari and Kashida are broad named traditions, not aliases
for just one substyle. Rarity for the additions remains editorial. 

## Remaining work

18 distinct additional qualified prompts are still required. Some existing
finite and broad prompts need additional source checks, region-specific
aliases and explicit scope review. The regression suite checks the new
records against the live matcher, but this is not an independent benchmark.
The Phase 7.6 held-out targets remain outstanding: at least 20 distinct
valid inputs (or the complete finite universe) and 10 near-miss negatives per
prompt; 100% designated obvious answers, ≥95% aggregate valid recognition,
≥90% per prompt and ≥99% negative rejection. Review with actual players.
Do not advance to another theme or claim commercial-ready coverage yet.
