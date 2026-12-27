# Phase 7.1 — Player-reported pulse and payasam recognition

27 December 2026. Player screenshots: "kollu parupu" under the pulse/legume
prompt and "paasi parupu" under the payasam prompt were rejected. Both are
legitimate in context. The live bank already had Horse gram and Parippu payasam;
the missing forms should not earn separate rarity rewards.

This release adds 72 pulse aliases, 74 payasam aliases, and one distinct
Chana dal payasam entry (estimated Uncommon, internal tier `rare`). Both exact
reported strings are regression-tested. Split moong remains distinct from
whole green gram, and split chana and split urad keep their existing IDs.
Payasam short names are explicit, question-scoped aliases, not unrestricted
ingredient acceptance or global suffix stripping. Generic "payasam" and
generic "paruppu" in the pulse question remain ineligible. Within the dessert
prompt, Paruppu is the already-recognized Parippu payasam variety.

Source references are recorded in the manifest and
`data/candidates/phase71-playtest-reviews.csv`: selected agricultural/local
pulse names, DAV Chennai's educational pulse table, culinary glossary and named
recipe equivalents. The shorter forms and spelling variants are editorial
adaptations of recognized names. No recipes or source prose are copied.
Editorial romanization review is not comprehensive native-speaker verification.

Only two questions change versions. All existing IDs, rarity tiers, and
previously saved published snapshots remain unchanged. The new aliases apply
to live-catalog practice (when the prompt is available) and newly generated
challenges; a daily or archived challenge already frozen before this release
still uses its original answer set and scores. Do not delete player or rarity
databases to apply an update.

Catalog: 148 questions, 10,409 canonical question-answer entries, 5,734 aliases.
No front-end, audio, timer, or scoring-policy changes.
