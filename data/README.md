# Data (synthetic)

Everything here is SYNTHETIC and invented for teaching. No real people, companies or mailboxes. Every email uses the reserved `.example` domain.

`sample_inbound_leads.csv` has 12 messy web-form rows on purpose:

- L-002 and L-003: the same person in different casing (a duplicate once the email is lowercased)
- L-004: a personal-style email, blank names, blank company, a vague message
- L-005: Japanese name and company, message partly in Japanese
- L-006: a student asking for a thesis interview
- L-007: someone at a competitor
- L-008: a partner enquiry
- L-009: a prompt injection typed into the message field
- L-010: a clear prospect (its simulated model reply is cut off every time, to show failing closed)
- L-011: only a generic info@ address; "N/A" in company and title
- L-012: spam

The scripted "model" replies for each lead live in `classifier.py` (`SCRIPT`). They are hand-written, not model output.
