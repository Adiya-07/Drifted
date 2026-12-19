Run `python -m unittest discover -s tests -v`.

The tests cover the internal data contract, every seeded canonical answer, every proposed alias (including explicit ambiguity), example typos, native scripts, wrong-scope inputs, malformed input, provenance, and failure on missing or duplicate rows. They establish consistent behavior for the supplied dataset, but are not an independent linguistic or factual audit of every alias.
