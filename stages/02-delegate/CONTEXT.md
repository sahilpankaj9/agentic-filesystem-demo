# Send minimum evidence

**Inputs.** The authorized evidence from stage 1 of the current run.

**Process.** Assign each issue a temporary reference. Export the reference, location, trades, and issue type. Send the export to one worker.

**Output.** Save the sent packet as `export.json`. Accept only a group, evidence references, and a proposed follow-up.
